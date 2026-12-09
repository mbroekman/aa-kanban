"""Open a ticket when someone joins or leaves an Auth group (GroupTicketRule).

Auth can change group membership, but some follow-up work can only be done
in-game, such as giving or taking away a corporation role: ESI cannot change
roles. A rule turns each join or leave into a ticket card for a team.
"""

import logging

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models.signals import m2m_changed
from django.utils.translation import gettext as _

from .models import Card, GroupTicketRule

logger = logging.getLogger(__name__)

SERVICE_USERNAME = "group-tickets"
JOINED = "joined"
LEFT = "left"


def service_user() -> User:
    """The user that 'creates' these cards, so the member is not pulled in."""
    user, created = User.objects.get_or_create(
        username=SERVICE_USERNAME,
        defaults={"first_name": "Group tickets", "is_active": False},
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    return user


def _characters(user: User) -> list[str]:
    """Main first, then the other characters, each with its corporation."""
    main = getattr(getattr(user, "profile", None), "main_character", None)
    chars = [
        o.character
        for o in user.character_ownerships.select_related("character").order_by(
            "character__character_name"
        )
    ]
    if main:
        chars = [main] + [c for c in chars if c.pk != main.pk]
    lines = []
    for char in chars:
        line = f"- {char.character_name} ({char.corporation_name})"
        if main and char.pk == main.pk:
            line += " " + _("**main**")
        lines.append(line)
    return lines


def _display_name(user: User) -> str:
    main = getattr(getattr(user, "profile", None), "main_character", None)
    return main.character_name if main else user.username


def build_ticket(rule: GroupTicketRule, user: User, change: str) -> tuple[str, str]:
    """Title and description of the ticket for one join or leave."""
    name = _display_name(user)
    action = rule.action or _("in-game role for %(group)s") % {"group": rule.group.name}
    if change == JOINED:
        title = _("Give %(action)s: %(name)s") % {"action": action, "name": name}
        todo = _(
            "%(name)s joined the Auth group **%(group)s**. Give them in-game: "
            "**%(action)s**."
        )
    else:
        title = _("Remove %(action)s: %(name)s") % {"action": action, "name": name}
        todo = _(
            "%(name)s left the Auth group **%(group)s**. Take away in-game: "
            "**%(action)s**."
        )
    todo %= {"name": name, "group": rule.group.name, "action": action}
    chars = _characters(user) or ["- " + _("No characters found.")]
    description = "\n\n".join(
        [
            todo,
            _("Characters of this member:") + "\n" + "\n".join(chars),
            _(
                "Check which character needs it; corporation roles can only be "
                "changed in-game. Move this card to the last column when done."
            ),
        ]
    )
    return title[:255], description


def open_tickets(user_id: int, group_ids: list[int], change: str) -> list[Card]:
    """Create one ticket per matching enabled rule. Returns the new cards."""
    from .services import create_kanban_card
    from .tasks import create_ticket_thread

    user = User.objects.filter(pk=user_id).first()
    if not user:
        return []
    rules = GroupTicketRule.objects.filter(
        group_id__in=group_ids, enabled=True
    ).select_related("group", "team__ticket_board")
    rules = (
        rules.filter(on_join=True) if change == JOINED else rules.filter(on_leave=True)
    )
    cards = []
    for rule in rules:
        board = rule.team.ticket_board
        if not board or board.is_archived or not board.lists.exists():
            logger.warning(
                "Group ticket rule %s: team %s has no usable ticket board",
                rule.pk,
                rule.team.name,
            )
            continue
        title, description = build_ticket(rule, user, change)
        card = create_kanban_card(
            board_id=board.id,
            title=title,
            creator=service_user(),
            description=description,
        )
        card.assigned_team = rule.team
        card.save(update_fields=["assigned_team", "updated_at"])
        create_ticket_thread.delay(card.pk)
        cards.append(card)
    return cards


def _schedule(user_id: int, group_ids: set[int], change: str) -> None:
    if not group_ids:
        return
    ruled = set(
        GroupTicketRule.objects.filter(
            group_id__in=group_ids, enabled=True
        ).values_list("group_id", flat=True)
    )
    if not ruled:
        return
    from .tasks import open_group_tickets

    ids = sorted(ruled)
    transaction.on_commit(lambda: open_group_tickets.delay(user_id, ids, change))


def _on_groups_changed(sender, instance, action, reverse, model, pk_set, **kwargs):
    """User.groups changed, from either side of the relation."""
    if action == "pre_clear":
        # pk_set is empty on clear: remember who/what is about to go.
        if reverse:
            instance._kanban_cleared = set(
                instance.user_set.values_list("pk", flat=True)
            )
        else:
            instance._kanban_cleared = set(instance.groups.values_list("pk", flat=True))
        return
    if action == "post_clear":
        pk_set = getattr(instance, "_kanban_cleared", set())
        change = LEFT
    elif action == "post_add":
        change = JOINED
    elif action == "post_remove":
        change = LEFT
    else:
        return
    if not pk_set:
        return
    if reverse:  # group.user_set.add(users...)
        for user_id in pk_set:
            _schedule(user_id, {instance.pk}, change)
    else:  # user.groups.add(groups...)
        _schedule(instance.pk, set(pk_set), change)


def connect_signals() -> None:
    m2m_changed.connect(
        _on_groups_changed,
        sender=User.groups.through,
        weak=False,
        dispatch_uid="aa_kanban_group_ticket_rules",
    )

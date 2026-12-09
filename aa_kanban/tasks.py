import logging
import re

from asgiref.sync import sync_to_async
from celery import shared_task
from django.contrib.auth.models import User
from django.db import close_old_connections
from django.utils.translation import gettext as _

from .models import Board, Card

try:
    from allianceauth.services.modules.discord.models import DiscordUser
except ImportError:
    DiscordUser = None

logger = logging.getLogger(__name__)


def notify_card_creator(
    card: Card,
    message: str,
    actor: User | None = None,
    posted_in_thread: bool = True,
) -> None:
    """Send the card's creator a Discord DM about a change to their card.

    Skipped when the creator made the change themselves, or when they are
    already an assignee or a member of the card's assigned team, since they
    are informed through those existing channels and would otherwise be
    notified twice. For the same reason it is skipped when the card has a
    ticket thread (the creator is in it) and the change is also posted there;
    pass posted_in_thread=False for changes the thread does not get.
    """
    creator_id = card.created_by_id
    if not creator_id or (actor is not None and creator_id == actor.id):
        return

    if posted_in_thread and card.discord_thread_id:
        return

    if card.assignees.filter(pk=creator_id).exists():
        return

    if (
        card.assigned_team_id
        and card.assigned_team.get_all_members().filter(pk=creator_id).exists()
    ):
        return

    try:
        from aadiscordbot.tasks import send_direct_message_by_user_id
    except ImportError:
        logger.warning("aadiscordbot is not installed or available.")
        return

    send_direct_message_by_user_id.delay(creator_id, str(message))


def _format_description_for_discord(description: str, site_url: str = "") -> str:
    """Format markdown description for Discord, making relative URLs absolute."""
    if not description:
        return ""

    text = description
    if site_url:
        text = re.sub(
            r"\]\((/(?:media|static)/[^)]+)\)",
            rf"]({site_url}\1)",
            text,
        )

    text = re.sub(
        r"!\[([^\]]*)\]\((https?://[^)]+)\)",
        r"[\1](\2)",
        text,
    )
    return text


def _split_discord_message(content: str, max_length: int = 1900) -> list[str]:
    """Split content into chunks that fit within Discord's message length limit."""
    if len(content) <= max_length:
        return [content]

    chunks = []
    lines = content.splitlines(keepends=True)
    current_chunk = ""
    for line in lines:
        if len(current_chunk) + len(line) <= max_length:
            current_chunk += line
        else:
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""
            while len(line) > max_length:
                chunks.append(line[:max_length])
                line = line[max_length:]
            current_chunk = line
    if current_chunk:
        chunks.append(current_chunk)
    return chunks


async def _drop_stale_db_connection() -> None:
    """Close a database connection the server has dropped.

    The Discord bot runs for days. Without this, its first query after the
    database's idle timeout fails with "Lost connection to MySQL server".
    """
    await sync_to_async(close_old_connections)()


async def _send_stale_cards_discord(bot, channel_id: int, message_content: str):
    """Async task run inside aadiscordbot to send stale card alerts to a Discord channel."""
    try:
        channel = bot.get_channel(channel_id)
        if not channel:
            try:
                channel = await bot.fetch_channel(channel_id)
            except Exception as e:
                logger.error(
                    f"Discord channel with ID {channel_id} not found by bot: {e}"
                )
                return

        for chunk in _split_discord_message(message_content, max_length=1900):
            await channel.send(content=chunk)

        logger.info(f"Sent stale cards notification to Discord channel {channel_id}")
    except Exception as e:
        logger.exception(f"Error in _send_stale_cards_discord: {e}")


def format_stale_cards_message(board, stale_cards) -> str:
    """Format a Discord message summarizing stale cards on a board."""
    from django.conf import settings
    from django.urls import reverse
    from django.utils import timezone

    count = len(stale_cards)
    site_url = getattr(settings, "SITE_URL", "").rstrip("/")
    try:
        board_path = reverse(
            "aa_kanban:board_detail", kwargs={"board_slug": board.slug}
        )
    except Exception:
        board_path = f"/kanban/board/{board.slug}/"
    board_url = f"{site_url}{board_path}" if site_url else board_path

    now = timezone.now()
    header = _(
        "⚠️ **Kanban Alert: Stale Cards on '{board_name}'** ⚠️\n"
        "There are **{count}** card(s) that have been inactive for more than **{hours}** hour(s):\n"
    ).format(
        board_name=board.name,
        count=count,
        hours=board.stale_card_alert_hours,
    )

    lines = [str(header)]
    max_display = 15
    for card in stale_cards[:max_display]:
        last_activity = card.updated_at
        if (
            hasattr(card, "last_comment_time")
            and card.last_comment_time
            and card.last_comment_time > last_activity
        ):
            last_activity = card.last_comment_time

        diff = now - last_activity
        hours_inactive = int(diff.total_seconds() // 3600)
        days = hours_inactive // 24
        remaining_hours = hours_inactive % 24
        if days > 0:
            duration_str = f"{days}d {remaining_hours}h"
        else:
            duration_str = f"{hours_inactive}h"

        assignee_names = [u.username for u in card.assignees.all()]
        assignee_str = (
            ", ".join(assignee_names) if assignee_names else str(_("Unassigned"))
        )

        lines.append(
            str(
                _(
                    "• **{title}** (List: `{list_name}`, Inactive: **{duration}**, Assigned: {assignees})"
                ).format(
                    title=card.title,
                    list_name=card.list.name,
                    duration=duration_str,
                    assignees=assignee_str,
                )
            )
        )

    if count > max_display:
        lines.append(
            str(
                _("\n*... and {extra_count} more card(s).*").format(
                    extra_count=count - max_display
                )
            )
        )

    lines.append(str(_("\n🔗 [View Board]({url})").format(url=board_url)))
    return "\n".join(lines)


@shared_task
def check_stale_cards():
    """Periodically check all boards with stale_card_alert_hours configured and alert Discord."""
    from aa_kanban.utils import send_discord_webhook

    boards = Board.objects.filter(stale_card_alert_hours__gt=0)
    for board in boards:
        stale_cards = list(board.get_stale_cards())
        if not stale_cards:
            continue

        message = format_stale_cards_message(board, stale_cards)
        channel_id = board.discord_alert_channel_id or board.discord_ticket_channel_id
        webhook_url = board.discord_alert_webhook or board.discord_webhook_cards

        sent_bot = False
        alert_dispatched = False
        if channel_id:
            try:
                from aadiscordbot.tasks import run_task_function

                run_task_function.apply_async(
                    args=["aa_kanban.tasks._send_stale_cards_discord"],
                    kwargs={
                        "task_args": [channel_id, message],
                        "task_kwargs": {},
                    },
                    queue="aadiscordbot",
                )
                sent_bot = True
                alert_dispatched = True
            except ImportError:
                logger.warning(
                    "aadiscordbot is not available, falling back to webhook if configured."
                )

        if not sent_bot and webhook_url:
            send_discord_webhook(webhook_url, message)
            alert_dispatched = True

        if alert_dispatched:
            from django.utils import timezone

            Card.objects.filter(pk__in=[c.pk for c in stale_cards]).update(
                last_stale_alert_at=timezone.now()
            )


@shared_task
def archive_done_cards():
    """Archive cards that have sat in a board's last list past archive_after_days."""
    from datetime import timedelta

    from django.db.models.functions import Coalesce
    from django.utils import timezone

    boards = Board.objects.filter(archive_after_days__gt=0)
    for board in boards:
        last_list = board.lists.order_by("order", "id").last()
        if not last_list:
            continue

        cutoff = timezone.now() - timedelta(days=board.archive_after_days)
        stale_done_cards = (
            last_list.cards.filter(is_archived=False)
            .annotate(effective_entry=Coalesce("moved_to_list_at", "created_at"))
            .filter(effective_entry__lte=cutoff)
        )

        count = stale_done_cards.update(is_archived=True, archived_at=timezone.now())
        if count:
            logger.info(
                f"Archived {count} card(s) on board '{board.name}' past the "
                f"{board.archive_after_days}-day limit."
            )


async def _create_discord_thread(bot, card_id: int):
    try:
        await _drop_stale_db_connection()
        # Load card and settings asynchronously
        card = await sync_to_async(
            Card.objects.select_related("assigned_team", "created_by", "list__board")
            .prefetch_related("labels")
            .get
        )(pk=card_id)

        # Prioritize the board's specific ticket channel
        channel_id = card.list.board.discord_ticket_channel_id
        if not channel_id:
            logger.warning(
                "No ticket_channel_id configured on board, skipping Discord thread creation."
            )
            return

        channel = bot.get_channel(channel_id)
        if not channel:
            try:
                channel = await bot.fetch_channel(channel_id)
            except Exception as e:
                logger.error(
                    f"Discord channel with ID {channel_id} not found by bot: {e}"
                )
                return

        # Prepare mentions
        mentions = []
        creator_discord = None
        if DiscordUser:
            try:
                creator_discord = await sync_to_async(
                    DiscordUser.objects.filter(user=card.created_by).first
                )()
                if creator_discord:
                    mentions.append(f"<@{creator_discord.uid}>")
            except Exception as e:
                logger.warning(
                    f"Could not fetch discord user for {card.created_by.username}: {e}"
                )

        assigned_team_msg = ""
        if card.assigned_team:
            assigned_team_msg = _("**Assigned Team:** {team_name}").format(
                team_name=card.assigned_team.name
            )
            if card.assigned_team.discord_role_id:
                assigned_team_msg += f" <@&{card.assigned_team.discord_role_id}>"
        thread_name = _("Ticket #{card_id}: {card_title}").format(
            card_id=card.id, card_title=card.title[:80]
        )
        message_content = _("🎫 **New Ticket Submitted** 🎫\n")
        message_content += _("**Title:** {card_title}\n").format(card_title=card.title)
        message_content += _("**Reporter:** {username} {mentions}\n").format(
            username=card.created_by.username, mentions=" ".join(mentions)
        )
        labels = list(card.labels.all())
        if labels:
            label_names = ", ".join(lbl.name for lbl in labels)
            message_content += _("**Type:** {labels}\n").format(labels=label_names)
        if assigned_team_msg:
            message_content += f"{assigned_team_msg}\n"

        from django.conf import settings

        site_url = getattr(settings, "SITE_URL", "").rstrip("/")
        if card.description:
            formatted_desc = _format_description_for_discord(
                card.description, site_url=site_url
            )
            message_content += f"\n**Description:**\n{formatted_desc}\n"

        try:
            import discord
        except ImportError:
            discord = None

        # Create a private thread directly on the channel (a thread created
        # from a message can only ever be public), then post the starter
        # message inside it so the ticket stays visible only to invited members.
        try:
            thread = await channel.create_thread(
                name=thread_name,
                type=discord.ChannelType.private_thread if discord else None,
                invitable=False,
            )
            for chunk in _split_discord_message(message_content):
                await thread.send(content=chunk)

            # Save the thread ID on the card
            card.discord_thread_id = thread.id
            await sync_to_async(card.save)(update_fields=["discord_thread_id"])
            logger.info(f"Created Discord thread {thread.id} for card {card.id}")

            # Invite the ticket creator so they can see their own private thread
            if creator_discord:
                try:
                    creator_target = (
                        discord.Object(id=creator_discord.uid)
                        if discord and hasattr(discord, "Object")
                        else type("DiscordObject", (), {"id": creator_discord.uid})()
                    )
                    await thread.add_user(creator_target)
                except Exception as creator_err:
                    logger.warning(
                        f"Failed to invite creator {creator_discord.uid} to thread: {creator_err}"
                    )

            # Auto-invite team members if a team is assigned
            if card.assigned_team and DiscordUser:
                try:
                    all_team_members = await sync_to_async(list)(
                        card.assigned_team.get_all_members()
                    )
                    team_discord_users = await sync_to_async(list)(
                        DiscordUser.objects.filter(user__in=all_team_members)
                    )
                    for du in team_discord_users:
                        try:
                            user_target = (
                                discord.Object(id=du.uid)
                                if discord and hasattr(discord, "Object")
                                else type("DiscordObject", (), {"id": du.uid})()
                            )
                            await thread.add_user(user_target)
                        except Exception as add_err:
                            logger.warning(
                                f"Failed to auto-invite DiscordUser {du.uid} to thread: {add_err}"
                            )
                except Exception as team_err:
                    logger.warning(
                        f"Error fetching Discord users for auto-invite: {team_err}"
                    )

        except Exception as e:
            if (
                discord
                and hasattr(discord, "errors")
                and isinstance(
                    e, (discord.errors.Forbidden, discord.errors.HTTPException)
                )
            ):
                logger.error(f"Discord error creating thread for card {card.id}: {e}")
            else:
                logger.exception(
                    f"Error creating Discord thread for card {card.id}: {e}"
                )

    except Card.DoesNotExist:
        logger.error(f"Card {card_id} does not exist.")
    except Exception as e:
        logger.exception(f"Error in _create_discord_thread: {e}")


@shared_task
def create_ticket_thread(card_id: int):
    """
    Celery task that delegates to aadiscordbot's run_task_function
    to run async code in the discord bot context.
    """
    try:
        from aadiscordbot.tasks import run_task_function

        # Instruct aadiscordbot to run our async function inside its event loop
        run_task_function.apply_async(
            args=["aa_kanban.tasks._create_discord_thread"],
            kwargs={"task_args": [card_id], "task_kwargs": {}},
            queue="aadiscordbot",
        )
    except ImportError:
        logger.error("aadiscordbot is not installed or available.")


async def _send_discord_thread_message(
    bot,
    thread_id: int,
    message_content: str,
    team_id: int | None = None,
    invite_user_id: int | None = None,
    remove_user_id: int | None = None,
):
    """Send an update message to a Discord ticket thread.

    Optionally auto-invites a team's members (team_id), invites a single
    user (invite_user_id), or removes a single user (remove_user_id) -
    used to keep thread access in sync with a card's Assignees.
    """
    try:
        await _drop_stale_db_connection()
        thread = bot.get_channel(thread_id)
        if not thread:
            try:
                thread = await bot.fetch_channel(thread_id)
            except Exception as e:
                logger.error(
                    f"Discord thread with ID {thread_id} not found by bot: {e}"
                )
                return

        await thread.send(content=message_content)
        logger.info(f"Posted update message to Discord thread {thread_id}")

        if team_id:
            from .models import KanbanTeam

            try:
                team = await sync_to_async(KanbanTeam.objects.get)(pk=team_id)
                try:
                    import discord
                except ImportError:
                    discord = None

                if DiscordUser:
                    all_team_members = await sync_to_async(list)(team.get_all_members())
                    team_discord_users = await sync_to_async(list)(
                        DiscordUser.objects.filter(user__in=all_team_members)
                    )
                for du in team_discord_users:
                    try:
                        user_target = (
                            discord.Object(id=du.uid)
                            if discord and hasattr(discord, "Object")
                            else type("DiscordObject", (), {"id": du.uid})()
                        )
                        await thread.add_user(user_target)
                    except Exception as add_err:
                        logger.warning(
                            f"Failed to auto-invite user {du.uid} to thread: {add_err}"
                        )
            except Exception as team_err:
                logger.warning(
                    f"Error auto-inviting team members to thread: {team_err}"
                )

        if (invite_user_id or remove_user_id) and DiscordUser:
            try:
                import discord
            except ImportError:
                discord = None

            if invite_user_id:
                try:
                    du = await sync_to_async(
                        DiscordUser.objects.filter(user_id=invite_user_id).first
                    )()
                    if du:
                        user_target = (
                            discord.Object(id=du.uid)
                            if discord and hasattr(discord, "Object")
                            else type("DiscordObject", (), {"id": du.uid})()
                        )
                        await thread.add_user(user_target)
                except Exception as invite_err:
                    logger.warning(f"Failed to invite assignee: {invite_err}")

            if remove_user_id:
                try:
                    du = await sync_to_async(
                        DiscordUser.objects.filter(user_id=remove_user_id).first
                    )()
                    if du:
                        user_target = (
                            discord.Object(id=du.uid)
                            if discord and hasattr(discord, "Object")
                            else type("DiscordObject", (), {"id": du.uid})()
                        )
                        await thread.remove_user(user_target)
                except Exception as remove_err:
                    logger.warning(f"Failed to remove assignee: {remove_err}")

    except Exception as e:
        logger.exception(f"Error in _send_discord_thread_message: {e}")


@shared_task
def notify_ticket_thread(
    thread_id: int,
    message_content: str,
    team_id: int | None = None,
    invite_user_id: int | None = None,
    remove_user_id: int | None = None,
):
    """Celery task to post an update message to a card's Discord thread."""
    if not thread_id:
        return

    try:
        from aadiscordbot.tasks import run_task_function

        run_task_function.apply_async(
            args=["aa_kanban.tasks._send_discord_thread_message"],
            kwargs={
                "task_args": [thread_id, str(message_content)],
                "task_kwargs": {
                    "team_id": team_id,
                    "invite_user_id": invite_user_id,
                    "remove_user_id": remove_user_id,
                },
            },
            queue="aadiscordbot",
        )
    except ImportError:
        logger.warning("aadiscordbot is not installed or available.")


async def _close_discord_thread(bot, thread_id: int, status_message: str | None = None):
    """Post a closing message, then archive and lock a Discord ticket thread.

    An optional status_message (e.g. the "card moved" update) is posted first,
    in the same coroutine, so it always lands before the thread is locked.
    """
    try:
        await _drop_stale_db_connection()
        thread = bot.get_channel(thread_id)
        if not thread:
            try:
                thread = await bot.fetch_channel(thread_id)
            except Exception as e:
                logger.error(
                    f"Discord thread with ID {thread_id} not found by bot: {e}"
                )
                return

        if status_message:
            await thread.send(content=status_message)
        await thread.send(
            content=_(
                "🔒 This ticket has been marked as done and this thread is now closed."
            )
        )
        await thread.edit(archived=True, locked=True)
        logger.info(f"Closed Discord thread {thread_id}")
    except Exception as e:
        logger.exception(f"Error closing Discord thread {thread_id}: {e}")


@shared_task
def close_ticket_thread(thread_id: int, status_message: str | None = None):
    """Celery task to archive and lock a card's Discord thread."""
    if not thread_id:
        return

    try:
        from aadiscordbot.tasks import run_task_function

        run_task_function.apply_async(
            args=["aa_kanban.tasks._close_discord_thread"],
            kwargs={
                "task_args": [thread_id],
                "task_kwargs": {"status_message": status_message},
            },
            queue="aadiscordbot",
        )
    except ImportError:
        logger.warning("aadiscordbot is not installed or available.")


def dispatch_ticket_thread_move(card: Card, target_list, status_message: str) -> bool:
    """Tell a card's Discord thread that the card moved to another column.

    When the card lands in the board's last column (Done), behavior depends
    on ``board.ticket_close_behavior``:
    - ``auto_close``: close and lock the thread automatically and return True.
    - ``stay_open`` / ``ask``: post the status update only and return False.
    """
    if not card.discord_thread_id:
        return False

    board = target_list.board
    last_list = board.lists.order_by("order", "id").last()
    if (
        last_list
        and last_list.pk == target_list.pk
        and board.ticket_close_behavior == Board.ThreadCloseBehavior.AUTO_CLOSE
    ):
        close_ticket_thread.delay(card.discord_thread_id, str(status_message))
        return True

    notify_ticket_thread.delay(card.discord_thread_id, str(status_message))
    return False


@shared_task
def open_group_tickets(user_id: int, group_ids: list[int], change: str):
    """Open tickets for a group join or leave (see group_tickets.GroupTicketRule)."""
    from .group_tickets import open_tickets

    cards = open_tickets(user_id, group_ids, change)
    if cards:
        logger.info(
            "Opened %s group ticket(s) for user %s (%s)", len(cards), user_id, change
        )

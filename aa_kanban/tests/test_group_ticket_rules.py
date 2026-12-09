"""Group ticket rules: a group join or leave opens a ticket (TASK-130)."""

import json
from unittest.mock import patch

import pytest
from allianceauth.authentication.models import CharacterOwnership
from allianceauth.eveonline.models import EveCharacter
from allianceauth.tests.auth_utils import AuthUtils
from django.contrib.auth.models import Group
from django.test import Client
from django.urls import reverse

from aa_kanban.group_tickets import JOINED, LEFT, SERVICE_USERNAME
from aa_kanban.models import Board, Card, GroupTicketRule, KanbanTeam


@pytest.fixture
def setup(db):
    board = Board.objects.create(name="Tickets", slug="tickets", is_ticket_board=True)
    team = KanbanTeam.objects.create(name="Director", ticket_board=board)
    group = Group.objects.create(name="Industrialist")
    other = Group.objects.create(name="Pilots")
    rule = GroupTicketRule.objects.create(
        group=group, team=team, action="Factory Manager role"
    )
    user = AuthUtils.create_user("pilot")
    main = EveCharacter.objects.create(
        character_id=1001,
        character_name="Main Pilot",
        corporation_id=98000001,
        corporation_name="Game of Drones",
        corporation_ticker="GOD",
    )
    alt = EveCharacter.objects.create(
        character_id=1002,
        character_name="Alt Builder",
        corporation_id=98000001,
        corporation_name="Game of Drones",
        corporation_ticker="GOD",
    )
    for char in (main, alt):
        CharacterOwnership.objects.create(
            user=user, character=char, owner_hash=f"hash-{char.pk}"
        )
    user.profile.main_character = main
    user.profile.save()
    return {
        "board": board,
        "team": team,
        "group": group,
        "other": other,
        "rule": rule,
        "user": user,
    }


@pytest.fixture
def run_now():
    """Run the Celery task inline and skip the Discord thread."""
    from aa_kanban import tasks

    with (
        patch.object(tasks.create_ticket_thread, "delay") as thread,
        patch.object(
            tasks.open_group_tickets,
            "delay",
            side_effect=lambda *a: tasks.open_group_tickets(*a),
        ),
    ):
        yield thread


def _cards():
    return list(Card.objects.order_by("id"))


@pytest.mark.django_db(transaction=True)
def test_join_opens_ticket_with_characters(setup, run_now):
    setup["user"].groups.add(setup["group"])

    [card] = _cards()
    assert card.title == "Give Factory Manager role: Main Pilot"
    assert card.assigned_team == setup["team"]
    assert card.list.board == setup["board"]
    assert card.created_by.username == SERVICE_USERNAME
    assert "Main Pilot (Game of Drones) **main**" in card.description
    assert "Alt Builder (Game of Drones)" in card.description
    run_now.assert_called_once_with(card.pk)


@pytest.mark.django_db(transaction=True)
def test_leave_and_reverse_side_open_ticket(setup, run_now):
    setup["user"].groups.add(setup["group"])
    setup["group"].user_set.remove(setup["user"])

    titles = [c.title for c in _cards()]
    assert titles == [
        "Give Factory Manager role: Main Pilot",
        "Remove Factory Manager role: Main Pilot",
    ]


@pytest.mark.django_db(transaction=True)
def test_clear_counts_as_leave(setup, run_now):
    setup["user"].groups.add(setup["group"], setup["other"])
    setup["user"].groups.clear()

    assert [c.title.split(":")[0] for c in _cards()] == [
        "Give Factory Manager role",
        "Remove Factory Manager role",
    ]


@pytest.mark.django_db(transaction=True)
def test_no_ticket_for_other_groups_or_disabled_rule(setup, run_now):
    setup["user"].groups.add(setup["other"])
    setup["rule"].enabled = False
    setup["rule"].save()
    setup["user"].groups.add(setup["group"])

    assert _cards() == []


@pytest.mark.django_db(transaction=True)
def test_on_join_only(setup, run_now):
    setup["rule"].on_leave = False
    setup["rule"].save()
    setup["user"].groups.add(setup["group"])
    setup["user"].groups.remove(setup["group"])

    assert len(_cards()) == 1


@pytest.mark.django_db
def test_open_tickets_skips_team_without_board(setup):
    from aa_kanban.group_tickets import open_tickets

    setup["team"].ticket_board = None
    setup["team"].save()
    assert open_tickets(setup["user"].pk, [setup["group"].pk], JOINED) == []
    assert open_tickets(999999, [setup["group"].pk], LEFT) == []


@pytest.mark.django_db
def test_settings_api_saves_and_deletes_rule(setup):
    manager = AuthUtils.create_user("manager")
    AuthUtils.add_main_character(manager, "Director Pilot", character_id=91501)
    for perm in ("basic_access", "manage_boards"):
        AuthUtils.add_permission_to_user_by_name(f"aa_kanban.{perm}", manager)
    client = Client()
    client.force_login(manager)

    resp = client.post(
        reverse("aa_kanban:spa_api_save_group_ticket_rule"),
        json.dumps(
            {
                "group_id": setup["other"].pk,
                "team_id": setup["team"].pk,
                "on_join": True,
                "on_leave": False,
                "action": "Hangar access",
                "enabled": True,
            }
        ),
        content_type="application/json",
    )
    assert resp.status_code == 200
    rules = resp.json()["group_ticket_rules"]
    assert {r["group_name"] for r in rules} == {"Industrialist", "Pilots"}

    dup = client.post(
        reverse("aa_kanban:spa_api_save_group_ticket_rule"),
        json.dumps({"group_id": setup["group"].pk, "team_id": setup["team"].pk}),
        content_type="application/json",
    )
    assert dup.status_code == 400

    resp = client.post(
        reverse(
            "aa_kanban:spa_api_delete_group_ticket_rule",
            args=[setup["rule"].pk],
        )
    )
    assert resp.status_code == 200
    assert not GroupTicketRule.objects.filter(pk=setup["rule"].pk).exists()

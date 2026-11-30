"""Tests for aa_kanban auth_hooks."""

import pytest
from django.contrib.auth.models import Permission, User
from django.test import RequestFactory

from aa_kanban import auth_hooks
from aa_kanban.models import Board, KanbanGroup


@pytest.fixture
def user_with_basic_access(db):
    user = User.objects.create_user(username="basic_user", email="basic@example.com")
    perm = Permission.objects.get(
        codename="basic_access", content_type__app_label="aa_kanban"
    )
    user.user_permissions.add(perm)
    return user


@pytest.fixture
def user_without_basic_access(db):
    return User.objects.create_user(
        username="no_access_user", email="no_access@example.com"
    )


@pytest.mark.django_db
class TestAuthHooks:
    def test_menu_item_hidden_for_standard_user_with_only_member_boards(
        self, user_with_basic_access
    ):
        Board.objects.create(name="Public Board", is_members_board=True)
        factory = RequestFactory()
        request = factory.get("/")
        request.user = user_with_basic_access

        assert auth_hooks.AaKanbanMenuItem().render(request) == ""
        members_rendered = auth_hooks.AaKanbanMembersMenuItem().render(request)
        assert "Member Boards" in members_rendered

    def test_menu_item_render_with_non_member_board_access(
        self, user_with_basic_access
    ):
        group = KanbanGroup.objects.create(name="Ops")
        group.members.add(user_with_basic_access)
        board = Board.objects.create(name="Ops Board", is_members_board=False)
        board.view_groups.add(group)

        factory = RequestFactory()
        request = factory.get("/")
        request.user = user_with_basic_access

        rendered = auth_hooks.AaKanbanMenuItem().render(request)
        assert rendered != ""
        assert "Kanban" in rendered

    def test_menu_item_render_for_board_manager(self, user_with_basic_access):
        group = KanbanGroup.objects.create(name="Managers", can_manage_boards=True)
        group.members.add(user_with_basic_access)

        factory = RequestFactory()
        request = factory.get("/")
        request.user = user_with_basic_access

        rendered = auth_hooks.AaKanbanMenuItem().render(request)
        assert rendered != ""
        assert "Kanban" in rendered

    def test_menu_item_render_without_permission(self, user_without_basic_access):
        factory = RequestFactory()
        request = factory.get("/")
        request.user = user_without_basic_access

        menu_item = auth_hooks.AaKanbanMenuItem()
        rendered = menu_item.render(request)
        assert rendered == ""

    def test_register_hooks(self):
        menu = auth_hooks.register_menu()
        assert isinstance(menu, auth_hooks.AaKanbanMenuItem)

        url_hook = auth_hooks.register_urls()
        assert url_hook.include_pattern.app_name == "aa_kanban"
        assert "kanban" in str(url_hook.include_pattern.pattern)

---
id: TASK-125
title: Hide main Kanban menu item for users who only see public member boards
status: Done
assignee: []
created_date: '2026-11-30 16:59'
updated_date: '2026-11-30 17:02'
labels:
  - enhancement
dependencies: []
ordinal: 509000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Standard users with basic_access currently see both Member Boards and the main Kanban (All Boards) menu item. Restrict AaKanbanMenuItem in auth_hooks.py so it is only rendered for board managers or users with access to at least one active non-member board.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 AaKanbanMenuItem.render() returns empty string when a user only has access to public member boards (is_members_board=True)
- [ ] #2 AaKanbanMenuItem.render() renders the menu item when user_can_manage_boards(user) is True or user has access to an active non-member board
- [ ] #3 Unit tests in test_auth_hooks.py cover standard users, KanbanGroup members, and board managers
<!-- AC:END -->

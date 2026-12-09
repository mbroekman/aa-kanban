---
id: TASK-130
title: >-
  Group membership rules: open a ticket when someone joins or leaves an Auth
  group
status: Done
assignee: []
created_date: '2026-12-09 07:12'
updated_date: '2026-12-09 08:27'
labels: []
dependencies: []
ordinal: 513000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Directors need to grant or revoke in-game corp roles by hand (ESI cannot change roles). When a user is added to or removed from a configured Auth group (e.g. Industrialist), open a ticket card for a chosen team with the user's characters in the corp and what to do in-game.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Rules configurable in the SPA settings (group, team, join/leave, in-game action text, enabled)
- [x] #2 Adding or removing a user from a ruled group creates one ticket card on the team's ticket board and a Discord ticket thread
- [x] #3 The card lists the user's main and their characters, and says whether the role must be given or removed
- [x] #4 The member is not invited to the ticket thread
- [x] #5 Tests cover add, remove, clear, disabled rule and non-ruled groups
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Released in v2.1.12 and deployed to prod 2026-12-09. Rule Industrialist -> Director (action 'Industrialist role') created on prod.
<!-- SECTION:NOTES:END -->

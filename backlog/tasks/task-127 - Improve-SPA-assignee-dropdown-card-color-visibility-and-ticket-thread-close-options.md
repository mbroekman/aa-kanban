---
id: TASK-127
title: >-
  Improve SPA assignee dropdown, card color visibility, and ticket thread close
  options
status: Done
assignee: []
created_date: '2026-12-05 06:32'
updated_date: '2026-12-05 13:14'
labels: []
dependencies: []
ordinal: 511000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Address three aa-kanban SPA usability issues: 1) Filter available assignees to active main-character users with Kanban access and replace the badge wall with a dropdown selector; 2) Render full tinted card backgrounds for card colors in BoardView and SummaryView; 3) Add per-board ticket_close_behavior setting (stay_open, auto_close, ask) with an in-page close-thread confirmation dialog.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Assignee list excludes unlinked/alt/non-Kanban accounts and uses a dropdown in CardDetailDialog
- [x] #2 Card colors render clearly across the ticket card in BoardView and SummaryView in both light and dark themes
- [x] #3 Board settings include ticket_close_behavior (Stay open, Automatically close tickets, Ask if to close the ticket) and moving a ticket card to the last list honors it
<!-- AC:END -->

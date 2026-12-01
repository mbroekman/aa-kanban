---
id: TASK-126
title: Show installed aa-kanban version instead of Modern UI badge in SPA header
status: Done
assignee: []
created_date: '2026-12-01 07:55'
updated_date: '2026-12-01 08:12'
labels:
  - enhancement
dependencies: []
ordinal: 510000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Replace the static 'Modern UI' badge in frontend/src/App.tsx with the actual installed aa_kanban.__version__ returned by the SPA bootstrap API.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 SPA bootstrap endpoint returns version: __version__
- [ ] #2 frontend/src/App.tsx renders v{version} instead of 'Modern UI'
- [ ] #3 SPA bundle rebuilt and unit test verifies version in bootstrap response
<!-- AC:END -->

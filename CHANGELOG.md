# Changelog

All notable changes to this project will be documented in this file.

## [2.1.12] - 2026-12-09

### Added

- **Group tickets:** a rule in Settings > Group tickets opens a ticket for a team when someone joins or leaves an Auth group, for work that can only be done in-game, such as giving or taking away a corporation role. The ticket lands on the team's ticket board with a Discord ticket thread, names the in-game action, and lists the member's main and characters with their corporation. The member is not added to the thread.

## [2.1.11] - 2026-12-06

### Fixed

- **SPA bundle path:** v2.1.10 shipped the SPA bundle in a nested `spa/assets/assets/` folder, so the board page could not load its JavaScript and CSS. The bundle is back in `spa/assets/`, `frontend/build.ps1` no longer nests the folder, and a test checks that the files `spa.html` loads ship in the package.

## [2.1.10] - 2026-12-06

### Changed

- **Team and group user selection (TASK-129):** The Edit Team and Edit Group dialogs in Settings now pick users from a dropdown and show the selected users as removable chips, instead of one toggle button per user. The selector is a shared `UserMultiSelect` component, also used for card assignees.

## [2.1.9] - 2026-12-06

### Changed

- **Assignee dropdown & filtered main-character users (TASK-127):** Filtered board/settings user lists to active users with a main character and `aa_kanban.basic_access` (removing unlinked/alt/guest accounts and the 200-user cap), and replaced the assignee badge wall in `CardDetailDialog` with removable chips and a dropdown selector.
- **Full card color tinting (TASK-127):** Updated `BoardView` and `SummaryView` cards to render tinted backgrounds and borders matching the selected card color (`primary`, `secondary`, `success`, `danger`, `warning`, `info`) across both light and dark themes.
- **Configurable ticket thread close behavior (TASK-127):** Added `Board.ticket_close_behavior` (`stay_open`, `auto_close`, `ask`) in Board Settings (`Discord & Alerts` tab) and migration `0029_board_ticket_close_behavior`, with an in-page confirmation dialog when set to `Ask if to close the ticket`.

## [2.1.8] - 2026-12-01

### Changed

- **Show installed version in SPA header (TASK-126):** Replaced the static `Modern UI` badge in `frontend/src/App.tsx` with the actual installed `aa_kanban.__version__` (`vX.Y.Z`) passed via `data-version` in `spa.html`.

## [2.1.7] - 2026-11-30

### Changed

- **Hide main Kanban menu item for standard users (TASK-125):** `AaKanbanMenuItem` in `auth_hooks.py` now renders only when the user can manage boards (`user_can_manage_boards`) or has access to at least one active non-member board (`is_members_board=False`), so users who only see public Member Boards no longer see the "Kanban" (All Boards) menu item.

## [2.1.6] - 2026-11-29

### Fixed

- **Discord thread now closes automatically when a card reaches Done (TASK-124):** Moving a ticket card into the board's last column posts the status update and a closing notice in its Discord thread, then archives and locks the thread, without asking. This applies to the SPA, the classic board view and the `move_kanban_card` service. The "Close Discord thread?" dialog is gone; it never appeared in the SPA anyway, because the board reload after the move unmounted `BoardView`. Board reloads from inside the board are now silent. The move API returns `thread_closed` instead of `prompt_close_thread`.

## [2.1.5] - 2026-11-25

### Changed

- **Auto-switch to Preview on Save Changes (TASK-123):** `CardDetailDialog` now switches the description tabs back to **Preview** after saving changes and disables **Save Changes** while a pasted image is still uploading.

## [2.1.4] - 2026-11-25

### Fixed

- **Clipboard image paste in Kanban cards (TASK-122):** Restored pasting images from clipboard (`Ctrl+V`) in the SPA card description and comment inputs (`CardDetailDialog.tsx`, `uploadImage` in `api.ts` posting to `/kanban/api/upload-image/`).

## [2.1.3] - 2026-11-25

### Removed

- **Python 3.10 support dropped.** Minimum supported version is now Python 3.11.

## [2.1.2] - 2026-11-24

### Fixed

- **Discord thread close-prompt and move notifications missing in SPA (TASK-121):** the classic board's move-card notifications (card-creator notification, Discord thread status update, board webhook) and the prompt to close a ticket's Discord thread when it reaches the last column never made it into the SPA after the v2.0.0 migration - moving a card there only moved it. Restored: the SPA now sends the same notifications and shows a confirmation dialog to archive+lock the Discord thread when a ticket card lands in the last column.

## [2.1.1] - 2026-11-24

### Fixed

- **Drag-and-drop on iPad / touch devices (TASK-120):** the board used a single `PointerSensor` with only a distance constraint, so on iPadOS Safari the browser claimed the touch for scrolling and cancelled the gesture before a drag could start. The board now uses a `MouseSensor` (unchanged desktop behaviour) plus a `TouchSensor` that starts a drag after a short long-press (200 ms), so swiping still scrolls the board and tapping still opens a card. Cards also suppress the iOS long-press callout.

## [2.1.0] - 2026-11-20

### Fixed

- **SPA root background follows the active Alliance Auth theme (TASK-119):** the Kanban board background now tracks the live computed background color of the Auth page itself (`document.body`), instead of two hardcoded light/dark values, so it matches whichever Bootstrap sub-theme (flatly, darkly, cerulean, ...) is selected. All other colors (foreground, card, border) are unchanged.

## [2.0.1] - 2026-11-18

### Fixed

- **Submit Ticket 500 error (TASK-118):** resolved `VariableDoesNotExist` when rendering `spa.html` on `GET /tickets/create/` without `title` or `app_name` in context.

## [2.0.0] - 2026-11-18

### Added

- **Modern React + TypeScript + Tailwind CSS + shadcn/ui SPA (TASK-116, TASK-117):**
  - Replaced the classic Bootstrap 5 / HTMX pages with a modern single-page application as the default UI across all Kanban routes (`/`, `/members/`, `/board/<slug>/`, `/board/<slug>/archived/`, `/boards/archived/`, `/summary/`, `/tickets/create/`, `/settings/`, `/search/`).
  - Scoped Tailwind CSS v4 (without global Preflight) under `.aa-spa-root` so Alliance Auth's Bootstrap 5 navigation remains unaffected.
  - Automatic light/dark theme synchronization with Alliance Auth themes (`data-bs-theme` + body luminance + `MutationObserver`).
  - Full drag-and-drop card movement (`@dnd-kit`), column CRUD, card detail dialog with Markdown preview/edit, image lightbox, comments, board CRUD/archive/restore, cross-board summary, ticket submission, global search, and full settings management (Groups, Teams, Labels, Global Settings).
  - New JSON API endpoints under `/kanban/api/v1/` (`views_spa_api.py`), with classic UI still reachable via `?classic=1`.

## [1.6.0] - 2026-11-07

### Added

- **Search across all boards (TASK-114):** a search box on the dashboard and in every board header.
  - Searches card titles, descriptions, comments, names (assignees, creator, comment authors), labels, team and card number, on every board the user can see.
  - Every word must match. Title matches come first; at most 100 results.
  - Results link straight to the card. Archived cards are searched when **Include archived cards** is ticked.
  - Follows the board rules: readers on an **Own cards only** board only find their own cards; archived boards only for board managers and the creator.

## [1.5.0] - 2026-11-06

### Added

- **DM to the card's creator (TASK-113):** the creator gets a Discord DM when someone else moves their card, comments on it, changes its assignees, labels or team.
  - No DM for their own changes, while they are an assignee or in the card's team, or when the change is also posted in the card's ticket thread (the creator is in it). Comments are not posted in the thread, so they still give a DM.
  - Dutch translations for the new messages.

### Changed

- **Manual:** the thread router replies in the thread with the card number, without a link (router TASK-7).

## [1.4.1] - 2026-11-06

### Fixed

- **Ticket threads were not created after the Discord bot had run for a while (TASK-112).** The bot kept a database connection the server had already closed, so creating the thread failed with "Lost connection to MySQL server". The bot tasks now close such a connection first.

## [1.4.0] - 2026-11-05

### Upgrade notes

- Run `migrate` (migration 0028 adds the own-cards setting).

### Added

- **Own cards only (TASK-111)**: tick **Own cards only** in the board settings so readers see only the cards they created or are assigned to, directly or through their team. Meant for members boards.
  - Readers can add a card in the first column, and edit the title, description and comments of their own cards. Opening someone else's card is refused.
  - Moving, labels, assignees, team, colour and delete stay with the write groups.
  - Write groups, the board creator and board managers still see all cards.
  - The board page, archived cards, summary and dashboard counts all follow the setting.

### Documentation

- User manual: board settings (members board, own cards only, archive), the dashboard attention signal, the members page and the General settings tab.

## [1.3.0] - 2026-11-05

### Upgrade notes

- Run `migrate` (migration 0027 adds board archiving and the members page).

### Added

- **Archive a board (TASK-109)**: "Archive Board" in the board settings. An archived board leaves the dashboards, the summary and the ticket form, and is read-only for everyone. It gets no stale alerts, intake API cards or Discord thread comments. Board managers find it under **Archived Boards** on the dashboard, can open it read-only and restore it.
- **Members page (TASK-110)**: tick **Members Board** on a board to move it from the management dashboard to a separate members page with its own Auth menu item.
  - Everyone with Kanban access can view a members board; only its write groups can change it.
  - The menu item shows once a members board exists. Its name is set in **Settings > General** (default "Member Boards").

## [1.2.0] - 2026-11-05

### Upgrade notes

- No migration needed. Reload the web server after the upgrade.

### Added

- **Board overview (TASK-108)**: Each board shows how many cards it holds. A board with cards that need attention gets a red edge and warning badge, with the reasons listed:

  - cards past their due date;
  - cards inactive longer than the board's stale-alert hours (only when stale alerts are on for that board);
  - columns over their WIP limit.

  Cards in the last column, in a column named like "Done", and archived cards never count as needing attention.

## [1.1.0] - 2026-11-02

### Upgrade notes

- Run `migrate` (migration 0026 adds Intake API keys).
- Add `'aa_kanban'` to `APPS_WITH_PUBLIC_VIEWS` in `local.py` so the intake endpoint is reachable without a login. Other Kanban pages still require a login.

### Added

- **Discord Thread Intake API (TASK-107)**: `POST /kanban/api/intake/discord-thread/` lets the Discord Thread Router turn a new Discord thread into a card on a given board and list, with labels and team.
  - The card is linked to the thread (`discord_thread_id`), so thread messages sync as comments.
  - Idempotent per thread.
  - The creator is the Auth user linked to the Discord account, or the service user `discord-intake`.
  - Authenticated with an Intake API key. Keys are managed in Django admin and stored only as a hash.
- **Card Deep Link**: `board/<slug>/?card=<id>` opens that card's detail modal.

## [1.0.0] - 2026-10-16

### Added

- **Image Thumbnail on Card Front (TASK-105)**: Cards whose description contains an image now show a real thumbnail preview on the card front in the board/list view, instead of the raw Markdown source text (e.g. `![image.png](/media/...)`). The image reference is stripped from the text snippet shown underneath, so it no longer duplicates as ugly raw syntax.
- **Auto-Open Card Detail on Create (TASK-104)**: Creating a card via a column's inline "New card title..." quick-add form now opens its detail modal immediately, instead of leaving the user to find and click the freshly added card themselves.

### Fixed

- **Card Description Preview Only Ever Showed the Last-Saved Content (TASK-103)**: The Preview button in the card modal's description editor was hardcoded hidden for a brand-new card with no description yet, and even once visible, clicking it only ever re-displayed the server-rendered HTML from page load rather than the current unsaved text -- so edits (including newly pasted/attached images) never actually showed in Preview until after saving. Preview now renders the live textarea content via the existing preview-markdown endpoint, matching the ticket submission form's already-correct behavior.
- **Potential Image Upload Placeholder Collision**: `uploadAndInsert()`'s in-textarea placeholder text was based solely on the uploaded filename, but clipboard-pasted images are always named `image.png` by the browser, so two images pasted in quick succession could share an identical placeholder string. Each upload now gets a unique token, eliminating any chance of the wrong upload's result landing in the wrong place.

## [0.14.2] - 2026-10-15

### Added

- **App Name and Version Badge in AA Header (TASK-101)**: The top navigation header brand (`header_nav_brand`) now displays the configured app name (`AA_KANBAN_APP_NAME`, matching the sidebar menu) together with a version badge (e.g. `v0.14.2`), following the `aa-industry` design pattern, instead of the generic Alliance Auth site name.

## [0.14.1] - 2026-10-14

### Added

- **Drag-and-Drop Column Reordering (TASK-99)**: Users with board write permissions can now reorder columns on any Kanban board via drag-and-drop. Added a visual grip handle (`.column-drag-handle`) and header-wide dragging with SortableJS, an atomic backend reordering endpoint (`POST /kanban/lists/<id>/move/` via `reorder_kanban_list`), and automatic state reversion on network failure.

### Fixed

- **Include Complete Ticket Description & Labels in Discord Thread (TASK-100)**: Ticket creation previously truncated ticket descriptions at 500 characters and enclosed them in code blocks (```` ```\n...\n``` ````), which broke native Discord markdown formatting and blocked embedded image unfurling. Now includes the entire description formatted for Discord (converting relative image media URLs to absolute URLs with clickable links), includes card labels/types, and safely splits long messages across sequential thread posts if exceeding Discord's 2000-character payload limit.
- **Newly Added Columns Immediately Ready for Drag-and-Drop (TASK-98)**: Adding a column dynamically via HTMX previously required reloading or re-entering the board before cards could be moved into it because SortableJS was only bound once on initial `DOMContentLoaded`. Extracted Sortable initialization with idempotency checks and wired it to `htmx:afterSwap` and `htmx:load`, aligned `board_column.html` partial markup with `column_header.html`, and updated card counters and empty placeholders optimistically on drag completion.
- **Full Multilingual (i18n) Audit & Dutch String Normalization (TASK-97)**: Replaced hardcoded Dutch strings in webhook notifications (`[Bekijk Bord]` -> `[View Board]`, `**Nieuwe Card Aangemaakt!**` -> `**New Card Created!**`, `**New Kanban Board Created!**`), template blocktrans tags (`Permanently delete column`), and form labels with standard gettext wrapped English base strings. Fully updated Dutch translation files (`django.po` and compiled `django.mo`) for all recent features (TASK-92, TASK-94, TASK-95, colors, and archived cards) and added bilingual unit test coverage.
- **Discord-to-Kanban Comment Sync Never Actually Worked (TASK-96)**: `aa_kanban/cogs.py`'s `sync_ticket_comment` (automatic thread-message sync) and `upload_to_ticket` (the "Upload to Ticket" context command) both called `Comment.objects.create(card=card, created_by=user, content=content)`, but the `Comment` model's actual fields are `author` and `text` — every call raised a `TypeError`, silently swallowed by a broad exception handler, so no Discord message was ever synced back to a card as a comment. Fixed the keyword arguments, and made `Comment.author` nullable (migration `0025`) since the code intentionally supports Discord users with no linked Alliance Auth account; `card_comments.html` now shows a Discord icon instead of a blank username for those comments. This bug predates TASK-93's `setup()` fix and was unreachable (the cog was never registered) until that fix shipped in v0.14.0.

## [0.14.0] - 2026-10-13

### Fixed

- **Discord Cog Never Actually Registered (TASK-93)**: `aa_kanban/cogs.py`'s `setup(bot)` entry point was declared `async def` and internally `await`ed `bot.add_cog(...)`, but py-cord's extension loader calls `setup()` synchronously (without awaiting it) — so the coroutine was created and immediately discarded (visible only as a `RuntimeWarning: coroutine 'setup' was never awaited` in the bot's logs), and `KanbanTicketCog` (Discord message -> ticket comment sync, "Upload to Ticket" context command) was never actually registered with the bot. Changed `setup` to a plain synchronous function calling `bot.add_cog(...)` directly, matching py-cord's actual (synchronous) `add_cog` signature.

### Added

- **Per-Board Auto-Archiving of Finished Cards (TASK-95)**: Boards can now set an "Auto-Archive After (days)" setting (0 to disable). Cards that have sat in the board's last list longer than this period are automatically archived by a new daily task: they disappear from the normal board view, and are only reachable via a new "Archived Cards" overview (linked from the board header), which also shows full card details.
- **Prompt to Close Discord Thread on Ticket Completion (TASK-94)**: Moving a ticket card into the last column of its board now asks whether to close the ticket's Discord thread. Confirming posts a closing message and archives+locks the thread via the bot; declining leaves it open and does not ask again until the card is moved out and back into the last column.
- **Global Label Editing in Frontend Settings (TASK-92)**: Added an Edit Label modal (`edit_settings_label`) to `/kanban/settings/#labels`, allowing users with board management permissions to update label names, colors, and ticket form availability without having to delete and recreate them.
- **Assignees Control Private Discord Thread Access (TASK-91)**: Adding a user as an Assignee on a ticket card now automatically invites their linked Discord account into the card's private Discord thread; removing them as an Assignee automatically removes them from the thread too. This gives officers a single recorded place (the card's Assignees list) to grant or revoke access to a ticket's private conversation, instead of managing thread membership by hand in Discord.

### Changed

- **Ticket Discord Threads Are Now Private (TASK-90)**: Ticket threads were previously created from a message posted publicly in the ticket channel, which the Discord API can only ever turn into a public thread (visible to anyone who can see the channel). Threads are now created directly as private threads (`discord.ChannelType.private_thread`, not invitable by regular members), with the ticket info posted inside the thread itself instead of the public channel. The ticket creator is now explicitly invited to their own thread, in addition to the existing assigned-team auto-invite.

### Fixed

- **Card Description Edit/Preview Buttons Nearly Invisible on Darkly Theme (TASK-87)**: The true root cause of reports that the description could not be edited and the Preview toggle had "disappeared": the dark-theme CSS override for `.btn-outline-secondary` targeted Bootstrap's native `[data-bs-theme="dark"]` attribute, but Alliance Auth's theme switcher sets `html[data-theme="darkly"]` instead, so the override never applied. The Edit/Preview/Attach Image buttons were present and functional all along, just rendered nearly invisible (dark-grey text and border on a dark-grey background) by Bootswatch Darkly's defaults. Fixed the selector to also match `html[data-theme="darkly"]`, restoring visible contrast across every `.btn-outline-secondary` button in the app (card/ticket description editors, group and team management, etc.).
- **Card Description Stale State After Save**: Also hardened the save flow so it no longer relies on client-side guesswork: after saving, the server now re-renders the entire description block (toggle buttons, rendered view, and edit form) as a single out-of-band swap, eliminating a related edge case where a stale "Add description" prompt could linger after a description was first saved.
- **Image Paste/Drag-and-Drop/Attach Never Worked on the Ticket Submission Form (TASK-88)**: `kanban.js`'s entire setup routine returned immediately on any page without a `.kanban-board-container` element, which includes the standalone ticket submission form. This silently disabled all markdown image uploads there (paste, drag-and-drop, and the Attach Image button) since the feature was first introduced, and meant a second image added to a draft never had a chance to be inserted, let alone appear in the preview. Restructured `kanban.js` so only the board-specific drag-and-drop column logic is gated behind the board container; image uploads and the rest of the script now initialize on every page that has a markdown editor.

## [0.13.0] - 2026-10-12

### Added

- **Frontend-Managed Board Management Permission (TASK-84)**: Added `can_manage_boards` flag to `KanbanGroup` (migration `0023_kanbangroup_can_manage_boards`), so officers can grant access to the Settings page and board create/edit/delete entirely from the frontend Settings UI (direct membership or via a linked Auth Group), without needing Django admin access to assign the native `aa_kanban.manage_boards` permission. The native permission still works as a backward-compatible fallback.
- **Image Support in Card Descriptions & Tickets (TASK-77)**:
  - Added backend endpoint `/kanban/api/upload-image/` with 5MB size limit, MIME type, and magic bytes validation (PNG, JPEG, GIF, WebP).
  - Added `KanbanAttachment` model and migration `0022_kanbanattachment` for tracking uploaded media securely in `MEDIA_ROOT`.
  - Added clipboard paste (`Ctrl+V`), drag-and-drop, and file upload picker button (`[Attach Image]`) to both the card description editor and ticket submission form.
  - Added safe Markdown rendering engine (`aa_kanban.markdown`) with BeautifulSoup XSS sanitization, responsive image styling, and Bootstrap 5 fullscreen lightbox zoom modal on image click.
  - Added `/kanban/api/preview-markdown/` endpoint and live `[Write]` / `[Preview]` tabs in the ticket submission form and card modal.

### Fixed

- **Card Modal Infinite Spinner on Click (TASK-83)**: Fixed card detail modal hanging with an infinite loading spinner when clicked. Migrated modal loading from conflicting click attributes on the SortableJS drag handle to native Bootstrap 5 `show.bs.modal` event handling with `htmx.ajax`, added clean loading spinner resets on show/hidden lifecycle, and ensured modal event handlers run for both read-only and write users.
- **Card & Ticket Description Input Field Contrast (TASK-82)**: Restored standard Bootstrap 5 `.form-control` appearance on card and ticket description textareas, ensuring high contrast, crisp borders, and distinct input background matching other form fields across all dark and light themes (e.g. Darkly).

## [0.12.1] - 2026-10-11

### Fixed

- **i18n / Stale Card Alerts**: Converted hardcoded Dutch strings in stale card alert notifications to standard English and added Dutch translations in `django.po` so alerts properly respect the configured site language (English by default, Dutch when configured).
- **Stale Card Alert Throttling & Repeat Interval**: Added `stale_card_repeat_hours` setting to `Board` (default 24h, 0 for one-time alert only) and `last_stale_alert_at` to `Card` to prevent hourly Discord alert spam for inactive cards.
- **CI / Test Coverage**: Handled missing `discord` module gracefully in `tasks.py` and mocked `discord` in thread auto-invite tests so tests run reliably in clean environments without `aadiscordbot`/`py-cord` preinstalled. Added `py-cord` to test dependencies.

## [0.12.0] - 2026-10-10

### Added

- **Stale Card Alerting**: Added board setting `stale_card_alert_hours` to configure inactivity alerts for cards (measured in hours).
- **Discord Notifications**: Added automated hourly notifications for stale cards dispatched to the board's Discord Bot Channel ID (via `aadiscordbot`) and/or Discord Webhook URL.
- **Finished Columns Exclusion**: Excludes cards placed in finished/completed columns ('Done', 'Afgerond', etc.) from stale card warnings.
- **Comment Activity Tracking**: Inactivity evaluation counts both card edits and comments placed on the card.
- **Periodic Celery Task**: Added `check_stale_cards` scheduled hourly in Celery Beat.
- **Discord Ticket Thread Activity Notifications**: Updates to ticket cards linked to a Discord thread (`discord_thread_id`) are now automatically posted directly into the thread:
  - Column/status movements (`move_card` and `services.move_kanban_card`).
  - Label additions and removals (`toggle_label`).
  - Team assignments, role mentions, and auto-inviting new team members to the thread (`update_card_team`).
- **Auth Groups for KanbanTeam & Thread Auto-Invite**: Teams (`KanbanTeam`) now support linking Django Auth Groups (`Group`) alongside individual members via frontend settings (`team_users_modal`). Auto-invite to Discord ticket threads (both on creation and team reassignment) automatically invites all members from both direct assignments and linked Auth Groups.
- **Team Settings Modal**: Converted `edit_team_modal.html` into a full Bootstrap 5 modal dialog with global `closeModal` event handling for seamless HTMX closes.
- **Agent Guidelines**: Aligned `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and `.cursorrules` with the central workspace standards.

### Fixed

- **CI & Pre-Commit**: Resolved Flake8 E203 whitespace error in Discord message chunking, added E203 to Flake8 extend-ignore, and formatted markdown files with mdformat.
- **CI & Pre-Commit**: Excluded `backlog/` from the mdformat hook, since backlog-md rewrites task files in its own format and repeatedly broke CI.

## [0.11.4] - 2026-10-02

### Fixed

- **Ticket Submission**: Fixed a bug where regular users would see an empty dialog when creating a ticket because they could inadvertently select a team without a ticket board. The dropdown now only shows valid teams.
- **Ticket Submission**: Improved the ticket form to preserve user inputs (title, description) when a validation error occurs.

## [0.11.3] - 2026-10-02

### Fixed

- **Discord Notifications**: Fixed an issue where Discord DM notifications for card assignments were failing silently (or causing serialization errors in Celery) because the lazy translation Promise objects were not cast to strings before dispatch.
- **Chore**: Updated `.gitignore` to exclude standard build, testing, and temporary cache directories.

## [0.11.2] - 2026-09-29

### Added

- **Ticket System**: Added the ability to designate specific Global Labels as 'Ticket Labels' via the frontend Kanban settings. Only these designated labels will be available for users to select when submitting a new ticket.

## [0.11.0] - 2026-09-29

### Added

- **Discord Integration**: Added auto-invite functionality. All Auth Users linked to a `KanbanTeam` will now be automatically added to the Discord thread when a ticket is created.

## [0.10.2] - 2026-09-29

### Fixed

- **Discord Integration**: Fixed a missing argument in the Celery payload for `aadiscordbot`'s `run_task_function` which caused the bot consumer to crash silently.

## [0.10.1] - 2026-09-29

### Fixed

- **Discord Integration**: Fixed an issue where the Celery worker would silently fail to queue the Discord thread creation if the default Celery queue was used instead of the `aadiscordbot` queue.
- **Discord Integration**: Fixed an issue where thread creation would silently fail if the Discord channel was not cached by the bot by adding an API fetch fallback.
- **Ticket Submission**: Fixed a bug where a new ticket card could be placed in the wrong column due to a case-sensitive search for the default "Backlog" column name.

## [0.10.0] - 2026-09-29

### Added

- **Multilingual Support**: The project is now fully translatable. Added comprehensive Dutch (NL) and English (EN) language files for both frontend templates and backend logic.
- **Translation Infrastructure**: Integrated Django's `gettext` for extracting, compiling, and loading locale files.

### Changed

- **Settings UI**: Re-organized settings page into semantic tabs for better overview (Groups, Teams, Labels).
- **Settings Layout**: Fixed CSS styling for tab headers to prevent spacing issues.
- **Empty States**: Fixed UI layout issues on the Teams and Labels pages when no items are defined.

## [0.9.0] - 2026-09-29

### Added

- **Per-Board Ticket Configuration**: Moved the "Ticket Board" configuration from a global setting to a per-board setting. Boards can now be individually marked as ticket boards.
- **Per-Board Discord Channels**: Moved the "Discord Ticket Channel ID" from global settings to the individual boards. Tickets created for different teams/boards can now trigger threads in their own designated Discord channels.
- **Team-based Ticket Routing**: The ticket submission form now automatically routes new tickets to the correct board based on the selected target team. The board selection dropdown was removed for simplicity.

### Changed

- **UI Improvements**: Added a "Ticket Board" badge on the main boards overview to easily identify ticket boards.
- **Settings UI**: Split the Settings page into organized tabs (Groups, Teams, Labels) for better overview and management.
- **Summary View**: Fixed the summary view to properly display columns and cards from all boards instead of just the first one.
- **Clean up**: Removed unused global Discord ID settings and fixed UI issues with tab layouts.
- **Styling**: Fixed the editability of the card title label for better contrast and visibility in dark themes. Added cache busting to the CSS file to ensure styling updates propagate.

## [0.8.2] - 2026-09-28

### Fixed

- **Git Tracking**: Removed accidentally committed `.tmp-env` directory from git tracking and added it to `.gitignore`.

## [0.8.1] - 2026-09-28

### Fixed

- **CI/CD Pipeline**: Resolved pre-commit hook failures across multiple tools (Pylint, Flake8, ESLint, Stylelint, Isort/Black conflicts) to ensure GitHub Actions succeed.
- **Pylint Issues**: Fixed missing `HttpResponse` return statements in HTMX views (`edit_kanban_group`, `edit_kanban_team`).

## [0.8.0] - 2026-09-28

### Added

- **Discord Ticket System Integration**: Implemented member ticket submission UI with team assignments. Built a Discord integration to spawn ticket threads and sync messages. Added Discord Context Menu to upload standard messages as ticket comments.
- **Kanban Teams**: Added `KanbanTeam` model to decouple card assignments from view/write restrictions, and integrated team management into the frontend settings.
- **Auth Group Integration**: You can now assign Django Auth Groups directly to Kanban Groups via the Kanban Settings UI. This makes it easier to authorize larger groups of members at once instead of assigning them individually.

## [0.7.3] - 2026-09-26

### Added

- **API Services**: Added `aa_kanban.services` module providing a Python API (`create_kanban_board`, `create_kanban_card`, `move_kanban_card`) for safe interaction from external plugins (like aa-industry) ensuring business logic and webhooks are executed properly.

## [0.7.2] - 2026-09-26

### Changed

- **Dynamic Titles**: Updated frontend templates (Dashboard, Board Detail, Summary, Settings) to dynamically use the `AA_KANBAN_APP_NAME` setting for page titles and headers instead of hardcoded 'Kanban' text, ensuring UI consistency with the sidebar menu.

## [0.7.1] - 2026-09-26

### Fixed

- **Card Creation UI**: Fixed an issue where creating a new card would append plain text instead of rendering the full card element due to conflicting HTMX directives.

## [0.7.0] - 2026-09-25

### Added

- **Card Background Colors**: Added the ability to assign a background color to individual Kanban cards directly from the card details modal, featuring automatic text contrast switching.
- **Card Deletion**: Implemented the ability to delete cards from the board with proper confirmation dialogues and live UI updates.
- **Default Columns**: Newly created boards now come with 5 default columns (Backlog, To Do, In Progress, Review/Testing, Done).
- **Summary View**: A new overview page showing all boards with cards grouped by the default columns.
- **Summary Column Mapping**: The Summary View now intelligently maps custom column names to the 5 default categories using keyword detection.
- **Summary Mode UI**: Cards displayed in the Summary View are now streamlined (hiding descriptions, labels, and due dates) for a cleaner overview.
- **Global Labels**: Labels are now shared globally across all boards instead of being restricted per board.
- **Ticket System**: Added a member-facing ticket submission form. Tickets are created as cards on a configured ticket board (set in Kanban Settings) and trigger Discord notifications.
- **Settings UI**: Added a frontend interface to the Kanban Settings page to select and manage the global Ticket Board.

### Fixed

- **HTMX Card UI Updates**: Fixed an issue where updating card properties (labels, assignees, colors) would incorrectly append a duplicate card to the end of the column instead of updating it in-place.
- **WIP Limit UI Refreshes**: Fixed a JavaScript bug where updating the Work-In-Progress (WIP) limit of a column would cause the limit indicator to disappear until the page was refreshed.
- **Dark Mode Compatibility**: Fixed an issue where Kanban columns appeared blindingly white in dark Bootswatch themes. Implemented a smart, theme-agnostic overlay system that naturally lightens the base theme colors for columns and cards.

## [0.6.2] - 2026-09-22

### Added

- Implemented native-looking custom Bootstrap confirmation modals for all destructive actions via HTMX (`htmx:confirm`).
- Added description tooltips to column names and card titles for better UX.

## [0.6.1] - 2026-09-22

### Fixed

- Included missing database migrations in the build to prevent `OperationalError` when accessing lists.
- Fixed an issue where removing users or groups using HTMX failed with a 403 Forbidden error due to missing CSRF tokens on buttons outside of forms.

## [0.6.0] - 2026-09-22

### Added

- **List Limits & Descriptions**: Added support for configuring Work-In-Progress (WIP) limits and descriptions for Kanban lists.
- **Dynamic Group Member Listing**: The list of members for Kanban groups now updates dynamically in the background when closing the user management modal.

### Changed

- Improved target list validation when moving cards to enforce WIP limits.
- Refactored list edit and group user endpoints to use HTMX `hx-swap-oob` for seamless UI updates.

## [0.5.0] - 2026-09-21

### Added

- **Discord notifications for card assignments**: Users now receive Discord Direct Messages (DMs) when they are assigned to or removed from a Kanban card (requires `aadiscordbot`).
- **Discord webhooks**: Added support for global board creation webhooks and board-specific card movement webhooks via the admin panel.
- **Labels**: Added a label management UI to categorize cards with customizable colors.
- **Groups**: Improved frontend settings for group management.
- Initial native Kanban boards with an intuitive drag-and-drop interface.

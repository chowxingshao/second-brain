---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Dashboard

Dashboard serves the mobile Home tab: summary tiles, a server-ranked "needs your attention" feed, today's team board, the Home handbook carousel and the Home header image. Every signed-in employee uses it as the first screen after login; Admins and Super-Admins can also change the header image. It is an aggregator: other modules contribute the content, and Dashboard merges, ranks and returns it.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Attendance]] · [[GMA Module - Leave]] · [[GMA Module - Events]] · [[GMA Module - Reminders]] · [[GMA Module - Announcements]] · [[GMA Module - Tickets]] · [[GMA Module - Notifications]] · [[GMA Module - Handbook]] · [[GMA Module - Media]] · [[GMA - Mobile UI and Theme]]

Last checked against source: 2026-11-12

## What it does

| Use case | Slice (`Features/`) | Who |
| --- | --- | --- |
| Summary tiles for the caller | `GetDashboardSummary` | Any signed-in user |
| Ranked "needs me now" feed | `GetDashboardFeed` | Any signed-in user |
| Today's team-presence board (whole roster) | `GetDashboardTeamBoard` | Any signed-in user |
| Home handbook section | `GetDashboardHandbook` | Any signed-in user |
| Read the Home header image URLs | `GetHeroImage` | Any signed-in user |
| Upload and set the header image for light or dark theme | `SetHeroImage` | Admin, Super-Admin |
| Clear the header image for one theme | `ResetHeroImage` | Admin, Super-Admin |

The header-image policy is `Dashboard.ManageHeroImage` (Admin and Super-Admin). Everything else needs only sign-in; any role check lives inside each contributing module.

## Domain rules

### How modules contribute

- **Tiles**: a module implements the shared port `IDashboardWidgetSource`. Dashboard injects every registered source, calls each one, and merges the results. A new tile needs no change to Dashboard.
- **Feed items**: a module implements `IDashboardFeedSource`.
- **Payload shapes** are a closed set of five, owned by the shared kernel and told apart by a `kind` field: `stat`, `status`, `agenda`, `people`, `queue`. Tile identities (`source`/`key`, such as `leave.balance`) are open strings owned by modules.
- **Authorization lives in each source.** A role-scoped tile returns nothing when the caller is not entitled, never a placeholder that would reveal the card exists.

### Current tiles

| Key | Shape | Order | From |
| --- | --- | --- | --- |
| `attendance.today` | status | 10 | Attendance |
| `notifications.unread` | queue | 20 | Notifications |
| `ticket.actionRequired` | queue with `segments` (`held`, `claimable`, `approvals`) | 30 | Tickets |
| `leave.balance` | stat | 110 | Leave |
| `leave.myRequest` | status | 115 | Leave |
| `event.next` | agenda (state `Empty` when nothing is upcoming) | 120 | Events |

`state: "Empty"` means the card exists but has nothing today. That is different from the tile being absent.

### Resilience

- Each source gets a time budget (`Dashboard:SourceTimeoutSeconds`, default 3 seconds). A source that throws or hangs is dropped and its key is listed in `degradedSources`. The request never fails with a 500 because of one bad source; this is the first screen after login and has no fallback.
- Sources run one after another, each with its own scoped database context. The timeout and degrade loop is shared by tiles and feed (`SourceRunner`).
- The summary never returns 400. An unknown key in `?sources=` is dropped silently, so an old app asking for a renamed tile just gets a smaller Home.
- Team board and handbook do not degrade per source. A failure there is a 500.
- No server cache anywhere. All responses send `Cache-Control: private, no-store`. A count that stays stale right after the user approves something would look broken.

### Feed ranking

1. Run the feed sources; each may contribute at most `MaxCandidatesPerSource` (10). A failing source sets `partial: true` and appears in `degradedSources`.
2. Drop items that are expired, not yet relevant, or missing `id`, `kind` or `title`. Truncate title to 120 and summary to 280 characters. Drop actions the server's allowlist does not recognise, and drop any item left with no action.
3. Rank by priority band (`Critical` > `High` > `Normal` > `Low`), then by `0.6 × urgency + 0.4 × recency`. Recency falls from 100 to 0 over 7 days from `updatedOn`. Ties go to the newer item, then by id. Duplicates by id keep the best.
4. Diversity cap: one source may place at most `MaxRoutineItemsPerSource` (2) items below `Critical`. `Critical` items bypass the cap.
5. Return `limit` items. Default 5, clamped to 1..10, never a 400.

Feed providers, all scoped to the caller:

- `leave.approvals`: approvers only, one aggregated "N awaiting approval" item at `High`.
- `event`: events starting within 2 hours (expire 10 minutes after start), and RSVP-pending invites with inline Accept and Decline.
- `announcement.unread`: last 14 days, not your own, not read. A `Policy` announcement is `High`.
- `reminder.due`: open reminders (own or shared) due before end of today; overdue or urgent is `High`; has a Complete command.
- `ticket`: held tickets, and cancellation approvals for managers.

Items are recomputed from live data on each request: they appear when relevant and disappear when resolved.

### Actions

- An action is semantic, not a URL: `{ id, type: Navigate | Command, target, params? }`. `target` must be in the backend allowlist `DashboardActionCatalog`; clients map each target to a route once.
- A `Command` is a one-tap call to an existing endpoint: `event.rsvp` → `POST /events/{eventId}/respond`; `reminder.complete` → `POST /reminders/{id}/complete`. The client re-fetches the feed afterwards.
- Each feed item has a stable `id` and a `version` that changes when its content does, so per-item dismissal can be added later without breaking the contract.
- The backend sends no labels. Tile headings and button labels are client translations keyed by tile `key` and action `id`. Feed `title` and `summary` are server text (English).

### Team board

- One row per active employee with today's `status`: `NotClockedIn`, `Present`, `Late`, `ClockedOut`, `Overtime`, `OnLeave`, `RestDay`, `Holiday`.
- `type`, `clockInAt` and `isOnCall` describe the latest session; `firstClockInAt` is when the day started.
- `Overtime` means an actual `Overtime` or `RestDay` session. Someone still on the clock past their end in a single ordinary session reads `Present`. On-call alone does not make someone `Overtime`.
- Events do not affect presence; there is no "in meeting" status since 2026-11-06.
- `leaveType` and `leavePortion` are shown for every row to every signed-in user. This is deliberate and differs from the Calendar, which hides other people's leave type.
- Built only on shared ports, with null fallbacks, so it survives the removal of any contributing module.

### Handbook section

- Returns the published content of every handbook category whose `sortOrder` is exactly 0 or 1. It is the literal value, not "the first two categories": several categories can share a value, and there may be none (`categories: []`).
- Drafts are never included for any role. A category with no published content is still returned with an empty list.
- `isRead` is the caller's own. Move a category in or out of Home by changing its `sortOrder` in Handbook.
- Read through the shared `IHandbookSectionReader` port.

### Header image (2026-11-11)

- One image per theme (light and dark). A null slot means the app shows its bundled image.
- Upload goes through the shared media service, category `HomeHeroImage`: images only, at most 10 MB, folder `dashboard`.
- Each upload creates a new media object and then deletes the image it replaced. It does not replace in place, because in-place replace is owner-only and this slot is shared by all admins.
- Delete clears the slot and deletes the file. Both calls return the current setting. Delete is idempotent.
- `updatedOn` changes whenever either image changes; it is null if nothing was ever set.

## API

Base route: `/api/v1/dashboard`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/summary?sources=` | Any user | Tiles: `{ contractVersion: 2, generatedAt, refreshAfterSeconds, tiles[], degradedSources[] }` |
| GET | `/feed?limit=` | Any user | Ranked items: `{ contractVersion, generatedAt, refreshAfterSeconds, items[], degradedSources[], partial }` |
| GET | `/team-board` | Any user | `{ contractVersion, generatedAt, refreshAfterSeconds, items[] }` |
| GET | `/handbook` | Any user | `{ contractVersion, generatedAt, refreshAfterSeconds, categories[] }` |
| GET | `/hero-image` | Any user | `{ lightImageUrl, darkImageUrl, updatedOn }` |
| PUT | `/hero-image/light`, `/hero-image/dark` | Admin, Super-Admin | Multipart field `file`; upload and set; returns the `GET` body |
| DELETE | `/hero-image/light`, `/hero-image/dark` | Admin, Super-Admin | Clear that theme; returns the `GET` body |

- Tiles carry `source`, `key`, `payload`, `order`, `state`, `title`, `open`.
- Feed items carry `id`, `source`, `kind`, `priority`, `title`, `summary`, `preview` (same payload union as tiles, may be null), `updatedOn`, `expiresOn`, `version`, `actions[]`.
- `refreshAfterSeconds` is a hint (default 60), not a contract.
- Header-image errors: `400 Media.CategoryTypeNotAllowed`, `400 Media.TooLarge`, `403` for other roles.
- Charts and analytics are deliberately not proxied here; they stay with the module that owns the data (for example Activity's own analytics endpoint).

Config keys (`Dashboard` section): `SourceTimeoutSeconds` (3), `FeedDefaultLimit` (5), `FeedMaxLimit` (10), `MaxCandidatesPerSource` (10), `MaxRoutineItemsPerSource` (2), `RefreshHintSeconds` (60).

Metrics: meter `GMA.Dashboard` with `dashboard.source.duration`, `dashboard.source.failures`, `dashboard.feed.items_returned`, `dashboard.feed.actions_dropped`.

## Data

Schema `dashboard` (`DashboardDbContext`, migration `InitialDashboard`, 2026-11-11).

- `home_hero`: a single row with a fixed id, holding `LightImageMediaId` and `DarkImageMediaId` (both nullable Media ids), plus audit columns. It never stores image bytes.
- That is the only table. The aggregated sections never read it and own no data; they still return empty if a contributing module is removed. Per-user or aggregated data must not be added here; it belongs with the module that owns it.

## Mobile

Feature slice `lib/features/dashboard`, the Home tab (first item in the bottom nav). The dashboard owns no backend data of its own beyond the header image; it composes other modules' data through the dashboard endpoints only.

Screen layout, top to bottom (`DashboardScreen`):

1. **Hero header** (`DashboardHeroHeader`), fixed while the body scrolls: a green band with the menu button, title and notification bell (badged from the `notifications.unread` tile), a time-of-day greeting, and the building photo. The photo is the admin-set image for the current theme from `/dashboard/hero-image`; the bundled image shows while it loads and stays if there is none, the fetch fails or the image is broken. It never shows an error.
2. **Update warning** (`DashboardUpdateBanner`): only when the app is out of date (`appUpdateMonitorProvider`). It opens the store and has no close button. This is the Home half of the mobile version guard: the API answers builds below the configured minimum with HTTP 426 `App.UpdateRequired`, which triggers a blocking update dialog at the app root; a build below the latest (but above the minimum) only gets this banner.
3. **Team board card** (`TeamBoardCard`): present / not in / late counts plus your own status; tap for the full roster sheet. This is the only place the team board appears.
4. **Handbook carousel** (`DashboardHandbookCarousel`): a paging carousel of the Home handbook articles, auto-advancing every 5 seconds (paused on touch, offstage, under reduced motion, or with one article). Tapping opens the article and marks it read. Hidden when empty or on error.
5. **Needs your attention** (`DashboardFeedSection`): the ranked feed, with inline Accept / Decline / Complete. Shows "You're all caught up" when empty and a quiet note when a source degraded.
6. **At a glance** (`DashboardTileGrid`): tiles in a two-column grid. The unread-notifications tile is never shown here (its count is the bell badge).

Behaviour:

- Pull to refresh reloads feed, tiles, handbook and team board.
- Summary and feed controllers re-fetch on a timer using the server's `refreshAfterSeconds`, so the bell badge re-syncs about every minute while Home is open.
- Feed commands are optimistic: the item disappears immediately; on success the feed and summary re-fetch; on failure the item comes back with an error snackbar. A 409 such as `Event.AlreadyResponded` counts as success. Each command asks for confirmation first.
- Unknown payload kinds, action types and priorities parse to safe defaults instead of crashing. Unknown or incomplete targets make the card non-tappable.
- Some targets open a list instead of a detail screen (`leave.request` opens the Leave screen; filter params on `ticket.queue` and `leave.approvals` are dropped).
- A one-off entrance animation plays the first time Home appears; reduced motion skips it.
- No role gating on Home itself; the server decides what each user gets.
- **Offline/caching**: none.

## Status and gaps

Implemented. Key dated changes:

- **2026-11-11**: admin-set Home header image; Dashboard gains its own `dashboard` schema.
- **2026-11-10**: mobile version guard (426); Home shows the update banner.
- **2026-11-06**: `/handbook` section; Availability module removed, so the team board lives only here; `InMeeting` status removed.
- **2026-11-05**: contract v2 (breaking): semantic `open` actions replace `deepLink` strings, new `/feed`, new `/team-board`, new envelope fields, no-store caching.
- **2026-09-10**: the sectioned aggregator and the first tiles (action items, upcoming event, leave request status).

Known gaps:

- No per-item feed dismissal yet (the `id`/`version` contract is ready for it).
- The `people` payload shape is defined but no source emits it.
- The handbook carousel's 3D illustrations and the bundled hero images come from a free personal-use licence; the mobile doc flags that a paid licence must be confirmed before release.

## Open questions

- **Wrong Activity route in the API reference.** `05-api-reference.md` (Dashboard section) says charts stay with `GET /api/v1/activity` and `GET /api/v1/activity/analytics`. The Activity module is mounted at `/api/v1/activities`.
- **Leave type on the team board.** Every signed-in user sees colleagues' leave type (for example Sick). The 2026-11-05 changelog itself says to revisit this if it is a PDPA concern. Has that decision been made?
- **Section count.** The Dashboard intro in `05-api-reference.md` says there are two sections (`summary` and `feed`), but the same page then documents `team-board`, `handbook` and `hero-image` as well. The intro predates 2026-11-05.
- **Module location.** Dashboard lives at `gma-api/src/GMA.Modules.Dashboard/`, while most modules are under `src/Modules/`. An empty `src/Modules/GMA.Modules.Dashboard/` folder also exists. Probably a leftover; not confirmed.

## Source docs

- `gma-api/docs/04-modules.md` — Dashboard section: contributors, resilience, ranked feed, header image
- `gma-api/docs/05-api-reference.md` — Dashboard section: every route with example payloads
- `gma-api/docs/CHANGELOG.md` — 2026-09-10, 2026-11-05, 2026-11-06, 2026-11-10 and 2026-11-11 entries
- `gma-api/src/GMA.Modules.Dashboard/` — `DashboardOptions.cs`, `DashboardPolicies.cs`, `Domain/HomeHero.cs`, `Features/*`, `TeamBoard/*`
- `gma_mobile/docs/features/dashboard.md` — Home tab layout, controllers, command handling, header image
- `gma_mobile/docs/04-networking-and-api.md` — mobile version guard (426) section
- `gma_mobile/docs/07-features.md` — the dashboard feature summary

---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Tickets

The `gma-web` side of the Tickets module, and the only place tickets can be worked: staff raise, route, comment on and close tickets on a board or list, and Super-Admins design the guided workflows and set the ticket-key prefixes. Two kinds of ticket share one page: **guided workflow** tickets (a multi-stage route an admin designed) and **general** self-created tickets (JIRA-style, with type, priority, labels and sub-tasks). What the module does, its business rules, endpoints and data are in [[gma-api Module - Tickets]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Tickets]] · [[gma-mobile Feature - Tickets]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-api Module - Media]] · [[gma-api Module - Department]] · [[gma-api Module - Notifications]] · [[gma-api Module - Dashboard]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/tickets/` (`api.ts` for guided tickets and types, `general.ts` for general tickets, plus the board, list, filter bar, dialogs, comment composer and type designer) and the route files under `src/app/(app)/tickets/` and `src/app/admin/tickets/`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/tickets` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Tickets is in `EMPLOYEE_NAV_ITEMS` with no `minRole` |
| `/tickets/[id]` (guided), `/tickets/general/[id]` (general) | Any signed-in user | Same. What each viewer may do on a ticket comes from `viewer*` flags the API returns (see below), not from the web role |
| `/admin/tickets`, `/admin/tickets/new`, `/admin/tickets/[id]`, `/admin/tickets/settings` | Super-Admin only | `AdminGate` → `adminRouteMinRole()` in `nav-config.ts`. Only `/admin/tickets` has a nav item ("Ticket types", `minRole: 'Super-Admin'`); the longest-prefix match gives the other three the same role |

- The in-page choices on `/tickets` hang off the user, not a route: the **Department** and **Up for grabs** views need `me.departmentId`; **Everyone** needs `role === 'Super-Admin'` (all in `tickets/page.tsx`). These are UI gates. The page comment says the API rejects the guided `department` scope for non-managers and `all` for non-Super-Admins, and the API source agrees; a non-manager's Department view silently falls back to the guided `involved` scope.
- `AppShell` renders `TicketNavBadge` on the Tickets nav item for everyone.
- Tours: `web.tickets.v2`, `web.tickets.detail.v1`, `web.tickets.types.v1` and `web.tickets.claim-queue.v1` ([[gma-web Feature - Walkthrough]]).

### Board and list (`/tickets`)

- **One page, two ticket kinds.** The page runs a guided feed (`GET /tickets`) and a general feed (`GET /tickets/general`) side by side and merges them.
- **View** (an authorization scope, kept apart from the filter bar):

  | View | Guided scope | General scope |
  | --- | --- | --- |
  | My tickets | `involved` | `mine` |
  | Department | `all` for a Super-Admin (with a department chip row), `department` for a manager, `involved` otherwise | `all`, narrowed by `assigneeDepartmentId` |
  | Up for grabs | none (feed off) | `unassigned`, narrowed to the user's department |
  | Everyone | `all` | `all` |

  Up for grabs is general-only: guided claim queues show under Department.
- **Layout toggle.** Board or List.
  - **Board** (`ticket-board.tsx`): four lanes, `New`, `In Progress`, `Review`, `Done` (`GENERAL_STATUSES`). Guided tickets are mapped onto them from the viewer's side by `ticketBoardColumn()`: your turn is New, someone else reviewing is Review, in flight elsewhere is In Progress, completed is Done. General cards sort by `rank`, then guided cards, newest first. The board drains every page of both feeds (`useLoadAll`, capped); past the cap it says to use List.
  - **Drag and drop** moves general cards only (`POST /tickets/general/{id}/move`, placed at the top of the target lane). A card is draggable when `viewerCanTransition` is true and it is not cancelled. Guided cards are links only.
  - **List** (`ticket-list.tsx`): a sortable table with Prev/Next paging (`?page=`, 25 per page), one tab per feed (**Self-created**, **Guided workflow**), because two independently paged feeds cannot be merged under one sort. Offset paging is deliberate: only that mode applies an arbitrary column sort and returns a total. Sort columns mirror each endpoint's whitelist (`GENERAL_SORT`, `WORKFLOW_SORT` in `filters.ts`); an un-whitelisted sort is a 400.
- **Filter bar** (`ticket-filter-bar.tsx`, state in `filters.ts`): search (350 ms debounce), type, status, priority, assignee (including "Unassigned (up for grabs)"), department (Everyone view only), labels with any/all matching, created-from and created-to, include cancelled. Active filters show as removable chips.
  - Priority, type, status, label and assignee exist only on general tickets. When one is set, `toWorkflowParams()` returns `null` and the guided feed is switched off rather than shown as empty.
  - Multi-value filters go out as repeated params. Date bounds are naive local times with a half-open upper bound, never `toISOString()`.
- **New ticket** (`new-ticket-dialog.tsx`): first a choice, then one of two forms. The dialog ignores backdrop clicks so a half-written ticket survives a stray click.
  - **Ticket** (general): type, priority, title, description, "Handled by" (department or a named person), labels. Types offered are Epic, Story, Task, Bug; sub-tasks are made from a parent's detail page. The API's `Story` and `Epic` show as Feature and Project (`ISSUE_TYPE_META`).
  - **Guided workflow**: pick from `GET /tickets/types/startable`, optional title, `POST /tickets`.
  - The form previews the key (`SOFT-…`) from the chosen department; see Gotchas.

### Guided ticket detail (`/tickets/[id]`)

- Header with key, title and status; a stage-flow diagram; the stage list with decisions and attachments; discussion; a details card; the activity timeline.
- **Panels.** Each appears only when the API's per-viewer flag says so, and the buttons map one to one to endpoints in [[gma-api Module - Tickets]]:

  | Panel | Shown when | Action |
  | --- | --- | --- |
  | Claim | `viewerCanClaim` | `POST …/stages/{id}/claim` |
  | Reserve ("Assign to your team") | `viewerCanReserve`; people list limited to the department (`UserPicker scope="department-only"`) | `…/reserve` |
  | Task, Assign or Approve | `viewerIsHolder`, chosen by the stage's `actionType` | `…/complete`, `…/approve`, `…/reject` |

  - Task: optional note and files; Complete is disabled until a file is attached when the stage `requiresAttachment`. Template download uses `ticketAttachmentUrl()`.
  - Assign: a department (anyone there can claim) or a person; the people list favours the user's own department but searches everyone (`scope="department-first"`).
  - The Cancel button shows when `viewerCanCancel`. It posts straight away with no reason and no confirmation.
- Comments use the shared composer (see below). The page does not poll; queries refresh only after a mutation (the app-wide default turns off focus refetch).

### General ticket detail (`/tickets/general/[id]`)

- **Layout.** Header with rename, a status stepper, a cancellation banner, description with attachments, sub-tasks, linked tickets, then Comments and History tabs. The sidebar holds status, assignee, priority, type, parent, labels, collaborators, department and reporter.
- **Every control is gated by a flag on the API response**, not by the web role: `viewerCanTransition` (status), `viewerCanChangePriority`, `viewerCanEditContent` (title, description, type, labels, attachments), `viewerCanAssign`, `viewerCanManageCollaborators`, `viewerCanCreateSubtask`, `viewerCanLink`, `viewerCanClaim`, `viewerCanCancel` with `viewerCanCancelDirectly` and `viewerCanRequestCancellation`, `viewerCanDecideCancellation`. The one exception is the assignee control: `canAssign = viewerCanAssign || isManager` (`isManager` is Admin or Super-Admin on the web side), so any manager sees the Change and "Assign to me" buttons. The API refuses an assignment the manager is not entitled to, and the page shows "You can only assign this to your own department."
- **Assignee control.** Shows the person, or the department with an "Unclaimed" badge. Buttons: Claim, "Assign to me", Change (person picker or department select), "Return to queue" (clears the assignee).
- **Cancellation** (`CancelTicketAction`, `CancellationBanner`): a viewer who can cancel directly gets "Cancel ticket"; the reporter or assignee gets "Request cancellation" with a mandatory reason. While a request is pending the button hides and a banner shows the reason; a viewer with `viewerCanDecideCancellation` sees Approve & cancel or Keep the ticket open. After a cancel, the page returns to the parent ticket, or to `/tickets`.
- **Sub-tasks** appear on top-level tickets only (`!t.parent`); the inline add posts `type: 'SubTask'` with `parentTicketId`.
- **Links** (`ticket-link-picker.tsx`): search by title, key or description, narrow by type, label and department, pick several, link them in one call with one relationship (Relates, Blocks, Duplicates). The current ticket and anything already linked are dropped from the results.
- **Labels** (`label-picker.tsx`): chips, suggestions from `GET /tickets/general/labels`, create on type.
- **History** tab groups the activity list by day; comments honour a `#comment-{id}` hash (see below).

### Comments (`ticket-comments.tsx`)

One composer and renderer serve both ticket kinds; only the mutation differs.

- Enter posts, Shift+Enter adds a line (chat's rule depends on a preference; this does not). Emoji picker, GIF picker (reuses chat's `GifPicker`, fetched through `fetchGifAsFile`), file attach, and images pasted from the clipboard.
- `@` mentions come from the full user directory (`useAllUsers`), six suggestions at a time. The composer tracks mentioned user **ids**, drops any id whose `@Name` was deleted from the text before posting, and sends them as repeated `mentionUserIds`.
- Rendering highlights the stored mention rows, not `@` tokens found in the text, so a hand-typed name is not a mention and a rename does not orphan one. Your own mentions get the brand colour and a "mentioned you" chip.
- A mention notification deep-links to `…#comment-{id}`; the general detail page scrolls to it and flashes it for 2.5 s. The guided page sets the same anchor but has no scroll code.
- Attachments open in a lightbox (images) or a new tab, through `/api/proxy/media/{id}/content` ([[gma-web Feature - Forms#Media]]).

### Admin console

- **`/admin/tickets`** (Ticket types): list with status badge and stage count; row menu Edit, Publish (when not Published), Archive (when not Archived). Calls are `GET /tickets/types`, `POST …/{id}/publish` and `…/archive`.
- **`/admin/tickets/new`, `/admin/tickets/[id]`**: `TicketTypeDesigner`.
  - Details card: KEY prefix (2 to 8 letters or digits, upper-cased; disabled once the type exists), name, description, "who can raise this" (any user or chosen departments).
  - Stage cards (add, reorder with arrows, remove) with action type, handler rule, instructions, public or private department queue, require-a-file, reject-back, and an optional template upload. A live flow preview sits beside them.
  - `toInput()` clears fields that do not apply: a "No action" stage is sent as an `Initiator` pass-through; the claim flag is kept only on stages that can land on a department.
  - **Create draft** saves and routes to the edit page. **Save & publish** exists on the edit page only, while the type is not yet Published. Saving and publishing are separate API calls.
  - Template files upload through `useUploadMedia` with `category: 'TicketAttachment'`, `folder: 'ticket-templates'` ([[gma-api Module - Media]]).
- **`/admin/tickets/settings`** (tab "Settings"): two blocks.
  - **Cancellation approvals**: `GET /tickets/general/cancellations`, each row with Approve & cancel or Decline and an optional note. The tab shows a live count; the query polls every 60 s.
  - **Ticket ID prefixes**: one row per department from `GET /tickets/settings/prefixes`, with the derived default, the next key, Save and Reset (`PUT …/prefixes/{departmentId}`; empty means clear the override). Changes apply to new tickets only.
- The repo's own walkthrough of the designer is `docs/07-ticketing.md`. Its table says the Settings tab holds cancellation requests only; the page also holds the prefix settings.

### Data hooks and query keys

| Hook | Key | Notes |
| --- | --- | --- |
| Guided: `useTickets`, `useTicketsFiltered`, `useTicketsPage` | `['tickets','list'\|'filtered'\|'page', …]` | the filtered feed is cursor mode (board), the page feed is offset mode (list) |
| `useTicket(id)` | `['tickets','detail',id]` | |
| `useTicketTypes`, `useTicketType`, `useStartableTypes` | `['tickets','types'…]`, `['tickets','startable']` | |
| `useTicketPrefixes` | `['tickets','settings','prefixes']` | |
| Guided mutations: raise, complete, claim, reserve, approve, reject, comment, cancel, type create, update, publish, archive, prefix | invalidate `['tickets']` | `useCompleteStage` and `useAddTicketComment` post multipart |
| General: `useGeneralTickets`, `…Filtered`, `…Page`, `useGeneralTicket`, `useGeneralTicketLabels` | `['general-tickets', …]` | |
| General mutations: create, update, assign, claim, transition, move, labels, collaborators, links, comment, attachments, cancel, decide cancellation | invalidate `['general-tickets']` | No optimistic updates, including the board drop |
| `usePendingCancellations` | `['general-tickets','cancellations']` | Polls every 60 s. Lives in `api.ts` but shares the general key |
| `useMyTickets` | reuses the two list hooks | First page of each feed only, for the dashboard cards and the nav badge. `awaiting.length` can under-count, never over-count |

### Realtime and polling

No SSE or websocket. Refresh comes from query invalidation after your own writes and the 60 s cancellation poll. The app-wide `QueryClient` sets `staleTime` 30 s and `refetchOnWindowFocus: false`, so another person's change shows up on your next navigation or mutation, not on tab focus. Push and bell notifications for tickets arrive through [[gma-web Feature - Notifications]]; the dashboard also reads `ticket.mention` and `ticket.comment` ([[gma-web Feature - Dashboard]]).

### Used elsewhere

- `useMyTickets` feeds `TicketNavBadge` (sidebar) and the dashboard's "on your plate" and flow cards.
- `useGeneralTickets({ assigneeUserId })` feeds the open-tickets list on a person's page ([[gma-web Feature - People]]).

### Gotchas

- **Ticket-key preview can be wrong.** The New ticket form mirrors the server's prefix rule as "department code, else initials, else `TKT`". The server checks a Super-Admin's override from the settings page first. If a department has an override, the preview shows the derived prefix, not the real one.
- **Failed board drops are silent.** `onDropGeneral` calls `move.mutate` with no error handler; the card snaps back on the refetch with no message.
- **"Settings" is not type configuration.** Types are on the "Ticket types" tab; Settings holds cancellations and prefixes.
- **Saving a type is not publishing it.** A draft is invisible to staff; the edit page's Save & publish, or the list menu, publishes.
- **Guided cancel is immediate.** The Cancel button posts with no confirmation and no reason, while the general ticket's cancel opens a dialog.
- **Two attachment URL helpers do the same job.** `ticketAttachmentUrl()` and `mediaContentUrl()` build the same `/api/proxy/media/{id}/content` URL.
- **Repo docs drift.** `docs/07-ticketing.md` describes the Settings tab as cancellation-only.

## Open questions

- **Possible issue:** The cancellation queue and the prefix settings live under `/admin/tickets/settings`, which `adminRouteMinRole()` makes Super-Admin only. [[gma-api Module - Tickets]] says an Admin decides cancellations for their own department's tickets, and `GET /general/cancellations` returns exactly those. A department Admin therefore has no queue and no count badge on the web. They can still decide from a ticket's own banner (`viewerCanDecideCancellation`), but only if they reach the ticket, for example from a `ticket.cancel-requested` notification. Confirm whether department Admins should get a queue outside `/admin`. Source: `nav-config.ts`, `settings/page.tsx` (its header comment says "Super-Admin"), and the API's `ListPendingCancellations`, which scopes by department.
- **Possible issue:** The key preview in the New ticket form ignores department prefix overrides (see Gotchas). The server stamps the real key, so tickets get the right key; only the hint is wrong.
- The web "Everyone" view is Super-Admin only because the guided `all` scope requires it. [[gma-api Module - Tickets]] lists `GET /general` as open to any user, and says the general team board is open. The web therefore never offers a general-only company-wide view to Admins or staff. [[gma-mobile Feature - Tickets]] has the same split (`canViewAllTickets`). Confirm this is intended.
- [[gma-api Module - Tickets]] says the web UI shows `Story` and `Epic` as Feature and Initiative. The code labels `Epic` "Project" (`ISSUE_TYPE_META`, hint "The largest unit"). The API note's wording is out of date or was written from an earlier label.
- [[gma-mobile Feature - Tickets]] says the web does create, comment, approve and assign. Confirmed here; the mobile note is a faithful pointer.

## Source docs

- [src/features/tickets/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/api.ts) - guided ticket types, hooks, board-lane mapping, prefix and cancellation queries
- [src/features/tickets/general.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/general.ts) - general ticket types, hooks, `viewer*` flags
- [src/features/tickets/filters.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/filters.ts) - filter state, param mappers, sort whitelists
- [src/features/tickets/ticket-board.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/ticket-board.tsx), [ticket-list.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/ticket-list.tsx), [ticket-filter-bar.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/ticket-filter-bar.tsx) - board, list, filters
- [src/features/tickets/new-ticket-dialog.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/new-ticket-dialog.tsx) - raise a ticket (both kinds), key preview
- [src/features/tickets/ticket-comments.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/ticket-comments.tsx) - shared comment composer and renderer
- [src/features/tickets/ticket-type-designer.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/ticket-type-designer.tsx) and [admin-tabs.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/admin-tabs.tsx) - type designer and admin tabs
- [src/features/tickets/use-my-tickets.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/use-my-tickets.ts) and [ticket-nav-badge.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/ticket-nav-badge.tsx) - "waiting on you" summary and badge
- [src/features/tickets/ticket-link-picker.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/ticket-link-picker.tsx) and [label-picker.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/tickets/label-picker.tsx) - link and label pickers
- [src/app/(app)/tickets/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/tickets/page.tsx) - board and list page
- [src/app/(app)/tickets/[id]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/tickets/%5Bid%5D/page.tsx) and [general/[id]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/tickets/general/%5Bid%5D/page.tsx) - guided and general detail pages
- [src/app/admin/tickets/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/app/admin/tickets) - admin routes, including [settings/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/tickets/settings/page.tsx)
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - nav items and admin route roles
- [docs/07-ticketing.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/docs/07-ticketing.md) - the repo's guide to configuring ticket types

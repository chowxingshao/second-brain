---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Walkthrough

The `gma-web` side of the Walkthrough module: first-run product tours that spotlight a piece of the UI and explain it. A tour starts by itself the first time a signed-in user lands on its page, and each user sees it once. It is web-only code: there is no page, no admin screen and no gma-mobile feature. It is an overlay mounted by both portal gates, and other features take part by carrying `data-tour` anchors: [[gma-web Feature - Chat]], [[gma-web Feature - Tickets]], [[gma-web Feature - Activity]], [[gma-web Feature - Leave]], [[gma-web Feature - Events]], [[gma-web Feature - Forms]], [[gma-web Feature - Calendar]], [[gma-web Feature - Reminders]], [[gma-web Feature - Notes]], [[gma-web Feature - People]], [[gma-web Feature - Profile]], [[gma-web Feature - Dashboard]], [[gma-web Feature - Attendance]], [[gma-web Feature - Public Holidays]] and [[gma-web Feature - Notifications]].

The backend stores only a list of finished tour ids per user. It has no module note yet; see Open questions. The two endpoints are named here from the code, not from a vault note.

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Identity]] · [[gma-api Module - Auth]] · [[gma-mobile Feature - Profile]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/walkthrough/` (`walkthrough-provider.tsx`, `tour-overlay.tsx`, `api.ts`, `tours/`). Anchors live in the host features, in `components/layout/nav-config.ts`, `app-shell.tsx` and `components/ui/tabs.tsx`.

### Where it runs and who sees it

| Portal | Mounted by | Guard |
| --- | --- | --- |
| Employee (`(app)`) | `AppGate` wraps `AppShell` in `<WalkthroughProvider portal="employee">` | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. Any signed-in user |
| Admin (`/admin/*`) | `AdminGate` wraps `AppShell` in `<WalkthroughProvider portal="admin">` | `AdminGate`: non-managers go to `/dashboard`; `canAccessAdminRoute` checks the per-route minimum role from `ADMIN_NAV` |

- There is no page and no route of its own. `/dev/*` previews render outside the provider; the context default is a no-op, so `useWalkthrough()` is safe there.
- Role gating is per tour and per step, not per route. `roleAtLeast` ranks `User` < `Admin` < `Super-Admin` and treats an unset minimum as "everyone". The route itself is still guarded by the gates above, so a tour's `minRole` never widens access.
- One tour is narrower than its route. `web.admin.push-log.v1` needs `Super-Admin`, but `/admin/notifications` opens for `Admin` (`ADMIN_NAV`), so an Admin gets no tour there. Every other admin tour's `minRole` equals the route's.

### How a tour starts

`WalkthroughProvider` reads the current user's role and the synced progress, then on every route change:

1. Waits until progress is ready: the server read has finished, or 2 s have passed (a slow or failing request must not block the tour; the localStorage copy is used).
2. If no tour is active, calls `nextEligibleTour(pathname, role, completed)`: the first entry of `WEB_TOURS` whose `minRole` passes, whose `match(pathname)` is true and whose id is not completed.
3. Skips a tour already auto-started in this mount (`autoStartedRef`), so closing one cannot restart it before the save round-trips.

Order in `WEB_TOURS` is priority. When one tour closes, the effect runs again and starts the next eligible one on the same page, so a first visit can chain several tours (for example a Super-Admin on `/admin/leave` gets the admin orientation, then balances, annual report and corrections). The registry comments record deliberate orderings: Events before the "mandatory events" tour, and the Activity person filter after the analytics tour.

**Replay.** The profile menu in `AppShell` has **Product tour**, which calls `replay()`: it starts the orientation tour of the current portal (`web.admin.orientation.v1` or `web.employee.orientation.v1`) whatever has been completed. `startTour(id)` also exists but nothing calls it. `tourForPath` in the registry is exported and unused.

### The tour engine (`tour-overlay.tsx`)

- A transparent full-screen backdrop blocks clicks. The spotlight is a box over the target with a primary ring and a large box-shadow that dims the rest. The popover is a `role="dialog"` portal with step count, dots, Back, Skip and Next/Finish.
- Steps are filtered by the step's own `minRole`. For each step the engine polls for `document.querySelector(step.target)` for up to 30 animation frames; if the element never appears it moves on silently. This is how one definition adapts to what a role can see.
- It scrolls the target into view and re-measures on resize, scroll and a 40-frame settle loop. `placement` is `top|bottom|left|right|auto`; `auto` picks the side with most room. The popover is clamped 12 px inside the viewport.
- Keys: Esc skips, Right or Enter goes next, Left goes back.
- The popover is a plain div with a CSS transition, not a Framer animation, so `prefers-reduced-motion` cannot leave it invisible.

### Progress storage (`api.ts`)

- Query key `['walkthrough']`. Value is `{ completedTours: string[] }`.
- `GET /auth/me/walkthrough` returns `{ walkthrough: string | null }` (a JSON string); `PUT` sends `{ walkthrough: JSON.stringify(progress) }`. Both go through the same-origin BFF ([[gma-web - Architecture]]).
- A per-user mirror in `localStorage` (`gma-walkthrough:{userId}`) seeds the query as stale initial data, so first paint has an answer and the server still reconciles on every mount (`refetchOnMount: 'always'`, `networkMode: 'always'`).
- Saving is optimistic with rollback on error, and revalidates on settle. Finish, Skip, the X and Esc all call the same close handler, which appends the id. All four count as "seen".
- A tour whose steps are all filtered out or all missing from the DOM also reaches the close handler and is marked seen.
- The server keeps one row per user and platform, read from the access token's `plat` claim. The web portal only ever touches its own bucket.

### The tour catalogue (`tours/`)

One file per tour, 30 tours in `WEB_TOURS`. Ids are `web.<area>.<name>.v<n>` and are the stored key: bump the version to show a changed tour again, never reuse an id.

| Tour id | Page it starts on | Offered to |
| --- | --- | --- |
| `web.employee.orientation.v1` | `/dashboard` | everyone (one step needs `Admin`: the switch-portal link) |
| `web.admin.orientation.v1` | any `/admin` path | `Admin` (steps for `Admin` and `Super-Admin`) |
| `web.activity.v3`, `web.activity.analytics.v2` | `/activity` | everyone |
| `web.activity.person.v1` | `/activity` | `Admin` |
| `web.activity.admin.v2` | `/admin/activity` | `Admin` |
| `web.activity.customers.v1` | `/admin/activity/customers` | `Super-Admin` |
| `web.tickets.v2`, `web.tickets.claim-queue.v1` | `/tickets` | everyone |
| `web.tickets.detail.v1` | `/tickets/general/[id]` | everyone |
| `web.tickets.types.v1` | `/admin/tickets` | `Super-Admin` |
| `web.forms.availability.v1` | `/admin/forms/new` and `/admin/forms/[id]` | `Admin` |
| `web.admin.forms.dates.v1` | `/admin/forms` | `Admin` |
| `web.forms.dates.v1` | `/forms` | everyone |
| `web.home-photo.v1` | `/admin/home-photo` | `Admin` |
| `web.leave.balances.v1`, `web.leave.annual.v1`, `web.leave.corrections.v1` | `/admin/leave` | `Super-Admin` |
| `web.admin.public-holidays.v1` | `/admin/public-holidays` | `Super-Admin` |
| `web.chat.encryption.v4` | `/chat` and `/chat/*` | everyone |
| `web.events.v1`, `web.events.mandatory.v1` | `/events` | everyone |
| `web.event-detail.v1` | `/events/[id]` | everyone |
| `web.reminders.v2` | `/reminders` | everyone |
| `web.notes.v1` | `/moments` | everyone |
| `web.calendar.v2` | `/calendar` and `/admin/calendar` | everyone |
| `web.people.v2` | `/people/[userId]` | everyone |
| `web.sidebar.v1` | `/settings` | everyone |
| `web.attendance.team-board.v1` | `/attendance` | everyone |
| `web.admin.push-log.v1` | `/admin/notifications` | `Super-Admin` |

"Offered to" is the tour's `minRole`; the page guard still applies, and a user with a lower role never reaches the admin pages in the first place. A tour on an employee path starts only in the employee portal, because the admin portal's provider sees only `/admin/*` paths. An Admin or Super-Admin who is browsing `/dashboard` gets the employee tours like everyone else.

### Anchors

- Selectors are `[data-tour="…"]`. Three shared sources:
  - Sidebar links: `tourId` on a `NavItem` in `nav-config.ts`, rendered by `AppShell` as `data-tour` (`nav-leave`, `nav-admin-users`, …).
  - Shell controls: `header-notifications`, `header-theme`, `header-profile`, `workspace-switch`, `sidebar-collapse`.
  - Tabs and segmented tabs: an item's `tourId` in `components/ui/tabs.tsx` ([[gma-web - UI and Theme]]).
- Point a step at a tab button, not at content inside a panel. Panels are unmounted until selected (and the event page keeps visited panels hidden), and a hidden panel's anchors exist with zero size. `event-detail.ts` targets `event-workspace-tab` and `event-attendees-tab` for this reason.
- 39 `.tsx` files carry `data-tour`. Features add their own: ticket filters, activity composer and filter bar, forms availability panel and date range, calendar filter and search, event dialog and attendees, chat encryption card and companion gate, the dashboard team board, the notes rail.

### Adding a tour

Add `data-tour` anchors, add one `Tour` with a new versioned id in `tours/`, append it to `WEB_TOURS`. No backend change. Put a tour's role gate on the tour, or on a step, rather than assuming a hidden nav item is enough.

## Open questions

- **Possible issue:** there is no `gma-api Module - Walkthrough` note. The API repo has a separate `GMA.Modules.Walkthrough` module (own schema, `UserWalkthrough` slice, 8000-character cap, platform from the `plat` claim), and `GMA - Decisions` and `GMA - Glossary` both list "Walkthrough" among modules no other doc describes. [[gma-api Module - Identity]] covers `/auth/me/preferences` but not `/auth/me/walkthrough`, so no vault note names this endpoint pair.
- **Possible issue:** the web docs' archived plan puts the progress entity in the Identity module. The code lives in its own `Walkthrough` module, and [[gma-api Module - Identity]] does not list the walkthrough routes. Whoever writes the module note should treat the plan as out of date.
- The API accepts and discards the write when the token has no `plat` claim (the app-store review account, or tokens issued before the claim), and the read then returns `null`. In the web client that makes the optimistic cache revert to empty on the next refetch, so such a session can see tours again after a reload. Not confirmed against the review account's token. [[gma-api Module - Auth]] describes that account; it does not mention walkthrough progress.
- [[gma-mobile Feature - Profile]] and the other mobile notes do not mention product tours. The web docs say the mobile app has its own independent tours; the mobile code was not checked here.
- `web.notes.v1` is anchored on the notes rail inside `/moments`. See [[gma-web Feature - Notes]] and [[gma-web Feature - Moments]] for where that code is documented.

## Source docs

- [src/features/walkthrough/walkthrough-provider.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/walkthrough-provider.tsx) - auto-start, replay, mark seen
- [src/features/walkthrough/tour-overlay.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tour-overlay.tsx) - spotlight and popover engine
- [src/features/walkthrough/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/api.ts) - progress hooks and localStorage mirror
- [src/features/walkthrough/tours/registry.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/registry.ts) and [types.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/types.ts) - tour list, eligibility, role ranking
- [src/features/walkthrough/tours/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/features/walkthrough/tours) - the tour definitions
- [src/components/layout/app-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/app-gate.tsx) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - provider mounts and route guards
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [app-shell.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/app-shell.tsx) - nav anchors, "Product tour" menu item
- [src/components/ui/tabs.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/ui/tabs.tsx) - tab anchors
- [docs/06-walkthroughs.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/docs/06-walkthroughs.md) - the repo's recipe for adding a tour
- [docs/archive/guided-walkthrough-plan.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/docs/archive/guided-walkthrough-plan.md) - original plan (puts the backend entity in Identity; the module is separate)

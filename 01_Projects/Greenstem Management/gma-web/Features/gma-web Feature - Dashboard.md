---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Dashboard

The `gma-web` side of the Dashboard module: every signed-in employee lands on a personal workspace dashboard, managers get a separate admin dashboard, and Admins and Super-Admins set the mobile Home header photo from a small admin page. The web does not call the aggregating `summary`, `feed` or `handbook` endpoints at all: both dashboards are built in the browser from other modules' hooks. What the module does, its business rules, endpoints and data are in [[gma-api Module - Dashboard]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Dashboard]] · [[gma-mobile Feature - Dashboard]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Leave]] · [[gma-web Feature - Attendance]] · [[gma-web Feature - Tickets]] · [[gma-web Feature - Events]] · [[gma-web Feature - Announcements]] · [[gma-web Feature - Notifications]] · [[gma-web Feature - Walkthrough]] · [[gma-api Module - Media]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/dashboard/` (`api.ts`, `charts.tsx`, `team-board-card.tsx`), `src/features/home-hero/api.ts`, and the pages `(app)/dashboard`, `admin` (index), `admin/dashboard` and `admin/home-photo`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/dashboard` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Dashboard is the first item of `EMPLOYEE_NAV_ITEMS` |
| `/admin` | Same as `/admin/dashboard` | `admin/page.tsx` only redirects to `/admin/dashboard` |
| `/admin/dashboard` | Admin, Super-Admin | `admin/layout.tsx` → `AdminGate` (`isManager`). The nav item has no `minRole`, and `adminRouteMinRole` defaults to Admin |
| `/admin/home-photo` | Admin, Super-Admin | `AdminGate`; nav item `minRole: 'Admin'` ("Mobile home photo") |

- Managers who open `/dashboard` get the workspace dashboard; `AdminGate` sends non-managers from any `/admin` route to `/dashboard`. The workspace switcher moves between the two ([[gma-web - Architecture#Navigation and route roles]]).
- The API side of the photo is policy `Dashboard.ManageHeroImage` (Admin and Super-Admin), which matches the web gate.

### Workspace dashboard (`/dashboard`)

Nothing here comes from `/dashboard/*`. Each card reads the module that owns the data:

| Card | Source hook | Notes |
| --- | --- | --- |
| Hero brief | `useCurrentUser`, `useMyEntitlements`, `useMyTickets`, `useMyLeave` | One sentence built from annual days left, tickets waiting on you, pending leave requests; "all caught up" when empty. A 1 s clock ticks inside `LiveClock` only |
| Annual leave gauge | `useMyEntitlements` | `RadialGauge` of the `Annual` entitlement; links to `/leave` |
| On the clock ring | `useMyOpenDay` | Fills toward the day's required hours (8 h default) while a session is open; own 1 s timer; links to `/attendance` |
| Leave pending | `useMyLeave` | Count of own `Submitted` requests |
| Tickets on your plate, ticket flow | `useMyTickets` | Five rows, awaiting-you first; lanes from `GENERAL_STATUSES`. See [[gma-web Feature - Tickets]] |
| Mentions and replies | `useNotificationsByType(['ticket.mention','ticket.comment'])` | Six newest; marks a row read on click ([[gma-web Feature - Notifications]]) |
| Attendance rhythm | `useMyAttendance({ from })` | `ActivityStrip` over the last 7 or 14 days (segmented toggle); days worked and average per day |
| Leave mix | `useMyEntitlements` | `Donut` of used days per type; colours from `LEAVE_TONE` |
| Announcements preview | `useAnnouncements()` | First four of page one; "New" within 48 h ([[gma-web Feature - Announcements]]) |
| Upcoming events | `useMyEvents()` | Four non-cancelled events not yet ended |

- `charts.tsx` holds hand-written SVG primitives (`RadialGauge`, `Donut`, `ActivityStrip`, `ChartLegend`, `RankedBars`). The entrance animation lives in `globals.css`; `ActivityStrip` and `RankedBars` are also used by Activity analytics ([[gma-web Feature - Activity]]).
- Data swaps wrap in `document.startViewTransition` when the browser has it.

### Admin dashboard (`/admin/dashboard`)

- **Brief and tiles**: "approvals waiting", "on the clock" and "out today" in the sentence; four `StatCard` tiles (On the clock, Pending approvals, On leave today, Upcoming events), each a link.
- **Pending leave approvals**: first six `Submitted` requests with an inline **Approve** (`useApproveLeave`). "Review all" links to `/admin/leave`.
- **Right rail**: `TeamBoardCard compact` (on-the-clock people, six at most, "Everyone" links to `/attendance`) and the next four events.
- **Data**: `useLeaveRequests('Submitted')` and `useLeaveRequests('Approved')` call `GET /leave`; events come from `useMyEvents()`; the board from `useTeamBoard()`.
- **Counts**: pending shows a "+" when another page exists. "On leave today" filters only the first page of Approved requests (page size 20) with no drain and no "+", so it can undercount.
- **Leave and Admins**: `GET /leave` is Super-Admin only, but this page is open to Admins. The leave note raises it ([[gma-web Feature - Leave]], Open questions). The page reads `isPending` only, never `isError`, so a 403 leaves an empty list and "0 approvals waiting".
- **Feed item not rendered**: `LeaveApprovalsFeedSource` in gma-api contributes a "N awaiting approval" item to `GET /dashboard/feed` for the approver roles (Admin and Super-Admin). The web never calls `/dashboard/feed`, so that item reaches only the phone ([[gma-mobile Feature - Dashboard]]). The admin dashboard's own queue is the only web substitute, and it needs the Super-Admin-only list.

### Team board

- `useTeamBoard()` (`['dashboard','team-board']`) reads `GET /dashboard/team-board` and re-polls at the server's `refreshAfterSeconds`, floored at 30 s, and on window focus.
- `TeamBoardCard` sorts people on the clock first, then clocked out, on leave, not in, rest day. Each row shows times or the leave type and portion, an "On call" badge and a status badge.
- Leave type is shown for everyone because the API sends it to everyone ([[gma-api Module - Dashboard]] Open questions).
- It is mounted on `/attendance` ([[gma-web Feature - Attendance]], tour `web.attendance.team-board.v1`) and in the admin dashboard rail. It is not on the workspace dashboard, which differs from mobile where it sits on Home.

### Mobile home photo (`/admin/home-photo`)

- `features/home-hero/api.ts`: `useHomeHero` (`['home-hero']`, `GET /dashboard/hero-image`), `useSetHomeHero` (`PUT /dashboard/hero-image/{light|dark}`, multipart `file`), `useResetHomeHero` (`DELETE` the same route). Both mutations write the returned setting straight into the cache.
- The page has two slots, light and dark, with a preview each (`object-right-bottom`, 4:3), **Upload or Replace photo** and, when a photo exists, **Use built-in photo**. A file over 10 MB (`HOME_HERO_MAX_BYTES`) is refused in the browser; the input uses `accept="image/*"`.
- Only the phone shows the image. The web never renders it, and `resolveMediaUrl` turns the stored URL into a same-origin proxy URL for the preview ([[gma-api Module - Media]]).
- Tour `web.home-photo.v1` (`minRole: 'Admin'`) points at the slots ([[gma-web Feature - Walkthrough]]).

## Open questions

- **Admin dashboard and Admins.** The admin dashboard asks Super-Admin-only `GET /leave` for its approvals queue and its "out today" count, and shows no error. Raised and explained in [[gma-web Feature - Leave]]; not repeated as a separate issue here.
- **No web consumer for `summary`, `feed` or `handbook`.** [[gma-api Module - Dashboard]] describes them as the Home aggregator "for the mobile Home tab". Web matches that scope: it never calls them, so tiles such as `ticket.actionRequired` and feed items such as `announcement.unread` have no web equivalent beyond the hand-built cards above. If a web home should show the same ranked feed, the data is ready on the API.
- [[gma-api Module - Dashboard]] lists the hero image as read by "any signed-in user" and written by Admins, and never says which client writes it. The web photo page is that client; the web itself never displays the image.
- [[gma-api Module - Dashboard]] says charts "stay with the module that owns the data". On web the Activity analytics endpoint feeds `ActivityStrip` and `RankedBars` imported from `features/dashboard/charts`, so the chart kit lives in Dashboard while its data does not.

## Source docs

- [src/app/(app)/dashboard/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/dashboard/page.tsx) - workspace dashboard
- [src/app/admin/dashboard/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/dashboard/page.tsx) and [src/app/admin/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/page.tsx) - admin dashboard and the index redirect
- [src/app/admin/home-photo/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/home-photo/page.tsx) - mobile home photo page
- [src/features/dashboard/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/dashboard/api.ts) - team board types and hook
- [src/features/dashboard/team-board-card.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/dashboard/team-board-card.tsx) - team board card and on-the-clock count
- [src/features/dashboard/charts.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/dashboard/charts.tsx) - SVG chart primitives
- [src/features/home-hero/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/home-hero/api.ts) - hero image hooks
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route roles
- [src/features/walkthrough/tours/home-photo.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/home-photo.ts) - home photo tour

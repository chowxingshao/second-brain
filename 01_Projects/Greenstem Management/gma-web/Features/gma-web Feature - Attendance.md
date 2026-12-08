---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Attendance

The `gma-web` side of the Attendance module: staff see whether they are clocked in and read their own month of days and sessions; Super-Admins read the company log, correct sessions and run a period summary with PDF and CSV export. Clocking in and out is not done on the web. What the module does, its business rules, endpoints and data are in [[gma-api Module - Attendance]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Attendance]] · [[gma-mobile Feature - Attendance]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/attendance/` (`api.ts`, `clock-in-map-link.tsx`) and the two page files.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/attendance` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. In `EMPLOYEE_NAV_ITEMS` for everyone |
| `/admin/attendance` | Super-Admin only | `AdminGate` → `canAccessAdminRoute`; the nav item has `minRole: 'Super-Admin'`. An Admin is redirected to `/admin/dashboard` |

The Super-Admin gate matches the API: `Attendance.Manage` guards the log, adjust, summary and export routes. [[gma-mobile Feature - Attendance]] gates the same screens on `canManageAttendance` (Super-Admin).

### Staff page: `/attendance`

- **Status banner** (`ClockCard`): read-only. `useMyOpenDay` shows "Clocked in" with a ticking elapsed time, the start time, "Office network" or "Off-network", and earlier minutes today; otherwise the current time and "You're not clocked in". A chip tells the user to clock in or out **from the mobile app**. The web has no clock-in hook or form.
- **History** (`HistorySection`): `useMyAttendance` for the first of this month to today, with "Load more". Columns: date, type badge (the day's last session; "N sessions" beside it), in, out, worked, status (Late, Open, Adjusted or Closed). A row expands to its sessions: type, optional On-call badge, times, office or off-site, an "Auto-closed" badge when `clockOutSource === 'System'`, the reason, and `ClockInMapLink`.
- **Team board**: the dashboard's `TeamBoardCard` sits beside the history ([[gma-web Feature - Dashboard]]).
- `ClockInMapLink` renders only when the session has a GPS fix. It opens a keyless Google Maps search URL in a new tab and shows the accuracy in metres. It appears on both pages.

### Admin page: `/admin/attendance`

Two tabs.

- **Log**: `GET /attendance` with From, To and an employee picker; cursor pages with "Load more". Rows expand to sessions, each with the map link and **Adjust**. `AdjustDialog` edits clock-in, clock-out (empty keeps it open), type and a note, then calls `PUT /attendance/{dayId}/sessions/{sessionId}/adjust`. The pickers send a local date-time with no zone. The API only accepts a change of time of day, not date; the dialog does not stop a date change, so the API's `Attendance.ClockInDateLocked` error is shown in the dialog.
- **Summary**: From (first of the month), To (today) and an optional employee. Nothing loads until **Calculate** (`run` flag). Result columns: days, worked, required, normal, overtime, rest day, holiday, on-time and late counts. Worked hours turn amber when below a non-zero required figure. PDF and CSV call `GET /attendance/summary/export` with the same query; errors go through `exportErrorMessage`.
- Employee names link to the person view through `PersonLink` ([[gma-web Feature - People]]).

### Data hooks and query keys

Base key `['attendance']`.

| Hook | Key | Call |
| --- | --- | --- |
| `useAttendance(filters)` | `['attendance',from,to,userId,type,status]` | `GET /attendance`, cursor pages |
| `useMyAttendance` | `['attendance','me',from,to]` | `GET /attendance/me` |
| `useMyOpenDay` | `['attendance','open']` | `GET /attendance/me/open` |
| `useAttendanceSummary` | `['attendance','summary',from,to,userId]`, `enabled` only after Calculate | `GET /attendance/summary` |

`useAdjustAttendance` invalidates the base key. `useExportAttendanceSummary` is a mutation. Date ranges on the two lists go out as `workDate.gte` and `workDate.lte` through `workDateRange`, because the API silently ignores the old `from` and `to`; the summary endpoint does take real `from` and `to`. No polling, and the app's default query options turn focus refetch off, so the open-day banner updates only on navigation, stale reads or invalidation; its elapsed clock is a local one-second timer.

## Open questions

- **Possible issue:** `AdjustDialog` never sends `isOnCall`. The API's adjust body declares `IsOnCall` as a required bool and applies it to the session, so a missing value reads as `false`. Adjusting a session on the web therefore clears its on-call flag. The dialog does not show the flag either, so the admin cannot see or keep it. [[gma-api Module - Attendance]] lists `isOnCall` among the fields an adjustment can change. On-call has no pay effect, but the flag is the only record that the session was on-call. Not run; confirmed by reading the request type and the web payload.
- [[gma-api Module - Attendance]] describes clocking in "from the mobile app (or web)" and accepts `platform=Web`. The web has no clock-in or clock-out screen, and says so in the banner. Confirm whether web clock-in is planned.
- [[gma-api Module - Attendance]] and [[gma-mobile Feature - Attendance]] both list `/summary` and `/summary/export` as missing from the API reference. The web uses both.
- The `schedule` breakdown on a day is not shown on either Attendance page; only the dashboard reads it (`requiredHours`, for its daily target).

## Source docs

- [src/features/attendance/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/attendance/api.ts) - types, hooks, query keys, date-range mapping
- [src/features/attendance/clock-in-map-link.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/attendance/clock-in-map-link.tsx) - Maps link
- [src/app/(app)/attendance/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/attendance/page.tsx) - staff page
- [src/app/admin/attendance/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/attendance/page.tsx) - log, adjust dialog, summary
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route role guard

---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Leave

The `gma-web` side of the Leave module: staff apply for leave, track requests and balances and cancel from the employee workspace; Super-Admins work the approval queue, set every employee's entitlements, read the annual report and correct any request from the admin console. What the module does, its business rules, endpoints and data are in [[gma-api Module - Leave]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Leave]] · [[gma-mobile Feature - Leave]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Walkthrough]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/leave/` (`api.ts`, `balances-table.tsx`, `admin-leave-dialogs.tsx`, `annual-report-table.tsx`), plus the two page files. Leave state is read elsewhere too: both dashboards use the hooks (see [[gma-web Feature - Dashboard]]), and the invite dialog uses `CONFIGURABLE_LEAVE_TYPES` to collect entitlements ([[gma-web Feature - Identity]]).

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/leave` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. "My leave" is in `EMPLOYEE_NAV_ITEMS` for everyone, admins included |
| `/admin/leave` | Super-Admin only | `AdminGate` calls `canAccessAdminRoute`; the `/admin/leave` item in `ADMIN_NAV` has `minRole: 'Super-Admin'`. An Admin is redirected to `/admin/dashboard` |

The page files hold no role checks of their own. The Super-Admin-only dialogs (`admin-leave-dialogs.tsx`) rely on the route guard, as their header comment says. The API enforces the real rules ([[gma-web - Auth and Session#Roles in the UI]]).

### Staff page: `/leave`

- **Balance tiles**: one per type from `GET /leave/entitlements/mine`, filtered to `EMPLOYEE_LEAVE_TYPES` (everything except Compassionate and Emergency). Shows days left (red when negative), a used-over-entitled bar and "used · entitled".
- **Request list** from `GET /leave/mine`, filtered in the browser by All, Pending, Approved or Rejected. Each card shows type, status badge, date range, total days, reason, and "Approved by {name} · {date}" once decided. Attachments render as chips that open in a new tab. A "Days" toggle lists each day with its portion.
- **Apply panel**: an inline panel, not a modal. Type, one or more day rows (date plus Full day, Morning or Afternoon), an optional reason (1,000 characters) and files. Submit posts multipart to `POST /leave` with `days` as a JSON string.
  - The employee type list leaves out Compassionate (admin-only) and Emergency. A request starting within `SHORT_NOTICE_DAYS` (3) shows an info alert that it will be recorded as Emergency, and a same-day one that it is approved automatically. The web mirrors the API's rule; the constant says it must be kept in sync by hand.
  - The web always submits through `POST /leave`. It never calls `/leave/emergency` or `/leave/batch`.
- **Cancel**: shown while the request is Submitted or Approved and its end date is not before today (`POST /leave/{id}/cancel`, behind a confirm dialog). "Cancel day" appears per day only on an Approved request, for a non-cancelled day dated today or later, while more than one active day remains (`POST /leave/{id}/days/cancel`). The last day is cancelled by cancelling the request.

### Admin page: `/admin/leave`

Four tabs under a row of four stat tiles (pending, on leave today, employees tracked, depleted balances), all computed in the browser from `GET /leave`, `GET /leave/entitlements` and the user list.

- **Requests** (default, filtered to Pending):
  - Status tabs Pending, Approved, Rejected, All. Fetches `GET /leave` and drains every page with `useLoadAll`, then filters in the browser by type, department, date overlap and free text over employee name and reason. The server `search` would match reason only, which is why the filtering is local.
  - Row actions: Approve (single), and a menu with Edit request, Reject request, "Approve all {n} from {person}" and "Reject all from {person}". Decided rows get Edit request only.
  - Tick pending rows for **Approve selected** or **Reject selected** (`/leave/approve-batch`, `/leave/reject-batch`). With nothing ticked, a bar offers **Approve all** and **Reject all** across every pending request (`/leave/approve-all`, `/leave/reject-all`).
  - `DecisionDialog` is the one dialog for every reject, and for approve-all. A reason is required to reject (1,000 characters); an approve note is optional.
  - **Add leave** opens `AddLeaveForEmployeeDialog` (`POST /leave/users/{userId}`, multipart, defaults to approved, "Add as pending" if unticked). **Edit request** opens `EditLeaveDialog` (`PUT /leave/{id}`): type, status, the full day set, reason, and a decision note kept only for Approved or Rejected. Both dialogs say the edit is a silent correction. The walkthrough tour `web.leave.corrections.v1` points at them.
- **Balances** (`BalancesView`): one row per active user, one column per type except Emergency. Cells are inputs in half-day steps. Edits stay staged until **Save changes**, which opens a confirm dialog and fans out single-row `PUT /leave/users/{id}/entitlements` and `DELETE …/entitlements/{type}` calls with six in flight (there is no bulk endpoint).
  - A blank or zero cell that already has an entitlement stages a **delete**, because a PUT of 0 would leave a zero-day row. Blank on an empty cell does nothing.
  - Filters: name search, department, coverage (all, missing, has). Row ticks plus "Fill entitlement…" write one value per type into every ticked row (staged only). Filters narrow what is shown, not what is saved.
  - A save always resolves; partial failures are listed by name and type and stay staged. Users disabled after getting an entitlement still appear, marked inactive.
- **Annual report**: year picker (current year plus one ahead, four back) and department filter drive `GET /leave/annual-summary`; PDF and CSV buttons call `GET /leave/annual-summary/export` and save the blob. A warning appears for any year other than the current one, because entitled and remaining show today's balance ([[gma-api Module - Leave]] explains why). `AnnualReportTable` has a sticky employee column and a totals footer. A 404 or 405 from either route is shown as "needs a newer build of the API" (`isReportEndpointMissing`), since web and API deploy separately.
- **Insights**: leaderboard of most approved days (top 12) and days by type, computed from all approved requests drained with `useLoadAll`.

### Data hooks and query keys

All in `api.ts`, base key `['leave']`; every mutation invalidates it.

| Hook | Key | Call |
| --- | --- | --- |
| `useMyLeave` | `['leave','mine']` | `GET /leave/mine` |
| `useMyEntitlements` | `['leave','entitlements','mine']` | `GET /leave/entitlements/mine` |
| `useLeaveRequests(status, search)` | `['leave', status\|'all', search]` | `GET /leave`, cursor pages |
| `useAllEntitlements` | `['leave','entitlements','all']` | `GET /leave/entitlements` |
| `useUserEntitlements` | `['leave','entitlements','user',id]` | `GET /leave/users/{id}/entitlements` (exported, no caller) |
| `useAnnualLeaveSummary` | `['leave','annual-summary',year,dept]` | `GET /leave/annual-summary` |

Mutations: submit, cancel, cancel day, approve, reject, the batch, per-user and all variants, entitlement set, delete and bulk (the single-row set and delete hooks have no caller; the grid uses the bulk one), edit, create-for-user, and the report export (a mutation, not a query). There is no polling or realtime, and the app's default query options turn focus refetch off, so data refreshes on invalidation or after the 30 s stale time on remount.

## Open questions

- **Possible issue:** [[gma-web - Auth and Session]] says `/admin/leave` is Super-Admin only although `Leave.CanApprove` admits Admins. Both halves hold. Web: `ADMIN_NAV` gives `/admin/leave` `minRole: 'Super-Admin'`, and `AdminGate` enforces it. API: `LeaveModule` registers `Leave.CanApprove` with `RequireRole(ApproverRoles)`, and `ApproverRoles` is Admin and Super-Admin, as [[gma-api Module - Leave]] says. The page also could not serve an Admin: its queue is `GET /leave`, which needs `Leave.ViewAll` (Super-Admin). So an Admin can approve through the API and through the phone ([[gma-mobile Feature - Leave]] gates approval on `canApproveLeave`, Admin or Super-Admin), but has no approval screen on the web. [[gma-api Module - Leave]] notes that Admins get no submission notification; in source they do get a pending-approvals item in the dashboard feed (`LeaveApprovalsFeedSource` returns it for the approver roles), which is mobile-facing, not a web screen. Decide whether Admins should approve on the web; if so the API needs an approver-scoped list.
- **Possible issue:** `/admin/dashboard` is open to Admins and calls `GET /leave` for its pending and on-leave tiles. An Admin gets a 403, so the dashboard brief can read "0 approvals waiting" when requests exist. See [[gma-web Feature - Dashboard]].
- The web never calls `POST /leave/emergency` or `POST /leave/batch`, which [[gma-mobile Feature - Leave]] uses (a batch for every submit, plus an emergency sheet). Not a conflict: the web relies on the API's short-notice relabel on single submits.
- The Requests tab calls `useLoadAll` with the default cap of 25 pages and ignores its `capped` flag, so on a very large history the list and the pending count are a prefix with no warning.
- The employee page's "Cancel" test is `endDate >= today`, the same as the API's `Leave.PastDate`; the per-day button checks `date >= today`. [[gma-mobile Feature - Leave]] notes its own `isCancellable` checks status only.

## Source docs

- [src/features/leave/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/leave/api.ts) - types, constants, hooks and query keys
- [src/features/leave/balances-table.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/leave/balances-table.tsx), [admin-leave-dialogs.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/leave/admin-leave-dialogs.tsx), [annual-report-table.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/leave/annual-report-table.tsx) - Balances grid, correction dialogs, annual matrix
- [src/app/(app)/leave/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/leave/page.tsx) - staff page
- [src/app/admin/leave/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/leave/page.tsx) - admin tabs, decision dialog, insights
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route role guard
- [src/features/walkthrough/tours/leave-corrections.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/leave-corrections.ts), [leave-balances.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/leave-balances.ts), [leave-annual.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/leave-annual.ts) - tours

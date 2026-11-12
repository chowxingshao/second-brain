---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Leave

Leave handles employees applying for time off, approvers deciding on it, and Super-Admins managing each person's leave balance. It is the one module in `gma-api` built as a rich domain model: a `LeaveRequest` aggregate with a State-pattern approval workflow, per-day full or half-day portions, per-day cancellation, emergency leave and entitlement bookkeeping. Every employee uses it to apply and track leave; Admins and Super-Admins approve; Super-Admins see the whole organisation, edit any request and set quotas.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA - Decisions]] · [[GMA Module - Notifications]] · [[GMA Module - Media]] · [[GMA Module - Calendar]] · [[GMA Module - Attendance]] · [[GMA Module - Work Schedule]] · [[GMA Module - Public Holidays]] · [[GMA Module - Dashboard]] · [[GMA Module - Identity]] · [[GMA Module - Department]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Slice (`Features/`) |
| --- | --- | --- |
| Submit one leave (multipart, days + attachments) | Any signed-in user | `SubmitLeaveRequest` (`POST /`) |
| Submit several leaves atomically | Any signed-in user | `SubmitLeaveRequest` (`POST /batch`) |
| Apply emergency leave for one day | Any signed-in user | `ApplyEmergencyLeave` |
| List my requests with approver name and date | Any signed-in user | `GetMyLeaveRequests` |
| Read my entitlements | Any signed-in user | `GetMyEntitlements` |
| Cancel my whole request | Owner | `CancelLeaveRequest` |
| Cancel one day of my request | Owner | `CancelLeaveDay` |
| Approve or reject one request | Admin or Super-Admin (`Leave.CanApprove`) | `ApproveLeaveRequest`, `RejectLeaveRequest` |
| Approve or reject a selected set (by ids) | Admin or Super-Admin | `ApproveLeaveRequest` (`/approve-batch`), `RejectLeaveRequest` (`/reject-batch`) |
| Approve or reject every pending request | Admin or Super-Admin | `ApproveAllLeaveRequests`, `RejectAllLeaveRequests` |
| Approve or reject every pending request of one employee | Admin or Super-Admin | `ApproveLeaveRequestsForUser`, `RejectLeaveRequestsForUser` |
| List all requests org-wide (filter, search, page) | Super-Admin (`Leave.ViewAll`) | `ListLeaveRequests` |
| List every user's entitlements | Super-Admin (`Leave.ViewAll`) | `ListAllEntitlements` |
| Annual-leave year matrix (JSON) and export (PDF or CSV) | Super-Admin (`Leave.ViewAll`) | `GetAnnualLeaveSummary`, `ExportAnnualLeaveSummary` |
| Read, set or delete one user's entitlements | Super-Admin (`Leave.ManageEntitlements`) | `ListUserEntitlements`, `SetUserEntitlement`, `DeleteUserEntitlement` |
| Record leave on an employee's behalf (may back-date) | Super-Admin (`Leave.ManageAll`) | `CreateLeaveForUser` |
| Edit any request regardless of status | Super-Admin (`Leave.ManageAll`) | `EditLeaveRequest` |
| Notify approvers and employees | System | `LeaveNotificationHandlers` |
| Show approved leave on the calendar | System | `LeaveCalendarSource` |
| Dashboard tiles and feed item | System | `LeaveBalanceWidgetSource`, `LeaveMyRequestStatusWidgetSource`, `LeaveApprovalsFeedSource` |
| Let Attendance cancel a leave day at clock-in | System | `LeaveDayCanceller`, `LeaveDayResolver` |

## Domain rules

### Request shape

- A `LeaveRequest` belongs to one employee and owns a list of `LeaveDay` rows: one per covered **date**, each `FullDay`, `Morning` (AM) or `Afternoon` (PM). Dates need not be contiguous, and full and half days can mix.
- `StartDate`, `EndDate` and `TotalDays` are derived from the active days. A full day counts 1.0, a half day 0.5.
- Fields: `EmployeeId`, `Type`, `Reason` (at most 1,000 characters), `Status`, `ApproverId`, `DecisionNote` (at most 1,000), `DecisionOn`, audit fields, attachments.

### Types

`LeaveType`: `Annual`, `Sick`, `Unpaid`, `Compassionate`, `Maternity`, `Paternity`, `Emergency`. Stored as strings.

`Emergency` is recorded as its own type but **deducts and refunds the `Annual` entitlement**. Every refund path looks the row up through `LeaveEntitlementRules.EntitlementTypeFor` (Emergency → Annual). Before 2026-11-06, refunds of emergency leave were silently lost.

### Status and transitions

`LeaveStatus`: `Draft`, `Submitted`, `Approved`, `Rejected`, `Cancelled`. Each status is a state class that allows only its own transitions; anything else returns `409 Leave.IllegalTransition`.

| From | Allowed | To |
| --- | --- | --- |
| `Draft` | Submit | `Submitted` |
| `Draft` | Cancel | `Cancelled` |
| `Submitted` | Approve | `Approved` |
| `Submitted` | Reject (reason required) | `Rejected` |
| `Submitted` | Cancel | `Cancelled` |
| `Approved` | Cancel (whole or per day) | `Cancelled` |
| `Rejected` | none (terminal) | |
| `Cancelled` | none (terminal) | |

The Super-Admin `AdminEdit` path bypasses this table on purpose (see below).

### Submitting

- Applies to **normal working days only** (`LeaveDateRules.EnsureWorkingDaysAsync`):
  - a public holiday fails with `400 Leave.PublicHoliday` (recurring holidays included);
  - a rest or off day in the user's effective schedule fails with `400 Leave.NonWorkingDay`;
  - a user with no schedule is treated as all-normal, so nothing is excluded.
- Self-service submission rejects any day before today (`400 Leave.DateInPast`, since 2026-08-29). Today is allowed.
- **Not quota-blocked.** Submitting deducts the entitlement immediately; the remaining balance may go negative. If no entitlement row exists for that type, a zero-quota row is created.
- **Overlap** with an active (submitted or approved, not cancelled) day of the same half fails with `409 Leave.DateOverlap`. A cancelled day frees its date. Duplicate dates in one request fail with `Leave.DuplicateDate`.
- **Half-day merge**: applying the complementary half of a pending same-type half-day on the same date upgrades the existing request's day to a full day (+0.5 used) instead of creating a new request. If that existing half is already approved, it fails with `409 Leave.ApprovedHalfDayExists` ("cancel it to apply for a full day"). A complementary half of a **different** type becomes its own half-day.
- **Short-notice relabel**: if the earliest day of a new request is within 3 days of today (`LeaveDateRules.EmergencyNoticeDays`, today counts as day 0), the request is stored as `Emergency` but still deducts the type the employee picked, and still goes through approval. A **same-day** request is auto-approved on submission. Merges are never relabelled.
- **Batch**: `POST /batch` submits several leaves in one transaction. Either all are created or none. Later items see earlier ones, so intra-batch clashes are caught.
- **Attachments**: images or documents (PDF, Office, text, CSV), no video, up to 25 MB each (Media category `LeaveAttachment`), stored under `leave/{requestId}` and linked through `LeaveRequestMedia`.

### Emergency leave

- `POST /leave/emergency` books **one** day, full or half, on an optional `date` (default today).
- Within 3 days of today: **auto-approved**. Further out: `Submitted` and sent to the Super-Admins like any request.
- Past date: `400 Leave.DateInPast`. Same working-day rules as normal leave. Overlap ignores cancelled days.
- Always deducts **Annual**. Response `201 { id, status }`.

### Approving and rejecting

- Approve takes an optional note; reject requires a reason (at most 1,000 characters).
- Reject restores the deducted entitlement.
- Batch, approve-all and by-user variants skip non-pending ids instead of failing, and still transition each request through its own aggregate, so per-request notifications fire.
- There is **no self-approval guard**: an approver can approve their own request.
- There is **no department scoping** in code: any Admin can approve any employee's request.

### Cancelling

- Only the owner can cancel (`403 Leave.NotOwner`).
- Whole request: allowed while `Draft`, `Submitted` or `Approved`, and only if the leave has not fully passed (`409 Leave.PastDate` when `EndDate` is before today). Restores the days still active.
- One day: `POST /{id}/days/cancel` with `{ date }`. The date must not be in the past. The day is flagged `IsCancelled`, only its portion is refunded, totals are recomputed, and if it was the last active day the whole request becomes `Cancelled`.
- Clocking in on an approved full-day leave day: Attendance returns `409 Attendance.OnLeave`; a retry with `cancelLeave=true` cancels that day through the `ILeaveDayCanceller` port, with cause recorded so the Super-Admin notification says it was cancelled to clock in. Half-day leave only shifts the expected attendance window.

### Super-Admin tools

- **Create for user** (`POST /leave/users/{userId}`, multipart): may be **back-dated**, still rejects holidays, rest days and obvious overlaps, deducts the employee's entitlement, and is created **Approved** unless `approve=false`. Unknown employee: `404 Leave.UserNotFound`.
- **Edit any request** (`PUT /leave/{id}`): changes type, days, reason, status and decision note regardless of current status, for example re-opening a rejected request or cancelling an approved one. It is a silent correction: **no notifications**. Entitlement is reconciled by removing the old contribution (only while `Submitted` or `Approved`) and applying the new one. The employee cannot be changed.

### Entitlements

- One `LeaveEntitlement` row per user and type: `EntitledDays`, `UsedDays`, `Remaining` = entitled − used.
- **No year dimension.** It is a single running balance per type. There is no automatic yearly reset or carry-forward in the code read.
- Submit deducts; reject, cancel and per-day cancel restore.

### Annual-leave summary

- One row per **active** user for a calendar year, 12 monthly columns in days (0.5 steps), plus `entitledDays`, `takenYtd`, `takenTotal`, `pendingDays`, `remainingDays`, and a totals row.
- Counting rules make each row reconcile with the balance: Emergency counts against Annual; both Approved and Submitted days count (`pendingDays` is the not-yet-approved part); cancelled days are excluded. So `sum(months) == takenTotal ==` the entitlement's `usedDays`.
- `takenYtd` stops at `asOfDate` (today for the current year, 31 December for a past one).
- For any year other than the current one, `entitlementIsCurrentBalance` is `true`: entitled and remaining show **today's** balance, because entitlements have no year.
- `year` must be between 2000 and next year. Optional `departmentId` narrows the roster.
- Export as `Pdf` (default, landscape) or `Csv` (UTF-8 with BOM so Excel shows Malay and Chinese names). `Xlsx` and `Docx` exist on the enum but return `400 Report.UnsupportedFormat`. Too many rows: `400 Report.TooManyRows`. The download needs the bearer token, so clients fetch bytes rather than opening a URL.

### Notifications

- Domain events (`LeaveRequestSubmitted`, `Approved`, `Rejected`, `LeaveDayCancelled`, `LeaveRequestCancelled`) are published **after commit**. Handlers are best-effort and swallow failures.
- On submit: every Super-Admin (except the employee) gets an actionable notification with Approve and Reject buttons, subject `leave-request`, deep link `/admin/leave/{id}`, and an attachment preview.
- On approve or reject: the employee is notified (`leave.approved`, `leave.rejected`), and `ResolveAsync` clears the buttons on every Super-Admin device.
- On cancel (whole or one day): Super-Admins are told, including when the employee cancelled to clock in.
- **Admins are not notified** of submissions even though they may approve (changed to Super-Admin only in 2026-07).

### Privacy

- On the company-wide calendar, the leave **type is caller-relative**: you see your own type; everyone else's leave reads "On leave" and `data.leaveType` is omitted. The AM/PM portion stays visible. Reason: the type can reveal health data, which Malaysia's PDPA 2010 treats as sensitive.
- The masking is uniform across all types so a blank label cannot itself reveal a medical absence.
- The Dashboard team board deliberately shows everyone's leave type (a documented exception; see [[GMA Module - Dashboard]]).

## API

Base route: `/api/v1/leave`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/leave` | Signed-in | Multipart: `type`, `days` (JSON array of `{ date, portion }`), `reason?`, repeated `files`. `201 { id }` |
| POST | `/leave/batch` | Signed-in | Multipart: `leaves` (JSON array of `{ type, days, reason }`) and files under `files0`, `files1`, … `201 { ids }` |
| POST | `/leave/emergency` | Signed-in | JSON `{ portion, date?, reason? }`. `201 { id, status }` |
| GET | `/leave/mine` | Signed-in | My requests, newest first, with days (`isCancelled`), attachments, my name/avatar/department, and `approverName`, `approverProfilePictureUrl`, `decisionOn` once decided |
| GET | `/leave/entitlements/mine` | Signed-in | `[{ userId, type, entitledDays, usedDays, remainingDays }]` |
| POST | `/leave/{id}/cancel` | Owner | Cancel the whole request |
| POST | `/leave/{id}/days/cancel` | Owner | `{ date }`, cancel one day |
| POST | `/leave/{id}/approve` | `Leave.CanApprove` | `{ note }` |
| POST | `/leave/{id}/reject` | `Leave.CanApprove` | `{ reason }` |
| POST | `/leave/approve-batch` | `Leave.CanApprove` | `{ ids, note? }` → `{ approved }` |
| POST | `/leave/reject-batch` | `Leave.CanApprove` | `{ ids, reason }` → `{ rejected }` |
| POST | `/leave/approve-all` | `Leave.CanApprove` | Approve every pending request org-wide; returns a count |
| POST | `/leave/reject-all` | `Leave.CanApprove` | Reject every pending request org-wide |
| POST | `/leave/users/{userId}/approve` | `Leave.CanApprove` | Approve every pending request of one employee |
| POST | `/leave/users/{userId}/reject` | `Leave.CanApprove` | Reject every pending request of one employee |
| GET | `/leave?cursor=&limit=&page=&sort=&search=` | Super-Admin (`Leave.ViewAll`) | Org-wide list; filters such as `?status=Approved&type=Annual&startDate.gte=`; search on reason; employee and approver resolved to name, avatar and department |
| GET | `/leave/entitlements` | Super-Admin (`Leave.ViewAll`) | Every user's balances |
| GET | `/leave/annual-summary?year=&departmentId=` | Super-Admin (`Leave.ViewAll`) | Year matrix (JSON, unpaged) |
| GET | `/leave/annual-summary/export?year=&departmentId=&format=` | Super-Admin (`Leave.ViewAll`) | File download, `Pdf` or `Csv` |
| GET | `/leave/users/{userId}/entitlements` | Super-Admin (`Leave.ManageEntitlements`) | One user's balances |
| PUT | `/leave/users/{userId}/entitlements` | Super-Admin (`Leave.ManageEntitlements`) | `{ type, entitledDays }`, upsert |
| DELETE | `/leave/users/{userId}/entitlements/{type}` | Super-Admin (`Leave.ManageEntitlements`) | Remove one entitlement row |
| POST | `/leave/users/{userId}` | Super-Admin (`Leave.ManageAll`) | Multipart: `type`, `days` JSON, `reason`, `approve?` (default true), `files` |
| PUT | `/leave/{id}` | Super-Admin (`Leave.ManageAll`) | Edit type, days, reason, status, decision note |

Common errors: `400 Leave.DateInPast`, `Leave.PublicHoliday`, `Leave.NonWorkingDay`, `Leave.NoDays`, `Leave.DuplicateDate`; `403 Leave.NotOwner`; `404 Leave.NotFound`, `Leave.UserNotFound`; `409 Leave.IllegalTransition`, `Leave.DateOverlap`, `Leave.PastDate`, `Leave.ApprovedHalfDayExists`, `Leave.CannotCombine`.

## Data

Schema `leave`, `LeaveDbContext` (audit and domain-event interceptors attached):

- `leave_requests`: the aggregate. `EmployeeId`, `Type` and `Status` as strings, `Reason`, `ApproverId`, `DecisionNote`, `DecisionOn`, audit columns. Indexes on `(EmployeeId, CreatedOn)` and `(Status, CreatedOn)`.
- `leave_request_days`: one row per date. `Portion` as string, `IsCancelled`, `CancelledBy`. Unique on `(LeaveRequestId, Date)`.
- `leave_request_media`: links to Media ids.
- `leave_entitlements`: one row per `(UserId, Type)` (unique), `EntitledDays`, `UsedDays`.

No foreign keys to `identity.users`; employee names come from `IUserDirectory`.

## Mobile

Slice `lib/features/leave/`.

- **Screens**:
  - `LeaveScreen`: my requests, entry to Manage Leave.
  - `LeaveFormScreen`: submit; composes a **batch** of leaves in one submission, each with its own days and attachments.
  - `LeaveRequestsScreen`: the approver queue, with multi-select approve and reject.
  - `LeaveDetailScreen`: approval timeline ("Approved · by {name} · {date}").
  - `LeaveEditScreen`: Super-Admin edit of any request.
  - `UserEntitlementsScreen`: Super-Admin balance management.
  - `emergency_leave_sheet.dart`: its own bottom sheet. A hint under the date predicts auto-approval (`kEmergencyAutoApproveDays` = 3) and the snackbar follows the returned status.
  - `leave_export_sheet.dart`: annual summary export from the approver screen's app bar.
- **Role gates** from `features/auth`'s `Role`:
  - submit, view, cancel own and read own entitlements: any signed-in user;
  - approve or reject: `canApproveLeave` (Admin or Super-Admin);
  - org-wide list and export: `canViewAllLeave` (Super-Admin);
  - create for user, edit any, manage entitlements: `canManageAllLeave` (Super-Admin).
- Submission always uses `POST /leave/batch`; a single leave is a one-element list. Approvals use the batch endpoints.
- The annual summary is **export only**: the app fetches PDF or CSV bytes with `BaseApi.getBytes` and hands them to the OS share sheet. The JSON matrix is not modelled.
- `LeaveType` and `LeaveDayPortion` live in the shared kernel (`lib/shared/domain/`) because the dashboard team board and attendance also use them.
- Notification deep links: `leave/requests/{id}` lands on the employee's list, `admin/leave/{id}` on the approver queue. No per-request detail deep link yet.
- Attendance's clock-in flow handles the "you are on leave" confirmation and the `cancelLeave` retry without importing the leave slice.
- Gotchas: `isHalfDay` and `halfDayPortion` are derived from `days`, not API fields; admin-list-only fields are `null` on `GET /leave/mine`; `isCancellable` checks status only, the backend also rejects past leave.

## Status and gaps

- **Implemented.** The reference rich-domain module.
- Known gaps:
  - Entitlements have no year dimension, so past-year summaries show today's balance and there is no yearly reset.
  - A normal request relabelled `Emergency` (short notice) deducts the type the employee picked, but refunds now credit Annual. So refunding a short-notice Sick request credits Annual instead of Sick (documented 2026-11-06, unchanged).
  - No self-approval guard and no department scoping for Admin approvers.
  - Admins can approve but are not notified of new requests.
- Recent changes:
  - 2026-11-06: `GET /leave/mine` carries approver name, avatar and decision date.
  - 2026-11-06: emergency leave takes an optional date with the 3-day auto-approve rule; response gains `status`; emergency refunds restore Annual.
  - 2026-09-09: annual-leave year matrix and PDF/CSV export.
  - 2026-08-29: Super-Admin create-for-user and edit-any-request; self-service rejects past dates.
  - 2026-08-19: leave type masked for other users on calendar and availability views.
  - 2026-07-24: short-notice requests relabelled `Emergency`; same-day requests auto-approved.
  - 2026-07-23: approve-batch and reject-batch by id; attachments returned on read endpoints.
  - 2026-07: calendar shows leave per day with portion; submit notifications go to Super-Admins only.

## Open questions

- `05-api-reference.md` documents `POST /leave` with `startDate` and `endDate` fields. Source binds a `days` JSON array of `{ date, portion }`. The reference is stale; so is the Leave example in `gma_mobile/docs/04-networking-and-api.md`.
- `04-modules.md` says approve/reject is for "Head-Dept / Super-Admin" and `07-security-and-auth.md` says Admins approve "within their department". Source has only the three roles, `Leave.CanApprove` = Admin or Super-Admin, and no department filter. Is department scoping intended but missing?
- `04-modules.md` describes the persistence as table `leave_requests` with indexes on `EmployeeId` and `Status`. Source has composite indexes and three more tables.
- `05-api-reference.md` does not list `/leave/batch`, `/approve-batch`, `/reject-batch`, `/approve-all`, `/reject-all`, the by-user routes, `GET /leave/entitlements`, `POST /leave/users/{userId}` or `PUT /leave/{id}`. They exist in source and the changelog.
- `05-api-reference.md` says the emergency auto-approve notification goes "to the Super-Admins"; normal requests go to Super-Admins too. Should Admins, who hold `Leave.CanApprove`, also be notified? The 2026-07 changelog asks the same question.
- The 2026-08-19 changelog says managers read leave through endpoints "gated on `LeavePolicies.ManageEntitlements`"; the org-wide list is actually gated on `Leave.ViewAll`.
- Whether `Draft` is ever used: every creation path in source submits straight away.

## Source docs

- `gma-api/docs/04-modules.md` — Leave section (domain model, state machine, entitlements)
- `gma-api/docs/05-api-reference.md` — "Leave" section, annual summary and export
- `gma-api/docs/07-security-and-auth.md` — `Leave.CanApprove` policy
- `gma-api/docs/CHANGELOG.md` — entries dated 2026-11-06 (two), 2026-09-09, 2026-08-29, 2026-08-19, 2026-07-24, 2026-07-23, 2026-07
- `gma-api/src/Modules/GMA.Modules.Leave/` — `Domain/` (`LeaveRequest`, `LeaveRequestState`, `LeaveDay`, `LeaveEntitlement`, `Enums`), `Features/`, `LeavePolicies.cs`, `LeaveDateRules.cs`, `LeaveEntitlementRules.cs`, `LeaveCalendarSource.cs`, `Persistence/`
- `gma_mobile/docs/features/leave.md` — mobile leave slice
- `gma_mobile/docs/06-security-and-auth.md` — `canApproveLeave` vs `canViewAllLeave`

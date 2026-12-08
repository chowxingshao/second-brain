---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Leave

The `gma-mobile` side of the Leave module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Leave]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Leave]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Leave]]

Last checked against source: 2026-11-12

## Implementation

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

## Open questions

- `05-api-reference.md` documents `POST /leave` with `startDate` and `endDate` fields. Source binds a `days` JSON array of `{ date, portion }`. The reference is stale; so is the Leave example in [docs/04-networking-and-api.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/04-networking-and-api.md).

## Source docs

- [docs/features/leave.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/leave.md) — mobile leave slice
- [docs/06-security-and-auth.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/06-security-and-auth.md) — `canApproveLeave` vs `canViewAllLeave`

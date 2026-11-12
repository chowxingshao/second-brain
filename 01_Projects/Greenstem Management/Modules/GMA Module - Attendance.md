---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Attendance

Attendance records when employees clock in and out. Any signed-in employee clocks in and out from the mobile app (or web) and sees their own history; Super-Admins see the whole company's log, correct sessions and run period summaries. It is the ledger that Payroll prices from.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Work Schedule]] · [[GMA Module - Office Location]] · [[GMA Module - Public Holidays]] · [[GMA Module - Payroll]] · [[GMA Module - Leave]] · [[GMA Module - Dashboard]] · [[GMA Module - Notifications]] · [[GMA Module - Media]]

Last checked against source: 2026-11-12

## What it does

Attendance used to be one big backend module. It is now five modules that talk only through shared-kernel ports: Attendance (this note), [[GMA Module - Work Schedule]], [[GMA Module - Office Location]], [[GMA Module - Public Holidays]] and [[GMA Module - Payroll]]. Attendance itself owns only the clock records, the auto clock-out job and the ledger Payroll reads.

| Use case | Slice (`Features/`) | Who |
| --- | --- | --- |
| Clock in (opens the day, or adds a session) | `ClockIn` | Any signed-in user |
| Clock out (closes the open session) | `ClockOut` | Any signed-in user |
| Get the day with my open session | `GetMyOpenEntry` | Any signed-in user |
| List my own days, with sessions | `ListMyAttendance` | Any signed-in user |
| List the whole company's attendance log | `ListAllAttendance` | Super-Admin (`Attendance.Manage`) |
| Correct one session's times, type or on-call flag | `AdjustAttendance` | Super-Admin |
| Period summary per employee (worked vs required hours) | `GetAttendanceSummary` | Super-Admin |
| Export that summary as PDF or CSV | `ExportAttendanceSummary` | Super-Admin |
| Close forgotten sessions automatically | `Reminders/AutoClockOutService` (background) | System |

Other pieces in the module:

- `AttendanceLedger` implements the `IAttendanceLedger` port. Payroll reads closed days through it and never touches Attendance tables.
- `AttendanceTodayWidgetSource` feeds the `attendance.today` tile on the Home dashboard.
- `AttendancePresenceQuery` and `AttendanceReminderQuery` answer presence and reminder questions for other modules (the team board, and the clock-in/out reminder service that lives in the Notification module).

## Domain rules

### Days and sessions

- An `AttendanceDay` is one row per user per date. It holds one or more `AttendanceSession` rows, one per clock-in to clock-out pair.
- A user may clock in and out many times a day (site visit, meeting, evening call-back). The first clock-in of a date creates the day; later ones add sessions.
- Only one session may be open at a time, across all days. A second clock-in while one is open fails with `409 Attendance.AlreadyClockedIn`, even if the open session is from yesterday.
- The day stores no type and no status of its own. `AttendanceDayDto.type` is the type of the day's last session (null if none). `status` is derived: `Open` while a session is open, `Adjusted` once a Super-Admin has corrected it, otherwise `Closed`.
- Times are server-authoritative (server local time). The client never supplies a clock-in time.

### Session type (classification)

Each session gets one `AttendanceType` at clock-in, and it never changes at clock-out. The values are `Normal`, `Overtime`, `RestDay`, `Holiday`. The rules live in `Domain/SessionTypeRules.cs`:

1. No schedule configured at all: `Normal`.
2. Public holiday: `Holiday`, until the schedule's `holidayRequiredHours` are already worked that day; after that, `Overtime`.
3. Weekday missing from the schedule: `Overtime` (out-of-schedule work). A non-working weekday needs an explicit `RestDay` or `OffDay` row to avoid this.
4. Otherwise the base type comes from the schedule row: `Normal` day gives `Normal`, rest or off day gives `RestDay`.
5. The base type becomes `Overtime` when:
   - on a fixed-window day, the clock-in is after the shift end plus `clockOutGraceMinutes` (PM half-day leave moves the end to the break start), or
   - on a required-hours (flexi) day, the hours already worked that day have met `requiredHours`.

Consequences worth remembering:

- A session that starts inside the shift stays `Normal` however long it runs. To record overtime, the employee must clock out at the scheduled end and clock back in. The clock-out reminder exists to make that happen.
- Arriving early is never overtime. The grace band only matters on the end side for classification.
- On-call is a separate `isOnCall` flag on the session. It needs a `reason` (`Attendance.OnCallNeedsReason`) and has no effect on type or pay. The legacy `type=OnCall` form value is still mapped to `onCall=true` as a one-release compatibility shim.

### Punctuality grading

Graded once per day in `Domain/AttendanceStatusRules.cs`:

- `ClockInStatus` (`OnTime`, `Late`, `NotApplicable`) is set at the day's first clock-in and never re-graded by later sessions.
- `ClockOutStatus` (`OnTime`, `LeftEarly`, `NotApplicable`) reflects the day's last clock-out.
- Grading is strict. A clock-in at or after the expected start is `Late`. A clock-out exactly at the expected end is `OnTime`; before it is `LeftEarly`.
- Grace is never a lateness tolerance. It only affects overtime classification.
- Only `Normal`, fixed-window days are graded. Rest days, off days, flexi days and full-day leave are `NotApplicable`.
- Half-day leave moves the boundary: AM leave means the expected start is `breakEnd`; PM leave means the expected end is `breakStart`. If the break is a duration only (no window), there is no boundary and the grade is `NotApplicable`.

### On-site, off-site and location

- At clock-in the server asks the OfficeLocation module (via `IOfficeNetworkResolver`) two things: is the client IP inside any active office's network list, and is the GPS fix inside any active office's geofence.
- The clock-in counts as on-site when the GPS is inside a geofence **or** the caller is on an office network. The result is stored on the session as `onOfficeNetwork` (despite the name, it now means "verified on-site"). `withinGeofence` is stored separately and is null when there was no GPS or no office has a geofence.
- An off-site clock-in is allowed but needs a `reason`. Without one the API returns `400 Attendance.OffsiteReasonRequired`, with `distanceMeters` and `radiusMeters` extension fields when a distance could be computed, so the app can show "you are about N m away".
- Bootstrap exception: while no active office location exists, no reason is required.
- The client IP is the socket address unless `Attendance:TrustForwardedFor` is enabled (only behind a trusted reverse proxy).
- GPS sanity (`Domain/GpsFix.cs`, added 2026-11-11): a fix of exactly `0, 0`, out of range, or not finite is treated as no location. It is not stored and does not count toward the geofence. A negative or non-finite accuracy is dropped on its own.
- Clock-out records no GPS. Older clients that send `lat`/`lng` at clock-out are ignored.
- A selfie is optional unless `Attendance:RequireSelfie` is on (`400 Attendance.SelfieRequired`). Selfies go through the shared media service, category `AttendanceSelfie`, one folder per user.

### Leave interplay

- Approved full-day leave on the date blocks clock-in with `409 Attendance.OnLeave`.
- Retrying with `cancelLeave=true` cancels that day's leave through the `ILeaveDayCanceller` port, restores the quota, and tells the Super-Admins with a `leave.cancelled-to-clock-in` notification. The cancel runs after all other validation, so a failed clock-in never leaves the leave cancelled.
- Half-day leave does not block. It shifts the graded boundary and the overtime window as described above.

### Auto clock-out

- `AutoClockOutService` runs every minute. For each open session it computes a cutoff from the user's schedule:
  - fixed-window day: schedule end + clock-out grace,
  - required-hours day: clock-in + required hours (grace is 0 on these days).
- Once the cutoff passes, the session is closed at the cutoff time (not the current time), with `clockOutSource = System`. It does not mark the day `Adjusted`.
- Sessions with no schedule row, no end time and no required hours are left open for manual correction.
- Since 2026-09-09 the employee gets an `attendance.auto-clocked-out` notification (feed and push) naming the date and the time the session was closed.

### Admin adjustment

- A Super-Admin can change a session's clock-in, clock-out, `type` and `isOnCall`, with an optional note. The supplied `type` is trusted, not re-derived.
- Only the time of day can change, not the date (`Attendance.ClockInDateLocked`, `Attendance.ClockOutDateLocked`).
- The corrected window must not overlap another session of the same day (`409 Attendance.SessionOverlap`). Clock-out before clock-in is `Attendance.ClockOutBeforeIn`.
- Turning on on-call for a session that has no reason fails with `Attendance.OnCallNeedsReason`.
- After an adjustment the day's first-in and last-out grades are re-derived where the edit moved them, and the day reads `Adjusted` with `adjustedBy` and `adjustmentNote`.

### Hour breakdown

Own-day responses carry a `schedule` breakdown. The four buckets `normalHours`, `overtimeHours`, `restDayHours`, `holidayHours` follow each session's own type and always add up exactly to `workedHours`. `onCallHours` is an informational subset of those, not a fifth bucket. `scheduledStart`/`scheduledEnd` are null on a flexi day.

### Reminders

The clock-in and clock-out nudges are sent by `AttendanceReminderService` in the Notification module, not here:

- Clock-in reminder 5 minutes before the user's own scheduled start; clock-out reminder at the scheduled end. Both follow each user's effective schedule, not a fixed company time.
- Skipped on rest/off days, for users already clocked in, on full-day leave, and (clock-in only) on public holidays. Half-day leave moves the nudge to the break boundary. Flexi days get no nudges.
- Push only; they do not create in-app feed rows (since 2026-07-29).
- A 2026-10-29 fix stops the same minute's reminder firing twice. Two API instances on one database would still each send.

## API

Base route: `/api/v1/attendance`. Schedules, locations, holidays and pay endpoints belong to the satellite modules and sit under their own `/api/v1` paths.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/clock-in` | Any user | Clock in. Multipart form. |
| POST | `/clock-out` | Any user | Close the open session. Body `{ platform? }`. |
| GET | `/me/open` | Any user | The day holding my open session, or null |
| GET | `/me` | Any user | My days, cursor-paged, each with sessions |
| GET | `/` | Super-Admin | Company-wide log; filter by `userId`, `type`, `status` and date |
| PUT | `/{dayId}/sessions/{sessionId}/adjust` | Super-Admin | Correct a session |
| GET | `/summary` | Super-Admin | Per-employee period summary (`from`, `to`, `userId?`) |
| GET | `/summary/export` | Super-Admin | Same summary as PDF or CSV (`format=Pdf|Csv`) |

Request and response notes:

- **Clock-in form fields**: `onCall?`, `reason?` (required off-site and for on-call), `cancelLeave?`, `lat?`, `lng?`, `accuracy?`, `platform?` (`Web`, `Android`, `Ios`; anything else is recorded as `Web`), optional `selfie` file.
- **Clock-in response**: `{ dayId, sessionId, sessionType, isOnCall, clockInAt, onOfficeNetwork, withinGeofence, status }`. `status` is always `Open` here and is deprecated.
- **Clock-out response**: the full `AttendanceDayDto` with the closed session appended. `409 Attendance.NoOpenEntry` when nothing is open.
- **`AttendanceDayDto`**: `clockInStatus`, `clockOutStatus`, first-in `clockInAt`, last-out `clockOutAt`, `workedMinutes`, `adjustedBy`, `adjustmentNote`, derived `type` and `status`, and `sessions[]`. Each session has `id`, `type`, `isOnCall`, `clockInAt`, `clockOutAt`, `workedMinutes`, `status`, `onOfficeNetwork`, `withinGeofence`, `reason`, and since 2026-11-11 `clockInLat`, `clockInLng`, `clockInAccuracyM`.
- **Date filtering on the lists** uses the generic filter syntax on `workDate` (`?workDate.gte=...&workDate.lte=...`). See Open questions: the API reference still documents `from`/`to`.
- **Log filters**: `type=` matches days holding at least one session of that type; `status=` matches the derived day status.
- **Summary**: per employee, days worked, worked hours split Normal / Overtime / Rest Day / Holiday, and the scheduled required hours for the period (working weekdays only, public holidays excluded). Only employees with at least one closed day in the range appear. It reads the same ledger as Payroll, so the two reconcile.

## Data

Schema `attendance` (`AttendanceDbContext`).

- `attendance_days`: `UserId`, `WorkDate` (unique per user and date), `ClockInStatus`, `ClockOutStatus`, `AdjustedBy`, `AdjustmentNote`, audit columns. No type or status columns since 2026-08-06. No user name column since 2026-08-05; names are resolved live through `IUserDirectory`.
- `attendance_sessions`: `AttendanceDayId`, `Ordinal`, `Type` (stored as text), `IsOnCall`, `ClockInAt`, `ClockOutAt`, `ClockInSource`, `ClockOutSource` (`Web`, `Android`, `Ios`, `System`), `LocationId` (matched office network), client IPs in and out, `OnOfficeNetwork`, `ClockInLat`, `ClockInLng`, `ClockInAccuracyM`, `WithinGeofence`, `ClockInSelfieMediaId`, `Reason`, `Status`, audit columns.
- A filtered index on sessions covers the "does this user have an open session?" lookup that every clock event and reminder tick performs.

## Mobile

Feature slice `lib/features/attendance`.

- **Clock in/out is not a screen.** It is the raised centre button of the bottom nav (`app/shell/main_shell.dart`), driven by `performClockAction` in `clock_action.dart` and `MyOpenEntryController`.
- **Off-site flow**: when the API rejects a clock-in with `Attendance.OffsiteReasonRequired`, the app opens `OffsiteClockInSheet` to collect a reason and resubmits.
- **On-leave flow**: on `Attendance.OnLeave` the app asks the user to confirm, then resubmits with `cancelLeave: true`.
- **Screens**: `AttendanceScreen` (own history; Super-Admins switch to the company log from an app-bar menu), `AttendanceAdjustScreen` (Super-Admin correction), `AttendanceUserPickerScreen` (also used by Payroll to pick an employee), `AttendanceSummaryScreen` (Super-Admin period summary, calls `/attendance/summary` and its export).
- **Session row details**: an auto-closed session shows an "auto clocked out" chip when `clockOutSource` is `System`. A green location pin (`ClockInMapButton`) opens the clock-in GPS fix in the device's maps app through a keyless Google Maps search URL, with "Open in Maps" and the accuracy in its tooltip. There is no in-app map. Owners and Super-Admins both see it because one `AttendanceCard` widget backs both lists.
- **Team board** is no longer here. It lives on Home ([[GMA Module - Dashboard]]). A clock in/out invalidates `dashboardTeamBoardProvider` so the Home card updates.
- **Shared kernel types**: `AttendanceType` and `DayType` live in `lib/shared/domain/`, because Payroll and Work Schedule also use them.
- **Role gating**: self-service for everyone; company log and adjustment need `Role.canManageAttendance`, which is true only for Super-Admin.
- **Deep link**: notification type `attendance` opens the Attendance screen. There is no per-day deep link.
- **Offline/caching**: none. Data comes straight from the API through Riverpod providers.

## Status and gaps

Implemented. Recent changes:

- **2026-11-11**: sessions return the clock-in GPS fix; impossible fixes are discarded; clock-out no longer touches GPS. Mobile shows the map pin.
- **2026-10-29**: duplicate clock-in reminder fix.
- **2026-10-22**: attendance period summary and its PDF/CSV export.
- **2026-09-09**: auto clock-out notifies the employee.
- **2026-08-08**: `Holiday` session type added (ordinal 4; 3 was the retired `OnCall`). Sessions worked on holidays before this deploy keep `RestDay` so old payroll runs reproduce.
- **2026-08-06**: classification moved from the day to the session; flexi schedules; on-call became a flag. Overtime recorded before this change was not carried forward, so re-running payroll for older periods shows zero overtime.
- **2026-08-05**: adjustment can no longer change the date; list date filters moved to `workDate.gte/lte`; stored user name removed.
- **2026-07-29**: geofence-or-network on-site rule; off-site message names the distance; reminders became push-only.

Known limitations:

- Overtime is only recorded if the employee clocks out and back in at the shift end.
- An employee must be on the clock before the start time to be on time; this surprises people and feeds payroll's on-time counts.
- Reminders and auto clock-out are per process; running two API hosts on one database would duplicate reminders.

## Open questions

- **Geofence: advisory or a gate?** `04-modules.md`, `05-api-reference.md` and the `OfficeLocation` entity's own doc comment say the geofence is advisory and never blocks, and that the network list is the gate. The code (`ClockIn.cs`, `OfficeNetworkResolver.cs`) and the 2026-07-29 changelog say on-site means inside a geofence **or** on an office network, so being outside the geofence and off-network forces the reason prompt. The code is what runs; the docs look stale.
- **Assigned office vs any office.** The mobile `office_location.md` says the backend checks the caller's assigned office. The resolver checks all active offices and does not look at the user's assignment. Is per-user office assignment meant to matter at clock-in?
- **Stale route in the API reference.** `05-api-reference.md` still lists `GET /attendance/board/today`. No such endpoint exists in the module; the Availability module was removed on 2026-11-06 and the team board is now `GET /dashboard/team-board`.
- **Stale filter params.** `05-api-reference.md` documents `GET /me?from=&to=` and `GET /?from=&to=`. Since 2026-08-05 the code uses `workDate.gte` / `workDate.lte`.
- **Undocumented endpoints.** `/summary` and `/summary/export` appear in the changelog but not in `05-api-reference.md` or the mobile `attendance.md`.
- **Auto clock-out timing.** The 2026-09-08 changelog says auto clock-out runs once at 23:59, closes at 23:59 and marks the day `Adjusted` with note `AUTO_CLOCKED_OUT`. The code runs every minute, closes at the schedule cutoff and records `clockOutSource = System` without marking the day `Adjusted`. The code and the mobile doc agree; the old changelog entry is superseded.
- **Auto clock-out and overtime sessions.** The cutoff is computed from the schedule end, so for an `Overtime` session that started after the cutoff, the computed close time is earlier than its clock-in. Reading `AttendanceDay.CloseOpenSession`, that close would fail with `Attendance.ClockOutBeforeIn` and be logged, leaving the session open. Not confirmed by running it. If true, a forgotten overtime session is never auto-closed and blocks the next clock-in until an admin fixes it.
- **Off-site error status.** The 2026-07-29 changelog says `409 Attendance.OffsiteReasonRequired`; the code raises a validation error (400), matching the API reference.
- **WorkSchedule doc comment.** `WorkSchedule.HolidayRequiredHours` still says a worked holiday "classifies as RestDay". Since 2026-08-08 it classifies as `Holiday`.

## Source docs

- `gma-api/docs/04-modules.md` — Attendance and satellites section: day/session model, classification, grace, leave interplay, payroll link
- `gma-api/docs/05-api-reference.md` — Attendance section: every route, `AttendanceDayDto` fields, breakdown identity
- `gma-api/docs/01-overview.md` — module table and route prefixes
- `gma-api/docs/CHANGELOG.md` — entries dated 2026-07-28 to 2026-11-11 on attendance (classification, holiday type, GPS, reminders, auto clock-out, summary)
- `gma-api/src/Modules/GMA.Modules.Attendance/` — `Features/ClockIn.cs`, `Domain/SessionTypeRules.cs`, `Domain/AttendanceStatusRules.cs`, `Domain/GpsFix.cs`, `Domain/AttendanceDay.cs`, `Reminders/AutoClockOutService.cs`, `AttendancePolicies.cs`
- `gma_mobile/docs/features/attendance.md` — mobile slice, clock action, map pin, auto-clock-out chip
- `gma_mobile/lib/core/network/api_endpoints.dart` — the routes the app calls

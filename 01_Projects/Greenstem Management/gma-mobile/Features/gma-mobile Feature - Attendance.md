---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Attendance

The `gma-mobile` side of the Attendance module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Attendance]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Attendance]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Attendance]]

Last checked against source: 2026-11-12

## Implementation

Feature slice `lib/features/attendance`.

- **Clock in/out is not a screen.** It is the raised centre button of the bottom nav (`app/shell/main_shell.dart`), driven by `performClockAction` in `clock_action.dart` and `MyOpenEntryController`.
- **Off-site flow**: when the API rejects a clock-in with `Attendance.OffsiteReasonRequired`, the app opens `OffsiteClockInSheet` to collect a reason and resubmits.
- **On-leave flow**: on `Attendance.OnLeave` the app asks the user to confirm, then resubmits with `cancelLeave: true`.
- **Screens**: `AttendanceScreen` (own history; Super-Admins switch to the company log from an app-bar menu), `AttendanceAdjustScreen` (Super-Admin correction), `AttendanceUserPickerScreen` (also used by Payroll to pick an employee), `AttendanceSummaryScreen` (Super-Admin period summary, calls `/attendance/summary` and its export).
- **Session row details**: an auto-closed session shows an "auto clocked out" chip when `clockOutSource` is `System`. A green location pin (`ClockInMapButton`) opens the clock-in GPS fix in the device's maps app through a keyless Google Maps search URL, with "Open in Maps" and the accuracy in its tooltip. There is no in-app map. Owners and Super-Admins both see it because one `AttendanceCard` widget backs both lists.
- **Team board** is no longer here. It lives on Home ([[gma-mobile Feature - Dashboard]]). A clock in/out invalidates `dashboardTeamBoardProvider` so the Home card updates.
- **Shared kernel types**: `AttendanceType` and `DayType` live in `lib/shared/domain/`, because Payroll and Work Schedule also use them.
- **Role gating**: self-service for everyone; company log and adjustment need `Role.canManageAttendance`, which is true only for Super-Admin.
- **Deep link**: notification type `attendance` opens the Attendance screen. There is no per-day deep link.
- **Offline/caching**: none. Data comes straight from the API through Riverpod providers.

## Status and gaps

- **2026-11-11**: sessions return the clock-in GPS fix; impossible fixes are discarded; clock-out no longer touches GPS. Mobile shows the map pin.

## Open questions

- **Assigned office vs any office.** The mobile `office_location.md` says the backend checks the caller's assigned office. The resolver checks all active offices and does not look at the user's assignment. Is per-user office assignment meant to matter at clock-in?
- **Undocumented endpoints.** `/summary` and `/summary/export` appear in the changelog but not in `05-api-reference.md` or the mobile `attendance.md`.
- **Auto clock-out timing.** The 2026-09-08 changelog says auto clock-out runs once at 23:59, closes at 23:59 and marks the day `Adjusted` with note `AUTO_CLOCKED_OUT`. The code runs every minute, closes at the schedule cutoff and records `clockOutSource = System` without marking the day `Adjusted`. The code and the mobile doc agree; the old changelog entry is superseded.

## Source docs

- [docs/features/attendance.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/attendance.md) — mobile slice, clock action, map pin, auto-clock-out chip
- [lib/core/network/api_endpoints.dart](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/lib/core/network/api_endpoints.dart) — the routes the app calls

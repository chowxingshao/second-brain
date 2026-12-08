---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Work Schedule

The `gma-mobile` side of the Work Schedule module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Work Schedule]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Work Schedule]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Work Schedule]]

Last checked against source: 2026-11-12

## Implementation

Feature slice `lib/features/work_schedule`.

- **Screens**: `MyScheduleScreen` (any user, read-only), `WorkSchedulesScreen` (Super-Admin list), `schedule_form_screen.dart` (create/edit weekday rows), `ScheduleAssignScreen` (pick a user and assign).
- **Entry points**: drawer item "My Schedule" for everyone; management items only when `Role.canManageAttendance` (Super-Admin).
- **Shared kernel types**: `DayType` and `WorkTimeMode` live in `lib/shared/domain/` because Attendance also uses them. `BreakMode` stays in this feature because nothing else needs it.
- **Request building**: the data source always sends both mode fields but only the time fields that match the mode, and always sends `holidayRequiredHours` on update so it is not reset to 0.
- **Display rules**: a flexi day shows a "flexible" label; only `OffDay` shows "day off" (a `RestDay` still shows its window or flexi label). `holidayRequiredHours` is shown only when above 0.
- **Assign screen** pages through users using `features/identity`'s `usersControllerProvider`. Returning from it does not refresh the schedule list, since assigning changes the user, not the schedule.
- **Offline/caching**: none.

## Open questions

- **Policy name drift.** `04-modules.md`, `05-api-reference.md` and the mobile docs say schedule management is gated by `Attendance.Manage`. The module actually uses its own `WorkSchedule.Manage` policy. Both are Super-Admin only, so behaviour is the same.

## Source docs

- [docs/features/work_schedule.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/work_schedule.md) — mobile slice, screens, request-building gotchas

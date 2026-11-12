---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Work Schedule

Work Schedule defines when each employee is expected to work: a named schedule holds one row per weekday with either a fixed start/end window or a number of required hours, plus break rules and an overtime grace band. Super-Admins create schedules and assign them to people; every employee can view their own effective schedule. Attendance grades and classifies clock-ins against it, and Payroll uses it to cap pay for worked rest days and holidays.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Attendance]] · [[GMA Module - Payroll]] · [[GMA Module - Public Holidays]] · [[GMA Module - Leave]] · [[GMA Module - Identity]]

Last checked against source: 2026-11-12

## What it does

| Use case | Slice (`Features/`) | Who |
| --- | --- | --- |
| View my effective schedule (my assignment, else the company default) | `GetMySchedule` | Any signed-in user |
| List all schedules with their weekday rows | `ListWorkSchedules` | Super-Admin |
| Create a schedule | `CreateWorkSchedule` | Super-Admin |
| Update a schedule (replaces all weekday rows at once) | `UpdateWorkSchedule` | Super-Admin |
| Delete a schedule (also removes its rows and assignments) | `DeleteWorkSchedule` | Super-Admin |
| Assign a schedule to a user, overriding the default | `AssignSchedule` | Super-Admin |

`WorkScheduleResolver` implements the shared `IWorkScheduleResolver` port. Attendance, Payroll, PublicHolidays and the reminder service read schedules only through it. It resolves a user's effective schedule and hands out per-weekday `ScheduleDay` values with the grace already applied or zeroed.

The management policy is `WorkSchedule.Manage`, held by Super-Admin only.

## Domain rules

### Schedule level

- `Name` (required, up to 128 characters) and `IsDefault`. Only one schedule is the company default. Saving one as default demotes the others (`ClearOtherDefaults`).
- A user's effective schedule is their assignment if they have one, else the default. A user with neither has no schedule; Attendance then classifies every session as `Normal`.
- `clockInGraceMinutes` and `clockOutGraceMinutes`: 0 to 240, default 0.
- `graceAppliesTo`: list of `DayType` values the grace covers. An omitted or empty list means all three types, never "no grace anywhere".
- `holidayRequiredHours`: 0 to 24, default 0. How many hours a public holiday is worth under this schedule. It does two jobs: it caps what one worked holiday pays, and once that many hours are worked on a holiday, further sessions that day are `Overtime`. `0` means unbounded, not "worth nothing". It lives on the schedule because a holiday is not a weekday; otherwise a worked holiday would borrow the hours of whatever weekday it landed on.

### Grace is about overtime only

- Grace widens the working window outward. Arriving up to `clockInGraceMinutes` early, or staying up to `clockOutGraceMinutes` late, is ordinary time rather than overtime.
- Grace never forgives lateness or leaving early. Punctuality is graded strictly against the scheduled start and end (see [[GMA Module - Attendance]]).
- The resolver returns grace 0 for day types outside `graceAppliesTo` and for any required-hours day, because a flexi day has no boundary to widen.

### Weekday rows

Each row has `dayOfWeek` (each weekday at most once), `dayType`, `workTimeMode`, `breakMode` and the fields those modes need.

- `dayType`: `Normal`, `RestDay`, `OffDay`.
  - `RestDay` vs `OffDay` matters to PublicHolidays: a holiday that lands on an `OffDay` of the default schedule earns a replacement holiday; a `RestDay` does not. For attendance classification both count as rest days.
- `workTimeMode`:
  - `FixedWindow`: `startTime` and `endTime` both required, start before end.
  - `RequiredHours` (flexi): both times must be omitted, and `requiredHours` must be above 0 unless the row is a rest or off day.
- `requiredHours`: 0 to 24. On a flexi day it defines the day and is the point past which work is overtime. On a rest day it caps pay for that worked day (0 means uncapped).
- `breakMode`:
  - `FixedWindow`: `breakStart` and `breakEnd` both required, ordered, and inside the day's window when the day has one. A fixed break is what half-day leave shifts against (AM leave starts at `breakEnd`, PM leave ends at `breakStart`).
  - `Duration`: no break times, only `breakMinutes` counts. A half-day on such a day has no boundary, so its punctuality is `NotApplicable`.
- `breakMinutes` must be 0 or more.
- The modes are stored, not inferred from nulls, so a half-filled day is a 400 instead of silently changing how attendance is classified and paid.

### Missing weekdays

A weekday with no row in the schedule is treated by Attendance as out-of-schedule work and classified `Overtime`. A weekday meant to be non-working must have an explicit `RestDay` or `OffDay` row. This changed on 2026-08-06 (before that, a missing day was `RestDay`).

### Update semantics

- `PUT` replaces the whole weekday set in one transaction, so a failed save cannot leave a schedule with no days.
- The update's optional parameters reset to defaults when omitted. In particular, omitting `holidayRequiredHours` resets it to 0. Clients must always send the full schedule.

## API

Base route: `/api/v1`. The routes sit at the top level, not under `/attendance`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/schedules/mine` | Any user | My effective schedule, including grace and `holidayRequiredHours` |
| GET | `/schedules` | Super-Admin | All schedules with days, grace, `graceAppliesTo`, `holidayRequiredHours` |
| POST | `/schedules` | Super-Admin | Create; returns `201 { id }` |
| PUT | `/schedules/{id}` | Super-Admin | Replace a schedule and its days |
| DELETE | `/schedules/{id}` | Super-Admin | Delete a schedule, its days and its assignments |
| PUT | `/schedules/assign` | Super-Admin | `{ userId, workScheduleId }`; override the default for one user |

Create/update body: `{ name, isDefault, clockInGraceMinutes?, clockOutGraceMinutes?, graceAppliesTo?, holidayRequiredHours?, days: [{ dayOfWeek, dayType, workTimeMode, startTime?, endTime?, requiredHours, breakMode, breakMinutes, breakStart?, breakEnd? }] }`. `dayOfWeek` is the .NET weekday name (`"Monday"`), times are `HH:mm:ss`.

Unknown schedule ids return `404 Attendance.ScheduleNotFound` (the error code keeps the old `Attendance.` prefix from before the split).

## Data

Schema `workschedule` (`WorkScheduleDbContext`).

- `work_schedules`: `Name`, `IsDefault`, `ClockInGraceMinutes`, `ClockOutGraceMinutes`, `GraceAppliesTo`, `HolidayRequiredHours`, audit columns.
- `work_schedule_days`: `WorkScheduleId`, `DayOfWeek`, `DayType`, `WorkTimeMode`, `StartTime`, `EndTime`, `RequiredHours`, `BreakMode`, `BreakMinutes`, `BreakStart`, `BreakEnd`.
- `work_schedule_assignments`: `UserId`, `WorkScheduleId`. One assignment overrides the default for that user.

## Mobile

Feature slice `lib/features/work_schedule`.

- **Screens**: `MyScheduleScreen` (any user, read-only), `WorkSchedulesScreen` (Super-Admin list), `schedule_form_screen.dart` (create/edit weekday rows), `ScheduleAssignScreen` (pick a user and assign).
- **Entry points**: drawer item "My Schedule" for everyone; management items only when `Role.canManageAttendance` (Super-Admin).
- **Shared kernel types**: `DayType` and `WorkTimeMode` live in `lib/shared/domain/` because Attendance also uses them. `BreakMode` stays in this feature because nothing else needs it.
- **Request building**: the data source always sends both mode fields but only the time fields that match the mode, and always sends `holidayRequiredHours` on update so it is not reset to 0.
- **Display rules**: a flexi day shows a "flexible" label; only `OffDay` shows "day off" (a `RestDay` still shows its window or flexi label). `holidayRequiredHours` is shown only when above 0.
- **Assign screen** pages through users using `features/identity`'s `usersControllerProvider`. Returning from it does not refresh the schedule list, since assigning changes the user, not the schedule.
- **Offline/caching**: none.

## Status and gaps

Implemented. Key dated changes:

- **2026-11-11**: new port method `GetDefaultScheduleDaysAsync`, used by PublicHolidays to plan replacement holidays.
- **2026-08-08**: `holidayRequiredHours` added; it also became the holiday overtime boundary.
- **2026-08-06**: `workTimeMode`, `breakMode` and `graceAppliesTo` added; flexi days; missing weekday now means `Overtime`; transactional update.
- **2026-07-28**: clock-in/out reminders follow each user's own schedule.
- **2026-07-23**: grace stopped tolerating lateness.

Known limitations:

- Schedule, assignment and roster changes reach the reminder service only the next day, because it caches each day's reminder buckets.
- There is one grace pair per schedule, not per weekday.

## Open questions

- **Policy name drift.** `04-modules.md`, `05-api-reference.md` and the mobile docs say schedule management is gated by `Attendance.Manage`. The module actually uses its own `WorkSchedule.Manage` policy. Both are Super-Admin only, so behaviour is the same.
- **Who may list all schedules.** `05-api-reference.md` lists `GET /schedules` beside `GET /schedules/mine` without saying it is admin-only. The code requires `WorkSchedule.Manage` for the list.
- **Stale doc comment.** `WorkSchedule.HolidayRequiredHours` in source says a worked holiday classifies as `RestDay`. Since 2026-08-08 it is `Holiday`.
- **Delete behaviour.** Deleting the default schedule leaves the company with no default, and users without an assignment then have no schedule (every session `Normal`, no reminders, no replacement holidays). No doc describes a guard against this; I found none in `DeleteWorkSchedule`.

## Source docs

- `gma-api/docs/04-modules.md` — Attendance section, grace and flexi rules as they apply to schedules
- `gma-api/docs/05-api-reference.md` — `/schedules` routes and body rules, grace and `holidayRequiredHours`
- `gma-api/docs/CHANGELOG.md` — 2026-07-28, 2026-08-06, 2026-08-08, 2026-11-11 entries
- `gma-api/src/Modules/GMA.Modules.WorkSchedule/` — `Domain/WorkSchedule.cs`, `Features/*`, `Features/WorkScheduleDtos.cs` (day validation), `WorkScheduleResolver.cs`, `WorkSchedulePolicies.cs`
- `gma_mobile/docs/features/work_schedule.md` — mobile slice, screens, request-building gotchas

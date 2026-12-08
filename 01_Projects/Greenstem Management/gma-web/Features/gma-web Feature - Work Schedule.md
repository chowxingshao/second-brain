---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Work Schedule

The `gma-web` side of the Work Schedule module: an admin builds weekly work patterns (fixed shifts or flexi hours, breaks, overtime grace, public-holiday hours), marks one as the default and assigns schedules to people. There is no staff page; employees do not see their schedule on the web. What the module does, its business rules, endpoints and data are in [[gma-api Module - Work Schedule]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Work Schedule]] · [[gma-mobile Feature - Work Schedule]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Attendance]] · [[gma-web Feature - Payroll]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/work-schedules/api.ts` and `src/app/admin/work-schedules/page.tsx`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/admin/work-schedules` | Admin and Super-Admin | `AdminGate` → `canAccessAdminRoute`; the nav item has `minRole: 'Admin'` |

This is looser than the API. See Open questions.

### Page

- **List** (`GET /schedules`): name, working days (the days whose type is Normal), grace in and out in minutes, "Holiday worth" (hours, or "Uncapped" for 0), a Default badge, and edit and delete buttons.
- **ScheduleDialog** (create and edit): name, default flag, clock-in and clock-out grace (0 to 240), "Grace applies to" (Normal, RestDay, OffDay), "A public holiday is worth (hours)" (0 to 24, with a link to [[gma-web Feature - Payroll]] for the Holiday pay rule), then a card for each weekday.
  - Per day: day type (Working day, Rest day, Off day). For a working day: Fixed shift (start and end) or Flexi hours (required hours); and a break as a window (from and to) or minutes.
  - Help text on the dialog repeats the rules: grace is not a lateness tolerance, a break window is what lets a half-day boundary be worked out, and a missing weekday counts as overtime. The rules themselves are in [[gma-api Module - Work Schedule]].
- **AssignDialog**: pick an employee (`UserPicker`) and a schedule, then `PUT /schedules/assign`. The page shows no list of who has which schedule, so an assignment cannot be reviewed here.
- **Delete** calls `DELETE /schedules/{id}` straight from the row button, with no confirm. Errors show under the table.

### Keeping payloads valid

The API makes both mode fields required and rejects a mismatched shape, so the web builds days through helpers in `api.ts`:

- `fixedWindowDay`, `restDay` and `requiredHoursDay` create valid days. `normalizeScheduleDay` runs on every edit and again in `toPayload`: it nulls the times that do not belong to the chosen mode, fills defaults (09:00 to 18:00, break 12:00 to 13:00), forces a worked flexi day above 0 hours, and recomputes `breakMinutes` from a break window.
- `holidayRequiredHours` is always sent, clamped to 0 to 24, because the API resets an omitted value to 0. The input is held as text so "7.5" survives typing.
- `daysFromSchedule` always fills all seven weekdays, adding a Rest day row for any weekday the saved schedule lacks, so a save cannot leave a gap. The default new schedule is Monday to Friday 09:00 to 17:00 with a 12:00 to 13:00 break, weekends as rest days.
- The API returns `dayOfWeek` as a name ("Monday"); `useWorkSchedules` converts it to 0 to 6 on read, and the payload goes back as numbers. [[gma-api Module - Work Schedule]] says the API sends the name; whether it accepts numbers on write is assumed here, not checked.

### Data hooks and query keys

Key `['work-schedules']`: `useWorkSchedules` (`GET /schedules`), create (`POST`), update (`PUT /schedules/{id}`), delete. Each mutation invalidates the key. `useAssignSchedule` invalidates nothing. The web never calls `GET /schedules/mine`.

## Open questions

- **Possible issue:** the web lets an Admin open `/admin/work-schedules` (`minRole: 'Admin'`), but every route the page uses needs `WorkSchedule.Manage`, which [[gma-api Module - Work Schedule]] says is Super-Admin only and the policy registration confirms (`RequireRole(SuperAdmin)`). An Admin sees the page, and the list call returns 403, shown as an error. [[gma-mobile Feature - Work Schedule]] shows management only to Super-Admin. Raise the nav item to `Super-Admin`, or confirm Admins were meant to manage schedules and change the API.
- [[gma-api Module - Work Schedule]] records that deleting the default schedule leaves the company with none and that it found no guard. The web adds none: delete has no confirm and no warning when the row is the Default.
- [[gma-mobile Feature - Work Schedule]] shows employees their own schedule. The web has no equivalent and does not use `GET /schedules/mine`.

## Source docs

- [src/features/work-schedules/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/work-schedules/api.ts) - types, payload helpers, hooks
- [src/app/admin/work-schedules/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/work-schedules/page.tsx) - list, schedule dialog, assign dialog
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route role guard

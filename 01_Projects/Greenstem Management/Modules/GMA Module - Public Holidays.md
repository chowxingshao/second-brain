---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Public Holidays

Public Holidays is the company's holiday calendar. Every signed-in employee can browse it; Super-Admins add, edit and delete holidays. Attendance, Leave, Calendar and Payroll all treat a date in this list as a public holiday, and since 2026-11-11 a holiday that falls on an off day automatically gets a replacement holiday.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Attendance]] · [[GMA Module - Work Schedule]] · [[GMA Module - Payroll]] · [[GMA Module - Leave]] · [[GMA Module - Calendar]]

Last checked against source: 2026-11-12

## What it does

| Use case | Slice (`Features/`) | Who |
| --- | --- | --- |
| List holidays, optionally between two dates | `ListPublicHolidays` | Any signed-in user |
| Create a holiday (may also create a replacement) | `CreatePublicHoliday` | Super-Admin |
| Edit a holiday's date, name and annual repeat | `EditPublicHoliday` | Super-Admin |
| Delete a holiday (an original also deletes its replacement) | `DeletePublicHoliday` | Super-Admin |

Shared services in `PublicHolidayServices.cs`:

- `IPublicHolidayChecker` implementation: answers "is this date a holiday?" and "which holidays fall in this range?", expanding annual repeats. Attendance uses it at clock-in; Leave uses it for date validation; Attendance's period summary uses it to exclude holidays from required hours.
- An `ICalendarEventSource` that feeds holidays into the Calendar aggregator.

`ReplacementHolidayPlanner.cs` holds the replacement rule. The module was renamed from `PublicHolidays` to `PublicHoliday` on 2026-08-29; the management policy is `PublicHoliday.Manage`, held by Super-Admin only.

## Domain rules

### Holidays

- Fields: `Date`, `Name` (required, up to 128 characters), `RepeatsAnnually`, `ReplacementForId`.
- One holiday per date: the date column is unique, so a second holiday on the same date returns `409 Attendance.HolidayExists`.
- Delete is a hard delete. There is no soft delete.

### Annual repeat

- A repeating holiday is one stored row, never expanded into extra rows.
- It matches the same month and day every year from its own date onward, never before its first year.
- A 29 February repeat simply does not occur in non-leap years.
- Recurrence is honoured by the shared checker and the calendar source, so attendance, leave validation and the calendar all see later years without anyone re-entering the holiday.

### Replacement holidays (2026-11-11)

- Trigger: the new holiday's weekday is an `OffDay` in the company **default** work schedule.
- The replacement goes on the first later date whose default-schedule weekday is `Normal` and which is not already a holiday (one-off rows and repeating occurrences both count). Example: Saturday off day → Monday, or Tuesday if Monday is already a holiday.
- The search looks up to 366 days ahead and gives up if no normal day is found.
- No replacement for a holiday on a `RestDay` or `Normal` weekday, or when the company has no default schedule.
- The replacement is named `"<name> (Replacement)"`, never repeats, and carries `ReplacementForId` pointing at the original.
- For a repeating original, the replacement is computed for the entered date only; later years get no automatic replacement.
- Kept in step with the original:
  - editing the original re-plans its replacement (moved, renamed, or removed if the new date is no longer an off day; the replacement keeps its id if it survives),
  - deleting the original deletes the replacement.
- Editing or deleting a replacement row affects only that row.
- Replacements are ordinary holiday rows, so Attendance, Leave and Payroll treat them as holidays with no special handling.
- The default schedule is read through `IWorkScheduleResolver.GetDefaultScheduleDaysAsync`, so this module never references Work Schedule.

### Effect on other modules

- **Attendance**: a session clocked in on a holiday is typed `Holiday`, or `Overtime` once the schedule's `holidayRequiredHours` are met. Clock-in reminders are suppressed on holidays.
- **Payroll**: holiday minutes are priced by a `Holiday` pay rule and capped per day by `holidayRequiredHours`. Without a `Holiday` rule, worked holidays pay nothing.
- **Leave**: leave cannot be requested on a holiday (date validation uses the checker).

## API

Base route: `/api/v1`. Routes sit at the top level.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/holidays?from=&to=` | Any user | List holidays ordered by date; both bounds optional |
| POST | `/holidays` | Super-Admin | Create `{ date, name, repeatsAnnually? }` |
| PUT | `/holidays/{id}` | Super-Admin | Edit `{ date, name, repeatsAnnually }` |
| DELETE | `/holidays/{id}` | Super-Admin | Delete (and its replacement, if an original) |

- Create returns `201 { id, replacementId, replacementDate }`. The last two are null when no replacement was made.
- List items are `{ id, date, name, repeatsAnnually, replacementForId }` in a bare array.
- Calendar `holiday` events carry `data.replacementForId` on replacement rows.
- Errors: `404 Attendance.HolidayNotFound`, `409 Attendance.HolidayExists` (codes keep the old `Attendance.` prefix).

## Data

Schema `publicholiday` (`PublicHolidayDbContext`; the schema was renamed from plural on 2026-08-29).

- `public_holidays`: `Date` (unique index), `Name`, `RepeatsAnnually` (added 2026-08-29, default false), `ReplacementForId` (added 2026-11-11, nullable, indexed). There is no foreign key on `ReplacementForId`, because SQL Server rejects a self-referencing cascade; the slices delete replacements explicitly.

## Mobile

Feature slice `lib/features/public_holiday`.

- **Screen**: `PublicHolidaysScreen`, with `add_holiday_dialog.dart` for create and edit.
- **Entry points**: a drawer item and a "Holidays" menu item on the dashboard, both shown to every role.
- **Role gating**: `PublicHolidaysScreen` reads `currentUserProvider`; the add action and each card's edit/delete appear only when `Role.canManageAttendance` (Super-Admin).
- **Replacement handling**: the add dialog's snackbar names the replacement date from the create response (`HolidayCreated`); replacement rows show a "Replacement" chip (`PublicHoliday.isReplacement`); deleting an original warns that its replacement goes too.
- **Fetching**: the `holidays` provider never passes `from`/`to`, so the app always loads the full list. It is invalidated after every change.
- **Offline/caching**: none.

## Status and gaps

Implemented. Key dated changes:

- **2026-11-11**: automatic replacement holidays (migration `AddReplacementHoliday`).
- **2026-08-29**: edit endpoint and `repeatsAnnually` (migration `AddRepeatsAnnually`); module and schema renamed to singular.
- **2026-08-08**: worked holidays got their own `Holiday` attendance type and pay rule instead of borrowing the rest-day rule.

Known limitations:

- Creating a holiday on a date already taken by a replacement returns `409 Attendance.HolidayExists`. The replacement has to be moved or deleted first.
- Replacement planning uses only the company default schedule, not each employee's assigned schedule.

## Open questions

- **List does not expand repeats.** `GET /holidays?from=&to=` filters on the stored date only and returns stored rows. A holiday that repeats annually and was first entered in an earlier year will not appear in a ranged query for a later year. The mobile doc says the backend expands recurring holidays into yearly instances; that is true for the checker and calendar, not for this list. The app is unaffected today because it never sends a range.
- **Policy name in docs.** The mobile doc names `PublicHoliday.Manage` correctly; `04-modules.md` and `05-api-reference.md` describe all satellite config as `Attendance.Manage`. Same role either way.
- **Edit route missing from the API reference.** `05-api-reference.md` lists only `POST`, `DELETE` and `GET` for `/holidays`; `PUT /holidays/{id}` (added 2026-08-29) and the replacement fields are documented only in the changelog.
- **Module name.** `04-modules.md`, `01-overview.md` and the hub note still say `PublicHolidays`; the source module is `GMA.Modules.PublicHoliday`. An empty `GMA.Modules.PublicHolidays` folder also remains in `src/Modules/`.

## Source docs

- `gma-api/docs/04-modules.md` — Attendance section (holiday classification) and module status table
- `gma-api/docs/05-api-reference.md` — `/holidays` routes
- `gma-api/docs/CHANGELOG.md` — 2026-08-08, 2026-08-29 and 2026-11-11 entries
- `gma-api/src/Modules/GMA.Modules.PublicHoliday/` — `Domain/PublicHoliday.cs`, `ReplacementHolidayPlanner.cs`, `PublicHolidayServices.cs`, `Features/*`
- `gma_mobile/docs/features/public_holiday.md` — mobile slice, replacement chip and snackbar

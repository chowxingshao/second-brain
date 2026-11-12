---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Payroll

Payroll calculates **additional pay** on top of base salary for non-normal hours: overtime, worked rest days and worked public holidays. It reads closed attendance days, sums the minutes of each session type, and prices them with pay rules set by a Super-Admin. It is a Super-Admin tool only; employees never see their own pay profile or payroll breakdown in the app.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Attendance]] · [[GMA Module - Work Schedule]] · [[GMA Module - Public Holidays]] · [[GMA Module - Forms]] · [[GMA Module - Identity]] · [[GMA - Glossary]]

Last checked against source: 2026-11-12

## What it does

| Use case | Slice (`Features/`) | Who |
| --- | --- | --- |
| List pay rules (with attached form title) | `ListPayRules` | Super-Admin |
| Create a pay rule | `CreatePayRule` | Super-Admin |
| Update a pay rule | `UpdatePayRule` | Super-Admin |
| Delete a pay rule | `DeletePayRule` | Super-Admin |
| List employee pay profiles, with computed ORP and HRP | `ListEmployeePayProfiles` | Super-Admin |
| Create or update one employee's pay profile | `UpsertEmployeePayProfile` | Super-Admin |
| Run the payroll summary over a date range | `GetPayrollSummary` | Super-Admin |
| Download the summary as PDF or CSV | `ExportPayrollSummary` | Super-Admin |

The calculation itself is `PayrollCalculator.cs`. The policy is `Payroll.Manage`, held by Super-Admin only.

Payroll reads other modules only through shared-kernel ports:

- `IAttendanceLedger` (Attendance): closed days with per-session minutes, types and first-in punctuality.
- `IWorkScheduleResolver` (Work Schedule): each employee's weekday required hours and `holidayRequiredHours`, for the per-day caps.
- `IFormDirectory` (Forms): resolves an attached form template and reads submissions.
- `IUserDirectory` (Identity): names, avatars and departments for the report.

## Domain rules

### Key terms

- **ORP (Ordinary Rate of Pay)** = monthly wage ÷ working days per month.
- **HRP (Hourly Rate of Pay)** = ORP ÷ normal hours per day.
- Both come from the Malaysian **Employment Act 1955** and are computed on the server from the pay profile. The client never derives them.

### What gets priced

- Minutes are summed per **session type**, using the type each session got at clock-in (see [[GMA Module - Attendance]]).
- `Normal` minutes are covered by base salary. They are reported as `normalMinutes` and never priced.
- `Overtime`, `RestDay` and `Holiday` minutes each form a bucket, priced by its own rule.
- The types are disjoint, so nothing is double-counted and nothing has to be subtracted.
- On-call has no pay effect. There is no on-call bucket; existing `OnCall` pay rules were deleted on 2026-08-06.
- Only closed days are read. An open session contributes nothing until it is closed.

### Pay rules

- A rule has `name`, `appliesTo` (`Overtime`, `RestDay` or `Holiday`; `Normal` is rejected), `method`, and the figures its method needs:

| `method` | Formula | Needs |
| --- | --- | --- |
| `MultiplierHrp` | hours × HRP × multiplier (for example 1.5× overtime) | multiplier > 0 |
| `MultiplierOrp` | Employment Act rest-day tiers, per day: up to half a normal day ⇒ ½ ORP; up to a full day ⇒ 1 ORP; beyond ⇒ 1 ORP + excess hours × HRP × multiplier | multiplier > 0 |
| `FlatPerHour` | payable hours × fixed amount | amount > 0 |
| `FlatPerHourCapped` | payable hours × fixed amount, with `hourCap` hours as a total for the whole period | amount > 0 and cap > 0 |

- **No fallback.** A bucket with no matching rule prices at 0.00 with a null rule name. A worked holiday does not borrow the rest-day rule. A `Holiday` rule must exist before worked holidays pay anything.
- **Two rules for one type**: the most recently created wins.
- **Attached form (optional, since 2026-09-09)**: a rule may point at a Forms template (for example an overtime claim form). The template is validated through `IFormDirectory` at write time (`400 Payroll.FormTemplateNotFound` if unknown or archived). There is no database foreign key because it crosses modules.

### Pay profiles

- One per employee, keyed by `userId`: `monthlyWage` (0 or more), `normalHoursPerDay` (above 0, up to 24), `workingDaysPerMonth` (1 to 31), `overtimeEligible`.
- `userName` is stored with the profile so payroll lists do not depend on Identity.
- `overtimeEligible: false` zeroes the overtime bucket and labels it `"Not OT-eligible"`. This is the Employment Act rule that statutory overtime applies only up to RM4,000 a month. The flag is set by hand; nothing checks the wage automatically.
- With no profile, ORP and HRP are 0, so multiplier rules price at 0. Flat rules still pay. Normal hours per day default to 8 for the ORP tiers.

### Caps

Two separate caps can apply:

1. **Per-day required-hours cap** (since 2026-08-08). Only for non-working days:
   - a `RestDay` day is capped at that weekday's `requiredHours` in the schedule,
   - a `Holiday` day is capped at the schedule's `holidayRequiredHours`.
   It applies only to the flat methods. The `MultiplierOrp` tiers already govern a whole day, and `MultiplierHrp` is unaffected. A figure of 0 means uncapped. The cap is per day so one long Saturday cannot eat another Saturday's allowance.
   Example: a Saturday rest day worth 5 hours on a flat rule at 27.00 pays at most 135.00, even if 8 hours were worked.
2. **Period cap** (`hourCap` on `FlatPerHourCapped`). A total for the whole range, filled in date order across days; days after it runs out price at 0.

`minutes` is always what was worked; `payableMinutes` is what was priced. They differ only on a capped day.

### Punctuality counts

Each employee also gets `onTimeDays`/`lateDays` and the dates behind them, graded at each day's first clock-in. Days with no scheduled start (rest days, flexi days, full-day leave) count in neither.

### Range and scope

- `to` must be on or after `from`; the range is at most 366 days.
- An employee appears only if they have at least one closed attendance day in the range. Someone who submitted the attached form but never clocked in does not appear.

## API

Base route: `/api/v1`. Routes sit at the top level.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/pay-rules` | Super-Admin | List rules, with `formTemplateId` and `formTitle` |
| POST | `/pay-rules` | Super-Admin | Create `{ name, appliesTo, method, multiplier?, flatAmountPerHour?, hourCap?, formTemplateId? }` → `201 { id }` |
| PUT | `/pay-rules/{id}` | Super-Admin | Update a rule |
| DELETE | `/pay-rules/{id}` | Super-Admin | Delete a rule |
| GET | `/pay-profiles` | Super-Admin | List profiles, including computed `orp` and `hrp` |
| PUT | `/pay-profiles` | Super-Admin | Upsert `{ userId, userName, monthlyWage, normalHoursPerDay, workingDaysPerMonth, overtimeEligible }` |
| GET | `/payroll?from=&to=&userId=` | Super-Admin | Run the summary (JSON) |
| GET | `/payroll/export?from=&to=&userId=&format=Pdf|Csv` | Super-Admin | Same summary as a file (default PDF) |

**`GET /payroll` response** (from the source records):

- Top level: `from`, `to`, `employees[]`, `grandTotalAdditionalPay`.
- Each employee: `userId`, `userName`, `userProfilePictureUrl`, `userDepartmentName`, `normalMinutes`, `breakdown[]`, `additionalPay`, `onTimeDays`, `lateDays`, `onTimeDates[]`, `lateDates[]`, `days[]`, `forms[]`.
- `breakdown[]` has one entry per non-normal type: `type`, `ruleName`, `minutes`, `payableMinutes`, `subtotalAmount`, and `rows[]`.
- Each row is one day: `workDate`, `minutes`, `payableMinutes`, `amount`, and `sessions[]` (`ordinal`, `isOnCall`, `minutes`). A type's subtotal equals the sum of its rows exactly.
- `days[]`: every closed day, `{ workDate, clockInStatus, normalMinutes }`.
- `forms[]`: one row per rule-with-a-form per calendar month the range touches (whole months, even if the range starts mid-month), with the submission id, date and status or nulls when not submitted.

**Export**: one section per employee (name and department heading, one row per attended day with hours and pay per type, a subtotal), then a grand total. PDF is landscape; CSV repeats employee and department on every row. Very long ranges can hit the 20,000-row report limit (`Report.TooManyRows`).

## Data

Schema `payroll` (`PayrollDbContext`).

- `employee_pay_profiles`: `UserId` (unique), `UserName`, `MonthlyWage`, `NormalHoursPerDay`, `WorkingDaysPerMonth`, `OvertimeEligible`, audit columns. ORP and HRP are computed, not stored.
- `pay_rules`: `Name`, `AppliesTo` (text, indexed), `Method`, `Multiplier`, `FlatAmountPerHour`, `HourCap`, `FormTemplateId` (nullable, no foreign key), audit columns.

Payroll stores no attendance data. Every run recomputes from the ledger, so re-running a closed period reproduces it as long as the attendance rows have not been adjusted.

## Mobile

Feature slice `lib/features/payroll`. Super-Admin only (`Role.canManageAttendance`), reached from drawer items.

- **Screens**:
  - `PayRulesScreen` with `pay_rule_form_screen.dart` (rule CRUD),
  - `PayProfilesScreen` with `pay_profile_form_screen.dart` (profile per employee; the form pre-fills from the existing profile because a partial `PUT` would reset fields),
  - `PayrollScreen` (pick a date range and optional employee, press run, review the result).
- **Result view**: three levels deep. Each type's summary line expands into its day rows; a day with several sessions lists them inline. A bucket with no rule is flagged as a "missing rule" warning instead of a silent zero (`TypeBreakdown.isUnpriced`). A capped day shows a "paid for X" hint (`isCapped`).
- **Employee picker** reuses Attendance's `AttendanceUserPickerScreen` by route.
- **State**: rules and profiles use generated Riverpod providers. `PayrollScreen` keeps its own result, error and loading state because the summary is a one-shot calculation, not a cached list.
- **Formatting** reuses Attendance's `formatMoney` and `formatWorkedMinutes`.
- **Export**: the app's endpoint list includes `/payroll/export`.
- **Offline/caching**: none.

## Status and gaps

Implemented. Key dated changes:

- **2026-10-26**: `onTimeDates`, `lateDates` and `days` added; export changed to one section per employee.
- **2026-10-22**: `GET /payroll/export` (PDF/CSV).
- **2026-09-09**: pay rules can attach a form; payroll reports each employee's form submissions per month.
- **2026-09-08**: per-type, per-day, per-session breakdown.
- **2026-08-08**: `Holiday` bucket and rule; per-day required-hours cap; `payableMinutes`.
- **2026-08-06**: payroll sums minutes per session type; on-call removed from pay. Overtime recorded before this change is not carried forward, so old periods re-run with zero overtime.

Known limitations:

- Only additional pay is computed. Base salary, deductions and net pay are out of scope.
- Employees with no closed attendance in the range are missing from the report even if they have form submissions.
- Worked holidays before 2026-08-08 stay typed `RestDay` and price by the rest-day rule.

## Open questions

- **Stale response shape in the API reference.** `05-api-reference.md` shows `employees[].buckets[]` with `amount` per bucket. The code returns `employees[].breakdown[]` with `subtotalAmount`, per-day `rows[]` and nested `sessions[]`. The mobile doc matches the code.
- **Changelog fields that do not exist.** The 2026-09-08 changelog says `PayBucket` gained `basePay`, `overtimePay`, `lateDeduction`, `leaveDeduction` and `netPay`. None of these appear in the Payroll source. Either they were removed later without a changelog entry or never shipped.
- **Policy name drift.** Docs say payroll is gated by `Attendance.Manage`; the module uses its own `Payroll.Manage`. Both are Super-Admin only.
- **Export not in the API reference.** `GET /payroll/export` is documented only in the changelog.
- **Missing profile.** What should happen when an overtime-eligible employee has no pay profile? Today multiplier rules silently price at 0. No doc covers this case.
- **Module availability lock.** The 2026-09-08 changelog introduced a date lock to gate whole modules (example given: Payroll after month-close); a 2026-09-09 entry says it was removed. Confirm nothing still references it.

## Source docs

- `gma-api/docs/04-modules.md` — Attendance section: Payroll calculator, Employment Act multipliers, form attachment
- `gma-api/docs/05-api-reference.md` — `/pay-rules`, `/pay-profiles`, `/payroll` and the required-hours cap
- `gma-api/docs/CHANGELOG.md` — 2026-08-06, 2026-08-08, 2026-09-08, 2026-09-09, 2026-10-22, 2026-10-26 entries
- `gma-api/src/Modules/GMA.Modules.Payroll/` — `PayrollCalculator.cs`, `Domain/PayConfig.cs`, `Domain/Enums.cs`, `Features/*`, `PayrollPolicies.cs`
- `gma_mobile/docs/features/payroll.md` — mobile slice, three-level breakdown, missing-rule warning

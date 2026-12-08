---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Payroll

The `gma-mobile` side of the Payroll module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Payroll]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Payroll]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Payroll]]

Last checked against source: 2026-11-12

## Implementation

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

## Open questions

- **Stale response shape in the API reference.** `05-api-reference.md` shows `employees[].buckets[]` with `amount` per bucket. The code returns `employees[].breakdown[]` with `subtotalAmount`, per-day `rows[]` and nested `sessions[]`. The mobile doc matches the code.
- **Policy name drift.** Docs say payroll is gated by `Attendance.Manage`; the module uses its own `Payroll.Manage`. Both are Super-Admin only.

## Source docs

- [docs/features/payroll.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/payroll.md) — mobile slice, three-level breakdown, missing-rule warning

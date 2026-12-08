---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Payroll

The `gma-web` side of the Payroll module: a Super-Admin runs the additional-pay summary for a date range, drills from each employee into days and sessions, opens the forms employees filed against pay rules, exports to PDF or CSV, and maintains the pay rules. There is no staff page. What the module does, its business rules, endpoints and data are in [[gma-api Module - Payroll]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Payroll]] · [[gma-mobile Feature - Payroll]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Forms]] · [[gma-web Feature - Attendance]] · [[gma-web Feature - Work Schedule]] · [[gma-api Module - Forms]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/payroll/api.ts`, `src/app/admin/payroll/page.tsx` and `src/app/admin/payroll/rules/page.tsx`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/admin/payroll` | Super-Admin only | `AdminGate` → `canAccessAdminRoute`; the nav item has `minRole: 'Super-Admin'` |
| `/admin/payroll/rules` | Super-Admin only | Its own nav item ("Pay rules", `minRole: 'Super-Admin'`); `adminRouteMinRole` picks the longest matching prefix |

Both match `Payroll.Manage` (Super-Admin) in [[gma-api Module - Payroll]] and the Super-Admin-only gate in [[gma-mobile Feature - Payroll]].

### Payroll page: `/admin/payroll`

- **Run**: From (first of the month) and To (today) pickers. Nothing loads until **Calculate** sets a `run` flag, then `GET /payroll?from=&to=` runs (`usePayrollSummary`, `enabled: run`). There is no employee filter on the page; a name search narrows the loaded rows in the browser (debounced), and a filtered total appears next to the grand total.
- **Export**: PDF and CSV buttons call `GET /payroll/export` with the same range and save the file. The hook accepts a `userId`; the page never passes one.
- **Table**: employee (person link, see [[gma-web Feature - People]]), normal time, punctuality ("N on-time · N late"), a one-line breakdown per type such as "Public holiday: 10h → paid 8h = 216.00", and additional pay.
- **Expanded row** (shown when there is a breakdown, a submitted form or attendance days):
  - one block per type with the rule name (or "Not OT-eligible"), then one line per day: minutes, "→ paid" when `payableMinutes` is lower, session count and amount;
  - **Forms**: only rows with status `Submitted`. Unsubmitted pay-rule-by-month rows are dropped because most are unsubmitted by design. **View** opens `ResponseDialog` from Forms ([[gma-web Feature - Forms]] describes it);
  - **Attendance days**: each closed day with On time, Late or a dash, and normal minutes.
- A comment in the page notes the API limit: an employee with no closed attendance day in the range is absent, so someone who filed a form but never clocked in is not listed ([[gma-api Module - Payroll]]).
- Amounts are shown to two decimals with no currency symbol on this page.

### Pay rules page: `/admin/payroll/rules`

- **List** (`GET /pay-rules`): name, applies to (Overtime, Rest / off day, Public holiday; a legacy `OnCall` label remains so stale rows still render), method, parameters (×multiplier, RM per hour, cap) and the attached form's title.
- **Holiday warning**: when no rule applies to Holiday, a banner says worked public holidays pay RM 0.00 with no error, because there is no fallback ([[gma-api Module - Payroll]]).
- **RuleDialog**: name, applies to, method with a one-line help text, and the fields the method needs. The Save button mirrors the API's validation: multiplier above 0 for the two multiplier methods, amount above 0 for the flat methods, cap above 0 for the capped one. Parameters not used by the chosen method are sent as null.
- **Attached form**: a select of published templates from `usePublishedTemplateOptions` ([[gma-web Feature - Forms]]). If the rule's own template is archived, it is added as an extra option so editing does not blank it. The API error `Payroll.FormTemplateNotFound` gets a friendlier message.
- **Delete** asks for confirmation, then `DELETE /pay-rules/{id}`.

### Data hooks and query keys

| Hook | Key | Call |
| --- | --- | --- |
| `usePayRules` | `['pay-rules']` | `GET /pay-rules` |
| create, update, delete | invalidate `['pay-rules']` | `POST`, `PUT`, `DELETE /pay-rules` |
| `usePayrollSummary` | `['payroll-summary', from, to]` | `GET /payroll`, `enabled` after Calculate |
| `useExportPayroll` | none (mutation) | `GET /payroll/export` |

No polling. Constants `PAY_APPLIES_TO`, `PAY_METHODS` and their labels live in `api.ts`.

## Open questions

- **Possible issue:** the delete confirm says "Payroll for future periods will no longer use it". The API reads pay rules live on every run (`GetPayrollSummary` loads `PayRules` with no effective date), and [[gma-api Module - Payroll]] says payroll stores nothing and recomputes from the ledger. So deleting or editing a rule also changes what a re-run of a **past** period shows. The copy understates the effect; nothing in the page warns that closed periods can change.
- **Possible issue:** the web has no pay-profile screen. [[gma-api Module - Payroll]] exposes `/pay-profiles` (monthly wage, normal hours, working days, overtime eligibility) and [[gma-mobile Feature - Payroll]] has `PayProfilesScreen`. The web never calls it. Multiplier rules price at 0 for an employee with no profile, and `overtimeEligible` decides the "Not OT-eligible" label the web shows, so the web can display a result it cannot fix. Profiles can only be set from the phone.
- [[gma-mobile Feature - Payroll]] flags a bucket with no rule as a missing-rule warning per employee (`isUnpriced`). The web warns only for the Holiday type, at the rules page; an unpriced Overtime or Rest day bucket on the summary shows no rule name and 0.00 without a flag.
- [[gma-mobile Feature - Payroll]] has an employee picker for the run. The web runs everyone and filters by name locally.

## Source docs

- [src/features/payroll/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/payroll/api.ts) - types, constants, hooks, query keys
- [src/app/admin/payroll/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/payroll/page.tsx) - summary, expanded rows, forms list
- [src/app/admin/payroll/rules/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/payroll/rules/page.tsx) - rule list and dialog
- [src/features/forms/response-dialog.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/response-dialog.tsx) and [src/features/forms/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/api.ts) - `ResponseDialog` and `usePublishedTemplateOptions`, reused here
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route role guard

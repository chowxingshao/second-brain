---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Public Holidays

The `gma-mobile` side of the Public Holidays module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Public Holidays]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Public Holidays]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Public Holidays]]

Last checked against source: 2026-11-12

## Implementation

Feature slice `lib/features/public_holiday`.

- **Screen**: `PublicHolidaysScreen`, with `add_holiday_dialog.dart` for create and edit.
- **Entry points**: a drawer item and a "Holidays" menu item on the dashboard, both shown to every role.
- **Role gating**: `PublicHolidaysScreen` reads `currentUserProvider`; the add action and each card's edit/delete appear only when `Role.canManageAttendance` (Super-Admin).
- **Replacement handling**: the add dialog's snackbar names the replacement date from the create response (`HolidayCreated`); replacement rows show a "Replacement" chip (`PublicHoliday.isReplacement`); deleting an original warns that its replacement goes too.
- **Fetching**: the `holidays` provider never passes `from`/`to`, so the app always loads the full list. It is invalidated after every change.
- **Offline/caching**: none.

## Open questions

- **List does not expand repeats.** `GET /holidays?from=&to=` filters on the stored date only and returns stored rows. A holiday that repeats annually and was first entered in an earlier year will not appear in a ranged query for a later year. The mobile doc says the backend expands recurring holidays into yearly instances; that is true for the checker and calendar, not for this list. The app is unaffected today because it never sends a range.
- **Policy name in docs.** The mobile doc names `PublicHoliday.Manage` correctly; `04-modules.md` and `05-api-reference.md` describe all satellite config as `Attendance.Manage`. Same role either way.

## Source docs

- [docs/features/public_holiday.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/public_holiday.md) — mobile slice, replacement chip and snackbar

---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Public Holidays

The `gma-web` side of the Public Holidays module: a Super-Admin keeps the company holiday list for one year at a time, adds, edits and deletes holidays, and sees when the API adds a replacement holiday. There is no staff page; employees see holidays on the calendar ([[gma-web Feature - Calendar]]). What the module does, its business rules, endpoints and data are in [[gma-api Module - Public Holidays]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Public Holidays]] · [[gma-mobile Feature - Public Holidays]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Work Schedule]] · [[gma-web Feature - Walkthrough]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/public-holidays/api.ts` and `src/app/admin/public-holidays/page.tsx`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/admin/public-holidays` | Super-Admin only | `AdminGate` → `canAccessAdminRoute`; the nav item has `minRole: 'Super-Admin'`. Matches `PublicHoliday.Manage` in [[gma-api Module - Public Holidays]] |

### Page

- **Year paging**: previous and next buttons around the year. The page asks `GET /holidays?to={year}-12-31` with **no** `from`, so it receives every stored row up to that year.
- **Repeats are expanded in the browser** (`rowsForYear`). The API lists stored rows only, so a `repeatsAnnually` holiday first set in an earlier year would vanish from later years. The page moves those rows onto the viewed year, labels them "Every year since {year}", skips 29 February in non-leap years and lets a stored row on the same date win. This is the web's answer to the open question in [[gma-api Module - Public Holidays]].
- **Rows** show date, name, a Replacement badge when `replacementForId` is set, and the repeat badge, with edit and delete.
- **Add and edit dialog**: date, name (128 characters) and "Repeats every year". The repeat box is hidden on a replacement row, whose edit is a plain override. Editing a repeated holiday from another year says changes apply to every year. A note says moving an original re-plans its replacement.
- **Replacement feedback**: after create, the success banner names the replacement date from the response. After editing an original, the page re-reads the refreshed cache and reports whether the replacement was added, moved or removed (`replacementMessage`); it stays silent when the replacement may have landed outside the visible year.
- **Delete** opens a confirm. It warns that a repeating holiday goes from every year, and that an original's replacement is deleted too, looked up by `replacementForId` in the loaded list (it may be missing when it falls in next year).
- Walkthrough anchors `holiday-add`, `holiday-edit` and `holiday-repeats` belong to the tour `web.admin.public-holidays.v1` ([[gma-web Feature - Walkthrough]]).

### Data hooks and query keys

Key `['public-holidays', from, to]` (`holidaysKey`, exported so the page can read the refreshed list after an edit): `useHolidays` (`GET /holidays`), `useCreateHoliday`, `useUpdateHoliday` (`PUT /holidays/{id}`), `useDeleteHoliday`. Mutations invalidate the base key. The update hook returns the refetch so the caller sees the re-planned replacement when `mutateAsync` resolves.

## Open questions

- A move onto a date that already holds a holiday, including a replacement, fails with `Attendance.HolidayExists`; the dialog shows the API message. [[gma-api Module - Public Holidays]] lists this as a known limitation.
- The web loads every holiday up to the end of the viewed year on each page change, which grows with history. [[gma-mobile Feature - Public Holidays]] also loads the full list.

## Source docs

- [src/features/public-holidays/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/public-holidays/api.ts) - types, hooks, query key
- [src/app/admin/public-holidays/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/public-holidays/page.tsx) - year view, repeat expansion, replacement messages
- [src/features/walkthrough/tours/public-holidays.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/public-holidays.ts) - tour
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route role guard

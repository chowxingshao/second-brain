---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Calendar

The `gma-web` side of the Calendar module: one month grid that merges leave, public holidays, birthdays, events and reminders, with a legend that doubles as a filter and a search across two years either side of today. The page only reads; nothing can be created or edited here. What the module does, its business rules, endpoints and data are in [[gma-api Module - Calendar]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Calendar]] · [[gma-mobile Feature - Calendar]] · [[gma-web Feature - Events]] · [[gma-web Feature - Reminders]] · [[gma-web Feature - Walkthrough]] · [[gma-web - Architecture]] · [[gma-web - UI and Theme]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/calendar/` (`api.ts`, `month-view.tsx`, `sources.ts`, `calendar-filter.tsx`, `search.tsx`). Both pages are thin: they call the same hooks and the same components.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/calendar` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Calendar is in `EMPLOYEE_NAV_ITEMS` for everyone |
| `/admin/calendar` | Admin and Super-Admin | `admin/layout.tsx` → `AdminGate`: non-managers go to `/dashboard`. The route is not in `ADMIN_NAV`, so `adminRouteMinRole` falls back to `Admin` |

- `/admin/calendar` has no menu entry. Nothing in `src/` links to it except the walkthrough tour's `match`, so it is reachable only by typing the URL.
- The two pages are line-for-line the same, apart from one comment. The data is the same too: the API applies each source's own visibility to the caller, and the role does not widen it ([[gma-api Module - Calendar]]).

### Screen

- **Month grid** (`MonthGrid`, `useMonthCursor`): six Monday-first weeks (42 days) for the cursor month. The fetch range is the first to the last grid day, so the leading and trailing days of neighbouring months are filled in. Prev, Today and Next sit in the page header; the month title animates by direction.
- **Cells**: at most three chips per day, then a plain "+N more" line. It is text, not a link, so there is no way to see the other entries of a busy day except search. An entry shows on every day from `startDate` to `endDate`, so a multi-day event or leave block repeats across cells. A timed event or reminder gets its time in front.
- **Chips** (`sourceStyle`, `chipClass`):
  - One colour per source from theme tokens. Leave green, holiday red, birthday amber, event blue, reminder neutral. An explicit `color` from the API wins.
  - An overdue or urgent reminder gets a danger outline.
  - A half-day leave carries "AM" or "PM" (`leavePortionTag`).
  - A source the API adds that the web does not know falls back to a neutral style and still appears in the legend.
- **Where a chip goes** (`calendarEntryHref`): an event opens its own page at that occurrence (`/events/{eventId}?occurrence=...`); a reminder opens `/reminders` (there is no page per reminder, see [[gma-web Feature - Reminders]]). Leave, holidays and birthdays are not links.
- **Legend as filter** (`CalendarFilter`, `useCalendarFilter`): one checkbox per source. The choice is stored per device in `localStorage` under `gma.calendar.hiddenSources` as the set of hidden keys, so a source added later shows by default. It is read through `useSyncExternalStore`, which keeps two open tabs in step. The filter works client-side on the fetched month and never refetches. `meeting` is kept as an alias of `event` so an old saved choice still applies.
- **Search** (`useCalendarSearch`): the box (350 ms debounce, 100 characters) swaps the grid for a results list over today ± 2 years, grouped by start day, and the legend filter still applies to it. A multi-day entry is listed once, under its first day. Clearing the box returns to the grid.

### Data

One hook, `useCalendar(from, to, q)` in `api.ts`: `GET /calendar?from=&to=&q=`, key `['calendar', from, to, q]`. Dates are `yyyy-MM-dd`.

- The web never sends `sources`; it filters locally.
- The ranges fit the API caps: a 42-day grid is under 366 days, and a search spans about 1,461 days, under the 1,830-day search cap.
- Source-specific values arrive in a string map (`data`), with booleans as `"True"` and `"False"`. `dataFlag` reads them. Documented keys are listed in the type comment and in [[gma-api Module - Calendar]].
- Reminders invalidate `['calendar']` after every write ([[gma-web Feature - Reminders]]). Events do not, and nothing polls (30 s `staleTime`, no refetch on focus), so a new or cancelled event can be missing from a month that is already loaded until it goes stale and the user changes month, searches or reloads.

### Tour

`web.calendar.v2` matches both `/calendar` and `/admin/calendar` and points at the legend-filter and the search box ([[gma-web Feature - Walkthrough]]).

## Open questions

- **Possible issue:** `/admin/calendar` says "Org-wide month view" in its code comment, but the API answers the same request with the caller's own visibility (events private to participants, other people's leave type masked). The admin page therefore shows nothing more than `/calendar`, and no menu entry leads to it. Either the page is dead weight or an admin view is missing; [[gma-api Module - Calendar]] has no admin variant and [[gma-mobile Feature - Calendar]] has no admin screen.
- **Possible issue:** event changes do not invalidate `['calendar']` (see Data). [[gma-mobile Feature - Calendar]] says mobile refetches its year after any event or reminder change.
- [[gma-mobile Feature - Calendar]] offers day, year and several month layouts and a quick-add sheet that opens event, reminder and leave forms. The web has only the month grid, search and a filter, and no create entry point.
- [[gma-api Module - Calendar]] and [[gma-mobile Feature - Calendar]] both say the web is out of scope or leave it unmentioned; this note now covers it.
- The mobile note asks whether the `meeting` source is still emitted after Meetings merged into Events. The web keeps a `meeting` alias for `event` in `sources.ts`, which suggests old saved filters only, not a live source.

## Source docs

- [src/features/calendar/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/calendar/api.ts) - `CalendarEvent`, `useCalendar`, `calendarEntryHref`
- [src/features/calendar/month-view.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/calendar/month-view.tsx) - cursor, grid, chips
- [src/features/calendar/sources.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/calendar/sources.ts) - source catalogue and the persisted filter
- [src/features/calendar/search.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/calendar/search.tsx) and [calendar-filter.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/calendar/calendar-filter.tsx) - search and legend
- [src/app/(app)/calendar/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/calendar/page.tsx) and [src/app/admin/calendar/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/calendar/page.tsx) - the two routes
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - `ADMIN_NAV`, `adminRouteMinRole`
- [src/features/walkthrough/tours/calendar.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/calendar.ts) - the calendar tour

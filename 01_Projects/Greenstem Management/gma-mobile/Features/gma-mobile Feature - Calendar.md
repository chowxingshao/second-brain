---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Calendar

The `gma-mobile` side of the Calendar module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Calendar]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Calendar]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Calendar]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/calendar/`, fully implemented (26 hand-written files per its doc). An "Apple Calendar lite".

- **Fetching**: one request per calendar year (`calendarYearProvider(year)`, 1 January to 31 December, inside the 366-day cap), indexed by day in `CalendarDayIndex`. Scrolling across New Year loads both years. Search (`calendarSearchProvider`) asks for today ± 2 years with `q`. `calendarMonthProvider` remains for the leave form's month picker.
- **No real-time channel**: fetch on navigate, pull to refresh, and a refetch of the visible year when the tab is re-entered. Event and reminder screens invalidate the year provider after a change.
- **Entity**: `CalendarEvent` is one source-polymorphic type. Source-specific values are decoded lazily from the string map by getters (`leavePortion`, `eventStartsOn`, `eventDuration`, `isAllDay`, `eventId`, `occurrenceStart`, `reminderId`, `dueHasTime`, `isUrgent`, `location`, `participants`). Bad or missing keys degrade gracefully instead of throwing.
- **One day rule**: `CalendarEvent.showsOnDay` (mirrored by `CalendarDayIndex`) says an item shows on every day in `[startDate, endDate]`, so month chips, week dots and day chips never disagree. "Timed" means it has a start time (a timed event, or a reminder with a time); everything else goes in the all-day band.
- **Screens and views** (`CalendarScreen`):
  - Months view (landing) in four saved modes: Compact, Stacked, Details, List (default List).
  - Year view of mini months.
  - Day view: a paged 7-day strip over a 24-hour timeline, in Single Day, Multi Day (two lanes) or List mode (default Single).
  - `CalendarSearchScreen` at `/calendar-search` for backend search; it pops with the tapped day.
  - View modes persist through `CalendarViewPrefsController`. The month list's "All of month" toggle and type filter (Holiday, Birthday, Leave, Event, Reminder) live in memory only and reset on restart.
- **Item details**: every chip and timeline block opens a tall detail **sheet**, never a new screen. Events open the full event sheet (RSVP, alerts, notes, attachments, edit, cancel); reminders open the reminder sheet; leave, holidays and birthdays open a generic item sheet.
- **Quick add**: the add sheet launches other features. New event, new reminder and new leave request are open to everyone. New public holiday is wrapped in `RoleGate` on `canManageAttendance` and reuses the public-holiday slice's `AddHolidayDialog`. Calendar itself has no write endpoint.
- **Colours**: one fixed colour and icon per source in `calendar_source_style.dart` (birthday green `chart1`, event blue `chart2`, leave yellow `chart3`, holiday salmon `chart4`, meeting lavender `chart5`, other `chart6`). Do not colour calendar items anywhere else.
- **Grids are Monday-first** everywhere; the rule lives only in `calendar_week.dart`.

## Status and gaps

- **Implemented** on both API and mobile.

## Open questions

- [docs/features/calendar.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/calendar.md) says Calendar was "mis-documented elsewhere as a `/ping` scaffold" and that this is being corrected. `04-modules.md` now marks Calendar implemented; check whether any other doc still says scaffolded.
- The mobile palette still reserves a `meeting` colour (`chart5`). Meetings were merged into Events on 2026-11-03, so the backend should no longer emit a `meeting` source. Is the mobile entry dead?

## Source docs

- [docs/features/calendar.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/calendar.md) — mobile calendar slice

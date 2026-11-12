---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Calendar

Calendar is a read-only aggregator in `gma-api`: one endpoint returns every dated item for a date range (approved leave, public holidays, events, reminders and birthdays) merged into a single list for the app's calendar screen. It owns **no data and no database schema**; each contributing module implements the shared `ICalendarEventSource` port and Calendar merges whatever is registered. Every signed-in employee uses it; what each person sees depends on the contributing module's own rules.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Leave]] · [[GMA Module - Public Holidays]] · [[GMA Module - Events]] · [[GMA Module - Reminders]] · [[GMA Module - Identity]] · [[GMA Module - Dashboard]] · [[GMA - Mobile Architecture]] · [[GMA - Mobile UI and Theme]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Slice |
| --- | --- | --- |
| Get merged calendar items for a date range, optionally filtered by source and search term | Any signed-in user | `Features/GetCalendar` |

Contributors (each registered in its own module):

| Source key | Implemented by | What it contributes |
| --- | --- | --- |
| `leave` | `LeaveCalendarSource` ([[GMA Module - Leave]]) | Approved leave, **one item per non-cancelled day**, with its portion |
| `holiday` | `PublicHolidayServices` ([[GMA Module - Public Holidays]]) | Public holidays, including annually repeating ones |
| `event` | `EventCalendarSource` ([[GMA Module - Events]]) | Events the caller organizes or is invited to, per occurrence |
| `reminder` | `ReminderCalendarSource` ([[GMA Module - Reminders]]) | Open, dated reminders on their due day, own and shared with the caller |
| `birthday` | `BirthdayCalendarSource` ([[GMA Module - Identity]]) | Employee birthdays |

Adding a new contributor needs no change to Calendar: implement `ICalendarEventSource` (a `Source` key and `GetEventsAsync(from, to)`) and register it.

## Domain rules

- **Range**: `from` and `to` are inclusive dates. `to` must not be before `from`.
- **Range cap**: at most 366 days without a search term (one leap-safe year); at most 1,830 days (about 5 years) with a non-blank `q`.
- **Search**: `q` is at most 100 characters. It keeps items whose `title`, `type`, person name, department name or `data.location` contains it, ignoring case. Other `data` keys are not searched. Filtering happens after merging, so sources do not change.
- **Source filter**: `sources` is a comma-separated allowlist of source keys, case-insensitive. An unknown key simply matches nothing.
- **Ordering**: merged results are sorted by `startDate`, then `title`.
- **No degrade**: sources are called one after another, and a failing source fails the whole request (a `500`). This differs from the Dashboard, which drops a failing source and reports it.
- **Visibility is each source's job.** Calendar applies no authorization of its own beyond requiring sign-in.
  - Leave masks other people's leave type: you see your own type, everyone else's reads "On leave", with `data.leaveType` omitted. The AM/PM portion stays visible. Emergency leave is folded into Annual for the visibility check.
  - Events are private to their participants.
  - Reminders show only the caller's own and ones shared with them.
  - Birthdays and holidays are company-wide. 29 February birthdays show on 28 February in non-leap years.
- **Date semantics**: `startDate` and `endDate` are date-only. An all-day event's `endDate` is its **last** day (the Events module stores an exclusive end internally).

## API

Base route: `/api/v1/calendar`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/calendar?from=YYYY-MM-DD&to=YYYY-MM-DD&sources=&q=` | Any signed-in user | Merged `CalendarEvent[]` (a bare JSON array) |

`400` when `to` is before `from`, when the range is too long, or when `q` is longer than 100 characters.

Each item (`CalendarEvent`):

- `source`, `type`, `title`, `startDate`, `endDate`, `color` (usually `null`).
- `data`: a string-to-string map of source-specific fields.
- `userId`, `userName`, `userProfilePictureUrl`, `userDepartmentName`: the person the item is about, or `null` for sources not tied to a person (holidays).

Source-specific `data` keys documented:

- **leave**: `employeeId`, `leaveType` (only for the caller's own leave), `requestId`, `portion` (`FullDay`, `Morning`, `Afternoon`). One item per day.
- **event**: `eventId`, `occurrenceStart`, `startsOn`, `endsOn`, `isAllDay`, `location` (free text), `url?`, `response?`, `participants` (a JSON string array of `{ userId, displayName, profilePictureUrl }`, organizer first). The user fields carry the organizer.
- **reminder**: `reminderId`, `dueOn`, `dueHasTime`, `isUrgent`, `isRecurring`, `isOverdue`, `autoComplete`, `isShared`, `isOwner`, `url?`.
- **birthday**: `type: "Birthday"`, title, `data.userId`, and the user fields.

## Data

None. Calendar has no `DbContext` and no schema. Every item is read live from the contributing modules' own schemas (`leave`, `publicholiday`, `event`, `reminder`, `identity`). There is no server-side cache.

## Mobile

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
- Single-request failure: one broken contributor blanks the whole calendar response.
- No per-source caching; each request reads every contributor live.
- Recent changes:
  - 2026-11-06: events lost venues; `data.venue` removed and `q` no longer matches a venue.
  - 2026-11-03: Meetings and the old Events module merged into one Events module; Reminders added as a source.
  - 2026-10-31: search term `q` with a wider 1,830-day range.
  - 2026-10-30: birthday source moved from Calendar into Identity, so Calendar references no module's data.
  - 2026-08-29: holidays can repeat annually and are expanded by the holiday source.
  - 2026-08-19: leave type masked for other people.
  - 2026-07: events carry creator and participants; leave shown per day with portion.

## Open questions

- `04-modules.md` documents the route as `GET /?from=&to=&sources=` without `q`, and calls Leave the "first contributor" with holidays and training as future work. The `ICalendarEventSource` doc comment and the `GetCalendar` summary ("Leave today; more later") are equally stale; five sources are live.
- `gma_mobile/docs/features/calendar.md` says Calendar was "mis-documented elsewhere as a `/ping` scaffold" and that this is being corrected. `04-modules.md` now marks Calendar implemented; check whether any other doc still says scaffolded.
- The mobile palette still reserves a `meeting` colour (`chart5`). Meetings were merged into Events on 2026-11-03, so the backend should no longer emit a `meeting` source. Is the mobile entry dead?
- `05-api-reference.md` says a calendar failure is a `500` (no degrade) only indirectly, through the Dashboard team-board text. Whether this is a deliberate choice for Calendar is not stated.
- The 2026-08-19 changelog says birthday greetings come from "the Calendar module's own source"; since 2026-10-30 that source lives in Identity.

## Source docs

- `gma-api/docs/04-modules.md` — Calendar section (aggregator technique)
- `gma-api/docs/05-api-reference.md` — "Calendar" section with `q`, range caps and per-source `data` keys
- `gma-api/docs/01-overview.md` — feature module table
- `gma-api/docs/CHANGELOG.md` — entries dated 2026-11-06, 2026-11-03, 2026-10-31, 2026-10-30, 2026-08-29, 2026-08-19, 2026-07 (two Calendar entries)
- `gma-api/src/Modules/GMA.Modules.Calendar/Features/GetCalendar.cs` — validation, merge, search
- `gma-api/src/GMA.Contracts/Calendar/ICalendarEventSource.cs` — port and `CalendarEvent` record
- `gma-api/src/Modules/GMA.Modules.Leave/LeaveCalendarSource.cs` — leave masking
- `gma_mobile/docs/features/calendar.md` — mobile calendar slice

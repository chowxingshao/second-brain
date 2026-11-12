---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Events

Calendar events modelled on Apple Calendar: timed or all-day, repeating, with invitees and RSVP,
per-person alerts, a URL, notes, attachments and a discussion thread. Anyone can create one; an event
with no invitees is a personal event, and only the organizer and invitees can see it.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Calendar]] · [[GMA Module - Reminders]] · [[GMA Module - Notifications]] · [[GMA Module - Dashboard]] · [[GMA Module - Media]] · [[GMA Module - Department]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who |
| --- | --- |
| Create an event (personal or with invitees) | Any user |
| Invite individuals, whole departments or everyone | Organizer |
| Edit an event, one occurrence, or this-and-following | Organizer |
| Cancel an event or occurrence | Organizer |
| Accept or decline (event-wide or one occurrence) | Invitee |
| Set my own alerts (at most two) | Any participant |
| List my events (organized or invited), view detail | Participants |
| Post, edit, delete discussion notes | Participants (edit: author; delete: author or organizer) |
| Attach or remove event-level files | Participants (remove: uploader or organizer) |
| View my schedule, a colleague's schedule, multi-user free/busy | Any user (titles masked to "Busy" unless the caller participates) |

## Domain rules

- `EventStatus`: `Scheduled` ↔ `Cancelled` only. A cancelled event is read-only: notes and files stay
  visible but nothing can be added or removed. Past events stay writable so minutes can be added
  afterwards. Past dates are allowed on create.
- `InviteStatus`: `Pending`, `Accepted`, `Declined`.
- **All-day** events are stored on midnights with an exclusive end (10–12 Nov is stored
  10 Nov 00:00 to 13 Nov 00:00). An end at 23:59 of the last day is rounded up; an end equal to the
  start means one day. All-day events never make anyone busy.
- **Recurrence** is one row carrying a rule (`frequency` Daily/Weekly/Monthly, `interval`,
  `byWeekDays`, `until` or `count`); occurrences are expanded on read. Per-occurrence changes are
  stored as `EventOccurrenceException` rows.
- **Edit scope** (`EventEditScope`): `Occurrence` (marks one occurrence overridden so series-wide edits
  skip it), `ThisAndFollowing` (splits the series; the tail keeps the original `until` or the
  remaining `count`), `All`. Cancel uses the same scopes: one occurrence writes an exception,
  this-and-following ends the rule early, all cancels the row.
- **Bulk invites**: `inviteDepartmentIds` and `inviteEveryone` are expanded to individual active users
  at save time, organizer excluded. On edit, a blank `inviteeIds` leaves the roster untouched; bulk
  picks without `inviteeIds` add to it; `clearInvitees` empties it.
- **Alerts** are per person: at most two offsets, 0 to 20160 minutes (14 days), deduplicated. Offsets
  count back from the occurrence start, or from 09:00 on the start date for all-day events. A
  background minute ticker fires `event.alert` pushes; anyone who declined is skipped. A dedup key per
  occurrence start prevents repeats after a restart, while a moved occurrence alerts again.
- **Mandatory events** (`isMandatory`, added 2026-11-10): everyone on the roster plus the organizer is
  alerted with the organizer's offsets, or once at the event time (09:00 for all-day) when the
  organizer set none, on top of their own alerts. Declining is still allowed but no longer silences
  alerts or `event.rescheduled` notices. On update the flag is event-wide whatever the scope.
- **Limits**: title required ≤ 256; description ≤ 4000; location ≤ 256 (free text); URL absolute
  http/https ≤ 1024; files are images and documents up to 25 MB; discussion note body ≤ 8000.
- **Discussion notes** hang off the event, not an occurrence, so a series shares one thread. A note
  may be text, files, or both, but not empty. Files posted in a note go only with that note.
- **Notifications**: `event.invited` (Accept / Decline actions, subject `event-invite`),
  `event.cancelled`, `event.rescheduled` (roster invitees only), `event.removed`, `event.response`,
  `event.note`, and push-only `event.alert` (High, deep link `/events/{id}?occurrence=…`). Data key
  `eventId`.
- **Contributions to other modules**: `EventCalendarSource` (calendar entries with `eventId`,
  `isAllDay`, `location`, `url`, participants), `EventFeedSource` (Home feed: starting within 2 hours,
  RSVP pending with inline Accept/Decline), `EventNextWidgetSource` (the `event.next` dashboard tile).

## API

Base route: `/api/v1/events`. All endpoints need authentication; the organizer, participant and
invitee rules are enforced per event.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/` | Any user | Multipart create → `201 { id }` |
| GET | `/` | Any user | Cursor list of my events (`search`, `sort=startsOn`, `status`, date filters) |
| GET | `/{id}?occurrence=` | Participant | `EventDetailDto` with invitees, media, `noteCount`, `myAlertOffsets` |
| PUT | `/{id}?scope=&occurrence=` | Organizer | Multipart update; adds `removeMediaIds`, `clearRecurrence`, `clearInvitees` |
| PUT | `/{id}/alerts` | Participant | `{ offsets: [...] }` replaces the caller's alerts |
| POST | `/{id}/cancel?scope=&occurrence=` | Organizer | Cancel |
| POST | `/{id}/respond?occurrence=` | Invitee | `{ response: "accept" \| "decline" }` |
| GET | `/{id}/notes` | Participant | Discussion thread |
| POST | `/{id}/notes` | Participant | Multipart note (text and/or files) |
| PUT | `/{id}/notes/{noteId}` | Note author | Edit a note |
| DELETE | `/{id}/notes/{noteId}` | Author or organizer | Delete a note with its files |
| POST | `/{id}/attachments` | Participant | Attach event-level files |
| DELETE | `/{id}/attachments/{mediaId}` | Uploader or organizer | Remove an event-level file |
| GET | `/schedule/me` | Any user | My schedule |
| GET | `/schedule/{userId}` | Any user | A colleague's schedule (titles masked unless I participate) |
| GET | `/schedule/availability?userIds=&from=&to=` | Any user | Multi-user free/busy grid |

Create fields: `title`, `description?`, `startsOn`, `endsOn`, `isAllDay?`, `location?`, `url?`,
`inviteeIds?` (CSV), `inviteDepartmentIds?` (CSV), `inviteEveryone?`, `alertOffsets?` (CSV, caller's
own), `isMandatory?`, repeat fields, `files`.

## Data

Schema `event`.

| Table | Entity | Notable fields |
| --- | --- | --- |
| `events` | `Event` | Title, description, start/end, `IsAllDay`, `Location`, `Url`, `IsMandatory`, status, recurrence rule, organizer |
| `event_invitations` | `EventInvitation` | Roster rows (`OccurrenceStart` null) and per-occurrence answers |
| `event_occurrence_exceptions` | `EventOccurrenceException` | Per-occurrence overrides and cancellations |
| `event_alerts` | `EventAlert` | Per-person offsets |
| `event_media` | `EventMedia` | Media id, uploader, upload time, optional note id |
| `event_notes` | `EventNote` | Discussion posts |

`RecurrenceRule` and its expander live in the shared kernel (`GMA.SharedKernel.Scheduling`) and are
also used by Reminders.

## Mobile

Slice `lib/features/event` (absorbed the old `features/meeting`).

- Screens: `EventsScreen` (search; Upcoming / Invitations / Past behind a filter button),
  `EventDetailScreen`, `EventFormScreen` (create and edit, full-screen dialog), `showEventSheet` (the
  calendar's tall detail sheet). `EventDetailsView` is the one shared details body.
- "Upcoming" cannot be filtered server-side because a series row keeps its first occurrence's dates;
  the controller pages through `GET /events` (up to five pages) and filters locally.
- The client never computes occurrence dates; it shows a recurrence summary.
- Alerts are sent with the form only on create; later changes go through `PUT /events/{id}/alerts`.
- The invitee picker is a bottom sheet with an "Everyone" switch and department chips, using the
  identity slice's `UserPickerList`.
- `byWeekDays` goes out as a CSV of .NET `DayOfWeek` integers (reminders send weekday names).
- Mandatory events show a "Mandatory" line; invitees see that declining keeps the alerts.
- Notification actions: `event.invited` Accept/Decline call `POST /events/{id}/respond`.
- No RBAC gate on creation; edit and cancel show only when `isOrganizer` and the event is scheduled.

## Status and gaps

- Implemented on API and mobile.
- 2026-11-03: Meetings merged into Events under `/api/v1/events`; public sign-up events, capacity and
  the `Event.Manage` policy removed. First start wiped old meeting and sign-up data (approved).
- 2026-11-06: venues removed; `location` is free text only and there is no room double-booking check.
- 2026-11-10: mandatory events; the legacy wipe moved into `PrepareDatabaseAsync` so the CI/CD
  `--migrate` path runs it. The first production deploy deletes all pre-unification events and meetings.

## Open questions

- The 2026-11-10 changelog entry says `isMandatory` was added to `MyEventDto` "(`GET /events/mine`)".
  No `/events/mine` route exists; the list is `GET /events`.
- `01-overview.md` still describes Events as "Company events + sign-ups", removed on 2026-11-03.
- The `CancelEvent` slice comment still talks about freeing a venue slot, though venues were removed
  on 2026-11-06.
- `05-api-reference.md` does not document the individual notes and attachments routes or their
  permission rules; they come from source and the 2026-09-08 meeting-notes changelog entry.
- The 2026-11-03 entry says Availability reports timed events as `InMeeting`; the Availability module
  was removed on 2026-11-06, so that statement no longer applies.

## Source docs

- `gma-api/docs/05-api-reference.md` — Events section
- `gma-api/docs/04-modules.md` — status table row
- `gma-api/docs/CHANGELOG.md` — 2026-11-03, 2026-11-06, 2026-11-10 entries; 2026-09-08 and 2026-09-09 meeting-notes entries
- `gma-api/src/Modules/GMA.Modules.Event/` — `Domain/Enums.cs`, `Domain/EventAlert.cs`, `Features/` (incl. `EventAccess.cs`, `EventAlertService.cs`, `CancelEvent.cs`)
- `gma_mobile/docs/features/event.md` — mobile slice

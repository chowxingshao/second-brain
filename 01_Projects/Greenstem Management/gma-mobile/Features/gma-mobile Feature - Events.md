---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Events

The `gma-mobile` side of the Events module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Events]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Events]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Events]]

Last checked against source: 2026-11-12

## Implementation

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

## Source docs

- [docs/features/event.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/event.md) — mobile slice

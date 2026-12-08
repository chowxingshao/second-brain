---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Reminders

The `gma-mobile` side of the Reminders module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Reminders]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Reminders]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Reminders]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/reminder`.

- Screens: `RemindersScreen` (open reminders grouped Overdue / Today / Upcoming / No date, plus a
  Completed list behind an Open | Completed toggle), `ReminderFormScreen` (create, edit, delete),
  `showReminderSheet` (calendar detail sheet) and `ReminderDetailsScreen` (page view for a reminder
  someone else shared).
- The open list loads whole (pages of 100, at most ten) and sorts by due date with undated last; the
  completed list pages by `-completedOn`.
- The checkbox is optimistic: the row leaves immediately and a repeating one returns at its new date
  from the server response.
- The form always sends the whole `assigneeIds` set and `autoComplete`. Repeat and auto-complete are
  disabled until a date is set.
- Route `/reminders/:id` opens the form for the owner and the read-only details page for anyone else,
  so a notification deep link never offers edits a recipient cannot make.
- The assignee picker reuses the identity slice's `UserPickerList` (caller hidden); the repeat editor
  is the shared `RecurrenceRule` / `AppRepeatRow`.
- Every change invalidates `calendarYearProvider` so the calendar refreshes.

## Status and gaps

- Implemented on API and mobile.

## Source docs

- [docs/features/reminder.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/reminder.md) — mobile slice

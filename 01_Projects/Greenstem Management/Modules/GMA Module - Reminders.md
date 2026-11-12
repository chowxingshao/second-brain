---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Reminders

Personal to-dos modelled on Apple Reminders: a title, notes, a link, an optional due date and time, an
urgent flag and a repeat rule. The creator can share a reminder with colleagues as one shared to-do and
can let it complete itself once past due. Any signed-in employee uses it.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Events]] · [[GMA Module - Calendar]] · [[GMA Module - Notifications]] · [[GMA Module - Dashboard]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who |
| --- | --- |
| Create a reminder, optionally shared | Any user (becomes the owner) |
| Edit or delete a reminder | Owner only |
| List my reminders (owned and shared with me), open or completed | Owner and assignees |
| View one reminder | Owner and assignees |
| Complete a reminder (for everyone) | Owner or any assignee |
| Reopen a completed reminder | Owner or any assignee |
| Receive a due alert with a Complete button | Owner and every assignee |

Anyone else gets `404`. An assignee calling edit or delete gets `403 Reminder.NotOwner`.

## Domain rules

- **Due date**: optional. `dueHasTime: false` stores the date at midnight; such reminders alert at
  09:00. A repeat and auto-complete each require a due date (`Reminder.RepeatNeedsDate`,
  `Reminder.AutoCompleteNeedsDate`).
- **Repeating** reminders are one row whose `DueOn` moves. Completing one advances it to the next
  occurrence and leaves it open; a `count` goes down by one per completion, and when the rule runs out
  the reminder closes for good. The rule re-anchors at each due date, so "monthly on the 31st" settles
  on the shorter month's last day after passing through one.
- **Sharing** (added 2026-11-07): `assigneeIds`, at most 100, each must exist
  (`400 Reminder.AssigneeNotFound`); the owner is dropped if listed. It stays one to-do; whoever
  completes it completes it for all and `completedBy` records who. On update, an absent or null
  `assigneeIds` leaves the list unchanged and `[]` un-shares it.
- **Auto-complete** (added 2026-11-07): the reminder completes itself at `dueOn` when timed, or at the
  next midnight when date-only; a repeating one advances instead. A ticker checks every minute and is
  not windowed, so a server that was down catches up. Reopening an auto-complete reminder that is
  already past due switches auto-complete off, otherwise it would close again a minute later.
- **Overdue** is computed by the server (`isOverdue`) so lists match when the alert fires.
- Complete on an already-completed reminder is `409 Reminder.AlreadyCompleted`; reopen on an open one
  is `409 Reminder.NotCompleted`.
- **Limits**: title ≤ 256, notes ≤ 4000, URL absolute http/https ≤ 1024.
- **Notifications**: `reminder.due` at the due time to the owner and every assignee (High when urgent;
  sender is the owner for assignees) with a `complete` action (subject `reminder-due`). A timed
  auto-complete reminder gets no action because it closes that minute. `reminder.assigned` goes to
  newly added assignees. Deep link `/reminders/{id}`.
- **Contributions**: `ReminderCalendarSource` puts open dated reminders on the calendar as
  `source: "reminder"`; `ReminderDueFeedSource` adds open reminders alerting before the end of today to
  the Home feed (overdue or urgent rank High, with a Complete command).

## API

Base route: `/api/v1/reminders`. All endpoints need authentication; owner and assignee rules are
enforced per reminder.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/?status=open\|completed&from=&to=` | Any user | Cursor list of owned and shared reminders; `search`, `sort=dueOn\|completedOn\|createdOn` |
| GET | `/{id}` | Owner, assignee | One `ReminderDto` (what the notification deep link opens) |
| POST | `/` | Any user | Create → `201 ReminderDto` |
| PUT | `/{id}` | Owner | Replace every editable field → `200 ReminderDto` |
| DELETE | `/{id}` | Owner | Delete → `204` |
| POST | `/{id}/complete` | Owner, assignee | Complete, or advance a repeating one |
| POST | `/{id}/reopen` | Owner, assignee | Reopen |

Body (JSON): `title`, `notes`, `url`, `dueOn`, `dueHasTime`, `isUrgent`, `recurrence` (`frequency`,
`interval`, `byWeekDays`, `until`, `count`), `assigneeIds`, `autoComplete`.

`ReminderDto`: `id`, `title`, `notes`, `url`, `dueOn`, `dueHasTime`, `isUrgent`, `recurrence`,
`isOverdue`, `isCompleted`, `completedOn`, `createdOn`, `autoComplete`, `isOwner`, `owner`,
`assignees[]` (never includes the owner), `completedBy?` (null when open or self-completed). People are
`{ id, displayName, profilePictureUrl? }`.

## Data

Schema `reminder`.

| Table | Entity | Notable fields |
| --- | --- | --- |
| `reminders` | `Reminder` | `OwnerId`, `Title`, `Notes`, `Url`, `DueOn`, `DueHasTime`, `IsUrgent`, `AutoComplete`, recurrence rule, `CompletedOn`, `CompletedById` |
| `reminder_assignees` | `ReminderAssignee` | Key `ReminderId + UserId`, cascade delete, index on `UserId` |

Migrations: `InitReminders` (2026-11-03), `ShareAndAutoCompleteReminders` (2026-11-07).

## Mobile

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
- 2026-11-03: module created with the unified Events work.
- 2026-11-07: sharing, auto-complete, `GET /{id}`, widened visibility for assignees.

## Open questions

- The Reminder module lives at `gma-api/src/GMA.Modules.Reminder/`, not under `src/Modules/` like the
  other feature modules. An empty `src/Modules/GMA.Modules.Reminder/` (build output only) also exists.
  Intentional?
- `04-modules.md` lists Reminders only in its status table; there is no Reminders section with use
  cases and domain notes.
- The `ReminderDueFeedSource` code comment says reminders are "private to the owner", but the
  2026-11-07 changelog says the Home feed now includes reminders shared with the caller. The comment
  looks stale; behaviour not verified.

## Source docs

- `gma-api/docs/05-api-reference.md` — Reminders section, `ReminderDto`, notifications
- `gma-api/docs/04-modules.md` — status table row
- `gma-api/docs/CHANGELOG.md` — 2026-11-03 and 2026-11-07 entries
- `gma-api/src/GMA.Modules.Reminder/` — `Domain/Reminder.cs`, `Features/`, `ReminderCalendarSource.cs`, `ReminderDueFeedSource.cs`, `ReminderPolicies.cs`
- `gma_mobile/docs/features/reminder.md` — mobile slice

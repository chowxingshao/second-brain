---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Reminders

The `gma-web` side of the Reminders module: a to-do list for the signed-in user, made of their own reminders and ones colleagues shared with them. Staff add, edit, tick off, reopen and delete reminders on one page. What the module does, its business rules, endpoints and data are in [[gma-api Module - Reminders]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Reminders]] · [[gma-mobile Feature - Reminders]] · [[gma-web Feature - Calendar]] · [[gma-web Feature - Events]] · [[gma-web Feature - Chat]] · [[gma-web Feature - Walkthrough]] · [[gma-web - Architecture]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/reminders/` (`api.ts`, `ReminderDialog.tsx`) and the page `src/app/(app)/reminders/page.tsx`. Bodies are JSON, unlike Events. `features/reminders/api.ts` borrows the recurrence types from [[gma-web Feature - Events]].

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/reminders` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Reminders is in `EMPLOYEE_NAV_ITEMS` for everyone |

- There is no admin route and no `/reminders/[id]` page. A reminder has no page of its own.
- Role never enters the feature. The row's `isOwner` flag decides the controls: only the owner sees Edit and Delete (the API would answer `403` to an assignee). Owner and assignees can complete and reopen.

### The page

- **Tabs**: Open and Completed (`SegmentedTabs`), one query per status.
- **Open list**: grouped Overdue, Today, Upcoming, No date (`reminderGroup`). `isOverdue` comes from the server and is never recomputed, so the grouping agrees with the push alerts. Each group is sorted in the browser (soonest first, urgent first on ties; undated newest first), because the server's cursor order is keyset-based.
- **Completed list**: newest completion first, with Reopen on each row. Edit is hidden for a completed reminder; Delete is not.
- **Row**:
  - A round checkbox completes it. For a repeating reminder it moves to its next date and stays open, and the label says so.
  - Badges: Urgent, "From <name>" when someone else owns it.
  - "N people" with a hover list when shared. A done row says who finished it, or "automatically".
  - Repeat summary (`describeReminderRepeat`), "Completes automatically", and the link (shown only when `safeUrl` passes).
  - Completing and reopening are not optimistic; the row waits for the refetch.
- **Delete** asks first (`DeleteReminderDialog`) and warns that future repeats go too. There is no undo.
- **Paging**: lists load 100 at a time with a "Load more" button.

### `ReminderDialog`

- Title (256), notes (4000), URL (1024, http or https), a Date switch and a Time switch, Urgent, repeat, auto-complete and share-with.
- A repeat and auto-complete both need a date, so their controls appear or enable only once a date is set. A date-only reminder sends midnight with `dueHasTime: false`.
- Repeat: Never, Daily, Weekly, Monthly, an interval, weekday buttons (none ticked means the due date's own weekday) and an end by never, date or count. Weekdays are sent as names, unlike Events, which sends integers.
- Share-with uses `MemberPicker` from [[gma-web Feature - Chat]]. The list is sent whole on every save, so `[]` un-shares.
- Only the owner reaches the dialog for an existing reminder.

### Data hooks and query keys

All in `features/reminders/api.ts`. Keys: `['reminders','list','open'|'completed']`.

| Hook | Notes |
| --- | --- |
| `useReminders(status)` | Infinite, `limit: 100`, sorted by `dueOn` (open) or `-completedOn` (completed). Each item goes through `withSharingDefaults`, which treats a missing sharing field as "personal, mine" |
| `useCreateReminder`, `useUpdateReminder`, `useDeleteReminder`, `useCompleteReminder`, `useReopenReminder` | Each invalidates both `['reminders']` and `['calendar']`, because open dated reminders appear on the calendar |

- No polling and no realtime channel (30 s `staleTime`, no refetch on window focus).
- `useCompleteReminder` is also used outside the page: `notification-card.tsx` completes a `reminder-due` notification inline from the bell ([[gma-web Feature - Notifications]]).
- The calendar links a reminder chip to this page ([[gma-web Feature - Calendar]]).

### Notifications and tour

- `resolveDeepLink` and the service worker's `mapDeepLink` send every `/reminders/...` link to `/reminders`. That covers `reminder.due` and `reminder.assigned`, whose API deep link is `/reminders/{id}` ([[gma-api Module - Reminders]]).
- Tour `web.reminders.v2` ([[gma-web Feature - Walkthrough]]) anchors on the sidebar item, the New button, the tabs and the first open row's checkbox.

## Open questions

- [[gma-mobile Feature - Reminders]] opens a read-only details page for a reminder shared by someone else (`/reminders/:id`). The web has no such page: a notification for a shared reminder lands on the list, where the row shows the same facts and the checkbox.
- The mobile checkbox is optimistic and the web's is not, so a tick can feel slower on the web.
- [[gma-api Module - Reminders]] and [[gma-mobile Feature - Reminders]] say nothing about the web, or call it out of scope; this note now covers it.
- Weekly repeats go out as weekday names here and as integers in Events. [[gma-mobile Feature - Events]] says mobile sends integers for events and names for reminders, so the web matches mobile on both. [[gma-api Module - Events]] and [[gma-api Module - Reminders]] do not state either format.

## Source docs

- [src/features/reminders/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/reminders/api.ts) - types, hooks, grouping and label helpers
- [src/features/reminders/ReminderDialog.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/reminders/ReminderDialog.tsx) - create and edit
- [src/app/(app)/reminders/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/reminders/page.tsx) - the page, rows and delete dialog
- [src/features/notifications/notification-card.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notifications/notification-card.tsx) - inline complete from a notification
- [src/features/notifications/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notifications/api.ts) - `resolveDeepLink`
- [src/features/walkthrough/tours/reminders.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/reminders.ts) - the reminders tour

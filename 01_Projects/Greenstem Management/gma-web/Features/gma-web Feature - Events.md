---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Events

The `gma-web` side of the Events module: staff keep a list of the events they organize or are invited to, create and duplicate events, answer invites, and open a full page per event with its overview, a notes-and-files workspace and the attendee roster. What the module does, its business rules, endpoints and data are in [[gma-api Module - Events]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Events]] · [[gma-mobile Feature - Events]] · [[gma-web Feature - Calendar]] · [[gma-web Feature - Walkthrough]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/events/` (`api.ts`, `event-utils.ts`, `EventDialog.tsx`, `components/`). `features/events/api.ts` also exports the recurrence types that [[gma-web Feature - Reminders]] reuses. `features/media` is not used: files go straight into multipart bodies, and attachment links go through `resolveMediaUrl` from `src/lib/media.ts`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/events` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Events is in `EMPLOYEE_NAV_ITEMS` for everyone |
| `/events/[id]` | Participants of that event | The same gate lets any user in; the API answers `403 Event.NotParticipant` to everyone else and the page turns that into "You're not part of this event" |

- There is no admin route for events. Admins use the same pages as everyone else.
- Role never enters the feature. The only conditions are per event: `isOrganizer` (Edit, Cancel event) and `myResponse` (RSVP buttons).
- Edit and cancel are hidden once `status` is `Cancelled`. Notes and files turn read-only (`readOnly`), and the page warns that they are read-only.

### Events list (`/events`)

- **Data**: `useMyEvents(search)` reads `GET /events` as an infinite query. The search box is debounced and sent to the server; everything else is client-side.
- **Tabs** (`matchesTab` in `event-utils.ts`): Upcoming, RSVP (pending invites not yet over, never for the organizer), Mine (organizer), Past (ended or cancelled). Counts are worked out over the pages loaded so far, so they can understate until "Load more" is pressed. The button is hidden in the Week view.
- **Grouping**: Today, Next 7 days, Later, Past. A repeating event is one row anchored at its first occurrence, so rows are placed by `nextOccurrenceStart` (`displayWindow`).
- **Stats strip** (`EventStats`): the next event with a live countdown (30 s timer), plus counts for Upcoming, Awaiting your RSVP and You organize.
- **Week view** (`EventWeekView`): a Monday-first grid fed by `GET /events/schedule/me`, not by the list. Only the schedule endpoint expands a repeating event into occurrences. Slots link to `/events/{id}?occurrence=...`.
- **Row** (`EventRow`):
  - A pending invite shows inline Accept and Decline.
  - Everyone gets a menu with Open link, Copy link, Add to calendar, Duplicate. The organizer also gets Edit.
  - "Add to calendar" builds one `.ics` event in the browser (`toIcs`). It leaves out any `RRULE` on purpose, because occurrences can be moved or overridden.
- **Create, edit, duplicate** all use `EventDialog`. Edit and duplicate first fetch the full detail (`EditFromList`, `DuplicateFromList`) because list rows lack invitees and attachments. A create goes to the new event's page.

### `EventDialog`

- **Fields**: title, description, all-day or timed, start and end, location (free text, 256), URL (http or https only, 1024), up to two personal alerts, the Mandatory toggle, invitees, files and recurrence.
- **Invitees**: `MemberPicker` (the chat component) for people, a department multi-select and an "Everyone" switch. In edit mode department picks add to the roster, and `clearInvitees` is sent only when everything is emptied, because a blank `inviteeIds` means "leave unchanged".
- **Busy check**: `useAvailability` calls `GET /events/schedule/availability` for the chosen invitees and times, and the dialog lists who is already busy. It is a heads-up only; saving is never blocked. All-day events skip it.
- **Recurrence**: frequency, interval, weekdays, and end by count or by date. The form keeps `until` and `count` separate, so editing a title never rewrites a "ends on a date" series into "repeat 8 times". Turning repeat off on an edit sends `clearRecurrence`.
- **Edit scope**: `SeriesScopePicker` (This event, This and later, The whole series) appears only when the event is repeating and the page was opened with `?occurrence=`. Without an occurrence the edit is the whole series, and the dialog says so.
- **Duplicate**: `template` seeds the form but never the files or the scope. The caller becomes organizer, so the old roster is rewritten: the caller is dropped and the original organizer is added as an invitee.
- **Alerts on edit**: sent with the form only when changed; an emptied list goes through `PUT /events/{id}/alerts`.

### Event page (`/events/[id]`)

- **Header**: badges (Cancelled, Mandatory, Organizer, Going or Not going, Repeating), the recurrence summary or the time, Open link. The organizer gets Edit and Cancel event. An invitee gets Accept and Decline, or "Change response" once answered.
- **Cancel** always sends scope `All`. The page asks "Cancel the whole repeating event?" for a repeating one. Cancelling one occurrence or "this and later" is not offered, although `useCancelEvent` accepts a scope.
- **Tabs**: Overview, Notes & Files, Attendees. The tab lives in React state and the URL is mirrored with `history.replaceState`, not `router.replace`, so switching does not trigger a page view-transition. Opened panels stay mounted (a half-typed note survives a trip to Overview). The old `?tab=notes` and `?tab=files` values still work as aliases for the merged tab, because the API's note notifications deep-link to them.
- **Overview**: description, time, place, link, organizer, `EventAlertsControl` (each participant sets their own alerts; presets from "At start" to "1 week before", at most two) and a Mandatory banner worded for organizer or invitee.
- **Notes & Files** (`EventWorkspace`): files on top, thread below.
  - `EventFiles`: event-level files with upload. A chip shows a remove button only when the API says `canRemove`.
  - `EventNotes`: oldest first, text (8000) and files, with pasted screenshots staged as thumbnails. A note may be only files. Edit and delete buttons follow the per-note `canEdit` and `canDelete` that the server sends, so the web never works out who the author is.
  - The two halves are independent. Files posted inside a note belong to that note.
  - No size or type check runs in the browser; the API's limits come back as an error.
- **Attendees** (`EventAttendees`): organizer first, then invitees with their answer; links to [[gma-web Feature - People]].
- `?occurrence=` is read once into state and opens that occurrence with its own (possibly moved) values. Week-view links, calendar chips and the `event.alert` push all use it.

### Data hooks and query keys

All in `features/events/api.ts`. Keys: `['events','list',search]`, `['events','detail',id,occurrence]`, `['events','notes',id]`, `['events','schedule','me',from,to]`, `['events','schedule','availability',ids,from,to]`.

| Hook | Notes |
| --- | --- |
| `useMyEvents`, `useEvent`, `useEventNotes` | `useEvent` does not retry a 403 or 404. Retrying would pause while the tab is hidden and leave the page on its skeleton |
| `useCreateEvent`, `useUpdateEvent` | Multipart (`postForm`, `putForm`); both invalidate the whole `['events']` tree |
| `useCancelEvent`, `useRespondToEvent`, `useSetEventAlerts` | Alerts invalidate the detail and the list, nothing else |
| `useAddEventNote`, `useUpdateEventNote`, `useDeleteEventNote`, `useAddEventAttachments`, `useRemoveEventAttachment` | Invalidate the notes thread and the detail (`noteCount`, `media`) but not the list. `mutateAsync` resolves after both refetches |
| `useMySchedule`, `useAvailability` | Week view and the busy check |

- No polling and no realtime channel. Data refreshes on navigation (30 s `staleTime`) and after a mutation; window-focus refetch is off app-wide. Pushes and the notification bell bring news ([[gma-web Feature - Notifications]]).
- A write does not refresh the calendar: nothing invalidates `['calendar']` after an event change ([[gma-web Feature - Calendar]]).

### Notifications and tours

- `resolveDeepLink` (and its copy in `public/firebase-messaging-sw.js`) lets `/events/{id}` through with its query, collapses deeper paths to `/events`, and rewrites the legacy `/meetings/{id}` to `/events/{id}`.
- Tours ([[gma-web Feature - Walkthrough]]): `web.events.v1` and `web.events.mandatory.v1` on `/events`, `web.event-detail.v1` on the event page. Hidden panels have zero-size anchors, so the detail tour targets the tab buttons.

### Gotchas

- **The `.ics` export is per occurrence and has no time zone.** It writes floating local times, which is what a time-zone-less event is.
- **`safeUrl`** drops any non-http(s) URL everywhere it would be opened, copied or exported, including rows written by older clients.
- **The calendar has no way to open an event dialog.** Calendar chips navigate to the event page; there is no popover.
- **"Upcoming" in the stats strip** counts every upcoming event, not only this week, despite the variable name.

## Open questions

- **Possible issue:** [[gma-api Module - Events]] lets an organizer cancel one occurrence, this-and-following or all (`scope`). The web event page always cancels the whole series (`scope: 'All'`), and `SeriesScopePicker` is only used by the edit dialog. [[gma-mobile Feature - Events]] does not say whether mobile offers scoped cancel. A user who wants to skip one meeting on the web has to edit it instead, or cancel everything.
- **Possible issue:** scoped edits on the web depend on `?occurrence=`. Editing from the list or from an event page opened without it always edits the whole series, so an organizer cannot move a single occurrence from the list. [[gma-api Module - Events]] describes the scopes without saying how a client picks the occurrence.
- [[gma-api Module - Events]] says the list endpoint supports `sort=startsOn`, `status` and date filters. The web uses none of them: tabs and grouping run on loaded pages, like [[gma-mobile Feature - Events]], so a user with many events can see a short Upcoming tab until they load more.
- [[gma-api Module - Events]] and [[gma-mobile Feature - Events]] both say web is out of scope or omit it; this note now covers it.
- The API note's file limit (25 MB) has no counterpart in the web UI.

## Source docs

- [src/features/events/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/api.ts) - types, hooks, query keys
- [src/features/events/event-utils.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/event-utils.ts) - tab and grouping logic, `.ics`, `safeUrl`; checked by [scripts/verify-events.mts](https://github.com/greenstem-web/gma-web/blob/22dbccf/scripts/verify-events.mts)
- [src/features/events/EventDialog.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/EventDialog.tsx) - create, edit, duplicate, scope picker
- [src/features/events/components/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/features/events/components) - [EventRow.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/components/EventRow.tsx), [EventWeekView.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/components/EventWeekView.tsx), [EventNotes.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/components/EventNotes.tsx), [EventFiles.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/components/EventFiles.tsx), [EventAlerts.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/events/components/EventAlerts.tsx)
- [src/app/(app)/events/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/events/page.tsx) and [src/app/(app)/events/[id]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/events/%5Bid%5D/page.tsx) - list and event page
- [src/features/notifications/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notifications/api.ts) - `resolveDeepLink`
- [docs/superpowers/specs/2026-09-08-meeting-notes-and-files-design.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/docs/superpowers/specs/2026-09-08-meeting-notes-and-files-design.md) - the design behind the notes thread and files, written before Meetings merged into Events (it uses the old `meetings` names)

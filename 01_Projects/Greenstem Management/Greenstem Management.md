---
created: 2026-11-11
status: active
tags: [project, greenstem, dotnet, flutter]
---

# Greenstem Management

GMA (Greenstem Management App) is Greenstem's internal HR app. Employees use it
for attendance, leave, payroll, announcements, handbook, events, forms, moments,
chat, reminders and tickets. It has a .NET backend API, a Flutter mobile app and a web portal.

Related: [[Work]] · [[Backend]] · [[Flutter]]

## Project Overview

**Added to vault**: 2026-11-11
**Started**: 2026-06-24 (first commit in both `gma-api` and `gma-mobile`)
**Target Completion**:
**Status**: Active, with commits landing daily as of 2026-11-11
**Repositories**:

- `gma-api` - https://github.com/greenstem-web/gma-api
- `gma-mobile` - https://github.com/greenstem-web/gma-mobile
- `gma-web` - https://github.com/greenstem-web/gma-web

**Scope of the notes**: all three repos, `gma-api`, `gma-mobile` and `gma-web`.

## Notes in this project

Notes are split by repository. Each repo folder holds notes about that repo
only. Anything that spans repos stays in this folder.

**Shared (this folder)**

- [[GMA - Decisions]] - dated log of design decisions and their reasons
- [[GMA - Glossary]] - domain and project terms
- [[GMA - Deployment and Release]] - how API and mobile releases are ordered
- [[GMA - Chat End-to-End Encryption]] - the chat encryption protocol shared
  by the server and the clients

**Per repository**

| Repo | Start here | What is there |
| --- | --- | --- |
| `gma-api` | [[gma-api]] | Stack and module list, architecture, auth and security, database, deployment, 24 module notes |
| `gma-mobile` | [[gma-mobile]] | Stack and conventions, architecture, UI and theme, release, 24 feature notes |
| `gma-web` | [[gma-web]] | Stack and conventions, architecture, auth and session, UI and theme, build and deployment, 23 feature notes |

## Context

- **Users**: Greenstem employees, a bounded base of hundreds to low thousands.
- **Team**: a single development team maintains all clients and the API.
- **Roles**: every feature is gated by the backend's RBAC roles, with
  Super-Admin for management functions.
- **Languages**: English, Bahasa Malaysia and Chinese on both API and mobile.

## Recent work

From the git history of both repos, 2026-11-10 to 2026-11-11:

- **Attendance location**: the API returns the clock-in GPS fix on each
  session, and mobile shows a pin with "Open in Maps". An impossible GPS fix is
  treated as no location.
- **Home header**: admins can set the Home header image, served from
  `/dashboard/hero-image`.
- **Holidays**: automatic replacement holidays.
- **Version guard**: the API answers outdated mobile builds with HTTP 426, and
  mobile shows an update nudge on Home plus an update-required dialog.
- **Events**: mandatory events alert every invitee.

## Objectives

<!-- Yours to fill in: what does done look like for this project? -->

- [ ]

## Success Criteria

<!-- How will we know this is complete? -->

## Progress Log

### 2026-11-11 - Note drafted from source

- Drafted from the READMEs, docs and git history of `gma-api` and `gma-mobile`.
- `gma-web` left out for now.

### 2026-11-12 - Full note set written

- Added 8 core notes and 25 module notes, checked against source code where
  the docs were thin or contradictory.
- Each note lists its own doc contradictions under "Open questions".

### 2026-11-13 - Notes split by repository

- Decision: every note about one repo lives in that repo's folder (`gma-api`,
  `gma-mobile`, `gma-web`). Only notes that span repos stay in the project
  folder. Reason: each repo's documentation has to stand on its own.
- The 25 module notes became 24 `gma-api Module` notes and 24
  `gma-mobile Feature` notes. Profile is mobile only. Engagement, removed,
  is API only.
- The deployment note was split into [[gma-api - Deployment]],
  [[gma-mobile - Release]] and the shared [[GMA - Deployment and Release]].
- Chat encryption moved to [[GMA - Chat End-to-End Encryption]].
- Gaps and open questions were divided by keyword. An item that mentions both
  sides appears in both notes.
- Store artwork beside the repos (`app-icon`, feature graphics) is no longer
  listed. Only repositories belong in the vault.

### 2026-12-08 - gma-web feature notes

- Wrote 23 `gma-web Feature` notes in `gma-web/Features/`, checked against
  `gma-web` at commit `22dbccf`, so the web folder matches `gma-mobile` in
  depth: four topic notes plus one note per feature.
- Calls made:
  - The `users` feature is named Identity, to match the API and mobile notes.
  - `features/notes` has no route and its only importer is the Moments page,
    so it is folded into [[gma-web Feature - Moments]]. There is no
    `gma-web Feature - Notes`.
  - `features/media` is documented in [[gma-web Feature - Forms]].
  - `home-hero`, `gif` and `preferences` are covered by
    [[gma-web Feature - Dashboard]], [[gma-web Feature - Chat]] and
    [[gma-web Feature - Profile]]. [[gma-web Feature - Walkthrough]] covers
    the guided tour.
  - Links were added back from the `gma-api Module` and `gma-mobile Feature`
    notes to their web counterparts.
- Topic-note corrections, each confirmed against the code:
  - [[gma-web - Auth and Session]]: sign-out now lists the chat-device revoke
    done by `signOut()` in `app-shell.tsx`, and the shorter sign-out after a
    password change, which calls `/api/bff/logout` directly (`profile/page.tsx`).
  - [[gma-web - Architecture]]: removed `hash-wasm` from chat crypto, since
    nothing in `src/` imports it, and noted it is only declared in
    `package.json`. Repointed its link to a Media feature note, which does not
    exist, to [[gma-web Feature - Forms]].
- Rewrote 3 stale "web out of scope" lines: [[gma-api Module - Chat]],
  [[gma-mobile Feature - Chat]] and the client-integration line in
  [[gma-api - Architecture]]. Each now points to the web note.
- The `gma-web` possible issues are collected below.

## Possible issues found while writing the notes

Found by reading code and docs, not by running anything. Confirm before acting.

- **Credentials not confirmed rotated**: the API docs still mark a SQL
  password, an SMTP password and the JWT signing key as "rotation required",
  and the mobile changelog says signing and store keys reached git history.
  No doc confirms rotation. See [[GMA - Deployment and Release]].
- **Leave approval**: no department scoping and no check against approving
  your own request, although the docs describe both. See
  [[gma-api Module - Leave]].
- **Leave entitlements** have no year, so nothing resets them annually.
- **Overtime auto clock-out**: a session starting after the schedule cutoff
  may fail to close and block the next clock-in. See
  [[gma-api Module - Attendance]].
- **Team board privacy**: it shows every colleague's leave type, against an
  earlier decision to hide it under PDPA. See [[gma-api Module - Dashboard]].
- **Saved login on mobile**: one doc says sign-out clears the saved email and
  password, another says nothing ever clears them. See
  [[gma-mobile - Architecture]].
- **Notes on mobile**: the `NotesRail` widget is not mounted anywhere, so
  users cannot reach notes. See [[gma-mobile Feature - Notes]].

**Web (`gma-web`)**, read from code at `22dbccf`:

- **Admin screens stricter or looser than the API**: web nav roles disagree
  with API policies in several places, so an Admin sees a page whose writes
  fail with 403 (or has no page at all):
  - `/admin/users` is open to Admins, but every write needs Super-Admin. See
    [[gma-web Feature - Identity]] and [[gma-web Feature - Office Location]].
  - `/admin/work-schedules` is open to Admins, but every call needs
    Super-Admin. See [[gma-web Feature - Work Schedule]].
  - `/admin/notifications` shows the compose form to Admins, but sending
    needs Super-Admin. See [[gma-web Feature - Notifications]].
  - `/admin/moments` offers delete on every row, but only the author or a
    Super-Admin may delete. See [[gma-web Feature - Moments]].
  - **Leave approval**: web treats `/admin/leave` as Super-Admin only, while
    the API lets Admins approve. An Admin can approve on the phone but has no
    web screen. `/admin/dashboard` also gets a 403 on its leave tiles and can
    show "0 approvals waiting". See [[gma-web Feature - Leave]].
  - Department Admins get no cancellation queue, because the ticket settings
    page is Super-Admin only. See [[gma-web Feature - Tickets]].
- **Attendance adjust clears on-call**: the adjust dialog never sends
  `isOnCall`, so adjusting a session on the web resets its on-call flag. See
  [[gma-web Feature - Attendance]].
- **Activity bulk limits**: bulk save and merge are capped at 50 in the API,
  but the web sends any number and the whole request fails. See
  [[gma-web Feature - Activity]].
- **Chat**:
  - Sign-out revokes the chat device but keeps the keys, and the API may then
    refuse the re-linked browser new Sender Keys. Confirm with a sign-out and
    sign-in test.
  - The composer does not enforce the 10-attachment cap, and a failed send
    has no retry. See [[gma-web Feature - Chat]].
- **Handbook**:
  - Editing on web forces `isPublished=true`, so it can publish drafts made
    elsewhere.
  - Notification taps for a new article open the list, not the article. See
    [[gma-web Feature - Handbook]].
- **Forms**:
  - The document template uploads with a `Document` category the API does not
    have, so it skips the upload limits.
  - A failed submit leaves orphan drafts, because the web never saves drafts.
    See [[gma-web Feature - Forms]].
- **Notification status labels**: the web knows 9 delivery statuses, the API
  has 11, so `SuppressedDuplicate` and `Expired` render an empty badge. See
  [[gma-web Feature - Notifications]].
- **Calendar**:
  - `/admin/calendar` shows only the caller's own view, the same as
    `/calendar`, and no menu entry leads to it.
  - Event changes do not refresh the calendar cache. See
    [[gma-web Feature - Calendar]].
- **Moment note privacy**: the dialog says only the author sees reactions
  and readers, but the API returns the lists to every caller. See
  [[gma-web Feature - Moments]].
- **Preferences save silently fails**: no error handling or rollback, so a
  failed save still shows "All changes saved". See
  [[gma-web Feature - Profile]].
- **Password change signs out with a shorter path**: it skips the push and
  chat-device clean-up. See [[gma-web Feature - Profile]].
- **Events**:
  - The event page always cancels the whole series.
  - Scoped edits need `?occurrence=`, so the list always edits the series.
    See [[gma-web Feature - Events]].
- **Walkthrough has no API note**: the API's `Walkthrough` module and its
  `/auth/me/walkthrough` routes are in no vault note, and the web docs' plan
  puts the data in Identity. See [[gma-web Feature - Walkthrough]].
- **Payroll**:
  - The delete-rule warning understates the effect: rules are read live, so
    closed periods change on re-run.
  - The web has no pay-profile screen, so profiles can only be set from the
    phone. See [[gma-web Feature - Payroll]].
- **Ticket key preview** ignores department prefix overrides; the server
  stamps the right key. See [[gma-web Feature - Tickets]].

## Open Questions

- Many `gma-api` docs (`01-overview`, `04-modules`, `05-api-reference`,
  `07-security-and-auth`) are behind the code: Auth and Engagement still
  listed, Activity, Notes, Reminders and Tickets missing, old routes and policy
  names. Refresh them, or treat the code and changelog as the source of truth?
- `pubspec.yaml` still has the default description "A new Flutter project."

## Next Actions

- [ ] Fill in Objectives, Success Criteria and Target Completion
- [ ] Triage the possible issues above
- [x] Write the `gma-web` notes

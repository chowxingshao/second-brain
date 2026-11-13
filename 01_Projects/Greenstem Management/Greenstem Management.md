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
**Started**: 2026-06-24 (first commit in both `gma-api` and `gma_mobile`)
**Target Completion**:
**Status**: Active, with commits landing daily as of 2026-11-11
**Repositories**:

- `gma-api` - https://github.com/greenstem-web/gma-api
- `gma-mobile` - https://github.com/greenstem-web/gma-mobile (local checkout folder: `gma_mobile`)
- `gma-web` - https://github.com/greenstem-web/gma-web

**Local folder**: `../Greenstem Management`, relative to the vault (not in git)
**Scope of the notes**: `gma-api` and `gma-mobile`. `gma-web` is not covered yet.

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
| `gma-web` | [[gma-web]] | Not documented yet |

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

- Drafted from the READMEs, docs and git history of `gma-api` and `gma_mobile`.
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

## Open Questions

- Many `gma-api` docs (`01-overview`, `04-modules`, `05-api-reference`,
  `07-security-and-auth`) are behind the code: Auth and Engagement still
  listed, Activity, Notes, Reminders and Tickets missing, old routes and policy
  names. Refresh them, or treat the code and changelog as the source of truth?
- `pubspec.yaml` still has the default description "A new Flutter project."

## Next Actions

- [ ] Fill in Objectives, Success Criteria and Target Completion
- [ ] Triage the possible issues above
- [ ] Write the `gma-web` notes

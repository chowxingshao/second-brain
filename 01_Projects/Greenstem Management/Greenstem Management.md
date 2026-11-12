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
- `gma_mobile` - https://github.com/greenstem-web/gma-mobile
- `gma-web` - https://github.com/greenstem-web/gma-web

**Local folder**: `../Greenstem Management`, relative to the vault (not in git)
**Scope of this note**: `gma-api` and `gma_mobile`. `gma-web` is not covered yet.

## Notes in this project

**How it is built**

- [[GMA - API Architecture]] - patterns, request lifecycle, shared kernel, adding a slice
- [[GMA - Auth and Security]] - tokens, sessions, roles, policies
- [[GMA - Database and Migrations]] - schema per module, EF Core workflow
- [[GMA - Mobile Architecture]] - layers, networking, persistence, sessions
- [[GMA - Mobile UI and Theme]] - theme tokens, widget catalogue, UI rules

**How it ships and why it is the way it is**

- [[GMA - Deployment and Release]] - API pipeline and runbook, mobile release
- [[GMA - Decisions]] - dated log of design decisions and their reasons
- [[GMA - Glossary]] - domain and project terms

**Platform modules**

[[GMA Module - Auth]] (part of Identity) · [[GMA Module - Identity]] ·
[[GMA Module - Department]] · [[GMA Module - Profile]] (mobile only) ·
[[GMA Module - Media]] · [[GMA Module - Notifications]]

**HR modules**

[[GMA Module - Leave]] · [[GMA Module - Attendance]] ·
[[GMA Module - Work Schedule]] · [[GMA Module - Office Location]] ·
[[GMA Module - Public Holidays]] · [[GMA Module - Payroll]] ·
[[GMA Module - Calendar]]

**Company life modules**

[[GMA Module - Dashboard]] · [[GMA Module - Announcements]] ·
[[GMA Module - Handbook]] · [[GMA Module - Forms]] · [[GMA Module - Events]] ·
[[GMA Module - Moments]] · [[GMA Module - Chat]] · [[GMA Module - Notes]] ·
[[GMA Module - Reminders]] · [[GMA Module - Tickets]] ·
[[GMA Module - Activity]] · [[GMA Module - Engagement]] (removed)

## Context

- **Users**: Greenstem employees, a bounded base of hundreds to low thousands.
- **Team**: a single development team maintains all clients and the API.
- **Roles**: every feature is gated by the backend's RBAC roles, with
  Super-Admin for management functions.
- **Languages**: English, Bahasa Malaysia and Chinese on both API and mobile.

## Components

| Folder | What it is | Covered here |
| --- | --- | --- |
| `gma-api` | ASP.NET Core backend API | Yes |
| `gma_mobile` | Flutter mobile app for staff | Yes |
| `gma-web` | Web portal | Not yet |
| `app-icon`, `feature-graphic*.png` | Store listing artwork (Android and iOS icons, feature graphics) | - |

## gma-api

**Stack**: ASP.NET Core on .NET 9, EF Core, SQL Server, MediatR.

**Architecture**: a modular monolith built from vertical slices with CQRS-lite.

- One deployable app, split into isolated modules that each own their data and
  database schema.
- One file per use case (endpoint, handler, response) under `Features/`.
- Modules never reference each other. Shared capabilities such as media,
  notifications and email are ports in `GMA.SharedKernel`, implemented by
  platform modules.
- Failures travel as `Result` / `Result<T>` instead of exceptions.
- Lists use cursor (keyset) pagination.

**Auth**: self-contained JWT with access tokens and rotating refresh tokens,
per-platform sessions, password reset and activation by OTP. No Entra or Azure
AD.

**Realtime**: SSE for live updates on web, FCM for mobile push, SMTP for email.

### Modules

Checked against the source code, not only the docs, on 2026-11-12. Several
`gma-api` docs are behind the code on the points marked below; each module
note has the detail.

Platform modules:

| Module | Purpose |
| --- | --- |
| Identity | Users, roles, profile. Also contains auth since 2026-09-10 (see [[GMA Module - Auth]]) |
| Department | Departments. Its own module with its own `department` schema |
| Media | Upload, storage and download of images, video and files |
| Notifications | In-app feed, push, email, device tokens |

Feature modules:

| Module | Purpose |
| --- | --- |
| Leave | Approval workflow, entitlements, attachments, per-day cancellation |
| Attendance | Clock in and out with multi-session days, office network or geofence on-site check, grace |
| WorkSchedule | Per-weekday working windows, breaks and grace |
| OfficeLocation | Office networks (CIDR) and geofences. Either one marks a clock-in as on-site |
| PublicHolidays | Public-holiday calendar, including automatic replacement holidays |
| Payroll | Pay profiles, pay rules, additional-pay calculation |
| Handbook | Categorised content with attachments and unread tracking |
| Forms | Form definitions and submissions |
| Announcements | Company-wide announcements pushed live |
| Calendar | Combines leave, holidays, events, reminders and birthdays |
| Dashboard | Server-ranked Home feed, team board and header image |
| Activity | Work activity feed at `/api/v1/activities`. Missing from the main API docs |
| Moments | Social feed of photos and videos with likes and comments |
| Events | Company events with invitees. Public sign-ups were removed on 2026-11-03 |
| Chat | Realtime group and direct messaging with end-to-end encryption |
| Notes | Short-lived notes with read receipts and reactions |
| Reminders | Personal and shared reminders |
| Tickets | Support tickets handled by departments |

Removed: Auth as a separate module (merged into Identity on 2026-09-10),
Engagement (removed on 2026-10-22) and the former Policies, Requests and
Training modules.

### Decisions and why

- **Modular monolith, not microservices**: the user base is bounded and one team
  maintains it, so the distributed-systems cost is not worth paying. Modules
  keep a clean extraction path if one outgrows the monolith.
- **No generic repository over EF Core**: slices query `DbContext` directly.
- **Rich domain modelling only where it earns it**: Leave uses DDD with the
  State pattern for its approval workflow. Simple modules such as
  PublicHolidays stay plain CRUD.

### Deployment

- GitHub Actions deploys to the on-prem Windows/IIS server on every push to the
  `Production` branch.
- The runner is self-hosted on the IIS server, because the app, SQL Server and
  uploaded media are on-prem.
- Steps: backup, migrate (`dotnet GMA.Api.dll --migrate`), deploy, health check
  on `/health/ready`, rollback on failure.

### Repo facts

- Working branch `main`, 260 commits, 5 authors.
- Docs in `gma-api/docs/`, numbered 01 to 10, plus changelog, deployment
  runbook and CI/CD architecture.

## gma_mobile

**Stack**: Flutter 3.41.6. App version 2.2.6+66 as of 2026-11-11.

| Concern | Choice |
| --- | --- |
| State management | Riverpod with code generation |
| Dependency injection | GetIt for services, Riverpod for state |
| Routing | go_router with auth-aware redirects |
| Networking | Dio with interceptors behind a `BaseApi` abstraction |
| Models | Freezed and json_serializable |
| Local persistence | Drift (SQLite), shared_preferences, secure storage |
| Errors | Sealed `AppException` and `Result<T>`, no thrown errors |
| Logging | Talker |
| Config | `.env` per flavor: dev, staging, prod |
| Lints | very_good_analysis |

**Structure**: `lib/app` (router, shell), `lib/core` (config, network, storage,
session, logging), `lib/shared` (design system and reusable widgets),
`lib/features` (one folder per feature with data, domain and presentation
layers), `lib/l10n`.

**Features**: 23 slices, each mirroring a backend module: activity,
announcement, attendance, auth, calendar, chat, dashboard, department, event,
form, handbook, identity, leave, moment, note, notification, office_location,
payroll, profile, public_holiday, reminder, ticket, work_schedule. New features
start from `lib/features/_template/`.

**UI conventions**:

- Screens use `AppScaffold` with its standard padding.
- Primary actions live in the app bar. No floating action buttons.
- List rows are feature-specific `*_card` widgets on `AppCard`.
- Status and type pills are `AppChip`.
- Dialogs are centred with `AppDialogLayout`.

### Release

- Pushing a `v*` tag builds a signed Android AAB and APK and an iOS IPA, and
  creates a GitHub Release.
- Production builds must pass `-t lib/main_prod.dart`. A plain build uses the
  dev flavor.
- Bump `version:` in `pubspec.yaml` first. The build number must increase for
  every store upload.

### Repo facts

- Working branch `main`, 604 commits, 3 authors.
- Docs in `gma_mobile/docs/`, numbered 01 to 15.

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

## Possible issues found while writing the notes

Found by reading code and docs, not by running anything. Confirm before acting.

- **Credentials not confirmed rotated**: the API docs still mark a SQL
  password, an SMTP password and the JWT signing key as "rotation required",
  and the mobile changelog says signing and store keys reached git history.
  No doc confirms rotation. See [[GMA - Deployment and Release]].
- **Leave approval**: no department scoping and no check against approving
  your own request, although the docs describe both. See
  [[GMA Module - Leave]].
- **Leave entitlements** have no year, so nothing resets them annually.
- **Overtime auto clock-out**: a session starting after the schedule cutoff
  may fail to close and block the next clock-in. See
  [[GMA Module - Attendance]].
- **Team board privacy**: it shows every colleague's leave type, against an
  earlier decision to hide it under PDPA. See [[GMA Module - Dashboard]].
- **Saved login on mobile**: one doc says sign-out clears the saved email and
  password, another says nothing ever clears them. See
  [[GMA - Mobile Architecture]].
- **Notes on mobile**: the `NotesRail` widget is not mounted anywhere, so
  users cannot reach notes. See [[GMA Module - Notes]].

## Open Questions

- Many `gma-api` docs (`01-overview`, `04-modules`, `05-api-reference`,
  `07-security-and-auth`) are behind the code: Auth and Engagement still
  listed, Activity, Notes, Reminders and Tickets missing, old routes and policy
  names. Refresh them, or treat the code and changelog as the source of truth?
- `pubspec.yaml` still has the default description "A new Flutter project."

## Next Actions

- [ ] Fill in Objectives, Success Criteria and Target Completion
- [ ] Triage the possible issues above
- [ ] Add `gma-web` to this note

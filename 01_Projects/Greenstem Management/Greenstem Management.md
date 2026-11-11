---
created: 2026-11-11
status: active
tags: [project, greenstem, dotnet, flutter]
---

# Greenstem Management

GMA (Greenstem Management App) is Greenstem's internal HR app. Employees use it
for attendance, leave, payroll, announcements, handbook, events, forms, moments
and chat. It has a .NET backend API, a Flutter mobile app and a web portal.

Related: [[Work]] · [[Backend]] · [[Flutter]]

## Project Overview

**Added to vault**: 2026-11-11
**Started**: 2026-06-24 (first commit in both `gma-api` and `gma_mobile`)
**Target Completion**:
**Status**: Active, with commits landing daily as of 2026-11-11
**Source folder**: `C:\Users\user\Desktop\JackyProject\Greenstem Management`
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

[[GMA Module - Auth]] · [[GMA Module - Identity]] · [[GMA Module - Department]] ·
[[GMA Module - Profile]] · [[GMA Module - Media]] · [[GMA Module - Notifications]]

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
[[GMA Module - Activity]] · [[GMA Module - Engagement]]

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

Platform modules:

| Module | Purpose |
| --- | --- |
| Auth | Login, refresh, logout, sessions, password reset, activation OTP |
| Identity | Users, roles, profile |
| Department | Departments |
| Media | Upload, storage and download of images, video and files |
| Notifications | In-app feed, push, email, device tokens |

Feature modules:

| Module | Purpose |
| --- | --- |
| Leave | Approval workflow, entitlements, attachments, per-day cancellation |
| Attendance | Clock in and out with multi-session days, office-network flag, grace |
| WorkSchedule | Per-weekday working windows, breaks and grace |
| OfficeLocation | Office networks (CIDR) and advisory geofence |
| PublicHolidays | Public-holiday calendar |
| Payroll | Pay profiles, pay rules, additional-pay calculation |
| Handbook | Categorised content with attachments and unread tracking |
| Forms | Form definitions and submissions |
| Announcements | Company-wide announcements pushed live |
| Calendar | Aggregates dated data such as approved leave |
| Dashboard | Server-ranked Home feed and header image |
| Moments | Social feed of photos and videos with likes and comments |
| Events | Company events and sign-ups |
| Chat | Realtime messaging, with end-to-end encryption docs |
| Engagement | Leaderboards. Scaffolded only |

The former Policies, Requests and Training modules were removed.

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

## Open Questions

- The mobile overview doc lists Policies as implemented and Requests and
  Training as stubs. The API overview says all three modules were removed.
  Which doc is stale?
- The API README still describes nine features with several marked scaffolded,
  while the API overview shows them implemented. Does the README need a refresh?
- `pubspec.yaml` still has the default description "A new Flutter project."

## Next Actions

- [ ] Fill in Objectives, Success Criteria and Target Completion
- [ ] Add `gma-web` to this note

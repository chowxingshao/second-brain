---
created: 2026-11-13
status: active
tags: [gma, gma-api, dotnet, backend]
---

# gma-api

The backend API of [[Greenstem Management]]: an ASP.NET Core modular monolith that serves the mobile app and the web portal. Notes in this folder are about this repo only.

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-web]] · [[Backend]]

**Repository**: https://github.com/greenstem-web/gma-api
**Local folder**: `../Greenstem Management/gma-api`, relative to the vault (not in git)

## Notes

- [[gma-api - Architecture]] - patterns, request lifecycle, shared kernel, adding a slice
- [[gma-api - Auth and Security]] - tokens, sessions, roles, policies
- [[gma-api - Database and Migrations]] - schema per module, EF Core workflow
- [[gma-api - Deployment]] - pipeline, migrations, rollback, runbook

**Modules** (24): [[gma-api Module - Activity|Activity]] · [[gma-api Module - Announcements|Announcements]] · [[gma-api Module - Attendance|Attendance]] · [[gma-api Module - Auth|Auth]] · [[gma-api Module - Calendar|Calendar]] · [[gma-api Module - Chat|Chat]] · [[gma-api Module - Dashboard|Dashboard]] · [[gma-api Module - Department|Department]] · [[gma-api Module - Engagement|Engagement]] · [[gma-api Module - Events|Events]] · [[gma-api Module - Forms|Forms]] · [[gma-api Module - Handbook|Handbook]] · [[gma-api Module - Identity|Identity]] · [[gma-api Module - Leave|Leave]] · [[gma-api Module - Media|Media]] · [[gma-api Module - Moments|Moments]] · [[gma-api Module - Notes|Notes]] · [[gma-api Module - Notifications|Notifications]] · [[gma-api Module - Office Location|Office Location]] · [[gma-api Module - Payroll|Payroll]] · [[gma-api Module - Public Holidays|Public Holidays]] · [[gma-api Module - Reminders|Reminders]] · [[gma-api Module - Tickets|Tickets]] · [[gma-api Module - Work Schedule|Work Schedule]]

Shared with the other repos: [[GMA - Decisions]] · [[GMA - Glossary]] · [[GMA - Deployment and Release]] · [[GMA - Chat End-to-End Encryption]]

## Overview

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

## Modules

Checked against the source code, not only the docs, on 2026-11-12. Several
`gma-api` docs are behind the code on the points marked below; each module
note has the detail.

Platform modules:

| Module | Purpose |
| --- | --- |
| Identity | Users, roles, profile. Also contains auth since 2026-09-10 (see [[gma-api Module - Auth]]) |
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

## Decisions and why

- **Modular monolith, not microservices**: the user base is bounded and one team
  maintains it, so the distributed-systems cost is not worth paying. Modules
  keep a clean extraction path if one outgrows the monolith.
- **No generic repository over EF Core**: slices query `DbContext` directly.
- **Rich domain modelling only where it earns it**: Leave uses DDD with the
  State pattern for its approval workflow. Simple modules such as
  PublicHolidays stay plain CRUD.

## Deployment

- GitHub Actions deploys to the on-prem Windows/IIS server on every push to the
  `Production` branch.
- The runner is self-hosted on the IIS server, because the app, SQL Server and
  uploaded media are on-prem.
- Steps: backup, migrate (`dotnet GMA.Api.dll --migrate`), deploy, health check
  on `/health/ready`, rollback on failure.

## Repo facts

- Working branch `main`, 260 commits, 5 authors.
- Docs in `gma-api/docs/`, numbered 01 to 10, plus changelog, deployment
  runbook and CI/CD architecture.

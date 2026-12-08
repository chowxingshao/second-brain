---
created: 2026-11-11
updated: 2026-12-08
status: active
tags: [project, modulith-backend, backend, dotnet]
---

# modulith-backend

## Project Overview

**Repository**: https://github.com/jackyjiale-oss/modulith-backend
**Status**: Active. Version 1.0 released 2026-11-30; the latest release is 1.2.0 (2026-12-07).

modulith-backend is a `dotnet new` template for production-ready backends: an ASP.NET Core 10 modular monolith on SQL Server. Each business module owns its code, schema and migrations behind a compiler-enforced boundary (`internal` by default) and talks to other modules only through its `.Contracts` project. The template ships the plumbing every service needs: `Result`/`Error` mapped to ProblemDetails, EF Core writes and Dapper reads, a per-module outbox, recurring jobs, idempotency keys, HTTP resilience pipelines, optional Redis, Serilog and OpenTelemetry.

Modules: Auth, Notifications, Audit, Sample and Files. Notifications, Sample, Files and Redis can each be left out when a project is generated.

It is the backend half of the template family with [[react-bedrock]] (web) and [[flutter-bedrock]] (mobile).

## Notes in this project

Every note below except this one is mirrored word for word from the repo by `.scripts/sync_repo_docs.py`. Edit the repo docs, then re-run the sync; never edit a mirrored note (`status: mirror`). The docs contain template markers such as `<!--#if (files)-->`, which switch sections on and off in a generated project. Obsidian hides them in reading view.

```bash
python3 .scripts/sync_repo_docs.py modulith-backend --repo <path to modulith-backend>
```

**Start here**
- [[modulith-backend - Architecture]] - module map, request lifecycle, data ownership per schema, the list of decisions
- [[modulith-backend - API Service]] - the host: services, middleware, every configuration section, health, environments, migrations
- [[modulith-backend - Coding Conventions]] · [[modulith-backend - API Compatibility]] · [[modulith-backend - Social Login Setup]]
- [[modulith-backend - Contributing]] · [[modulith-backend - Releasing]] · [[modulith-backend - Repository Management]] · [[modulith-backend - Changelog]]

**Building blocks**
- [[modulith-backend Building Block - Shared Kernel]] · [[modulith-backend Building Block - Application Common]] · [[modulith-backend Building Block - Infrastructure Common]] · [[modulith-backend Building Block - Web Common]] · [[modulith-backend Building Block - Platform Redis]]

**Modules** (in `Modules/`)
- [[modulith-backend Module - Auth]] · [[modulith-backend Module - Notifications]] · [[modulith-backend Module - Audit]] · [[modulith-backend Module - Sample]] · [[modulith-backend Module - Files]]

**Deployment**
- [[modulith-backend - Deployment]] - the delivery pipeline, maintenance mode, repository variables and environments
- [[modulith-backend Deployment - Docker]] · [[modulith-backend Deployment - IIS]] · [[modulith-backend Deployment - Migrations]] · [[modulith-backend Deployment - Production Checklist]]

**Runbooks**
- [[modulith-backend Runbook - User Locked Out]] · [[modulith-backend Runbook - Lost MFA Device]] · [[modulith-backend Runbook - Signing Key Rotation]]
- [[modulith-backend Runbook - Restore Backup]] · [[modulith-backend Runbook - Dead Letter Replay]] · [[modulith-backend Runbook - Contract Phase]]

**Decision records** (in `Decisions/`, 45)
- Structure: [[modulith-backend ADR 0001 - Modular Monolith Two Projects per Module|0001]] · [[modulith-backend ADR 0002 - Result Pattern|0002]] · [[modulith-backend ADR 0005 - Injected Handlers with Scrutor Decorators|0005]] · [[modulith-backend ADR 0035 - Template Switches by Engine Conditionals|0035]] · [[modulith-backend ADR 0036 - Module Item Template|0036]]
- Data: [[modulith-backend ADR 0003 - SQL Server Only v1|0003]] · [[modulith-backend ADR 0004 - SQL Server Ordered Sequential GUIDs|0004]] · [[modulith-backend ADR 0006 - EF Core Writes Dapper Reads|0006]] · [[modulith-backend ADR 0010 - Cursor Pagination|0010]] · [[modulith-backend ADR 0028 - Retention Policy and the Inbox Window|0028]] · [[modulith-backend ADR 0038 - ETag over Editable State|0038]]
- Messaging and jobs: [[modulith-backend ADR 0007 - Per Module Outbox|0007]] · [[modulith-backend ADR 0017 - Outbox Secrets Protected with Data Protection|0017]] · [[modulith-backend ADR 0018 - In Process Integration Events with Inbox|0018]] · [[modulith-backend ADR 0020 - Secrets in Cross Module Events|0020]] · [[modulith-backend ADR 0026 - Recurring Jobs on Our Own Scheduler|0026]] · [[modulith-backend ADR 0030 - Audit Trail Through the Owning Modules Outbox|0030]]
- API: [[modulith-backend ADR 0008 - Literal v1 Routes|0008]] · [[modulith-backend ADR 0009 - Internationalization|0009]] · [[modulith-backend ADR 0011 - In Repo OpenAPI Snapshot|0011]] · [[modulith-backend ADR 0029 - Standard HTTP Resilience Pipelines|0029]] · [[modulith-backend ADR 0031 - API and Database Compatibility Policy|0031]]
- Identity and security: [[modulith-backend ADR 0014 - Own Identity Model with Identity Password Hasher|0014]] · [[modulith-backend ADR 0015 - ES256 JWT with Configured Signing Keys|0015]] · [[modulith-backend ADR 0016 - Server Side Permissions with per User Cache|0016]] · [[modulith-backend ADR 0021 - SignalR Hub Tickets|0021]] · [[modulith-backend ADR 0022 - TOTP Secrets and Replay Protection|0022]] · [[modulith-backend ADR 0023 - Step Up Through Auth Time and AMR|0023]] · [[modulith-backend ADR 0024 - MFA Challenge as a Hashed Server Side Token|0024]] · [[modulith-backend ADR 0025 - Trusted Devices Bound to the Security Stamp|0025]] · [[modulith-backend ADR 0032 - External Login by Client Posted Proof|0032]] · [[modulith-backend ADR 0039 - Session Bound Push Devices|0039]] · [[modulith-backend ADR 0040 - Phone Verification Codes and SMS|0040]] · [[modulith-backend ADR 0041 - Phone Number Sign-in|0041]] · [[modulith-backend ADR 0042 - Key Ring Protected by a Certificate|0042]]
- Notifications and files: [[modulith-backend ADR 0019 - Embedded Scriban Notification Templates|0019]] · [[modulith-backend ADR 0044 - File Storage Module|0044]] · [[modulith-backend ADR 0045 - Video Poster with ffmpeg|0045]]
- Platform and delivery: [[modulith-backend ADR 0012 - SqlClient Native Runtime Licence Exemption|0012]] · [[modulith-backend ADR 0013 - Prerelease EF Core OpenTelemetry Instrumentation|0013]] · [[modulith-backend ADR 0027 - Optional Redis Through One Project|0027]] · [[modulith-backend ADR 0033 - Delivery Pipeline|0033]] · [[modulith-backend ADR 0034 - Maintenance Mode for Contract Phase Releases|0034]] · [[modulith-backend ADR 0037 - Publishing the Template Package|0037]] · [[modulith-backend ADR 0043 - Version 1.0 and What the Package Promises|0043]]

**Not mirrored** (on GitHub)
- [BACKEND_TEMPLATE_BLUEPRINT.md](https://github.com/jackyjiale-oss/modulith-backend/blob/14c32da/BACKEND_TEMPLATE_BLUEPRINT.md) - the original design, and its [review and amendments](https://github.com/jackyjiale-oss/modulith-backend/blob/14c32da/docs/blueprint-review.md); the decision records hold what came out of them
- [Design specs](https://github.com/jackyjiale-oss/modulith-backend/tree/14c32da/docs/superpowers/specs) and [implementation plans](https://github.com/jackyjiale-oss/modulith-backend/tree/14c32da/docs/superpowers/plans)
- [README.md](https://github.com/jackyjiale-oss/modulith-backend/blob/14c32da/README.md) - feature list, Windows long-path setup, using the template, running the backend

## How to use it

```bash
dotnet new install Modulith.Backend.Templates   # from nuget.org; @<version> pins one
dotnet new modulith-backend -n Acme.Hr          # --notifications false, --includeSample false, --caching memory, --files false leave parts out
dotnet new modulith-module                      # one more module in a generated project
```

Needs the .NET SDK 10.0.401 or a later 10.0 feature band (pinned in `global.json`), Docker Desktop for SQL Server and the integration tests, and Git with Bash. To run the template repo itself (as `TemplateName`): copy `.env.example` to `.env`, `docker compose up -d`, set the connection string and admin seed in user secrets, then `dotnet run --project src/Host/TemplateName.Api`. The README has the exact commands.

## Progress Log

### 2026-12-08 - Docs mirrored into the vault

- **Decision:** the vault mirrors the repo's docs word for word through the shared `.scripts/sync_repo_docs.py`, as it does for [[Cloud Verification]]: 75 notes at `14c32da`. **Why:** the vault is the one place for every project, and a mirror refreshed by script cannot drift. The hand-written notes from 2026-11-17 were already 62 commits behind.
- Removed those five hand-written notes (Architecture, Data and Persistence, Docker and Deployment, and the Audit and Notifications module notes); the mirrors cover what they described.
- **Decision:** three decision records have "Secrets" in their titles (0017, 0020, 0022). The vault git-ignores `*secret*`, so one `.gitignore` line lets through only `modulith-backend ADR *` notes in `Decisions/`, and the sync's name check skips only the ADR rule. **Why:** they are security decisions worth having searchable, and their text is still scanned for secrets.
- Design and plan: [[2026-12-08 - Documentation Mirror - Design]], [[2026-12-08 - Documentation Mirror - Plan]].

### 2026-11-17 - First notes from the code

- Wrote hand-written notes on the architecture, data, deployment and two modules at `bd686ef` (replaced on 2026-12-08).

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

## Open Questions

-

## Next Actions

- [ ] Re-run the docs sync after the repo's docs change

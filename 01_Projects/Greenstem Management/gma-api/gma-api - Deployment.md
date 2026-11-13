---
created: 2026-11-12
tags: [gma, gma-api, deployment]
---

# gma-api - Deployment

How `gma-api` is built, migrated and deployed to the on-prem IIS server: environments, workflows, pipeline steps, migrations, health checks, rollback, configuration and secrets. The mobile release is in [[gma-mobile - Release]]. Ordering a backend deploy against a store release is in [[GMA - Deployment and Release]].

Related: [[Greenstem Management]] · [[gma-api]] · [[GMA - Deployment and Release]] · [[gma-mobile - Release]] · [[gma-api - Architecture]] · [[gma-api - Auth and Security]] · [[gma-api - Database and Migrations]]

Last checked against source: 2026-11-12

## Environments and branches

- **Branching:** GitHub Flow plus a `Production` branch. `main` is the integration branch; `feature/*`, `bugfix/*` and `hotfix/*` branch off it. Merging `main` into `Production` deploys production.
- **Branch protection on `main`:** one approving review, strict status checks, and a single required check named `CI gate`. Admins are included.

| | DEV | UAT | PROD |
| --- | --- | --- | --- |
| Purpose | Fast feedback | Pre-prod validation, client sign-off | Live |
| Trigger | Local runs / `main` | Merge to `main` (once infrastructure exists) | Push to `Production`, plus optional approval |
| Config file | `appsettings.Development.json` + local override | `appsettings.UAT.json`, written from a secret | `appsettings.Production.json`, written from a secret |
| Database | Shared dev SQL Express / LocalDB | Separate UAT database | Production database |
| Migrations | Applied on app startup (Development only) | `--migrate` step | `--migrate` step |
| Swagger | On | On if `Swagger:Enabled=true` | Off |
| Runner label | none | `gma-uat` | `gma-prod` |

- **UAT is not live.** `deploy-uat.yml` is scaffolded but runs only by manual dispatch; its `push: branches: [main]` trigger is commented out until a UAT server, IIS site, database and runner exist.
- The same build artifact is meant to be promoted DEV → UAT → PROD unchanged ("build once, deploy many"); only the injected `appsettings.<Env>.json` differs.

## Workflows and what triggers them

| Workflow | Runs on | Trigger | Purpose |
| --- | --- | --- | --- |
| `backend-ci.yml` | GitHub-hosted `windows-latest` | PRs to `main`, pushes to `main` and `Production`, manual | Build, test, migration-drift check, artifact |
| `security.yml` | GitHub-hosted | PRs to `main`, pushes to `main` and `Production`, every Monday 03:00 UTC, manual | CodeQL, dependency review, vulnerable NuGet scan, gitleaks secret scan |
| `deploy-production.yml` | Self-hosted `[self-hosted, windows, gma-prod]` | Push to `Production`, manual dispatch | Production deploy |
| `deploy-uat.yml` | Self-hosted `gma-uat` (not provisioned) | Manual dispatch only | UAT deploy, inactive |
| `set-mobile-version.yml` | Self-hosted | Manual dispatch only | Rewrite the live mobile minimum/latest build policy without a deploy |

Manual production runs accept three inputs: `skip_migrations` (code-only redeploy), and `app_version` + `app_build` (raise the mobile minimum, see [[#Mobile version guard]]).

**Concurrency:** CI cancels superseded runs. Deploys use one concurrency group per environment with cancel-in-progress off, so two deploys never hit the same environment and a deploy is never cancelled mid-swap.

## CI pipeline (`backend-ci.yml`)

1. Checkout with full history.
2. Set up .NET 9 with NuGet cache.
3. `restore`.
4. `build` in Release with `-m:1` and `-warnaserror`. Warnings fail the build in CI only; the repo default stays lenient.
5. Unit and in-memory integration tests, with coverage (`tests/GMA.Api.Tests`).
6. EF migration-drift check: each module's `DbContext` model is compared with its migration snapshot without a database (`has-pending-model-changes`). Catches "changed an entity, forgot the migration".
7. Publish an immutable artifact named `gma-api-<version>+<sha>.zip`.
8. `ci-gate`: one always-running job that depends on the real jobs. It is the only check branch protection requires, so a path-filtered skip never leaves a required check stuck on "pending".

Test placement by stage:

| Stage | Tests |
| --- | --- |
| PR / CI | Unit + in-memory integration |
| DEV after deploy | DB-backed integration and API smoke (planned) |
| UAT | Full integration, critical user flows, manual UAT (planned) |
| PROD after deploy | Readiness smoke only: `/health/ready`, `/version` |

## Production deploy steps, in order

The workflow only wires steps together. The logic lives in parameterised PowerShell scripts under `deployment/` (`_common.ps1`, `backup.ps1`, `migrate.ps1`, `deploy.ps1`, `health-check.ps1`, `rollback.ps1`, `cleanup.ps1`, `apply-mobile-version.ps1`, `write-mobile-version.ps1`), reusable for UAT.

1. **Checkout** the commit.
2. **Set up .NET 9.**
3. **Compute version** (SemVer + git SHA + run number).
4. **Restore.**
5. **Publish** in Release, version-stamped (`-p:Version`, `-p:SourceRevisionId`), into a staging folder.
6. **Write production configuration**: `appsettings.Production.json` from the `APPSETTINGS_PRODUCTION` secret, and the Firebase service-account file from `FIREBASE_SERVICE_ACCOUNT_B64` if present.
7. **Write mobile version policy**: `appsettings.MobileVersion.json` into the staging folder. Keeps the live minimum unless a version flag was supplied; a malformed flag fails the deploy here, before anything is swapped.
8. **Apply database migrations** with `migrate.ps1` → `dotnet GMA.Api.dll --migrate`. Skipped when `skip_migrations` is ticked.
9. **Back up the current site** with `backup.ps1`: robocopy of the live folder, excluding `wwwroot/uploads`, keeping the last 10 snapshots and recording the latest in `last.txt`.
10. **Deploy files (offline swap)** with `deploy.ps1`: write `app_offline.htm`, robocopy the new build (no `/MIR`, so uploads survive), recycle the app pool, remove `app_offline.htm`. Writes the audit record.
11. **Health check (readiness)** with `health-check.ps1`, polling `HEALTH_URL` with retries.
12. **Roll back on failure** with `rollback.ps1` (runs only if an earlier step failed).
13. **Cleanup** with `cleanup.ps1`: staging folder and old backups.

Uploaded media in `wwwroot/uploads` is never copied, overwritten or deleted by a deploy.

## Database migration strategy

- **Layout:** one SQL Server database, one schema per module, each module with its own `DbContext` and its own `__EFMigrationsHistory` table. Details in [[gma-api - Database and Migrations]].
- **Migrate mode:** `dotnet GMA.Api.dll --migrate` (in `Program.cs` / `DatabaseMigrator.cs`) applies every registered module's migrations and exits without starting the web server. It does **no seeding**; the Development-only Super-Admin seed never runs in production.
- **Pre-migration fix-ups:** since 2026-11-10, `--migrate` first calls each module's `IModule.PrepareDatabaseAsync` hook when the database exists. It holds idempotent fix-ups that must run before migrating (for example the Event module's wipe of pre-unification event and meeting tables).
- **New module = no pipeline change.** `--migrate` discovers every registered `DbContext`.
- **Forward-only.** The pipeline never reverts a migration. A bad migration is fixed with a new fix-forward migration, or a DBA-led point-in-time restore. Never put `dotnet ef database drop` in CI/CD; it drops the whole database regardless of `--context`.
- **Timing:** additive migrations run before the file swap. Breaking ones belong inside the downtime window.
- **Expand → migrate → contract** for risky changes, so an older binary keeps working against a newer schema after a rollback:

| Change | Safe sequence |
| --- | --- |
| Add column | Add nullable or with default → deploy → backfill → make NOT NULL in a later release |
| Rename column | Add new → dual-write → backfill → switch reads → drop old in a later release |
| Change type | Add new column → convert → switch → drop old |
| Drop column | Stop writing → deploy → confirm unused → drop in a later release |
| Add index | Online where possible; large tables off-peak |
| Data migration | Idempotent and batched; prefer a one-off job to a blocking migration |

- **Non-EF objects** (SQL full-text catalogs, schema transfers) ride inside guarded `migrationBuilder.Sql(...)` blocks so they travel with the same step and no-op where the feature is missing.
- **Controlled apply option:** generate an idempotent script per context with `dotnet ef migrations script --idempotent --context <Ctx> --project <module> --startup-project src/GMA.Api`.

Version combinations this protects:

| Running | Meaning |
| --- | --- |
| Backend v2 + DB v2 | Normal state after a good deploy |
| Backend v2 + DB v1 | Migration failed or skipped; readiness should fail and block promotion |
| Backend v1 + DB v2 | The rollback case; safe only because v2's schema change was additive |

## Health checks

| Endpoint | Auth | Meaning |
| --- | --- | --- |
| `GET /health/live` | Anonymous | Liveness. 200 while the process runs; no dependency checks |
| `GET /health/ready` | Anonymous | Readiness. Probes SQL Server; 503 if the database is unreachable |
| `GET /health` | Anonymous | Aggregate `{ status, totalDurationMs, checks[] }` |
| `GET /version` | Anonymous | `{ version, commit, environment, buildTimeUtc }` stamped at publish |

The post-deploy gate polls `/health/ready`, so a build that starts but cannot reach the database fails the deploy and triggers rollback instead of going live blind. The health and version endpoints are exempt from the mobile version guard.

## Rollback

- **Application rollback is automatic and files-only.** On any failure, `rollback.ps1` restores the last backup snapshot, recycles the pool and the run is marked failed. The mobile minimum-version file is part of the snapshot, so it rolls back too.
- **Database is never auto-reverted.** A down-migration risks data loss. Recovery is a fix-forward migration or a DBA-led point-in-time restore.
- **Bad but healthy release:** `git revert <sha>` on `Production` and push, which runs a normal deploy of the reverted code. Migrations still do not revert.
- **Chat E2EE caveat:** the `AddE2eeKeyDirectory` migration's `Down()` recreates plaintext message columns and the full-text index. Downgrading past it, or restoring a database backup from before it, reintroduces plaintext chat storage. Treat pre-E2EE backups as sensitive.

## Audit and observability

- **Deploy audit record:** every deploy writes `<BackupRoot>\deployments\<timestamp>.json` with app, environment, version, commit, artifact, whether migrations ran, who deployed, UTC time, result and backup path. Cross-check against the live `/version`.
- **Logs:** Serilog to console and a daily rolling file `logs/gma-*.log` (14-day retention), one-line HTTP request logging.
- **Correlation:** every request gets an `X-Correlation-ID` (honoured if the caller sends one, otherwise generated, echoed on the response) stamped on all its log lines.
- **Dashboard metrics:** meter `GMA.Dashboard` (`dashboard.source.duration`, `dashboard.source.failures`, `dashboard.feed.items_returned`, `dashboard.feed.actions_dropped`), readable with `dotnet-counters`.
- **Push delivery trail:** `push_deliveries`, `push_receipts` and the outbox tables in the `notification` schema, with Super-Admin views at `GET /api/v1/notifications/receipts` and `GET /api/v1/notifications/deliveries/{batchId}/timeline`.
- **Metrics to watch (design):** request count, latency, 4xx/5xx rates, CPU/memory, app-pool restarts, DB latency and connection count.
- **Not done yet:** alerting is not wired to any channel; OpenTelemetry export to Seq/Grafana/App Insights is the planned next step.

## Versioning and API compatibility

- Product versions are SemVer `MAJOR.MINOR.PATCH`, plus git SHA and CI run number. The running build reports them at `GET /version`, in logs and in the audit record.
- `/api/v1` is a cosmetic prefix today; there is no version negotiation. Real versioning (`Asp.Versioning.Http`) only arrives if a breaking v2 becomes unavoidable, with v1 and v2 run side by side through a deprecation window.
- **Contract:** the backend never removes or repurposes a field or endpoint within a major version; clients must tolerate unknown new fields; removals happen only after a deprecation window with telemetry showing no callers. The changelog marks every change 🔴 breaking, 🟢 additive, 🟡 behavioural or ⚫ removed.

## Mobile version guard

The API can force outdated mobile builds to update. Mobile sends `X-App-Platform`, `X-App-Build` and `X-App-Version` on every request; a build below the platform minimum gets **HTTP 426** with the store URL. Web and header-less requests are never blocked. See [[gma-api Module - Identity]] for where each user's last app build is recorded (`identity.user_mobile_apps`).

- The minimum lives in `appsettings.MobileVersion.json` beside the app. It is written into the staging folder by each deploy, so it goes live atomically with the code and is restored by rollback. The host hot-reloads it.
- `AppVersionGuard` in the committed `appsettings.json` holds `Enabled` and the per-platform store URLs.
- The gate compares the integer **build** number; the version string is only display text.
- **A deploy never raises the minimum on its own.** To raise it, put a flag in the message of the last commit pushed to `Production` (usually the merge commit): `--app-version=<x.y.z> --app-build=<N>`. Both parts are required and validated. No flag keeps the current minimum. GitHub Actions cannot read `git push -o` options, which is why the flag lives in the commit message.
- Raise without a code change by pushing an empty commit with the flag. Manual runs use the `app_version` / `app_build` inputs, which win over the commit message.
- The commit flag sets both platforms. For one platform, or for the softer "latest build" prompt, run **Actions → Set mobile version policy**.
- **Emergency unblock:** run Set mobile version policy with `0`, or redeploy with the previous version/build. No restart or build needed.

## Configuration and secrets

Values are never committed. The committed `appsettings.json` holds placeholders only.

| Name | Kind | Where it is set | What it holds |
| --- | --- | --- | --- |
| `APPSETTINGS_PRODUCTION` | Secret, **required** | GitHub repo → Settings → Secrets and variables → Actions | Full production config JSON: `ConnectionStrings:Default`, `Jwt` (issuer, audience, signing key, token lifetimes), `Smtp`, `Firebase:CredentialsPath`, `ClientApp:BaseUrl`, `Cors:AllowedOrigins`, `ReviewAccount`, `Media:Storage` |
| `FIREBASE_SERVICE_ACCOUNT_B64` | Secret, optional | Same page | Base64 of the Firebase service-account JSON. Omit and push is a logged no-op |
| `APPSETTINGS_UAT` | Secret | GitHub Environment `uat` | UAT equivalent of the production config |
| `SITE_PATH`, `APP_POOL`, `BACKUP_ROOT`, `HEALTH_URL` | Variables, optional | GitHub Environment → Variables | Live IIS folder, app pool name, backup folder, readiness URL. The workflow falls back to built-in defaults (readiness default is `/health/ready` on localhost) |
| `production` | GitHub Environment | Settings → Environments | Add required reviewers here for a manual approval gate |
| `ASPNETCORE_ENVIRONMENT=Production` | Machine environment variable | On the IIS server | Makes the app load `appsettings.Production.json` and keeps Swagger and startup migration off |
| `Swagger:Enabled` | Config key | Per-environment config | Turn Swagger on outside Development (UAT) |
| `AppVersionGuard` | Config section | Committed `appsettings.json` | Guard on/off and store URLs |
| `Search:UseFullText` | Config key | Per-environment config | Use SQL full-text indexes; only valid where full-text is installed and the migrations created the indexes |
| `Notifications:Outbox` | Config section | `appsettings.json` | Push outbox `PollSeconds`, `BatchSize`, `MaxAttempts`, `CompletedRetentionHours` |
| `Dashboard:*` | Config keys | `appsettings.json` | Feed limits, per-source timeout, refresh hint |
| Local dev secrets | Git-ignored file | `src/GMA.Api/appsettings.Development.local.json` | Real dev values. `Program.cs` loads `appsettings.local.json` and `appsettings.{Environment}.local.json` last |

Review `Jwt:AccessTokenMinutes` before composing the production secret: the runbook notes it is `1` locally (a testing value) and recommends `15`.

## First-time activation runbook (summary of `deployment-runbook.md`)

Do the phases in order. Phase D's push triggers a real deploy.

- **A. Prepare the IIS server (once).** Install the .NET 9 SDK (the runner builds on the box), Git for Windows on the machine `PATH`, and the ASP.NET Core 9 Hosting Bundle, then `iisreset`. Run `git config --system core.longpaths true`. Ensure IIS is installed. Create the app pool with "No Managed Code", the site pointing at the live folder, and the backup folder. Set `ASPNETCORE_ENVIRONMENT=Production` at machine level.
- **B. Install the self-hosted runner (once).** Repo → Settings → Actions → Runners → New self-hosted runner (Windows). Install as a service, with label `gma-prod`, unattended. The service account must be able to write the site and backup folders and recycle the app pool (simplest: local Administrator). Confirm the runner shows Idle.
- **C. Configure GitHub (once).** Compose the production config from the template in `deployment.md`, stored outside the repo. `gh auth login`, then `gh secret set APPSETTINGS_PRODUCTION` and optionally `FIREBASE_SERVICE_ACCOUNT_B64`. Set `HEALTH_URL` only if the site is not on localhost port 80. Optionally create the `production` environment with a required reviewer.
- **D. Rotate credentials, then activate.** Rotate the SQL login password, SMTP password and JWT signing key (all leaked in git history), confirm the workflow paths, commit and push to `Production`.
- **E. Watch and verify.** `gh run watch`, hit the health endpoint, then log in via `POST /api/v1/auth/login` to prove the database migrated.
- **F. Ongoing.** Deploy = merge/push to `Production`. Failed deploys auto-roll back files. Revert a bad release with `git revert`.
- **G. Secret rotation (required, manual).** Rotate SQL, JWT and SMTP secrets, update the secret, redeploy. Rotating the JWT key signs every user out, which is accepted.
- **H. UAT provisioning.** Separate IIS site, app pool and database; a runner labelled `gma-uat` (preferably a dedicated deployment box); GitHub Environment `uat` with `APPSETTINGS_UAT` and the four path variables; then uncomment the `main` trigger.

## What stays manual by design

Production approval, approval of destructive DB changes, secret rotation, emergency rollback decisions, mobile store production submission, high-risk infrastructure changes and UAT provisioning.

## Common failures and fixes (API)

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Checkout` step fails on the self-hosted runner | Git not on the machine `PATH`, so `actions/checkout` falls back to a zip download that breaks Windows' 260-character path limit | Install Git for Windows, `git config --system core.longpaths true`, restart the runner service |
| App starts against a LocalDB placeholder and fails | `APPSETTINGS_PRODUCTION` secret missing | Create the secret; the committed config has only placeholders |
| Deploy fails and rolls back after the swap | `/health/ready` returned 503: database unreachable or migration skipped/failed | Check SQL connectivity and the migrate step log; fix forward |
| Deploy fails before the swap at the mobile version step | Malformed `--app-version` / `--app-build` flag | Use `x.y.z` and a positive integer, both present |
| `SqlException 2714` in `InitUnifiedEvents` during `--migrate` (fixed 2026-11-10) | Legacy event tables not wiped because `--migrate` skipped the Development-only init hook | Fixed by the `PrepareDatabaseAsync` hook; the first deploy with it deletes all pre-unification events and meetings |
| PUT/DELETE requests do not reach the app | IIS WebDAV module intercepts them | The committed `web.config` removes WebDAV; keep it |
| Full-text search query throws | `Search:UseFullText` turned on where the full-text indexes do not exist | Apply the full-text migrations on a full-text-enabled SQL Server first |
| Worked public holidays pay `0.00` | No `Holiday` pay rule exists | Create a pay rule with `appliesTo: "Holiday"`; there is no fallback to the rest-day rule ([[gma-api Module - Payroll]]) |
| Duplicate reminders with two API instances | Background tickers and SSE are per process | Run one API host per database |

## Open questions

- **Runner placement.** `ci-cd-architecture.md` says a runner on the production IIS box should be avoided and recommends a dedicated deployment runner, but the production setup and runbook install the runner on the IIS server itself. Is moving it planned?
- **Runner database rights.** `deployment.md` says the runner's Windows account needs `db_owner` or DDL rights on the database; the runbook says it needs none because migrations connect with SQL authentication from the connection string. Which is correct for the current server?
- **Health URL default is stale in the docs.** `deployment.md` and the runbook still show `/health` as the `HEALTH_URL` default and verification URL; the workflow default is `/health/ready`. `deployment.md`'s pipeline diagram also says "health check GET /health".
- **Where server paths are set.** `deployment.md` says `SITE_PATH`, `APP_POOL`, `BACKUP_ROOT` come from GitHub Environment variables; the runbook says to confirm them in the workflow `env:` block. The workflow reads variables with hard-coded fallbacks. Are the variables actually set in the `production` environment?
- **Is the approval gate on?** Docs say "add required reviewers" to the `production` environment; nothing confirms it was done.
- **DEV deploy.** The environment table lists a DEV tier triggered by `main`, but no DEV deploy workflow exists. Is DEV just local development?
- **Alerting** is not wired to any channel, and there is no database restore runbook for disaster recovery (both unchecked in the production checklist).
- **Credential rotation status.** Both API docs mark rotation of the SQL password, SMTP password and JWT key (leaked in git history) as still required. The mobile changelog (around 2026-09-24) says the CI secrets runbooks with real signing and store keys were pushed to git history and should be treated as compromised. Has either rotation happened?

## Source docs

- `gma-api/docs/deployment.md` — pipeline overview, one-time server setup, GitHub secrets, forward-only migrations, mobile version guard, security follow-ups
- `gma-api/docs/deployment-runbook.md` — first-time activation phases A to H, ongoing use, secret rotation, UAT provisioning
- `gma-api/docs/ci-cd-architecture.md` — full CI/CD design: environments, DB strategy, rollback, versioning, observability, DevSecOps, roadmap
- `gma-api/.github/workflows/deploy-production.yml` — checked for step order, triggers and variable defaults only
- `gma-api/docs/CHANGELOG.md` — 2026-09-05 CI/CD hardening, 2026-11-10 version guard and `--migrate` fix-ups

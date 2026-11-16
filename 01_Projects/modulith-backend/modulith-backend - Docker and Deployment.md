---
created: 2026-11-16
tags: [modulith-backend, backend, dotnet, docker, deployment, iis, ci-cd]
---

# modulith-backend - Docker and Deployment

How a change in `modulith-backend` becomes a verified image, a migrated database and a running service: the local Compose dependencies, the API image, the `migrate` and `healthcheck` modes of the host binary, the CD workflow, the IIS script, configuration sources per environment, and the production checklist. The template ships a real pipeline that gates and verifies, but leaves the actual roll-out to each project (one stub hook), except IIS, which has a full script. Decisions are in ADR 0033.

Related: [[modulith-backend]] · [[modulith-backend - Architecture]] · [[modulith-backend - Data and Persistence]] · [[modulith-backend - Auth and Security]] · [[modulith-backend - Errors, Localization and Logging]] · [[modulith-backend - Events, Outbox and Jobs]] · [[modulith-backend - Tooling and CI]] · [[modulith-backend - Starting a New Project]] · [[modulith-backend - Decisions]] · [[modulith-backend - Testing]] · [[react-bedrock - Docker and Deployment]] · [[Backend]]

Last checked against source: 2026-11-16 (commit `6f94b66`)

## The things to remember

1. **Migrate first, then roll out.** The API never migrates itself outside Development. Run `dotnet TemplateName.Api.dll migrate` (or `docker run … <image> migrate`) with the **DDL login** before the new version starts.
2. **`AllowedHosts` must list `127.0.0.1`** beside the public host names in a container. The image's own `HEALTHCHECK` sends `Host: 127.0.0.1:<port>`; without it the check gets 400 and an orchestrator restarts a healthy container.
3. **Never give the container an HTTPS port** (`HTTPS_PORT`, `ASPNETCORE_HTTPS_PORT(S)`, an https URL). HTTPS redirection is on outside Development and the health probe does not follow the 307. TLS ends at the proxy.
4. **`build/deploy/roll-out.sh` is a stub that exits 1.** Setting `DEPLOY_ENABLED=true` without writing it gives a red deploy job, by design.
5. **Production refuses to start without a JWT signing key** (`Auth:Jwt:SigningKeys`) and a `ConnectionStrings:Database`.
6. **The Data Protection key ring is in the database unencrypted.** Treat every backup as a secret.
7. **Nothing here has run against a real target.** The docs say outright that no real IIS server, real deploy or local Docker run was executed when the pipeline was written. The first release of a project is the first real test.

## Local dependencies: `docker-compose.yml`

Compose runs only the dependencies, never the API (ADR 0033 lists "an `api` service in `docker-compose.yml`" as not built, on purpose). Copy `.env.example` to `.env` (git-ignored) first: it holds `SQL_SA_PASSWORD`, and Compose fails with `set in .env` without it.

| Service | Image | Host port(s) | Purpose |
| --- | --- | --- | --- |
| `sqlserver` | `mcr.microsoft.com/mssql/server:2022-latest` | `127.0.0.1:1433` | The database. `MSSQL_SA_PASSWORD` from `SQL_SA_PASSWORD`; data in the named volume `sqldata` |
| `aspire-dashboard` | `mcr.microsoft.com/dotnet/aspire-dashboard:latest` | `127.0.0.1:18888` (UI), `127.0.0.1:4317` (OTLP gRPC, mapped to container 18889) | Logs, traces and metrics. Anonymous access. Point the API at it with `OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317` |
| `mailpit` | `axllent/mailpit:v1.31.4` | `127.0.0.1:1025` (SMTP), `127.0.0.1:8025` (UI and REST) | Catches every email the Notifications module sends. Matches the `Notifications:Email` defaults (`localhost:1025`, no TLS) |
| `valkey` | `valkey/valkey:9.1.2-alpine` | `127.0.0.1:6379` | Redis-protocol cache (BSD-3, ADR 0027). **Only under the `redis` profile**: `docker compose --profile redis up -d`, then run the API with `Caching__Provider=redis` and `ConnectionStrings__Redis=localhost:6379`. No password |

- Every port is bound to loopback only: the SA password is a local default, the dashboard is anonymous, Mailpit and Valkey have no login.
- The Mailpit and Valkey tags are pinned and must match `MailpitFixture.Image` and `ValkeyFixture.Image` in the integration tests; a test checks it.
- `.env.example` holds only a placeholder local password. The real `.env` is not tracked.

## The image: `build/docker/Dockerfile`

Built from the repository root: `docker build -f build/docker/Dockerfile -t api:local .`

| Stage | Base | Does |
| --- | --- | --- |
| `build` | `mcr.microsoft.com/dotnet/sdk:10.0` | Copies the root build files (`global.json`, `Directory.*`, `Version.props`) and the `.csproj` plus `packages.lock.json` of every project the API references, one `COPY` per project; `dotnet restore --locked-mode`; then copies `src/` and runs `dotnet publish -c Release --no-restore /p:UseAppHost=false` |
| `final` | `mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled-extra` | The publish output only |

Facts about the runtime image:

- **Distroless.** No shell, no package manager, no curl. The `-extra` variant carries ICU (and tzdata), which the `ms` and `zh-Hans` resources and locale and time-zone validation need.
- **Non-root.** `USER $APP_UID`, the base image's built-in user. `container-verify.sh` asserts it.
- **Port.** HTTP 8080 only: `ENV ASPNETCORE_HTTP_PORTS=8080`, `EXPOSE 8080`. Change the port through `ASPNETCORE_HTTP_PORTS`, not `ASPNETCORE_URLS`: the health check reads only the first number in `ASPNETCORE_HTTP_PORTS`.
- **Entry point** `dotnet TemplateName.Api.dll`.
- **`HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3`** runs `dotnet TemplateName.Api.dll healthcheck`.
- **Nothing baked in.** No secret and no environment-specific setting. `.dockerignore` drops `.git`, `bin`, `obj`, `tests`, `docs`, `.env*` and every `appsettings.Development.json`.
- **Stateless.** Data Protection keys live in `auth.DataProtectionKeys`, logs go to the console as compact JSON, and the outbox, inbox and jobs are tables.
- **Moving tags, failing builds.** `sdk:10.0` floats (`global.json` pins the SDK inside it) and NuGet Audit runs during restore, so a newly disclosed advisory can fail the image build with no code change. That is intended; the fix is a package bump.
- **Adding a project.** A new project referenced by the API needs its own `COPY` line in the restore layer; the locked restore fails loudly otherwise. The solution file is left out on purpose so adding a test project does not bust the cache.

## Host command modes (`HostCommand.cs`)

`Program.cs` checks the **first argument only**, exact and case-sensitive. Anything else, `--urls` and `--environment` included, runs the normal web host.

| Command | Builds the host? | What it does | Exit code |
| --- | --- | --- | --- |
| *(none)* | Yes, and starts it | The web API | — |
| `migrate` | Yes, never started | Calls `MigrateModuleDatabasesAsync`: `platform` first, then each module context in registration order, each with its own `__EFMigrationsHistory` in its own schema. No Kestrel, outbox dispatcher, scheduler or delivery worker runs, and nothing is seeded. Reads `ConnectionStrings:Database`; ignores `Database:ApplyMigrationsOnStartup`. Logs `The module databases are migrated` or the exception at Error (never the connection string). Idempotent | 0 success, 1 any failure (missing string, refused login, DDL error, unreachable server, cancellation) |
| `healthcheck` | No (runs before `CreateBuilder`) | One GET to `http://127.0.0.1:{port}/health/live`, 3-second timeout, redirects not followed. `{port}` is the first valid number in `ASPNETCORE_HTTP_PORTS`, else 8080. Prints one line: `healthy (200)`, `unhealthy (503)`, `unhealthy (307)`, `unhealthy (400)`, `unhealthy (TaskCanceledException)` | 0 on 2xx, 1 otherwise |

From a source tree: `dotnet run --project src/Host/TemplateName.Api -- migrate`.

## Health endpoints

| Endpoint | Checks | Used by |
| --- | --- | --- |
| `GET /health/live` | Nothing; 200 while the process answers | The image `HEALTHCHECK`; Kubernetes liveness |
| `GET /health/ready` | Every check tagged `ready`: one EF Core `DbContext` check per schema (`platform`, `auth`, `notify`, `sample`, `audit`, plus one per added module), and `redis` (a PING) when `Caching:Provider=redis` | Load balancer, uptime monitor, `container-verify.sh`, the CD smoke test, the IIS script |

- Both are anonymous and exempt from rate limiting, logged at `Verbose` when healthy, and left out of traces.
- Redis down gives **200 `Degraded`**, not 503: a cache outage must not drain every instance. A failing database check gives 503 `Unhealthy`.
- Liveness checks nothing on purpose, so a database outage does not make Docker restart healthy containers.

## Running the image

```bash
# migrate gets the DDL login; the API gets the runtime login
docker run --rm -e ConnectionStrings__Database api:local migrate
docker run -d -p 8080:8080 -e ConnectionStrings__Database \
  -e Auth__Jwt__SigningKeys__0__KeyId -e Auth__Jwt__SigningKeys__0__PrivateKeyPem api:local
```

`-e NAME` with no value takes the value from the shell, so the secret is on no command line and in no file.

### Minimum Production configuration

| Variable | Why it is required |
| --- | --- |
| `ConnectionStrings__Database` | `[Required]`, validated on start. `migrate` reads it too |
| `Auth__Jwt__SigningKeys__0__KeyId` | An empty `Auth:Jwt:SigningKeys` fails validation outside Development and Testing |
| `Auth__Jwt__SigningKeys__0__PrivateKeyPem` | EC P-256 private key, PEM `PRIVATE KEY` (PKCS#8) or `EC PRIVATE KEY` |

Everything else starts with the `appsettings.json` defaults, which `container-verify.sh` proves. A real deployment also sets the keys in the next table.

## Configuration a deployment sets

Environment variables use `Section__Key`, arrays `Section__Key__0`. Defaults are from `src/Host/TemplateName.Api/appsettings.json` unless marked.

| Key (env var form) | Default | Set it to |
| --- | --- | --- |
| `ASPNETCORE_ENVIRONMENT` | `Production` (the .NET default; the image does not set it) | `Production` for every deployed environment. `Staging` would expose OpenAPI and Scalar (see gotchas) |
| `ASPNETCORE_HTTP_PORTS` | `8080` in the image | Leave it, or change the port here only |
| `ConnectionStrings__Database` | empty (required) | The **runtime** login (no DDL) for the API; the DDL login only for `migrate` |
| `ConnectionStrings__Redis` | empty | Required only when `Caching__Provider=redis` |
| `Caching__Provider` | `memory` | `redis` to use Valkey/Redis |
| `Auth__Jwt__SigningKeys__0__KeyId`, `…__PrivateKeyPem` | `[]` (ephemeral key in Development and Testing only) | Required in Production |
| `Auth__Jwt__Issuer`, `Auth__Jwt__Audience` | `templatename`, `templatename-api` | Your names |
| `AllowedHosts` | `*` | `api.example.com;127.0.0.1;localhost` (public names plus `127.0.0.1` in a container; plus any host a load balancer probe sends) |
| `ForwardedHeaders__KnownProxies__0` / `__KnownNetworks__0` | `[]` (only loopback proxies trusted) | The proxy's address or CIDR, e.g. `10.0.0.0/24`. Validated on start |
| `Cors__AllowedOrigins__0` | `[]` | The front-end origins |
| `Auth__Links__ConfirmEmailUrl`, `Auth__Links__ResetPasswordUrl` | `http://localhost:3000/…?token={token}` | The real front-end URLs |
| `Notifications__Email__Host` / `Port` / `UseTls` / `Username` / `Password` / `From` / `FromName` | `localhost` / `1025` / `false` / empty / empty / `no-reply@localhost.test` / `TemplateName` | The real SMTP server. Password from a secret store. Any leftover `Auth:Email` key stops the host |
| `Auth__Seed__RunOnStartup` | `true` | Leave on; it seeds roles and permissions at each start |
| `Auth__Seed__AdminEmail`, `Auth__Seed__AdminPassword` | empty | Set **for the first start only**, then remove. Each start logs a warning while the password is still set |
| `Auth__DataProtection__ApplicationName` | `TemplateName` when missing (not in `appsettings.json`) | The same value on every instance of a farm |
| `Database__ApplyMigrationsOnStartup` | `false` | Never `true` in a deployed environment |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | unset | The collector, if any. Read once at host build |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | gRPC | `http/protobuf` to switch |
| `Serilog__MinimumLevel__Default` | `Information` | Leave; overrides at `Warning` for ASP.NET Core, EF Core and System |
| `Kestrel__Limits__MaxRequestBodySize` | `10485760` (10 MiB) | Raise for uploads |
| `Audit__Retention__Trails` | not set (off) | A window only if older trails may be lost; see [[modulith-backend Module - Audit]] |

The Auth sections (`Auth:Password`, `Auth:Verification`, `Auth:RefreshToken`, `Auth:Lockout`, `Auth:Mfa`, `Auth:StepUp`, `Auth:External`, `Auth:Retention`) have working defaults; see [[modulith-backend - Auth and Security]].

### Configuration sources per environment

| Environment | Where settings come from | Behaviour that differs |
| --- | --- | --- |
| Development (`dotnet run`, `launchSettings.json`, `https://localhost:5001`, `http://localhost:5000`) | `appsettings.json`, then a git-ignored `appsettings.Development.json`, **user secrets** (`UserSecretsId` in the API `.csproj`; `dotnet user-secrets set "ConnectionStrings:Database" "…" --project src/Host/TemplateName.Api`), then environment variables | Readable console logs, OpenAPI + Scalar, `exceptionDetails` in 500 responses, migrations on start only if `Database:ApplyMigrationsOnStartup` is set locally, ephemeral signing key allowed, no HSTS/redirect |
| Testing (integration tests) | `WebApplicationFactory` overrides | OpenAPI + Scalar; ephemeral key; harness migrates and seeds |
| Production (container) | Environment variables only | Compact JSON logs, HSTS and HTTPS redirection, no OpenAPI or Scalar, signing key required, never migrates on start |
| Production (IIS) | `appsettings.Production.json` in the site folder for non-secrets (the swap never touches it); **app pool environment variables** for secrets | As above |

`appsettings.Development.json` is git-ignored everywhere (`**/[Aa]ppsettings.[Dd]evelopment.json`); `appsettings.json` is tracked and holds no secret. There is no key-vault integration: inject secrets from your vault as environment variables.

## Behind a proxy or load balancer

- TLS ends at the proxy, load balancer or IIS https binding.
- Set `ForwardedHeaders:KnownProxies` or `KnownNetworks`. With both empty only loopback is trusted, so a remote proxy's `X-Forwarded-For` and `X-Forwarded-Proto` are ignored: every request looks like plain HTTP from one address, and the rate limiter puts every caller in one partition.
- The proxy must send `X-Forwarded-For` and `X-Forwarded-Proto`.
- Point the proxy's health probe at `/health/ready`.

## Migrations at deploy time

Two logins, one key:

| Login | Used by | Rights | Lives in |
| --- | --- | --- | --- |
| Migration (DDL) | The `migrate` process only | Create and alter schemas, tables, indexes (typically `db_owner` on this database) | Environment secret `MIGRATION_CONNECTION_STRING`, passed as `ConnectionStrings__Database` to that one process |
| Runtime | The running API | Read and write, `EXECUTE` where needed, no DDL | The API's own `ConnectionStrings__Database` |

- There is **no `ConnectionStrings:Migrations` key** on purpose (ADR 0033 D2): the DDL secret can never reach the running API by accident.
- The split is **unproven**: tests and `container-verify.sh` use one privileged login. Prove it on staging with a runtime login that is only `db_datareader` + `db_datawriter`.
- The database must exist, or the DDL login must be allowed to create it. In production create it yourself and make the DDL login its owner.
- **Expand, then contract** (ADR 0031). `migrate` runs before the swap, so the old code runs on the new schema for a while. Every migration adds only. A drop or rename goes in a later release, marked `[ContractMigration("reason")]` (an architecture test refuses one without it). After a contract release, rolling back to the previous release fails; restore the database first.
- **Failure.** `migrate` exits 1, the deploy job stops before `roll-out.sh`, the old version keeps serving. Migrations that applied before the failing one stay applied (each in its own transaction); the next run resumes. Never edit an applied migration.
- **Not shipped:** the upgrade-path test ADR 0031 requires (apply up to the previous release, load data, apply the rest). Each project must write it.
- Concurrent migrators are serialised by EF Core 9+ on the history table; untested here.

Details of migrations in code: [[modulith-backend - Data and Persistence]].

## The pipeline

| Workflow | Trigger | Does |
| --- | --- | --- |
| `ci.yml` | PR, push to `main`, dispatch, `workflow_call` | `build-test`, `template-smoke`, `licenses`, `container` (builds the image, runs `container-verify.sh`), `actionlint`, `scripts` (Pester + PSScriptAnalyzer) |
| `cd.yml` | Push to `main`, `workflow_call` from `release.yml`, dispatch | Calls `ci.yml`, then builds, verifies and deploys the image |
| `release.yml` | Push to `main` | release-please; when it cuts a release, calls `cd.yml` with `release: true` (no `secrets: inherit`) |
| `codeql.yml`, `gitleaks.yml`, `pr-title.yml` | PR / `main` / weekly | Scanning and commit lint; see [[modulith-backend - Tooling and CI]] |

### `cd.yml` jobs

| Job | Runs when | Does |
| --- | --- | --- |
| `detect` | Always | `is_template=true` when `.template.config/template.json` exists (only the template repo). Then `image` and everything after are skipped |
| `ci` | Always | Calls `ci.yml`, so what ships passed the PR checks |
| `image` | `ci` green, not the template repo | Checks the release ref and version, lower-cases the name, builds and pushes `ghcr.io/<owner>/<repo>/api` with SBOM and provenance (`mode=max`) as BuildKit attestations, GHA layer cache. Outputs the digest |
| `verify` | After `image` | Pulls by digest, runs `container-verify.sh` on it |
| `deploy-staging` | `DEPLOY_ENABLED=='true'` and (release or ref is `main`) | Environment `staging`: `docker run … migrate` with `MIGRATION_CONNECTION_STRING`; `roll-out.sh staging <image@digest>`; `curl` `$STAGING_URL/health/ready` (10 retries, 6 s apart, 15 s max each). Empty `STAGING_URL` fails the step |
| `deploy-production` | Release, after staging, `DEPLOY_ENABLED=='true'` | Environment `production` (approval gate): the same three steps with `PRODUCTION_URL` |
| `deploy-iis` | Release, after `verify`, `IIS_ENABLED=='true'` | Environment `production`, runner `[self-hosted, windows, iis]`: locked restore, `dotnet publish src/Host/TemplateName.Api -c Release -o publish`, then `deploy-iis.ps1` under Windows PowerShell 5.1. Does **not** wait for staging |

### What each trigger does

| Trigger | Image tags | Deploys |
| --- | --- | --- |
| Push to `main` | `sha-<short>`, `edge` | Staging (with `DEPLOY_ENABLED`) |
| Release from `release.yml` | `sha-<short>`, `x.y.z`, `latest` | Staging, then production after approval; IIS if `IIS_ENABLED` |
| Dispatch, no `release`, from `main` | `sha-<short>`, `edge` | As a push to `main` |
| Dispatch, no `release`, other ref | `sha-<short>` only | None (dry run) |
| Dispatch with `release`, from `v*` tag | `sha-<short>`, `x.y.z`, `latest` | As a release; `version` must equal the tag without `v` |
| Dispatch with `release`, from `main` | `sha-<short>`, `x.y.z`, `latest` | As a release |
| Dispatch with `release`, other ref | none (`image` fails: "A release runs only from main or a v* tag") | None |
| Any `version` not exactly `x.y.z` (pre-release, leading `v`, leading zero, multi-line) | none (`image` fails at "Check the version") | None |

Pre-releases can never be published, so `latest` never points at one.

### Concurrency

- Group `deploy-<ref>` for pushes (GitHub keeps only the newest pending run, which suits `edge`), `deploy-<ref>-release` for releases, so a later push cannot replace a waiting release. Never cancelled mid-run.
- Cost: a release commit is built twice (the push and the release call). Staging is rolled out twice and `sha-<short>` is re-pointed to the second digest. **Deploy by digest**, and make `roll-out.sh` tolerate two overlapping runs.
- `release.yml` has its own `Release` group: a release waiting for production approval blocks later release-please runs. Approve or reject promptly.

### Repeating a failed release

Run `cd.yml` by hand **from the tag `vX.Y.Z`** with `release` ticked and `version=X.Y.Z`. Never from a branch: `main` may be ahead and would ship under that version. No check stops a dispatch from an **old** tag: it publishes `latest` and deploys that old code to production.

### Repository settings

| Setting | Kind | Meaning |
| --- | --- | --- |
| `DEPLOY_ENABLED` | Repository variable | `true` turns on the Docker deploy jobs |
| `IIS_ENABLED` | Repository variable | `true` turns on `deploy-iis` |
| `IIS_SITE_PATH` | Repository variable | IIS site physical path |
| `IIS_APP_POOL` | Repository variable | The site's app pool |
| `IIS_HEALTH_URL` | Repository variable | `https://<public host>/health/ready`, never `http://localhost` |
| `CODEQL_ENABLED` | Repository variable | `false` skips CodeQL; anything else runs it |
| `STAGING_URL`, `PRODUCTION_URL` | Repository or environment variable | Base URLs for the smoke test |
| `MIGRATION_CONNECTION_STRING` | **Environment** secret on `staging` and `production` | The DDL login. Must be an environment secret: `release.yml` calls `cd.yml` without `secrets: inherit`, so a repository secret would not reach a release |
| `RELEASE_PLEASE_TOKEN` | Repository secret, optional | For the release PR |

Variables read in a job's `if` must be repository or organisation variables; environment variables are not visible there.

Environments: create `staging` and `production`, add required reviewers (needs a paid plan on a private repo). `deploy-production` and `deploy-iis` both use `production`, so a release that deploys both ways asks for approval twice. Restrict each environment's deployment branches and tags to `main` and `v*`, and protect `v*` with a tag ruleset: the ref check in `cd.yml` guards against mistakes, not against a writer who edits the workflow on a branch.

### GHCR

- `ghcr.io/<repository>/api`, pushed with `GITHUB_TOKEN` (`packages: write`). A new package is **private**; set visibility and link the repository on the package page. A deploy host pulls with a `read:packages` token.
- Inspect the SBOM and provenance with `docker buildx imagetools inspect <image>`.
- No `id-token` is requested. A cloud deploy should add `id-token: write` and the provider's federated login in its roll-out step instead of a long-lived key.
- The runner must reach the database: a GitHub-hosted runner usually cannot reach a private network. Use a self-hosted runner or a VPN.

## `build/deploy/roll-out.sh`

`roll-out.sh <environment> <image@digest>`. The only hook the Docker deploy jobs call, after the image is verified and the database migrated.

- Ships as a stub that prints what to replace and **exits 1**.
- The header carries two examples: SSH + Docker Compose (`IMAGE='$2' docker compose pull && up -d`) and Kubernetes (`kubectl set image deployment/api api="$2"` then `kubectl rollout status`).
- Keep credentials in environment secrets passed through `env:` on the workflow step. Use the digest, not a tag.

## `build/scripts/container-verify.sh`

`bash build/scripts/container-verify.sh <image>`. Run by `ci.yml` (`container` job) on every PR and by `cd.yml` (`verify`) on the pushed digest, so CI and CD cannot drift.

1. Starts a throwaway SQL Server (`VERIFY_SQL_IMAGE`, default `mssql/server:2022-latest`) on a private network with a generated SA password.
2. Runs `<image> migrate` twice (the first retried while SQL starts); both must exit 0.
3. Starts the image with `ASPNETCORE_ENVIRONMENT=Production`, `AllowedHosts=api.example.test;127.0.0.1;localhost` and the minimum configuration (a generated P-256 key).
4. Waits for Docker to report the `HEALTHCHECK` `healthy`.
5. `GET /health/ready` must return 200.
6. Asserts the configured user is not root.
7. Removes everything labelled `container-verify=<pid>`, printing logs first on failure.

- Needs `docker`, `openssl`, `curl`. `VERIFY_TIMEOUT` (default 120 s) bounds each wait.
- Secrets are generated per run, masked in Actions logs, passed with `-e NAME`, never written to disk.
- **Limit:** it starts against an empty database, so the outbox, jobs, delivery worker and seeding run with nothing to do. A data-dependent problem is not seen.

## IIS: `build/scripts/deploy-iis.ps1`

```powershell
./build/scripts/deploy-iis.ps1 -PublishPath publish -SitePath C:\inetpub\api -AppPool api -HealthUrl https://api.example.com/health/ready
```

| Parameter | Meaning |
| --- | --- |
| `-PublishPath` | The `dotnet publish` output; must hold `TemplateName.Api.dll` |
| `-SitePath` | IIS site physical path. Trailing separator dropped; a drive root is refused |
| `-AppPool` | Must exist and be **No Managed Code** |
| `-HealthUrl` | Public readiness URL that must answer 2xx after the swap |

The connection string is never a parameter: the script reads `ConnectionStrings__Database` (the DDL login) from the environment and never prints it. Runs on Windows PowerShell 5.1 and PowerShell 7. Exits 0 or 1 explicitly (robocopy leaves 1 or 3 in `$LASTEXITCODE` after a good copy, and the runner ends a step with `exit $LASTEXITCODE`).

### Order

| Step | Does | On failure |
| --- | --- | --- |
| 1. Preflight | `IISAdministration` module present; Hosting Bundle present (`%ProgramFiles%\IIS\Asp.Net Core Module\V2\aspnetcorev2.dll`); app pool exists with no CLR version; publish folder holds the DLL | Stops, nothing touched |
| 2. Migrate | `dotnet TemplateName.Api.dll migrate` from the publish folder while the old version still serves | Stops, site untouched, no `app_offline.htm` |
| 3. Back up | robocopy the site to `{SitePath}.previous` (a sibling, replaced, never merged) | Stops |
| 4. Swap | Write `app_offline.htm`, `robocopy /MIR` publish over site, remove `app_offline.htm` | Roll back |
| 5. Check | Poll `HealthUrl` every 3 s for up to 120 s, 10 s per request, TLS 1.2 forced on 5.1 | Roll back |
| 6. Roll back | Offline, mirror `.previous` back, online, fail ("the previous files were restored"). Restored files are **not** health-checked. If the restore fails the site is **left offline** on purpose | Database is never rolled back |

- **Server-owned files**: `appsettings.Production.json`, `app_offline.htm` and any `logs` folder are excluded (`/XF`, `/XD`) from backup, swap and restore, matched by name at any depth. **Everything else in the site folder is replaced**, so never keep other server-only files there.
- **First deploy failure** has no `.previous`. A failed health check leaves the new build online; a failed robocopy leaves the site offline with `app_offline.htm` until fixed.
- **Manual rollback**: mirror `.previous` back with `/MIR /XF appsettings.Production.json app_offline.htm /XD logs` while `app_offline.htm` is in place.
- robocopy exit 0 to 7 is success, 8 and above failure; `/R:3 /W:5`.

### The health URL trap

`IIS_HEALTH_URL` must be the **public https URL** with a certificate valid for that host. With an https binding, the ASP.NET Core Module passes `ASPNETCORE_ANCM_HTTPS_PORT`, HTTPS redirection 307s a plain `http://localhost` request to `https://localhost`, the certificate does not match, and the deploy rolls back a healthy app. On a web farm, add a `hosts` entry so the public name resolves to this server. `AllowedHosts` must list that host. Exempting `/health/*` from the redirect is an open ADR 0033 follow-up.

### Server settings

- .NET 10 **Hosting Bundle** installed after IIS. The publish is framework-dependent.
- One app pool per app, **No Managed Code**, least-privilege identity.
- Non-secret settings in `appsettings.Production.json` in the site folder. Secrets (runtime connection string, `Auth__Jwt__SigningKeys__0__PrivateKeyPem`, SMTP password) as **app pool environment variables** (Configuration Editor, `system.applicationHost/applicationPools`) or machine-level. Never in `web.config`: every publish overwrites it.
- Web farm: same database and same `Auth:DataProtection:ApplicationName` on every server; no shared key folder needed.
- Runner service account: write on the site folder **and its parent** (for `.previous`), read IIS configuration, network access to the database. Execution policy not `Restricted`.

### Tests

`build/scripts/tests/deploy-iis.Tests.ps1`: Pester tests with IIS, `dotnet`, health and robocopy calls mocked (61 `It` blocks, several data-driven with `-ForEach`; the docs count 89 cases). One runs real robocopy; three run the script in a child PowerShell to prove the exit code the runner sees. CI's `scripts` job runs them on PowerShell 7 on Linux with Pester 5.9.1 and PSScriptAnalyzer 1.25.0. **The IIS calls have never run against a real IIS server.** The manual checklist in `docs/deployment/iis.md` (first deploy, second deploy, health-failure drill, migration-failure drill, health URL from the runner account, green step on success, web farm) is the real verification and is mandatory before the first production release.

## Rolling back

- **Container:** redeploy the previous digest (better) or `x.y.z` tag through the same `roll-out.sh`. No automatic rollback, no blue/green, no canary. Find the previous digest in GHCR's version list or the previous `cd.yml` run's `image` output.
- **IIS:** automatic file rollback on failure; `.previous` is kept for a manual one.
- **Database:** never rolled back. Expand-only migrations make that safe until a contract migration ships.

## Production checklist (condensed)

From `docs/deployment/production-checklist.md`; "enforced" means a test, start-up validation or the pipeline refuses the wrong state.

- [ ] `ASPNETCORE_ENVIRONMENT=Production` on every deployed instance (default when unset; check it, since `Development` exposes Scalar and exception details).
- [ ] OpenAPI and Scalar off: enforced in Production by `Program.cs` and `HostTests.Scalar_is_not_mapped_in_production`. There is no job dashboard to protect.
- [ ] Valid certificate at the proxy, load balancer or IIS binding; proxy forwards the scheme. HSTS and redirection are enforced in code outside Development.
- [ ] Migrations by command only: `Database__ApplyMigrationsOnStartup` never `true` when deployed; `MIGRATION_CONNECTION_STRING` is the DDL login; the runtime login has no DDL rights.
- [ ] Secrets only from the environment or user secrets; none in `appsettings*.json`. gitleaks runs on every PR. Remove `Auth:Seed:AdminPassword` after the first start.
- [ ] **Data Protection key ring is persisted (`auth.DataProtectionKeys`) but NOT encrypted at rest.** No `ProtectKeysWith…` call exists. Anyone with a database copy can read TOTP secrets and pending single-use links. Add a key protector (certificate, Key Vault, DPAPI) with its own ADR before real users enrol authenticator apps. **Not satisfied by the template.**
- [ ] `ForwardedHeaders` set to the proxy's address or network; `AllowedHosts` = public names + `127.0.0.1` (container) + any LB probe host.
- [ ] Load balancer or monitor on `/health/ready`, with alerting.
- [ ] Read the production logs of a real sign-in and password reset once: masking covers only destructured properties named like `password`, `token`, `secret`, `otp`, `apikey`.
- [ ] Database backups scheduled and one restore tested. Restore the database **as a whole** (losing `auth.DataProtectionKeys` makes every TOTP secret unreadable). Protect backups like secrets.
- [ ] `Auth:Links`, `Notifications:Email`, `Cors:AllowedOrigins` point at real hosts (defaults are `localhost`).
- [ ] `roll-out.sh` written before `DEPLOY_ENABLED=true`; `production` (ideally `staging`) has required reviewers.
- [ ] Environment deployment branches = `main` + `v*`; tag ruleset on `v*`.
- [ ] `MIGRATION_CONNECTION_STRING` is an environment secret on each environment, not a repository secret.
- [ ] `container`, `codeql`, `gitleaks` (and `build-test`, `template-smoke`, `commit-lint`, `licenses`) are required checks; CODEOWNERS on `.gitleaks.toml` and `.github/`.
- [ ] For IIS: the manual checklist has been run on a test server.

## ADR 0033: delivery pipeline (summary)

| Point | Chosen | Rejected |
| --- | --- | --- |
| Runtime image (D1, D3) | `aspnet:10.0-noble-chiseled-extra` + the binary's own `healthcheck` mode probing `/health/live` | `aspnet:10.0` + curl (bigger, root-capable shell); chiseled with no `HEALTHCHECK` |
| Migration login (D2) | Same key `ConnectionStrings:Database`, set to the DDL login for the one process | A second `ConnectionStrings:Migrations` key |
| Workflow shape (D4, D5) | Reusable workflows: `cd.yml` calls `ci.yml`; `release.yml` calls `cd.yml` | One big `cd.yml`; a `workflow_run` chain |
| Deploying (D7, D8) | Real but dormant jobs behind `DEPLOY_ENABLED` and one hook; IIS script migrates **before** going offline | A concrete cloud target; no deploy jobs; the blueprint's offline-copy-migrate-online order |
| Scanning (D9, D10) | gitleaks CLI 8.30.1 pinned by SHA-256; CodeQL on unless `CODEQL_ENABLED=false` | gitleaks-action (needs a paid licence for orgs); CodeQL off by default |
| Template guard (D11) | `detect` job skips publish and deploy in the template repo | — |
| Attestations (D12) | BuildKit SBOM + provenance; no `id-token` | — |

Not built by design: load test, ZAP, image vulnerability scan, Kubernetes or cloud target, EF migration bundles, an `api` service in Compose. Still open: the ADR 0031 upgrade-path test, contract-phase runbook, operational runbooks (locked-out user, lost MFA device, rotating signing keys, restore, replaying dead letters), key-ring encryption, `/health/*` exemption from HTTPS redirection.

## Gotchas

- **`Staging` exposes the API reference.** `Program.cs` maps OpenAPI and Scalar whenever the environment is not `Production`, anonymously. Run every deployed environment as `Production` and vary configuration instead of the environment name.
- **The first deploy after setting `DEPLOY_ENABLED` fails** until `roll-out.sh` is replaced. Intended.
- **A release builds twice** and re-points `sha-<short>`. Deploy by digest.
- **Two approvals** for a release that deploys to both Docker production and IIS.
- **`deploy-iis` can finish before the staging smoke test.** It needs only `verify`.
- **No guard against a release dispatched from an old `v*` tag**, and a release from `main` is not compared with `Version.props`.
- **Docker Desktop-only checks were never run** locally when the pipeline was written; the `container` CI job is the first execution.
- **`appsettings.json` defaults point at `localhost`** (links, SMTP) and pass validation, so a deployment that forgets them starts fine and sends broken links.
- **A runtime login with DDL rights works silently.** Nothing checks the split.

## Doc vs code

- `docs/deployment/iis.md` says the script has 89 Pester tests. The test file has 61 `It` blocks; several are data-driven (`-ForEach`), so 89 cases is plausible but was not run here.
- `docs/services/api.md` (`Retention:Inbox`) names only `NotificationsInboxCleanup` as an inbox cleanup job "today". The Audit module also registers one (`AddInbox<AuditDbContext>` gives `AuditInboxCleanup`).
- The `.gitignore` comment above the `appsettings.Development.json` rule says "appsettings.json … should not be committed". The rule ignores only `appsettings.Development.json`; `src/Host/TemplateName.Api/appsettings.json` is tracked and is meant to be (it holds the defaults, no secrets).
- `docs/services/api.md`'s `healthcheck` row lists three output lines; the code (and `docker.md`) also print `unhealthy (307)` and `unhealthy (400)`.

## Open questions

- Will real projects deploy to IIS (as Greenstem's other apps do, see [[gma-api]]) or to containers? The IIS path is the only one with a complete roll-out, yet it is the least tested (mocked only).
- Who adds the Data Protection key protector, and which one (DPAPI on IIS, certificate, Key Vault)? The checklist says before real users enrol MFA.
- Does a runtime login with only `db_datareader` + `db_datawriter` survive start-up seeding? The seeder writes roles and permissions at every start, which needs write rights only, but this has not been proven.
- Should `/health/*` be exempted from HTTPS redirection so IIS can probe `http://localhost`? Open in ADR 0033.
- The upgrade-path migration test is required by ADR 0031 but absent; who writes the first one?

## Source

- [build/docker/Dockerfile](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/build/docker/Dockerfile)
- [docker-compose.yml](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docker-compose.yml) · [.env.example](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/.env.example) · [.dockerignore](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/.dockerignore)
- [.github/workflows/cd.yml](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/.github/workflows/cd.yml) · [ci.yml](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/.github/workflows/ci.yml) · [release.yml](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/.github/workflows/release.yml)
- [build/deploy/roll-out.sh](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/build/deploy/roll-out.sh)
- [build/scripts/deploy-iis.ps1](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/build/scripts/deploy-iis.ps1) · [build/scripts/tests/deploy-iis.Tests.ps1](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/build/scripts/tests/deploy-iis.Tests.ps1)
- [build/scripts/container-verify.sh](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/build/scripts/container-verify.sh)
- [src/Host/TemplateName.Api/HostCommand.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Host/TemplateName.Api/HostCommand.cs) · [Program.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Host/TemplateName.Api/Program.cs) · [appsettings.json](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Host/TemplateName.Api/appsettings.json)
- [docs/deployment/README.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/deployment/README.md) · [docker.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/deployment/docker.md) · [iis.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/deployment/iis.md) · [migrations.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/deployment/migrations.md) · [production-checklist.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/deployment/production-checklist.md)
- [docs/services/api.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/services/api.md) (configuration, health, environments)
- [docs/adr/0033-delivery-pipeline.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/adr/0033-delivery-pipeline.md)

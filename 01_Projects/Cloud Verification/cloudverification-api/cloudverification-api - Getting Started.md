---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/getting-started.md
---

> [!info] Mirrored from [Docs/getting-started.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/getting-started.md) at `764bd00`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Getting started

Cloud Verification API is the ASP.NET Core 8 Web API (`net8.0`) behind Greenstem's mobile and cloud verification system. It signs in the warehouse mobile apps, the salesman app and the web portal (staff and company accounts), and checks on every request that the caller's user, company, subscription and device are still allowed in.

It is multi-tenant: each `Company` row points at that company's own SQL Server database (credentials stored encrypted), and a mobile login is checked against the company's legacy VB6 tables there.

```
  callers                                this API                       stores and services
  ───────                                ────────                       ───────────────────
  mobile apps (warehouse modules,  ──►  /api/mobile/auth, /api/...  ──►  Cloud_Verification database
    Despatch)                                                             (ApplicationDbContext)
  salesman app                     ──►  /api/salesmanApp/auth       ──►  each company's own database
  web portal (staff, companies)    ──►  /api/web/auth, /api/...           (DatabaseValidationDbContext,
  Despatch / Warehouse backends    ──►  /api/web/auth (key caller),       legacy VB6 tables, read-only)
                                        /api/Notification/send      ──►  Firebase Cloud Messaging
                                                                    ──►  SMTP (invitations, codes)
```

## Prerequisites

| Tool | Why |
|---|---|
| .NET 8 SDK | Build and run (`net8.0`) |
| Access to a SQL Server with the `Cloud_Verification` schema | `ConnectionStrings:DefaultConnection`. Migrations can't build the schema from nothing (see [[cloudverification-api - Data Model#Migrations]]), so point at an existing database. |
| SQL Server LocalDB (`(localdb)\MSSQLLocalDB`) | The integration tests create and drop a throwaway database there |
| The team's shared `SecureKey` | Decrypts the company database credentials already stored in the database |
| A Firebase service-account JSON (optional) | Push notifications. Without it, start-up logs "Firebase initialization failed" and the API runs without push. |

## First run

1. Copy `appsettings.Development.example.json` to `appsettings.Development.json` (git-ignored, never published) and fill in:
   - `ConnectionStrings:DefaultConnection`
   - `Jwt:Key` (at least 32 characters; it must match the Despatch backend's if you test against it)
   - `SecureKey` (the team's shared key)
   - optionally `SmtpSettings:Password`, `ReviewerAccount:*` secrets, and `Firebase:ServiceAccountPath` (put the JSON under `Config/`, which is git-ignored)

   The API refuses to start without the first three (`Extensions/RequiredSecrets.cs`); the message names what's missing. Every setting is described in [[cloudverification-api - Configuration]].

2. Run it from the repo root:

   ```powershell
   dotnet build
   dotnet run
   ```

   The `https` launch profile listens on `https://localhost:7287` and `http://localhost:5082`; the `http` profile on `http://localhost:5082` only. Both set `ASPNETCORE_ENVIRONMENT=Development`.

3. Open Swagger UI at `/swagger` (served in every environment except Production). The web portal generates its API client from this document, so operation ids are `{Controller}_{Action}`: renaming an action renames the web's generated function.

4. `GET /health` answers `Healthy` (200) when the database can be reached, `Unhealthy` (503) when it can't.

> **`DefaultConnection` in a developer's settings may point at a shared, live database.** Never run `dotnet ef database update` unless you mean to change that database; generate the SQL instead ([[cloudverification-api - Data Model#Migrations]]).

## Running with the web portal

The web portal (`cloudverification-web`) proxies `/api/*` to the API in development:

```bash
VITE_ENABLE_MOCKS=false API_PROXY_TARGET=https://localhost:7287 pnpm dev
```

In Development the API uses the permissive `DevelopmentCORS` policy (any origin, with credentials), so the refresh cookie works either way.

## Tests

```powershell
dotnet test tests/CloudVerification.Api.Tests
```

Add `-c Release` while a `dotnet run` holds `bin/Debug`. Each run creates a LocalDB database, runs every test against a real API host, and drops it. See [[cloudverification-api - Testing]].

## EF Core tools

`dotnet-ef` 9.0.10 is a local tool (`.config/dotnet-tools.json`):

```powershell
dotnet tool restore
dotnet ef migrations script --context ApplicationDbContext --idempotent
```

Every `dotnet ef` command needs `--context ApplicationDbContext`, because the tools also find `DatabaseValidationDbContext`. The migration workflow is in [[cloudverification-api - Data Model#Migrations]].

## Before you change anything

- Record every change in `CHANGELOG.md` in the same commit ([[cloudverification-api - Contributing]]).
- `development` → preprod: pushing `development` (until it is merged into `main`) or `main` deploys preprod, migrations included ([[cloudverification-api - Deployment]]).
- The project compiles every `.cs` file under the repo. Don't add another C# project or sample folder at the root without excluding it in the `.csproj` (the tests are excluded already).

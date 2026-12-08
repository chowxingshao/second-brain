---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/Docs/repo-layout.md
---

> [!info] Mirrored from [Docs/repo-layout.md](https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/Docs/repo-layout.md) at `058ed53`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Repo layout

The project sits at the repo root: `CloudVerification.Api.csproj` and `CloudVerification.Api.sln` are side by side, next to the source folders. There is no project subfolder, so the project's default globs compile **every `.cs` file under the repo** (dot-folders, `bin/`, `obj/` and the excluded `tests/**` aside).

```
cloudverification-api/
├── Program.cs                     composition root: configuration, DI, middleware pipeline
├── CloudVerification.Api.csproj   the API project (net8.0)
├── CloudVerification.Api.sln      solution (dotnet build picks it up)
├── Controllers/                   HTTP endpoints; all extend BaseController
│   └── AuthenticationController/  the login surfaces: mobile, salesman app, web portal, passwords
├── Services/                      business logic and cross-cutting services, one folder per service
├── Repositories/                  data access over ApplicationDbContext, one folder per entity
├── Context/                       the two DbContexts, the audit interceptor, DB error helpers
├── Models/                        EF entities, legacy VB6 entities, options classes
├── Dtos/                          request/response shapes, one folder per entity, plus Shared/
├── MapperProfile/                 AutoMapper profiles (entity ↔ DTO)
├── Enums/                         Status, Role and the other enums
├── Exceptions/                    typed exceptions that BaseController maps to status codes
├── Extensions/                    query helpers, transactions, logging, security, settings loading
├── Validation/                    password and email-domain rules
├── Migrations/Application/        EF Core migrations for ApplicationDbContext
├── Scripts/                       hand-written SQL (Sql/) and server scripts (Server/)
├── tests/CloudVerification.Api.Tests/   integration tests (own project, excluded from the API's globs)
├── wwwroot/uploads/images/        uploaded profile images, served as static files
├── Docs/                          this documentation (Markdown only)
├── .github/                       deploy workflows and their PowerShell helpers
├── .config/dotnet-tools.json      pins dotnet-ef 9.0.10
├── appsettings*.json              configuration (see configuration.md)
├── CHANGELOG.md                   every change, by date
├── README.md                      the front page: what the API is, how to run it
└── CLAUDE.md                      the short map and the rules, for AI coding agents
```

## Source folders

| Folder | What lives there | Notes |
|---|---|---|
| `Controllers/` | One controller per resource (`CompanyController`, `DeviceController`, …) and `BaseController` | Controllers stay thin: validate, check company scope, call a repository or service, map to a DTO. See [[cloudverification-api - Architecture]] and [[cloudverification-api - API Reference]]. |
| `Controllers/AuthenticationController/` | `MobileAuthenticationController` (`/api/mobile/auth`), `SalesmanAppAuthenticationController` (`/api/salesmanApp/auth`), `WebAuthenticationController` (`/api/web/auth`), `AuthenticationController` (`/api/auth`, the password endpoints) | Login paths bypass `AuthenticationMiddleware`. See [[cloudverification-api - Authentication]]. |
| `Services/<Name>Service/` | An interface (`I<Name>Service`) and its implementation, sometimes with helpers | `Services/Middleware/` holds `AuthenticationMiddleware` and `CorrelationIdMiddleware`; `Services/AuthenticationService/` holds the mobile and web sign-in services. See [[cloudverification-api - Services]]. |
| `Repositories/<Entity>Repository/` | `I<Entity>Repository` and its implementation | Paging, search and filters are composed here, never in controllers. |
| `Context/` | `ApplicationDbContext` (partial, hand-written `OnModelCreating`), `DatabaseValidationDbContext`, `AuditSaveChangesInterceptor`, `UniqueConstraintMessages` (409 messages), `DatabaseUnavailable` (503 detection) | See [[cloudverification-api - Data Model]]. |
| `Models/` | EF entities of the main database; `Models/DatabaseValidationModel/` for the tenant's VB6 tables; `IAuditable`; options classes bound from configuration (`SmtpOptions`, `WebSessionSettings`, `WebPortalSettings`, `ImageUploadSettings`, `RefreshTokenSettings`, `ReviewerAccountSettings`); `JwtClaims` (claim names) | Column types are data annotations on the properties. |
| `Dtos/<Entity>Dtos/` | `CreateDto`, `ReadDto`, `UpdateDto`, `FullDetailDto` and request/response records per entity | `Dtos/Shared/` holds `ApiResponseDto<T>`, `ApiErrorResponseDto`, `PagedQueryDto`, `PagedResponseDto<T>`, `FilterEntry`/`FilterMap<T>`. The folder `CompanySubsciptionDtos` is spelled that way in the code. |
| `MapperProfile/` | One AutoMapper `Profile` per entity, found by assembly scan | |
| `Enums/` | `Status`, `Role`, `WebSessionKind`, `RecipientKind`, `PushDeliveryStatus`, `DatabaseConnectionStatus` | Values in [[cloudverification-api - Data Model#Enums]]. |
| `Exceptions/` | `ForbiddenAccessException` (403), `CodedBadRequestException` (400 with `code`), `RetryLaterException` and its `ServiceUnavailableException` (503) / `TooManyRequestsException` (429) | Mapping in [[cloudverification-api - Architecture#Errors exceptions and status codes]]. |
| `Extensions/` | `QueryableExtensions` (search, filters, sort, paging), `CompanyScopeQueryExtensions` (`.InCompany`), `DbContextTransactionExtensions` (`InTransactionAsync`), `LoggingExtensions`, `LoginProtectionExtensions`, `SecurityExtensions`, `RequiredSecrets`, `ServerSettingsFile`, `FilterEntryExtensions` | |
| `Validation/` | `PasswordRules` (staff password strength), `EmailDomainRules` (staff emails on `greenstem.com.my`) | |

## Database and scripts

| Path | What it is |
|---|---|
| `Migrations/Application/` | EF Core migrations for `ApplicationDbContext`, starting with the deliberately empty `InitialBaseline`, plus `ApplicationDbContextModelSnapshot.cs` |
| `Scripts/Sql/001_CreateCodeSequences.sql` | The `Seq_*` sequences, from before migrations were adopted. Leave it in place. |
| `Scripts/Sql/002_…`, `004_…`, `005_…` | Read-only checks to run before a migration (duplicates before unique indexes, staff email domains, staff ids) |
| `Scripts/Sql/003_…`, `006_…` | Data fixes. Preview by default; `@Apply = 1` changes data. |
| `Scripts/Server/Export-ServerSettings.ps1` | Read-only IIS script that exported an app pool's settings for the server-settings cut-over |

The list with one line each is in [[cloudverification-api - Data Model#Hand-written SQL]].

## Deploy

| Path | What it is |
|---|---|
| `.github/workflows/deploy.yml` | The reusable deploy: build, test, script migrations, then on the IIS runner write settings, go offline, migrate, copy, wait for `/health` |
| `.github/workflows/deploy-preprod.yml`, `deploy-production.yml` | Callers with each environment's folders, URL, runner label and GitHub environment |
| `.github/deploy/*.ps1` | `Write-ServerSettings.ps1` (validates `CV_API_APPSETTINGS` and writes `appsettings.Server.json`), `Protect-SecretFiles.ps1`, `Invoke-MigrationScript.ps1` (one transaction), `Test-DeployScripts.ps1` |

See [[cloudverification-api - Deployment]].

## Files that never reach git or the server

| Path | Why |
|---|---|
| `appsettings.Development.json` | Local secrets (copy the `.example`) |
| `appsettings.Server.json` | Written by the deploy on the server |
| `Config/*.json` | Firebase service-account keys |
| `ServerSettings/` | Local drafts of the `CV_API_APPSETTINGS` secrets |
| `logs/` | Serilog output |

The `.csproj` also keeps the example settings files, `Config/**` and `ServerSettings/**` out of the published output.

## Docs

`Docs/` is Markdown only, since the project compiles every `.cs` file under the repo. `Docs/README.md` is the index; plans, specs and roadmaps live under `Docs/superpowers/`, like the web repo's `docs/superpowers/`.

---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, api, configuration, deployment]
---

# cloudverification-api - Configuration and Running

How to build and run `cloudverification-api` locally, what each configuration key does, the CORS setup, the state of the committed secrets, and what the repo does not say about deployment.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-api - Architecture]] · [[cloudverification-api - Auth and Access Control]] · [[cloudverification-api - Data Model]]

Last checked against source: 2026-11-13. Nothing here was run.

## Requirements

- .NET 8 SDK
- A SQL Server instance holding the `Cloud_Verification` database, with its schema already in place
- For push: a Firebase service-account key file
- For email: an SMTP account

## Commands

From the repo root:

```powershell
dotnet build
dotnet run --project Mobile_Cloud_Verification
```

- Listens on `http://localhost:5082` and `https://localhost:7287` (from `Properties/launchSettings.json`).
- Swagger UI at `/swagger`. The launch profiles open it in the browser.
- All launch profiles set `ASPNETCORE_ENVIRONMENT=Development`.

EF Core tooling is a local tool:

```powershell
dotnet tool restore
dotnet ef dbcontext scaffold ...
```

`dotnet-ef` is pinned at 9.0.10 in `Mobile_Cloud_Verification/.config/dotnet-tools.json`. There are no migrations to apply; see [[cloudverification-api - Data Model#Schema management]].

A second `Mobile_Cloud_Verification.sln` sits inside the project folder. The one at the repo root is the one the repo's own guide uses.

## Setting up a database

The repo does not contain the schema. To stand up a new environment:

1. Restore or script the `Cloud_Verification` database from an existing environment.
2. Run `Scripts/Sql/001_CreateCodeSequences.sql` once. It is idempotent.
3. Point `ConnectionStrings:DefaultConnection` at it.

Without step 2, inserts fail: EF Core omits the code column and expects the database default to fill it.

The Bluetooth printer tables live in the same database and are also not scripted in the repo.

## Configuration keys

One file: `Mobile_Cloud_Verification/appsettings.json`. There is no `appsettings.Development.json` and no environment-specific override in the repo.

| Key | Used by | Purpose |
| --- | --- | --- |
| `ConnectionStrings:DefaultConnection` | Both registered DbContexts | The central database |
| `Jwt:Key` | `Program.cs`, `TokenService` | HS256 signing key for every token |
| `Jwt:Issuer` | `TokenService` | Written into tokens; not validated |
| `Jwt:Audience` | nothing | Unused |
| `SecureKey` | `EncryptionService` | Master key for tenant database credentials |
| `SmtpSettings` | `EmailService` | `Host`, `Port`, `Username`, `Password`, `EnableSsl`, `FromEmail`, `FromName` |
| `Firebase:ServiceAccountPath` | `FirebaseInitializer` | Path to the service-account key, relative to the working directory |
| `ImageUploadSettings` | `ImageUploadService` | `DirectoryPath` (`wwwroot/uploads/images`), `AllowedExtensions`, `MaxFileSizeBytes` (5 MB) |
| `ReviewerAccount` | `MobileAuthHelperService`, salesman controller | The app-store review account: email, password hash and salt, profile, company, database credentials, Google Maps values, module list |
| `AuditLog:Projects` | `UserActivityController` | List of `{ Name, Path }` log locations to read. Fallback: `AuditLog:Path` |
| `AppSettings:BaseUrl` | nothing found | Present, unused |
| `Logging:LogLevel` | ASP.NET Core | Includes levels for EF Core and its SQL command logging |
| `AllowedHosts` | ASP.NET Core | `*` |

Standard ASP.NET Core configuration applies, so any key can be overridden by an environment variable with `__` as the separator, for example `Jwt__Key` or `ConnectionStrings__DefaultConnection`. That is the route to getting secrets out of the file without code changes.

## CORS

Two policies in `Program.cs`:

| Policy | When | Rule |
| --- | --- | --- |
| `DevelopmentCORS` | `ASPNETCORE_ENVIRONMENT=Development` | Any origin, method and header |
| `AllowReactApp` | Otherwise | Fixed origins, any method and header, credentials allowed |

`AllowReactApp` origins:

- `http://localhost:3000`, `https://localhost:3000`
- `https://cloudverification-admin.greenstem.com.my`
- `https://cloudverification-web.greenstem.com.my`

The last two are the production addresses of [[cloudverification-admin]] and [[cloudverification-web]]. The API's own production address is not recorded in the repo.

CORS only limits browsers. The mobile apps and other backends are not affected by it.

## Secrets

**`appsettings.json` is committed with live values.** The repo's own `CLAUDE.md` says so. What is exposed to anyone who can read the repository or its history:

| Secret | Consequence if misused |
| --- | --- |
| Central database connection string, with password | Full read and write of the verification database |
| `Jwt:Key` | Forge a token for any user, company or staff member |
| `SecureKey` | Together with the database, decrypt every customer's database credentials |
| SMTP password | Send mail as the system's sender |
| Reviewer account database credentials | Direct access to the review database |
| A commented-out second connection string, with password | Access to whatever server it names |
| `Config/greenstem-app-firebase-adminsdk-*.json` | Send push notifications as the Greenstem Firebase project |

On the Firebase file: `.gitignore` has a rule for it, but the file was committed first (commit `261fd50`), so git keeps tracking it. An ignore rule does not untrack a file.

What fixing this takes, in order:

1. **Rotate** every value above. Removing them from the file does not help while old commits still hold them.
2. Move them to environment variables or user-secrets and leave placeholders in `appsettings.json`.
3. `git rm --cached` the Firebase key and supply it at deploy time.
4. Rotating `SecureKey` needs a one-off job that decrypts every company's four database fields with the old key and re-encrypts with the new one.
5. Rotating `Jwt:Key` logs everyone out and invalidates every 360-day salesman token. Other backends that validate these tokens need the new key at the same time.
6. Decide whether to rewrite git history. It is only worth it once everything is rotated.

No values are recorded in this vault.

Also in `.gitignore`: `loadtest/`, added on 2026-10-09 because its `users.csv` holds test-login passwords, and `.claude/`.

## Deployment

**Not documented in the repo.** What can and cannot be read from it:

- No Dockerfile, no compose file, no publish profile, no IIS `web.config`.
- `.github/workflows/` exists and is empty.
- `launchSettings.json` has an IIS Express profile, which is a local development default, not evidence of production hosting.
- The audit log viewer reads other backends' log files by path, so in production this API shares a machine or a file share with `WarehouseBackend` and `SparepartsManagementBackend`.
- Uploaded images are written under the application's own `wwwroot`. A redeploy that replaces the folder loses them unless the path is preserved or redirected.
- OTPs and nothing else are held in process memory. The API can restart freely, but cannot run as several instances without breaking password reset.

In a non-Development environment the differences are: the `AllowReactApp` CORS policy applies, and nothing else. Swagger stays on. HTTPS redirection is on in both.

## Branches

`main` is the only branch that matters for reading the code. Seven remote branches hold unmerged work; the list is in [[cloudverification-api#Status and gaps]]. Three of them (`perf/reduce-login-cost`, `fix/login-resilience-phase1`, `feature/login-stress-test-suite`) are about login cost under load and were last touched in late September 2026.

## Dependencies

From `Mobile_Cloud_Verification.csproj`.

| Package | Version | Used |
| --- | --- | --- |
| `Microsoft.EntityFrameworkCore.SqlServer`, `.Design` | 9.0.9 | yes |
| `Microsoft.AspNetCore.Authentication.JwtBearer` | 8.0.0 | yes |
| `System.IdentityModel.Tokens.Jwt` | 8.13.1 | yes |
| `Microsoft.IdentityModel.JsonWebTokens` | 8.14.0 | transitively |
| `AutoMapper`, `AutoMapper.Extensions.Microsoft.DependencyInjection` | 12.0.1 | yes |
| `Isopoh.Cryptography.Argon2` | 2.0.0 | yes |
| `FirebaseAdmin` | 3.4.0 | yes |
| `Swashbuckle.AspNetCore` | 9.0.5 | yes |
| `BCrypt.Net-Core` | 1.6.0 | no |
| `MailKit`, `MimeKit` | 4.14.x | no |
| `Flurl.Http` | 4.0.2 | no |
| `JWT` | 11.0.0 | no |
| `Newtonsoft.Json` | 13.0.4 | no |
| `itext.pdfhtml` | 6.3.1 | no; one stray `using` only |

"No" means no code in the project calls the package. Removing them was not tested.

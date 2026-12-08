---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/Docs/configuration.md
---

> [!info] Mirrored from [Docs/configuration.md](https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/Docs/configuration.md) at `058ed53`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Configuration

Standard ASP.NET Core configuration. Secrets are **not in git**: `appsettings.json` holds the non-secret settings and empty placeholders for the secrets.

## Where settings come from

Later sources win:

| # | Source | Holds | In git |
|---|---|---|---|
| 1 | `appsettings.json` | Non-secret settings and defaults; empty placeholders for secrets | yes |
| 2 | `appsettings.{Environment}.json` | `Development`: a developer's secrets (copy `appsettings.Development.example.json`). `Production`: production's non-secret values (`WebPortal:BaseUrl`) | Production only |
| 3 | Environment variables (`Section__Key`) | The tests' overrides; formerly the IIS app pools' settings | — |
| 4 | Command-line arguments | | — |
| 5 | `appsettings.Server.json` | A server's settings, written by the deploy from the `CV_API_APPSETTINGS` GitHub secret | no |

`appsettings.Server.json` is added last by `Program.cs` (`Extensions/ServerSettingsFile.cs`), so on a server it wins over environment variables; the API logs a warning naming (never valuing) every setting that is set in both. The environment comes from `ASPNETCORE_ENVIRONMENT`: `Development` locally (launch profiles), `Testing` in the tests. Nothing in the repo sets it for IIS (`web.config` doesn't), and ASP.NET Core then defaults to `Production`, so the servers load `appsettings.Production.json` unless their app pool sets another environment.

The project has no `UserSecretsId`, so .NET user secrets are not loaded; use `appsettings.Development.json` or environment variables locally.

How servers get their settings, and the cut-over from app pool variables, is designed in [superpowers/specs/2026-12-02-server-settings-from-github-design.md](https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md). `appsettings.Server.example.json` lists every name a server may set; keep it in step when a setting is added or removed.

## Secrets

Never commit these, never log them, and never put them in the changelog or these docs.

| Setting | For | Required |
|---|---|---|
| `ConnectionStrings:DefaultConnection` | The `Cloud_Verification` database | yes: start-up stops without it |
| `Jwt:Key` | Signs and validates every JWT. At least 32 characters; must match the Despatch backend's | yes |
| `SecureKey` | Encrypts and decrypts each company's database credentials. Never change it without re-encrypting the stored credentials | yes |
| `SmtpSettings:Password` | Staff invitations, password reset codes | for email |
| `ReviewerAccount:PasswordHashed`, `PasswordSalted`, `DatabasePassword` | The app-store reviewer account | for the reviewer login |
| `WebSession:ServerClientKeys` | Keys of trusted servers (the Despatch backend), an array; a second entry during a rotation | for key callers |
| `Firebase:ServiceAccountPath` | Path to the Firebase service-account JSON (the file itself is never committed; locally under `Config/`, on a server written by the deploy from `CV_API_FIREBASE_KEY`) | for push |

The three required ones are checked by `Extensions/RequiredSecrets.cs`; the error names the missing setting and where it should come from.

## Settings by section

Defaults are those in `appsettings.json` or, where it has none, the code's.

### Authentication and sessions

| Setting | Default | Meaning |
|---|---|---|
| `Jwt:Issuer` | `MyApiIssuer` | Written into tokens; not validated (`ValidateIssuer = false`) |
| `Jwt:Audience` | `MyApiAudience` | Not read by the code |
| `RefreshTokenSettings:DefaultLifetimeDays` | `1` | Mobile/salesman refresh token lifetime |
| `RefreshTokenSettings:LifetimeDaysByApplication:<code>` | `SMA` = `30` | Per-application override, keyed by the application code stored on the session |
| `WebSession:AccessTokenMinutes` | `15` | Web portal access token |
| `WebSession:RememberMeDays` | `30` | A "Remember me" sign-in and its cookie |
| `WebSession:SessionHours` | `12` | Server-side limit of a sign-in without "Remember me" (its cookie ends with the browser session) |
| `WebSession:ReuseGraceSeconds` | `30` | A replaced refresh token presented again within this window is two tabs, not theft |
| `WebSession:CookieName` | `cv_web_rt` | The refresh cookie |
| `WebSession:CookieSameSite` | `Lax` | `None` only for a portal on another site |
| `WebSession:ServerClientKeys` | none | See Secrets |
| `ReviewerAccount:*` | see `appsettings.json` | The reviewer demo account: email, user and company names, database server/name/user/port, Google Maps ids, and the canned `AvailableModules` list. Secrets as above |

Details: [[cloudverification-api - Authentication]].

### Login protection and hashing

| Setting | Default | Meaning |
|---|---|---|
| `PasswordHashing:MaxConcurrentHashes` | `0` (one per core) | Argon2 hashes running at once |
| `PasswordHashing:QueueTimeoutSeconds` | `10` | A hash waiting longer gets 503 `SERVICE_BUSY` |
| `LoginProtection:MaxFailedAttempts` | `10` | Wrong passwords per email and account kind… |
| `LoginProtection:FailedAttemptWindowMinutes` | `15` | …within this window, then 429 `TOO_MANY_ATTEMPTS` |
| `LoginProtection:PerIpPermitLimit` | `0` (off) | Requests per IP to login/password endpoints. Off because the Despatch and Warehouse backends sign everyone in from one IP |
| `LoginProtection:PerIpWindowSeconds` | `60` | Window of the per-IP limit |
| `DatabaseValidation:ConnectTimeoutSeconds` | `5` | How long a mobile login waits for the company's own database |
| `DatabaseValidation:SkipWhenUnreachableApplications` | `["SMA"]` | Application codes whose login skips the VB6 check when the company database can't be reached (others get 503 `COMPANY_DATABASE_UNAVAILABLE`) |

Details: [[cloudverification-api - Services#Login protection]].

### Web portal, notifications, email, uploads

| Setting | Default | Meaning |
|---|---|---|
| `WebPortal:BaseUrl` | unset (production: in `appsettings.Production.json`) | The web portal's https origin. Makes invitation and push links absolute; unset means pushes carry no link |
| `Notifications:RetentionDays` | `90` | Notification history and inbox items older than this are purged daily |
| `SmtpSettings:Host`, `Port`, `Username`, `EnableSsl`, `FromEmail`, `FromName` | see `appsettings.json` | SMTP for invitations and codes (`System.Net.Mail`) |
| `ImageUploadSettings:DirectoryPath` | `wwwroot/uploads/images` | Where profile images are written |
| `ImageUploadSettings:AllowedExtensions` | `.jpg .jpeg .png .gif .webp .bmp` | |
| `ImageUploadSettings:MaxFileSizeBytes` | `5242880` (5 MB) | |
| `Firebase:ServiceAccountPath` | empty | See Secrets |

### Platform admin

| Setting | Meaning |
|---|---|
| `PlatformAdmin:Email` | When no staff account is `Active`, start-up invites this address as the first admin ([[cloudverification-api - Services#Platform admin seeder]]) |
| `PlatformAdmin:Name` | Optional name for that staff row |

Set these only through environment variables, `appsettings.Development.json` or `CV_API_APPSETTINGS` (never in the committed files), and only for a new database.

### CORS, hosting, logging

| Setting | Default | Meaning |
|---|---|---|
| `Cors:AllowedOrigins` | none | Extra origins for the `AllowReactApp` policy. Built in: `http(s)://localhost:3000`, `https://cloudverification-admin.greenstem.com.my`, `https://cloudverification-web.greenstem.com.my` |
| `AllowedHosts` | `*` | |
| `Serilog:*` | console + daily JSON file | Levels and sinks ([[cloudverification-api - Error Handling and Logging#Logging]]) |

CORS policies: `DevelopmentCORS` (Development: any origin echoed, with credentials, which the refresh cookie needs) and `AllowReactApp` (everywhere else: the fixed list plus `Cors:AllowedOrigins`, any method and header, with credentials). Swagger is served everywhere except `Production`; HSTS (one year, no subdomains) is sent outside `Development` and `Testing` (`Extensions/SecurityExtensions.cs`).

### Leftovers

| Setting | Status |
|---|---|
| `AppSettings:BaseUrl` | Not read by the code |
| `AuditLog:Projects` (or `AuditLog:Path`) | Read by `UserActivityController`'s log-file endpoints: a list of `{ Name, Path }` folders of log files on the API's machine. The committed value points at a developer's local folders ([[cloudverification-api - API Reference#UserActivityController api/UserActivity]]) |

## Adding a setting

1. Add it to `appsettings.json` with a safe default (or an empty placeholder for a secret), and bind it with `Configure<T>` or read it where it's used.
2. If a server may need to set it, add its name to `appsettings.Server.example.json`.
3. If it's a secret: add it to `appsettings.Development.example.json` as an empty value; if the API can't run without it, to `RequiredSecrets.Keys`.
4. Record it in `CHANGELOG.md`, with **Action required** when servers need a value before the next deploy.

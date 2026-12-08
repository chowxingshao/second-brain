---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/CHANGELOG.md
---

> [!info] Mirrored from [CHANGELOG.md](https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/CHANGELOG.md) at `058ed53`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Changelog

All notable changes to this project are recorded here, newest first.

Entries are grouped by date (`YYYY-MM-DD`) and then by type: **Added**, **Changed**,
**Fixed**, **Removed**, **Security**, **Database**. Anything that needs a manual step on
deploy (running a migration or SQL script, a new config key) goes under **Database** or is
marked **Action required**.

History before 2026-11-17 is not recorded here; see `git log`.

## 2026-12-03

### Added

- `README.md` at the repo root, the front page for people: what the API is, who calls it, how to run it and its tests, where the docs are, and the two things to know before pushing (the changelog rule; pushing `development` deploys preprod). Documentation only.

- Developer documentation for the API in `Docs/`, one page per topic, modelled on the web portal's docs and indexed in `Docs/README.md`: `getting-started.md`, `repo-layout.md`, `architecture.md` (pipeline, DI, `BaseController` envelope, exception → status mapping, paging, company scope), `data-model.md` (every table, key, relationship, `Seq_*` sequence, unique index and migration), `api-reference.md` (every endpoint with its roles and DTOs), `authentication.md`, `services.md`, `notifications.md`, `error-handling-and-logging.md` (with every error code), `configuration.md` (every setting and its default), `testing.md`, `deployment.md` and `contributing.md`. `data-model.md`, `api-reference.md`, `authentication.md`, `services.md` and `notifications.md` end with a "Known quirks" list: what looked wrong or surprising in the code while the page was written, including places where `CLAUDE.md` disagrees with the code (Argon2i rather than Argon2id, `System.Net.Mail` rather than MailKit, no PDF generation) and possible security problems for the team to review (the salesman app login checks no password; tokens without a role skip the per-request checks). Nothing in the code was changed. Documentation only.

### Changed

- `CLAUDE.md` rewritten as a short guide for AI coding agents, in the web repo's shape: a map of the folders with the `Docs/` page to read for each, the rules that break things when ignored (changelog, migrations and `dotnet ef database update`, keys and `Seq_*` sequences, unique indexes, transactions, audit, `BaseController` and typed exceptions, company scope, rate limiting, Argon2 settings, logging, secrets), the checks to run before finishing, common tasks and branches. The detail it used to carry (web sessions, platform admin, notifications, settings, CORS, deploy steps) now lives only in `Docs/`. It no longer says passwords use Argon2id, email uses MailKit, OTP codes live in `IMemoryCache` or the API generates PDFs: none of that matched the code. `Docs/README.md` and `Docs/repo-layout.md` mention the new `README.md`, and `Docs/configuration.md` no longer calls the SMTP settings MailKit. The "Known quirks" in `Docs/services.md`, `Docs/authentication.md` and `Docs/data-model.md` now say "earlier versions of `CLAUDE.md`" where they quoted claims it no longer makes. Pointers to `CLAUDE.md` sections that no longer exist now point at the docs: the start-up error for a missing required setting (`Extensions/RequiredSecrets.cs`) says "See Docs/configuration.md", the deploy's missing-migration error (`.github/workflows/deploy.yml`) names `Docs/data-model.md`, and so does a `.gitignore` comment. No behaviour changes beyond those two messages.

- The plans, specs and roadmaps moved into `Docs/superpowers/`, as in the web repo: `Docs/superpowers/login-load-roadmap.md`, `Docs/superpowers/server-setup-check.md`, `Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md` (was `Docs/server-settings-from-github.md`) and `Docs/superpowers/plans/2026-12-02-server-settings-from-github.md` (was `Docs/server-settings-from-github-plan.md`). The references in `CLAUDE.md`, the deploy scripts' messages (`.github/deploy/*.ps1`, `.github/workflows/deploy.yml`), `Scripts/Server/Export-ServerSettings.ps1` and a comment in `Extensions/ServerSettingsFile.cs` point at the new paths. Older changelog entries keep the paths they had. No behaviour changes.

- `Docs/server-settings-from-github.md`, the cut-over steps, now has what preprod's cut-over showed was missing. Steps 0–3 are marked done for preprod. Documentation only; nothing changes in the API or its deploy. The additions:
  - Step 0: the command that creates `C:\inetpub\secrets\<pool>` and grants the runner's account (NETWORK SERVICE) access. Without it the deploy stops at **Write the server settings**.
  - Step 1: settings that were only on the app pool must be added to `CV_API_APPSETTINGS` by hand, because the start-up warnings can't name them. That covers preprod's `Cors:AllowedOrigins` (the preprod web portal's origin) and `ReviewerAccount:*`.
  - Steps 2–3: the PowerShell commands that list the start-up warnings and the pool's remaining variables, both by name only.
  - Step 4: what production still needs: its `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY` secrets, and the five `VITE_FIREBASE_*` values in the production web portal's `config.js` for browser push.
  - Risks: every service running as NETWORK SERVICE can read the secret files; a pool-only setting is lost silently.

- `Docs/server-settings-from-github.md`, step 4 (production): production's `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY` secrets now exist, so the step lists what to check in the master copy before Gate 2. It also records that production's API still runs a build from before the change (no `/health`, no `production` branch yet), and that production's web portal is still the old site with no `config.js`. That file is created when the rebuilt web portal goes to production, not before. In `Docs/login-load-roadmap.md`, Gate 1's preprod-secrets item is ticked, and Gate 2's production-secrets item notes that the secrets exist but their master copy is unchecked. Documentation only; nothing changes in the API or its deploy.

- `Docs/login-load-roadmap.md`: Part 4 (client-app fixes and API follow-ups) is skipped for now, so release no longer waits on it. Gate 2's Warehouse item is ticked as accepted. Without those fixes, an overloaded database or a busy hash gate still signs Warehouse, web portal and other app users out, as it did before the login load protection. The per-IP login limit stays off, and old `UserSession` rows aren't purged. Documentation only; nothing changes in the API or its deploy.

## 2026-12-02

### Added

- A `Docs/` folder for plans and write-ups. `Docs/README.md` indexes it. The first page, `Docs/login-load-roadmap.md`, lists what's left after the login load protection work: server and measuring steps, client-app fixes, API follow-ups and the two release gates. Documentation only; nothing changes in the API or its deploy.
- `Docs/server-setup-check.md`, for roadmap Part 3, steps 2 and 3. It has a read-only PowerShell script for the IIS server that lists:
  - the cores and RAM;
  - every site and app pool, with its current CPU limit;
  - whether SQL Server runs on the machine;
  - which database server each API site uses (the name only; the connection string is never printed).

  It also has the `appcmd` commands that set an app pool CPU limit:
  - production at 80% `ThrottleUnderLoad`;
  - preprod at a hard 25% `Throttle`, so a preprod load test can't slow production, which runs on the same server.

  **Action required (IIS server, by hand):** run the script, then set the limits. Changing an app pool's settings recycles it.
- `Docs/server-settings-from-github.md`, a draft design for moving the servers' settings out of IIS app pool variables. Each environment would get one GitHub secret (`CV_API_APPSETTINGS`) that the deploy validates and writes as `appsettings.Server.json`, plus `CV_API_FIREBASE_KEY` for the Firebase key. The doc also covers the cut-over order. Documentation only; nothing is built yet.
- `Docs/server-settings-from-github-plan.md`, the task-by-task implementation plan for that design. Documentation only.
- `.github/deploy/Write-ServerSettings.ps1`, the deploy step that turns the `CV_API_APPSETTINGS` secret into `appsettings.Server.json` and `CV_API_FIREBASE_KEY` into the Firebase key file. It refuses empty or invalid JSON, or a missing `ConnectionStrings:DefaultConnection`, `Jwt:Key` or `SecureKey`, without printing any value, and masks the values in the GitHub log. `.github/deploy/Test-DeployScripts.ps1` checks it locally. Not wired into the workflow yet.
- `.github/deploy/Protect-SecretFiles.ps1`: removes inherited permissions from the deploy's secret files, so only Administrators, SYSTEM, the deploy's own account and the site's app pool can read them, not every app pool on the server. Not wired into the workflow yet.
- `Scripts/Server/Export-ServerSettings.ps1`, run once on the IIS server per API app pool. It collects the settings that pool's API reads (machine-wide, app pool and per-site `aspNetCore` variables), prints only their names and where each came from, and writes them as the first `CV_API_APPSETTINGS` JSON to an Administrators-only file.
- `appsettings.Server.example.json`: every setting a server may set, with empty values, as the template for the `CV_API_APPSETTINGS` secret. What each one is for is in `CLAUDE.md`, Configuration. It is not published with the API.
- A limit on how many Argon2 password hashes run at once (`PasswordHashGate`). A burst of logins used to run every hash at once, each taking 64 MB and all CPU cores, which could exhaust the server and slow every request. Extra hashes now wait in a queue. One that waits longer than `PasswordHashing:QueueTimeoutSeconds` (10) gets **503** with code `SERVICE_BUSY` and `Retry-After`. Settings: `PasswordHashing:MaxConcurrentHashes` (0 = one per CPU core).
- A per-email limit on wrong passwords for `POST /api/mobile/auth/login`, `POST /api/salesmanApp/auth/Salesman-login`, `POST /api/web/auth/staff/login`, `POST /api/web/auth/company/login` and `POST /api/auth/change-password`. After `LoginProtection:MaxFailedAttempts` (10) wrong passwords within `LoginProtection:FailedAttemptWindowMinutes` (15), that email gets **429** `TOO_MANY_ATTEMPTS` with `Retry-After`, without a hash, until the window ends. A correct password clears the count. Mobile users, staff and companies are counted separately. The counts are kept in memory, so they reset when the app pool recycles. Someone who knows an email can lock that account out for up to 15 minutes this way.
- A per-IP request limit on the login and password endpoints: the five routes above, plus `POST /api/mobile/auth/switch-company` and every `/api/auth` endpoint. It is **off by default** (`LoginProtection:PerIpPermitLimit` = 0). The Despatch and Warehouse backends sign in all their users from one server IP, so any per-IP limit would apply to all of their users at once. Turn it on (for example 300 per `LoginProtection:PerIpWindowSeconds`, 60) only once those backends are exempt or forward the caller's address. When it is on, a caller over the limit gets **429** `RATE_LIMITED` with `Retry-After`. Refresh endpoints are never limited. A proxy or CDN in front of the API would also make every caller share one address. While the limit is off, the per-email limit and the hash gate are what protect logins.
- Optional settings `PasswordHashing:*`, `LoginProtection:*`, `DatabaseValidation:ConnectTimeoutSeconds` and `DatabaseValidation:SkipWhenUnreachableApplications`, with their defaults in `appsettings.json` and listed in `app-pool-env.example.txt`. Nothing needs to be set.

### Changed

- `CLAUDE.md`, `Docs/server-setup-check.md` and `Docs/login-load-roadmap.md` describe settings coming from `CV_API_APPSETTINGS` instead of app pool variables, and both release gates now require the secrets to exist. **Action required (cut-over, in this order; `Docs/server-settings-from-github.md`):**
  1. On the IIS server, run `Scripts/Server/Export-ServerSettings.ps1` for each API app pool.
  2. Review each JSON, store it in the password manager, and paste it into `CV_API_APPSETTINGS`, and the Firebase key into `CV_API_FIREBASE_KEY`, for both environments.
  3. Push to deploy preprod, then check health, a staff and a mobile login, a push and an email.
  4. Remove the preprod app pool variables that the start-up warnings name.
  5. Do the same for production at Gate 2.
  6. Delete `CV_API_DB_CONNECTION` and the old Firebase key file.
- The deploy (`.github/workflows/deploy.yml`) writes `appsettings.Server.json` from the `CV_API_APPSETTINGS` secret before taking the API offline, writes the Firebase key from `CV_API_FIREBASE_KEY` to the new `secrets_dir` input, restricts both to Administrators and the site's app pool (the new `app_pool` input), and deletes the workspace copy after every run. Migrations take their connection string from `CV_API_APPSETTINGS`; `CV_API_DB_CONNECTION` is no longer read. **Action required:** each GitHub environment (`preprod`, `production`) needs `CV_API_APPSETTINGS` before its next deploy, or that deploy stops before touching the server (`Docs/server-settings-from-github.md`, cut-over).
- The API loads `appsettings.Server.json` from its folder, if present, as its last configuration source, so it wins over environment variables (`Extensions/ServerSettingsFile.cs`). It's the file the deploy will write from the `CV_API_APPSETTINGS` GitHub secret (`Docs/server-settings-from-github.md`). At start-up the API logs a warning naming (never valuing) every setting that is also set as an environment variable. Without the file nothing changes. The file is git-ignored and never published.
- `CLAUDE.md` and `Docs/login-load-roadmap.md` now say that, until `development` is merged into `main`, a push to `development` deploys preprod and applies its migrations (`deploy-preprod.yml` triggers on both branches). Both used to say that only `main` deploys.
- Requests with a bearer token whose access check fails because the database can't be reached (pool exhausted, connection or command timeout) now get **503** `DATABASE_UNAVAILABLE` with `Retry-After`, instead of **401 "Invalid token."**. Phone apps took that 401 as a dead session and signed users out, sending them to log in again. Any other failure in the access check is now **500**. A malformed or expired token is still 401.
- A controller error caused by an unreachable database is now **503** `DATABASE_UNAVAILABLE`, not **400** with SqlClient's message. SqlClient's pool timeout is an `InvalidOperationException`, so it used to look like a bad request. The unhandled-error handler answers 503 for these too.
- Error bodies from `AuthenticationMiddleware` now use the standard envelope (`success`, `message`, `statusCode`, `code`, `correlationId`).
- A mobile login now runs one Argon2 hash instead of two: a matching VB6 database-validation key is remembered for 12 hours (`Vb6KeyVerifier`). The "user exists in `Mobile_User_tbl`" query still runs on every login. A mismatch is never remembered, and a changed key or salt is hashed again.
- The connection to a company's own database at login (and `POST /api/Company/TestDbConnection`) opens asynchronously and gives up after `DatabaseValidation:ConnectTimeoutSeconds` (5) instead of 15 seconds, without blocking a request thread.
- Argon2 runs each hash on one thread (`Threads = 1`) instead of one per CPU core, so parallel logins don't compete for every core. The output is unchanged and every stored password still matches (`PasswordHashVectorTests` pins a hash made with the old setting).
- **Action required (phone and web apps):** handle **429** and **503**: wait for `Retry-After` and retry, never sign the user out. Code: `TOO_MANY_ATTEMPTS`, `RATE_LIMITED`, `SERVICE_BUSY`, `DATABASE_UNAVAILABLE`, `COMPANY_DATABASE_UNAVAILABLE`.

### Removed

- `app-pool-env.example.txt`. Servers no longer take settings from app pool variables; see `appsettings.Server.example.json`.

### Security

- A `ServerSettings/` folder at the repo root is now git-ignored, never published (`CloudVerification.Api.csproj`), and refused by the deploy's publish check. It holds local drafts of the `CV_API_APPSETTINGS` secrets (`preprod.json`, `production.json`) while they are filled in; delete them once the secrets are in GitHub and the password manager.

- A mobile login is now refused when the company's own database can't be reached for the VB6 check, instead of letting the user in unchecked. This applies to `POST /api/mobile/auth/login`, `POST /api/mobile/auth/switch-company` and `POST /api/salesmanApp/auth/Salesman-login`. The caller gets **503** `COMPANY_DATABASE_UNAVAILABLE` with `Retry-After: 30`, and the refusal is logged with the company and application code. Before, a slow, down or misconfigured company server silently skipped the check. Applications listed in `DatabaseValidation:SkipWhenUnreachableApplications` keep the old behaviour: they skip the check and log a warning. `appsettings.json` lists `SMA`. The salesman login's catch-all no longer swallows this 503. **Action required:** before deploying to production, look for companies whose database can't be reached or whose stored credentials are wrong. Their non-SMA users will be unable to log in until it is fixed. After deploying, the log line `Login refused for company` lists them.

### Database

- Migration `AddUserSessionRefreshTokenHashIndex` (**not applied**; the next preprod deploy applies it): adds a non-unique index `IX_UserSession_RefreshTokenHash`. Mobile `refresh-token`, `logout` and company-profile lookups used to scan the whole `UserSession` table. It skips itself when the table already has an index leading on `RefreshTokenHash`, and `Down` drops only the index it created.

## 2026-11-30

### Changed

- `AuditLog`, `Notification`, `PushDelivery`, `InboxItem`, `WebSession` and `WebPushToken` are keyed by a GUID (generated by EF, like `Staff.StaffId`) instead of a `bigint` IDENTITY, so the ids in these responses are now GUID strings instead of numbers:
  - `auditLogId` in `GET /api/AuditLog/paged` and `GET /api/AuditLog/{tableName}/{recordKey}`;
  - `notificationId` and `pushDeliveryId` in `GET /api/Notification/paged`, `GET /api/Notification/deliveries/paged` and `GET /api/Notification/{notificationId}/deliveries`. That route now takes a GUID, and a number answers 404. The `NotificationId` filter of `deliveries/paged` takes a GUID;
  - `notificationId` in the reply to `POST /api/Notification/send` (still null when the history could not be saved). The Despatch and Warehouse repositories don't read it;
  - `inboxItemId` in `GET /api/inbox/paged`. `POST /api/inbox/{inboxItemId}/read` now takes a GUID.

  A web sign-in's current row is now found by `CreatedDateTime` (then id), and a notification's deliveries are listed by `CreatedDateTime`, since GUIDs don't say which row came first. `UserActivity` keeps its int key: the phone apps' `PUT` and `DELETE /api/UserActivity/multiple` send it.

### Removed

- The subscription expiry notices: `SubscriptionExpiryService`, `SubscriptionExpiryNotifier` and the `SubscriptionExpiryNotice` table. The API no longer puts "Subscription expires in 30/7/1 days" or "Subscription expired" items in the inbox, or pushes them. The `subscription_expiring` / `subscription_expired` inbox types and the `subscription-expiry` notification source are gone; items and history rows already sent stay until the retention purge deletes them. The `Notifications:ExpiryCheckMinutes` setting is no longer read: remove `Notifications__ExpiryCheckMinutes` from the app pool if it was set. The retention purge no longer counts expiry notices.

### Database

- Migration `GuidKeysAndRemoveSubscriptionExpiryNotice` (**not applied**; the next preprod deploy applies it): drops `SubscriptionExpiryNotice`, and rebuilds the keys of `AuditLog`, `Notification`, `PushDelivery`, `InboxItem`, `WebSession` and `WebPushToken` as `uniqueidentifier`. Existing rows get a new random GUID, and `PushDelivery.NotificationId` and `WebSession.ReplacedByWebSessionId` are remapped to them, so no history or sign-in is lost. Tested on a copy of the schema with sample rows: up through `.github/deploy/Invoke-MigrationScript.ps1`, then down and up again. `Down` renumbers the keys from 1 and recreates an empty `SubscriptionExpiryNotice`.
- `Scripts/Sql/006_RemoveParentApplicationSubscriptions.sql` no longer counts or deletes `SubscriptionExpiryNotice` rows, so it still runs once that table is gone. Before the migration, the rows it leaves behind are dropped with the table.

### Added

- `POST /api/DatabaseValidation/vb6-hashing` (admin, new `DatabaseValidationController`): returns the VB6 database-validation hash of `{companyCode}-{ddns}`, salted with `securityKey`, the value for a tenant's `VB6_Company.MobileDBValidation`. It takes a JSON body (`companyCode`, `securityKey`, `ddns`, all required), not query parameters, so the security key no longer travels in the URL. It calls `IDatabaseValidationService.VB6Hashing` directly. A `securityKey` that is not Base64 of at least 8 bytes is a 400 instead of a 500. The web portal's admin sidebar gets a Database validation screen that calls it.

### Changed

- An application with modules (other applications whose `ParentApplicationCode` points at it) is now only a sign-in context, never something a company subscribes to. The rules live in the new `IApplicationHierarchyService` (`Services/ApplicationHierarchyService/`):
  - `POST /api/CompanySubscription` and `POST /api/CompanySubscription/multiple` refuse an application with modules: 400, `code: "APPLICATION_HAS_MODULES"`. Nothing is saved, even when only one row of a `multiple` request is refused.
  - `POST /api/Application` and `PUT /api/Application/{code}` check a new or changed parent. Modules are one level deep, so a parent that is itself a module, an application that has modules becoming a module, and an application as its own parent are refused: 400, `code: "INVALID_PARENT"`. The checks run only when the parent changes, so editing a module's name never trips over its parent's data.
  - When the parent already has company subscriptions, its first module takes them over. The request is refused (400, `code: "PARENT_HAS_SUBSCRIPTIONS"`) unless it sends the new `moveParentSubscriptions: true`. With it, every subscription of the parent moves to the module in the same transaction as the save. Devices, user assignments and expiry notices point at the subscription code, so they move too, and phones keep signing in with the parent's code without being approved again. Moving into an application that already has subscriptions of its own is refused: 400, `code: "MODULE_HAS_SUBSCRIPTIONS"`.
  - `ApplicationReadDto` has a new `isParent` (true when the application has modules), on `GET /api/Application`, `GET /api/Application/paged`, `GET /api/Application/{code}` and the create, update and icon upload replies.
  - Mobile sign-in (`MobileAuthHelperService.ResolveOrCreateDevicesForParentAppAsync`) uses an application's own subscription only when it has no modules. An application with modules but no module subscription for the company now refuses sign-in ("No active subscription found"), instead of registering the phone on a subscription held by the parent.

### Removed

- `POST /api/mobile/auth/vb6-hashing` and `IMobileAuthenticationService.VB6Hashing`. **Action required:** anything that still calls the old route (it answers 404 now) must move to `POST /api/DatabaseValidation/vb6-hashing` with an admin token and a JSON body.

### Security

- The VB6 hash endpoint is now admin only. The old route accepted any signed-in token, including mobile and company tokens, and, being under `/api/mobile/auth`, skipped `AuthenticationMiddleware`'s live access checks; every call runs a full Argon2 derivation (64 MB).

### Database

- `Scripts/Sql/006_RemoveParentApplicationSubscriptions.sql` (new, **not applied**): deletes the company subscriptions held by an application with modules that no device uses, with their `UserSubscription` rows. It previews by default (`@Apply = 1` to delete) and lists any such subscription that a device uses as "manual", to move to a module or delete by hand. **Action required:** back up, then run it on preprod and production before this release reaches them, so a phone registered on such a subscription is found before sign-in starts ignoring it.

## 2026-11-28

### Fixed

- PUT and DELETE requests (`PUT /api/Company/{code}`, `DELETE /api/Application/{code}` and the rest) answered `405 Method Not Allowed` on IIS servers with WebDAV Publishing installed, because the WebDAV module handled them before the API did. A committed `web.config` at the repo root now removes `WebDAVModule` and the `WebDAV` handler; `dotnet publish` keeps it and fills in the `aspNetCore` element. The release's `web.config` replaces the server's on deploy, so the fix arrives with the next release; until then, add the same two `<remove>` lines to the site's `web.config` on the server.

## 2026-11-27

### Added

- `app-pool-env.example.txt`: every environment variable a server's app pool can set, with empty values and what each one is for, plus the ones to remove. It is not published with the API.
- `POST /api/Staff/invite` (admin): invites a staff member by name and email (on greenstem.com.my). It creates the staff row with status `Invited` and no password and emails a 6-digit code, valid for 72 hours, with a link to the web portal's `/admin/accept-invite` page when `WebPortal:BaseUrl` is set. If the email cannot be sent, nothing is saved and the admin gets a 400 ("The invitation email could not be sent."). **Action required:** a server needs the `SmtpSettings` (and `SmtpSettings__Password`) to send invitations.
- `POST /api/Staff/{code}/invite/resend` (admin): emails an Invited staff member a new code, valid for another 72 hours, and unlocks the invitation; the old code stops working. Only Invited rows (otherwise 400); a failed email changes nothing.
- `POST /api/staff-invitations/verify` and `POST /api/staff-invitations/accept` (public): the invitee checks the email and code (verify answers with their name), then chooses a strong password, which activates the account. Every refusal (unknown email, wrong code, expired, locked after 5 wrong codes) is the same 400, `This invitation is invalid or has expired.`, with `code: "INVITATION_INVALID"`; a weak password is a separate 400 that does not count as a wrong code.
- Error responses can carry a `code` (`ApiErrorResponseDto`, `CodedBadRequestException`); only the invitation endpoints set one so far.
- `PushDeliveryReadDto.staffName`: the name of the staff member a delivery went to (null once they are deleted). Dynamic filters accept GUID values (`staffId`).
- `StaffReadDto.invitation` (`sentAt`, `sentBy`, `expiresAt` in UTC, `locked`): set on Invited rows only. Revoking an invitation is `DELETE /api/Staff/{code}`.
- `WebSession:ServerClientKeys`: keys of trusted servers (the Despatch backend), checked against the `X-Client-Key` header (`ServerClientKey.Matches`, constant time). Empty (the default) means no key callers. Used by the web sign-in from the next entries on. **Action required:** set `WebSession__ServerClientKeys__0` on an app pool whose Despatch backend signs in through `api/web/auth`; never put a key in `appsettings.json`.
- Key callers on `POST /api/web/auth/company/login`: a request whose `X-Client-Key` is in `WebSession:ServerClientKeys` (the Despatch backend) also gets `databaseCredential` (the company's tenant database credential, decrypted) and `refreshToken` in the body, and no cookie. The company picker answer carries neither. Browsers see no change: the fields are left out of their JSON.
- `googleMapsApiKey` and `googleMapsMapId` on a key caller's `POST /api/web/auth/company/login`: the company's Google Maps browser key and map ID, for the Despatch web app's maps. Browsers, the company picker answer and refresh never carry them.
- Key callers on `POST /api/web/auth/refresh` and `/logout`: an optional body `{ "refreshToken": "…" }` (`WebRefreshRequestDto`) is read when `X-Client-Key` is valid, instead of the cookie. Refresh answers with the rotated `refreshToken` in the body and sets no cookie; when a simultaneous refresh already rotated it, the answer has no `refreshToken` (keep the current one). `X-Requested-With: cv-web` stays required. Browsers are unchanged (they still post no body).

### Removed

- `POST /api/Staff` and `StaffCreateDto`: staff are invited instead, and choose their own password.
- `PlatformAdmin:Password`: ignored, with a startup warning. **Action required:** remove `PlatformAdmin__Password` from the app pools.
- `mustChangePassword` from `StaffReadDto`, `WebMeDto`, `WebAuthResponseDto`, `WebsiteLoginResponseDto` and `StaffLoginResponseDto`. No account is forced to change its password any more: invited staff choose their own (G2), admins never set another staff member's password (G1), and the first admin is invited. The 403 "Password change required" is gone. `POST /api/auth/change-password` is unchanged.
- `POST /api/website/auth/login` (with `WebsiteAuthenticationService` and its DTOs) and `POST /api/staff/auth/login` (with `StaffAuthenticationService` and its DTOs). Companies sign in through `api/web/auth/company/login` (Despatch as a key caller), staff through `api/web/auth/staff/login`. The `WebsiteLogin:ServerClientKeys` setting is gone. **Action required:** remove `WebsiteLogin__ServerClientKeys__*` from the app pools.
- `GET /api/Report/stats` (with `ReportRepository` and `ReportDto`): only the old admin app called it.

### Changed

- Invited staff (no password yet) cannot sign in through the staff login (`/api/web/auth/staff/login`: 401 "Invalid credentials"), and the password endpoints (`/api/auth/forgot-password`, `reset-password`, `change-password`) treat their email as unknown, so a reset can never skip the invitation.
- `PUT /api/Staff/{code}` refuses to set `Invited`, or to move an Invited row to another status (400); its name and email stay editable.
- The Platform Admin seeder invites the first admin instead of creating it with a configured password: when no staff account is `Active`, it creates an `Invited` Admin row for `PlatformAdmin:Email` and emails the invitation (72 hours, accepted at `/admin/accept-invite`). If the email fails, the code is logged once at Warning. A restart while the row is still `Invited` sends a fresh code.
- Staff are identified by `staffId`, a GUID, instead of `staffCode` (`STAFF-n`): `StaffReadDto.staffId`, `WebMeDto.staffId`, `StaffLoginResponseDto.staffId`, `PushDeliveryReadDto.staffId`; the routes `GET`/`PUT`/`DELETE /api/Staff/{id}` and `POST /api/Staff/{id}/invite/resend` take a GUID (anything else is 404); `DELETE /api/Staff/multiple` takes GUIDs; the JWT claims `StaffCode` and `ActingStaffCode` are now `StaffId` and `ActingStaffId` (tokens issued before the deploy are refused once; the web portal refreshes them); staff inbox items, the notification-history filter and the request log use the id. The staff list search no longer matches a code.
- The web portal sign-in is named like the mobile one: `WebAuthenticationController`, `IWebAuthenticationService` / `WebAuthenticationService` (`Services/AuthenticationService/WebAuthenticationService/`) and the DTO namespace `…AuthenticationDtos.WebAuthenticationDtos`. Its route (`api/web/auth`), cookie and JSON are unchanged; Swagger's operation ids and tag become `WebAuthentication_…` / `WebAuthentication`.
- The web sign-in's token claims are built by `WebAuthenticationClaims` (`ForAdmin`, `ForCompany`). No claim changes.

### Database

- Migration `AddStaffInvitations` (not applied yet; the deploy applies it): `Staff.StaffHashedPassword` and `Staff.StaffSaltedPassword` allow NULL, for staff who are invited but have not chosen a password yet, and the new table `StaffInvitation` holds each pending invitation (the code's hash, expiry, wrong-code count, who sent it), removed with its staff row. `Status` gains `Invited` (staff only).
- Migration `RemoveStaffMustChangePassword` (not applied yet; the deploy applies it): drops `Staff.MustChangePassword`.
- Migration `StaffIdReplacesStaffCode` (not applied yet; the deploy applies it; **back up first**): gives every staff row a new GUID `StaffId` (the primary key), remaps `StaffInvitation`, `WebSession`, `PushDelivery`, staff `InboxItem` rows and the `AuditLog` rows of `Staff`/`StaffInvitation` to it, and drops `Staff.StaffCode`, its default and the `Seq_STAFF` sequence. `Down` rebuilds `STAFF-1…n` codes in creation order (not the original numbers), so audit rows of deleted staff can end up under another member's code: restore the backup rather than run it. Rehearsed on a copy of the dev database (Up, Down, Up) through the deploy's migration runner. After it runs, check the database with `Scripts/Sql/005_CheckStaffIds.sql` (read-only). `001_CreateCodeSequences.sql` no longer creates `Seq_STAFF`.

## 2026-11-26

### Added

- `EmailDomainRules` and `PasswordRules` (`Validation/`): the staff email domain (greenstem.com.my) and the strong staff password rule (8+ characters with a lowercase letter, a capital, a number and a symbol). Used by the endpoints in the entries below.

### Changed

- Staff emails must be on greenstem.com.my, checked by staff create and staff email change; a violation is a 400. Companies and users may use any domain. Existing staff are not checked until their email changes; `Scripts/Sql/004_CheckEmailDomains.sql` lists the ones to fix. **Action required:** fix those rows before deploying.
- `POST /api/Staff` needs a strong first password (8+ characters with a lowercase letter, a capital, a number and a symbol).
- Changing or resetting a staff password (`/api/auth/change-password`, `/api/auth/reset-password`) needs a strong password; a weak one is a 400 that names the rule. On change it is checked after the current password, so a wrong one is still a 401. Company and mobile-user passwords keep their rules.
- The web portal signs staff and companies in separately: `POST /api/web/auth/staff/login` (staff accounts only) and `POST /api/web/auth/company/login` (company accounts only, with the company picker). A staff account and a company that share an email no longer interfere. The web sends `role` to the password endpoints from now on.

### Removed

- Admins can no longer set another staff member's password: `Password` is gone from `StaffUpdateDto` (a sent value is ignored). `POST /api/Staff/multiple` and `PUT /api/Staff/multiple` are removed; the web never called them, and the second took raw staff rows, password hashes included.
- `POST /api/web/auth/login`, the combined sign-in that tried staff first and fell through to companies. Only the web portal called it; deploy the web and the API together.

### Database

- `Scripts/Sql/004_CheckEmailDomains.sql`: a read-only report of staff whose email is not on greenstem.com.my. **Action required:** run it on each database before deploying G1 and fix every row it lists.

## 2026-11-25

### Added

- Continuous deployment to preprod: every push to `main` runs `.github/workflows/deploy-preprod.yml` and deploys to `https://cloudverification-api-preprod.greenstem.com.my`, migrating the preprod database. Production and preprod now share their steps in `.github/workflows/deploy.yml`; `deploy-production.yml` only passes production's values, and its behaviour is unchanged. `production` is now fast-forwarded from `main` once preprod is green. **Action required (once):** add the label `cv-api-preprod` to the API runner, create the preprod site, app pool and database, and create the `preprod` environment, restricted to `main`, with its own `CV_API_DB_CONNECTION`. The steps are in cloudverification-web's `docs/deployment-iis.md`, "Preprod", which also covers what a copy of production data must not be allowed to do (mail, push, company databases).

## 2026-11-24

### Added

- `GET /health`, anonymous: `200 Healthy` when the API can connect to its database, `503 Unhealthy` otherwise (the reason goes to the log, not the response). The production deploy waits for it; a monitor can use it too. A request carrying an invalid bearer token still gets 401 from `AuthenticationMiddleware`.
- Continuous deployment to production IIS: `.github/workflows/deploy-production.yml`. A push to `production` builds, runs the tests, fails on model changes without a migration, scripts the migrations, then, on the self-hosted runner on the IIS server, takes the API offline (`app_offline.htm`), applies the pending migrations in one transaction (`.github/deploy/Invoke-MigrationScript.ps1`; any error rolls all of them back), mirrors the release in (keeping `logs`, `wwwroot/uploads` and `Config`) and waits for `/health`, rolling the files back if anything fails. Applied migrations are never rolled back. **Action required (once):** register the runner (label `cv-api-production`), grant its account write access to the site and backup folders, and create the `production` environment, restricted to the `production` branch, with the `CV_API_DB_CONNECTION` secret. The steps are in cloudverification-web's `docs/deployment-iis.md`, "API continuous deployment". Data scripts in `Scripts/Sql/` still run by hand, before the deploy.

### Removed

- `CompanySubscription.accessibleStartTime` and `accessibleEndTime` are gone from the model, `CompanySubscriptionCreateDto`, `CompanySubscriptionReadDto` and `CompanySubscriptionUpdateDto`. Nothing enforced them (the access-hours check was commented out), and the new web portal no longer shows them. A request that still sends them is accepted; the fields are ignored.
- `Device.loginDateTime` (never written) and `Device.lastActiveDateTime` (stamped on every create and update, so it was not activity) are gone from the model and `DeviceReadDto`. Sorting devices by `lastActiveDateTime` falls back to the default sort. `User.lastActiveDateTime` is unchanged.

### Security

- HSTS (one year, no subdomains) outside Development and Testing, and the https redirect now runs before everything else, so uploaded images and Swagger redirect too.
- Swagger (`/swagger`) is not served when `ASPNETCORE_ENVIRONMENT=Production`. Development and the contract tests keep it.
- The web refresh cookie defaults to `SameSite=Lax` (was `None`): the portal and the API are both under `greenstem.com.my`. Set `WebSession:CookieSameSite=None` only for a portal on another site.
- Secrets left git: `appsettings.json` keeps empty placeholders, development reads the git-ignored `appsettings.Development.json` (template: `appsettings.Development.example.json`), servers read app-pool environment variables, and the Firebase service-account JSON is no longer tracked. The API refuses to start when `ConnectionStrings:DefaultConnection`, `Jwt:Key` or `SecureKey` is missing, naming what is missing. **Action required (every developer):** after pulling, copy `appsettings.Development.example.json` to `appsettings.Development.json` and fill it in; git deletes your tracked copy of the Firebase JSON on pull, so get the new key file from the team. **Action required (servers):** set the secrets as app-pool environment variables before deploying (CLAUDE.md, Configuration). **Action required (rotation):** the old values stay in git history; rotate the Firebase key, the DB password, `Jwt:Key` (signs everyone out once) and the SMTP password. Do not rotate `SecureKey` without a re-encryption of the stored company DB credentials.

### Database

- Migration `DropUnusedSubscriptionAndDeviceFields` (**not applied**): drops `CompanySubscription.AccessibleStartTime`, `CompanySubscription.AccessibleEndTime`, `Device.LoginDateTime` and `Device.LastActiveDateTime`. Irreversible for the data (only `Device.LastActiveDateTime` held values, and they were save times). Apply with `dotnet ef migrations script AddInboxAndWebPush DropUnusedSubscriptionAndDeviceFields --idempotent --context ApplicationDbContext`.

## 2026-11-23

### Added

- `POST api/web/push-tokens` `{ token }` saves the browser's Firebase push token for the caller's web sign-in (a token registered by another sign-in moves to this one). `DELETE api/web/push-tokens` `{ token }` removes it (a token of another sign-in is left alone). Both need a web portal sign-in (`api/web/auth`); other tokens get 401. A browser gets the pushes of whoever its sign-in is acting as: staff in the admin portal get their own, and a company account, or staff viewing a company, get that company's.
- The web portal's inbox: `GET api/inbox/paged` (newest first; filters `Type` and `Unread` = `true`; search on title and body), `GET api/inbox/unread-count`, `POST api/inbox/{inboxItemId}/read` and `POST api/inbox/read-all`. An admin token reads the staff member's inbox; a company token reads the company's, also when it is staff viewing that company. Another recipient's item is 404; a token that is neither gets 403.
- Inbox events are also pushed to the browsers signed in as each recipient (`api/web/push-tokens`), in the background (the request never waits on Firebase), and recorded in the notification history under the sources `device-pending` and `subscription-expiry`: the company's push in its own history, the staff push in the admins' only. The push's data carries `type` and `link` (a web portal path). **Action required (production):** set `WebPortal:BaseUrl` (e.g. `https://cloudverification-web.greenstem.com.my`) so a browser notification opens that page; without it, or with a non-https URL, the web app opens it itself.
- A device waiting for approval appears in the inbox of its company and of every active staff member, one item per sign-in, linking to the pending devices of that user (`/company/devices?user=…`, `/admin/devices?company=…&user=…`), and is pushed to their browsers.
- Subscription expiry notices: every hour (`Notifications:ExpiryCheckMinutes`, default 60; 0 turns it off) active subscriptions expiring in 30, 7 or 1 days, or expired in the last 7 days, are announced in the inbox of their company and of every active staff member, and pushed to their browsers. Each notice is sent once per expiry date (a renewal starts them again); after downtime only the most urgent missed one is sent. Server-local time.

### Changed

- Pushes to more than 500 devices are sent in chunks of 500 (Firebase's limit per send); before, such a send failed.
- The daily retention job also deletes inbox items and expiry notices older than `Notifications:RetentionDays`, and the push tokens of web sign-ins that have ended (signed out, revoked or expired), the last even when retention is off.

- `POST api/web/auth/logout` also deletes the sign-in's push tokens.
- Push tokens Firebase reports dead (`Unregistered`, `SenderIdMismatch`) are also deleted from `WebPushToken`.

- `GET api/User/full-paged`: each of a user's companies also carries `userCompanyCode` and `isOffline` (beside `userCompanyStatus`), so a list can show and switch the membership without a second request.
- `GET api/User/paged` and `GET api/User/full-paged` accept a `UserCompanyStatus` filter: users whose membership has that status, in the caller's company (company tokens), in the `CompanyCode` filter's company, or in any company. An unknown status is 400. The `Status` filter still means the account's global status.
- `POST api/User/onboard` answers `UserOnboardResultDto`: the user's fields as before, plus `accountExisted` (true when the email already had an account, which was only linked to the company; the name, contact number and password sent were ignored).
- `POST api/User/onboard` and `PUT api/User/{userCode}/company/{companyCode}/subscriptions` refuse (400, "No seats left on SUBS-x (n of m used).") to give a subscription more users than its `numberOfEmailAccounts`, for company accounts and staff viewing a company. Staff in the admin portal may still go over. Keeping a subscription the user already has never counts. The old company website's onboarding is refused the same way.

### Fixed

- A phone signing in to a parent app with N module subscriptions sent the staff "New Device Pending Approval" push N times; it is sent once (data `deviceCount` says how many devices). It no longer goes to suspended or inactive staff, and the mobile login no longer waits for Firebase.
- `DELETE api/User/{userCode}/company/{companyCode}` signs the user out of their sessions at that company (revoked, with a force-logout push), as making the membership inactive does. Before, the sessions stayed until the API refused their next request.

### Security

- `PUT api/User/{code}` is admin only. It changes the global account (name, email, contact number, status) that every company of the user shares, so a company account (or staff viewing a company) gets 403; it manages the membership with `PUT api/UserCompany/{code}/status` and `/isOffline`. The old company website's user edit now gets 403.

### Database

- Migration `AddInboxAndWebPush` (**not applied**): new tables `WebPushToken` (browser push tokens of web sign-ins, unique `Token`), `InboxItem` (the web portal's inbox, per staff member or company) and `SubscriptionExpiryNotice` (expiry notices already sent; unique per subscription, threshold and expiry date). Nothing existing changes. Apply with `dotnet ef migrations script AddWebSession AddInboxAndWebPush --idempotent --context ApplicationDbContext`.

## 2026-11-20

### Added

- `POST api/Device/delete`, body `{ "deviceCodes": [...] }` (1–500), deletes several devices. Each device is deleted on its own with the force-logout a single delete does; the response lists the `deleted` codes and the `failed` ones with the reason. Admins and company accounts (their own devices only). `DELETE api/Device/multiple` is unchanged.

### Changed

- `GET api/Device/paged`, `GET api/Device/full-paged`, `GET api/User/paged` and `GET api/User/full-paged` accept a `CompanyCode` filter (`Filters[0].field=CompanyCode&Filters[0].value=COMP-x`). A company token still sees only its own company. A user found this way still lists all their companies.
- `POST api/User/onboard`: `userName`, `userContactNo` and `password` are required only when the email has no account yet. Staff add an existing user to another company with the email, the company and the subscriptions. Callers that send all fields behave as before.
- `PUT api/Staff/{code}`: every field is optional; a missing field keeps its value (before, the request failed with 400 unless it carried every field, password included). A password set for another staff member is temporary: `mustChangePassword` becomes true, their web sessions stop refreshing and the web sign-in asks for a new one. Changing your own password here is not temporary. An unknown status or another staff member's email is refused with 400 (it was a 500).
- `POST api/Staff` and `POST api/Staff/multiple` save new staff with `mustChangePassword` true, so they choose their own password at their first web sign-in. The old admin app's sign-in returns the flag but does not enforce it.
- `GET api/Staff/paged` accepts a `Status` filter.
- `GET api/UserSession/paged` is newest first by default and accepts the filters `UserEmail`, `CompanyCode`, `ApplicationCode`, `DeviceId` and `State` (`Active`, `Expired` or `Revoked`); `FromDate` / `ToDate` limit `CreatedDateTime`.
- Staff viewing a company in the web portal (`api/web/auth/switch-company`) whose company is then deactivated or deleted go back to the admin portal: their requests get **401** (they got 403), and `POST api/web/auth/refresh` and `GET api/web/auth/me` answer with the admin portal and stop viewing the company (before, the refresh ended the whole sign-in). A company account's own token for a deactivated company still gets 403. The old company website's admin sign-in as a company gets 401 too.

### Fixed

- `PUT api/Staff/{code}` without a `status` no longer sets the staff member Active: the mapper turned the missing status into `Active` (the enum's first value), so, for example, resetting a suspended staff member's password re-activated them. The status now changes only when one is sent.
- `POST api/web/auth/refresh`: a refresh that another request with the same cookie already rotated (within the 30-second grace, or by winning a simultaneous race) now gets an access token and **no new cookie**. Before, it rotated the token a second time, and the browser kept whichever `Set-Cookie` arrived last; when that was the already-replaced token, the next refresh after the grace period revoked the whole sign-in as a reused token. Two tabs, or the web app's development double start-up, could sign the user out this way.

### Security

- `DELETE api/Staff/{code}`, `DELETE api/Staff/multiple` and `PUT api/Staff/{code}` refuse (400) to delete the caller's own staff account or change its status, so an admin cannot lock themselves out.
- `GET api/UserSession/paged` no longer searches push tokens.
- Company accounts (Company-role tokens, staff viewing a company included) no longer receive the company's database settings: `databaseServer`, `databaseName`, `databaseUsername` and `databasePort` are left out of every company in their responses (`api/Company`, `GetCompanyFullDetailsByCode`, and the companies inside Device, CompanySubscription and UserCompany responses). Admin, mobile and anonymous responses are unchanged. The old company portal's Company details and Database tabs show these fields empty.

## 2026-11-19

### Changed

- `POST api/auth/forgot-password`, `reset-password` and `change-password`: `role` is now optional. Without it, the account is found by email, staff first, then company, the same order as `POST api/web/auth/login`; the combined web portal relies on this. Callers that send a role (the old web and admin apps, the mobile apps with `User`) behave as before. A mobile user is never found without a role. For `change-password`, an email with no staff or company account gets the same 401 as a wrong password.
- Swagger now documents every endpoint's response: each action declares `ApiResponseDto<T>` for 200, and every operation has an `operationId` of the form `{Controller}_{Action}` (e.g. `Application_GetPaged`). Responses are declared as `application/json` only (`[Produces]` on `BaseController`). cloudverification-web generates its typed client from this document, so renaming an action or changing a response DTO changes that client. No runtime behaviour changes.
- The existing 200 response types of the mobile, salesman-app and user-activity endpoints named the unwrapped DTO; they now name the envelope that is actually returned.
- `GET api/CompanySubscription/full-paged` can also filter on `ExpirationDate` (e.g. `gte`/`lt` with `yyyy-MM-dd`, for subscriptions expiring within 30 days) and `CompanySubscriptionCode`.

### Added

- `tests/CloudVerification.Api.Tests/SwaggerContractTests.cs` keeps the Swagger document complete. `SWAGGER_OUT=<file> dotnet test --filter SwaggerContractTests` writes it to a file.
- `GET api/Company/{code}/database` (admin only) returns a company's database server, name, username and port, decrypted, and `hasPassword`. It never returns the password. `unreadable` is true when a saved value cannot be decrypted; that value is then left out. cloudverification-web's company record shows these settings.

## 2026-11-18

### Added

- `PUT api/Device/status`, body `{ "deviceCodes": [...], "status": "Active" }`, changes several devices at once (1–500). Each device is changed on its own with the usual force-logout. The response lists `updated` devices and `failed` ones with the reason.

- `POST api/web/auth/switch-company` (`{ companyCode }`) and `POST api/web/auth/exit-company`, for staff only. Staff can view the company portal as any active company and come back. While viewing, the access token is the same Company-role token with `ActingStaffCode`/`ActingStaffEmail` that the website login gives admins, so the audit trail records "<staff email> (as COMP-x)". The chosen company survives token refreshes.

- `POST api/web/auth/refresh` and `POST api/web/auth/logout`. Both need the `X-Requested-With: cv-web` header and send the `cv_web_rt` cookie. Each refresh replaces the refresh token. Presenting an already-replaced token more than `WebSession:ReuseGraceSeconds` (30) later ends the whole sign-in, since the token was probably stolen. Within that window it counts as two browser tabs refreshing together.

- **Web portal sign-in:** `POST api/web/auth/login` and `GET api/web/auth/me` for the new combined web portal.
  - One sign-in serves staff (admin portal) and company accounts (company portal, with a picker when one email has several companies).
  - The response returns a 15-minute access token. The refresh token is set as an httpOnly, Secure cookie (`cv_web_rt`, path `/api/web/auth`): kept 30 days with `rememberMe`, otherwise until the browser closes (and at most 12 hours).
  - Optional settings live in the `WebSession` section: `AccessTokenMinutes`, `RememberMeDays`, `SessionHours`, `ReuseGraceSeconds`, `CookieName`, `CookieSameSite`.
- `Cors:AllowedOrigins` setting: extra frontend origins added to the production CORS policy.

- **Integration tests** in `tests/CloudVerification.Api.Tests` (xUnit, `WebApplicationFactory`, a throwaway LocalDB database per run). Run with `dotnet test tests/CloudVerification.Api.Tests`; needs SQL Server LocalDB. The API project now excludes `tests/**` from its build, and `Program` is declared `partial` so the tests can host it.

- **Push notification history.** Every push the API sends is now saved: one `Notification`
  row per send (title, body, data, source, company, who sent it, counts) and one
  `PushDelivery` row per device or recipient, with the result Firebase gave. This answers
  "did user X get it?" without searching the log files.
  - Sources recorded: `api` (`POST /api/Notification/send`, e.g. from the Warehouse
    backend), `force-logout` (session ended by a login on another device) and
    `new-device-alert` (staff told about a device waiting for approval).
  - Delivery statuses: `Accepted`, `NoDevice` (the recipient had no app session with a push
    token, the most common reason a push "didn't arrive"), `InvalidToken`,
    `TransientFailure`, `PermanentFailure`, `ConfigurationError` (our Firebase/APNs
    credentials are wrong; logged as an error) and `NotSent` (the whole send failed).
  - `Accepted` means Firebase took the message, not that the phone displayed it.
  - Only the first 12 characters of a push token are stored.
  - `POST /api/Notification/send` now records requested emails that have no app session as
    `NoDevice`, and its response has a new `notificationId` field.
  - Saving history never fails the send or the caller's request; a failure is logged as a
    warning.
- **Dead push tokens are cleared.** When Firebase reports a token as `Unregistered` or
  `SenderIdMismatch` (app uninstalled or reinstalled), it is removed from every session and
  staff account that has it, so it isn't sent to again. The app registers a new token at its
  next login.
- **Endpoints to read the history**, the first endpoints in this API with a role check:
  - `GET /api/Notification/paged`: notifications, newest first. Search: title, body,
    source, sender. Filters: `Source`, `CompanyCode`, `ApplicationCode`, `SentBy`;
    `FromDate`/`ToDate`.
  - `GET /api/Notification/{notificationId}/deliveries`: every delivery of one notification.
  - `GET /api/Notification/deliveries/paged`: deliveries across notifications. Search:
    recipient email, title. Filters: `RecipientEmail`, `Status`, `UserSessionCode`,
    `StaffCode`, `NotificationId`.
  - **Who can read:** admin tokens see every company. Company tokens, including an admin who
    entered a company through the website login, see only that company's notifications
    (another company's notification returns 404). Staff alerts have no company, so only
    admins see them. Any other token gets **403**, and no token gets 401.
- `ForbiddenAccessException`: thrown by a controller or service, it returns **403** in the
  usual response format.
- History older than `Notifications:RetentionDays` (default **90**; 0 keeps everything) is
  deleted once a day, starting a minute after the API starts.

### Changed

- `CLAUDE.md` now documents the web portal login (`api/web/auth`), role enforcement (`[Authorize(Roles = "Admin")]` plus `ICompanyScope`), `Cors:AllowedOrigins` and the integration tests.

- Notification history scoping now goes through the shared `ICompanyScope` service (`Services/CompanyScopeService/`). Behaviour is unchanged, except for the 403 message text.

- Development CORS now echoes the caller's origin and allows credentials, which the web refresh cookie needs. It previously allowed any origin without credentials.

- AutoMapper now scans only the API assembly for profiles (`Program.cs`), instead of every loaded assembly. All profiles live in `MapperProfile/`, so mapping is unchanged; startup no longer fails when an assembly that cannot be reflected over (such as `Microsoft.Data.SqlClient`) is already loaded.

- **Column types are now declared on the model classes** in `Models/`, as data annotations,
  instead of in `OnModelCreating`. Each column's type is stated once, on its property:
  `[Unicode(false)]` and `[MaxLength(n)]` for `varchar(n)`, `[MaxLength(n)]` for
  `nvarchar(n)`, `[Column(TypeName = "datetime")]` for `datetime`, and `[Required]` where the
  C# type is nullable but the column is not.
  - This covers the existing tables (`Context/ApplicationDbContext.ExistingColumnTypes.cs` is
    deleted), the audit columns, `Staff.Status`, `AuditLog`, `Notification` and
    `PushDelivery`.
  - `UserCompany.DatabaseValidation` is now `string?`, because the column allows NULL.
  - `OnModelCreating` keeps only conversions, keys, indexes, relationships and defaults.
  - The EF model is unchanged: no migration was needed, and the model still matches the live
    schema column for column.
- **Push notification logs now only show problems.** The detail is in the history tables, so
  each send logs one Information line with its `NotificationId` and counts. Errors still go to
  the log: Firebase down, wrong Firebase credentials, history not saved, dead tokens cleared.
  These log lines were removed:
  - the per-token "FCM send failed" warning and the "Token validation summary" warning
    (`FirebaseNotificationService`);
  - "Notification requested for N email(s)" (`POST /api/Notification/send`);
  - "FCM force-logout sent" and the "FCM token missing. Cannot send force-logout" warning
    (`MobileAuthHelperService`);
  - "Notifying N staff device(s)" and "No staff FCM tokens registered" (`DeviceService`).
- A force-logout to a session with no push token is now recorded as a `NoDevice` delivery
  instead of a warning. The new-device staff alert records every active staff account
  without a push token as `NoDevice`, and is recorded even when no staff member has a token.
- **Less noise in the logs from push notifications.** These no longer appear as warnings:
  - The per-token "Skipped empty/null token" warning is removed.
  - The per-token "Invalid FCM token format" message is now Debug.
  - "No valid tokens to send" (`FirebaseNotificationService`) and "No FCM tokens found for
    emails" (`POST /api/Notification/send`) are now Information. Both are normal when the
    recipients have no app session.
  - The one "Token validation summary" warning per send still reports empty and invalid
    tokens, so nothing is hidden.

### Fixed

- `GET api/Device/companySubscription/{companySubscriptionCode}` always returned an empty list, because the route value never reached the method. It now returns the subscription's devices.

- **The EF model now matches the real column types.** Compared with a fresh copy of the live
  database, 71 columns of the existing tables had the wrong type or nullability in the model:
  text columns assumed `nvarchar(max)`/`nvarchar(450)` instead of their real `varchar(N)` or
  `nvarchar(N)`, dates assumed `datetime2` instead of `datetime`, and 8 had the wrong
  nullability. They are now declared on the model properties (see **Changed**).
  - EF now sends parameters of the column's own type, so SQL Server no longer converts the
    column on every comparison and can use its indexes.
  - Future migrations will no longer generate `ALTER COLUMN`s for differences that don't
    exist, which is what broke the unique-index migration.
  - Date parameters are now `datetime`, which can't hold dates before 1753. No query in the
    API compares those columns with such a date.
- **Migration `20261117093709_AddUniqueIndexesAndApplicationCodeSequence` failed on a real
  database.** `dotnet ef database update` stopped with "The object
  'FK_UserSubscription_UserCompany' is dependent on column 'UserCompanyCode'". EF 9 applies
  pending migrations in one transaction, so nothing was applied.
  - Cause: EF's model snapshot recorded the indexed columns as `nvarchar(max)`. In the
    database they are already `varchar(50)`–`varchar(150)` NOT NULL, five of them with
    foreign keys, so the migration's eight `ALTER COLUMN`s were unnecessary and blocked by
    those keys.
  - The migration no longer changes any column; it only adds the unique indexes, `Seq_APP`
    and the Application code default. The C# model now declares the real types (`varchar`,
    NOT NULL), so EF sends `varchar` parameters that can use the new indexes.
  - `UX_Staff_StaffEmail` is no longer filtered to non-NULL emails, because
    `Staff.StaffEmail` is NOT NULL in the database.
  - `Scripts/Sql/002_CheckBeforeUniqueIndexes.sql` now checks for duplicates and for indexed
    columns stored as `(max)`, and lists the current column types. The "too long", "NULLs"
    and "blocking foreign keys" sections were removed because nothing is altered any more.
- A failed Argon2 password hash was logged twice, once by `Argon2Service.HashPassword` and
  again by whoever handled the error. It is now logged once, by the handler.

### Security

- Company tokens now see only their own company's users in `api/User` (`paged`, `full-paged`, get-all). Users who belong to several companies show only the caller's company in `full-paged`. Reading, updating, onboarding into, removing from, or changing subscriptions in another company returns 404.
- `POST api/User/{code}/uploadProfileImage` with a mobile User token is limited to the token's own user. Admin and company tokens follow the company rule.
- Assigning a subscription that belongs to another company (`PUT api/User/{userCode}/company/{companyCode}/subscriptions`, or `companySubscriptionCode` on onboarding) now returns 400 instead of creating the link.

- Company tokens now see only their own company's devices: `api/Device` `paged`, `full-paged`, get-all, by code, by device id and by subscription. Another company's device returns 404 for reads, status changes and deletes.

- Company tokens now see only their own company in the `api/CompanySubscription` and `api/UserCompany` lists (`paged`, `full-paged` and get-all).
  - Another company's subscription, membership or company (`api/Company/{code}`, `GetCompanyFullDetailsByCode/{code}`) returns 404, and so do status and offline changes to another company's membership.
  - Admin tokens still see everything. Tokens that are neither Admin nor Company get 403 on these endpoints.

- **Admin-only endpoints now need an Admin token.** Company, mobile User and role-less (salesman) tokens get 403 on:
  - all of `api/Staff`, `api/AuditLog`, `api/UserSession` and `api/UserSubscription`;
  - Application create, update, delete and icon upload (Application reads stay open to any signed-in caller);
  - Company list, get-all, by-email, create, update, delete, logo upload, the `multiple` variants and `TestDbConnection`;
  - CompanySubscription create, update, delete and their `multiple` variants;
  - Device create, raw update and the `multiple` variants;
  - User create, delete and the `multiple` variants;
  - UserCompany create, raw update and delete.
- `api/UserSession` responses no longer include `refreshTokenHash` or `fcmToken`.
- **Action required:** before deploying, check the production request logs for calls to these endpoints made without a Role. The salesman backend's token has none and its source isn't available to check; those calls will now get 403.

- Web portal access tokens stop working as soon as their sign-in ends (logout, reuse detection, expiry, or the account being deactivated), not only when the 15-minute token expires.

### Database

- Migration `AddWebSession` (**not applied**): new table `WebSession`, which holds web portal sign-ins (one row per refresh token; only the token's SHA-256 hash is stored), with indexes `UX_WebSession_RefreshTokenHash` (unique) and `IX_WebSession_SessionKey`. **Action required:** apply it with the idempotent script before deploying the `api/web/auth` endpoints.

- New migration `20261118040410_AlignModelWithExistingColumnTypes`: **Not applied.**
  Model-only, with empty `Up` and `Down`: it changes nothing in the database and only adds its
  row to `__EFMigrationsHistory`. Apply it with the others.
- New script `Scripts/Sql/003_RemoveDuplicateUsers.sql`: removes the duplicate rows that stop
  `AddUniqueIndexesAndApplicationCodeSequence` from creating `UX_User_UserEmail` and
  `UX_UserCompany_UserCode_CompanyCode`. **Not run on any database.**
  - Deletes `User` rows that share an email with another row and are linked to no company,
    keeping one row per email (the company-linked one, then Active, then most recently
    active, then oldest). Deletes repeated `UserCompany` rows (same user and company) that
    have no subscriptions.
  - Leaves anything that would need moving company links or subscriptions, and lists it as
    "manual". Runs as a preview unless `@Apply = 1`; all deletes are one transaction; safe to
    run again. The deletes are not recorded in the audit trail.
  - On the dev copy it would delete 50 of 74 `User` rows (68 copies of 18 emails) and 1 of 2
    `UserCompany` rows. Tested there inside a rolled-back transaction, followed by all
    pending migrations, which then applied cleanly.
  - **Action required (before the unique-index migration):** back up, run `002` and `003`
    in preview on the target database, check the rows marked "delete" (the names on deleted
    duplicates are lost), then run `003` with `@Apply = 1`.
- New migration `20261118024521_AddNotificationHistory`: **Not applied.**
  - Creates the tables `Notification` and `PushDelivery` (deleting a notification deletes
    its deliveries) and their indexes. It does not change or read any existing table, and
    `Down` drops only these two tables.
  - **Action required:** apply it with the three 2026-11-17 migrations. Until it is
    applied, sending a push still works, but the history save fails (logged as a warning)
    and the new endpoints return errors.

## 2026-11-17

### Added

- **Duplicate protection enforced by the database.** Two requests arriving at the same
  moment (double-click, retry, two people at once) could both pass the code's "already
  exists?" check and insert duplicates. Unique indexes now make that impossible for: user
  email, staff email, a device under a subscription (`DeviceId` + `CompanySubscriptionCode`),
  a user's link to a company, and a user's subscription under that link.
  - A rejected duplicate now returns **409 Conflict** with a readable message (e.g. "A user
    with this email already exists.") instead of a generic 400 "Database update failed".
  - Mobile login: when two logins from the same new device arrive together, both now use the
    one device row, and the new-device email and staff notification are sent once.
  - Company subscriptions are deliberately not made unique per application, because a
    renewal may keep the old row.
- `Scripts/Sql/002_CheckBeforeUniqueIndexes.sql`: a read-only check to run on the database
  before applying the migration below. It lists existing duplicates and any indexed column
  that can't be indexed (see 2026-11-18).
- **Audit trail.** Every insert, update and delete made through the API on `Application`,
  `Company`, `CompanySubscription`, `Device`, `Staff`, `User`, `UserCompany` and
  `UserSubscription` is now recorded.
  - Each of those tables gets `CreatedBy`, `ModifiedBy` and `ModifiedDateTime` columns
    (plus `CreatedDateTime` on the four that lacked it), filled in automatically on save
    by `Context/AuditSaveChangesInterceptor.cs`. "Who" is the email in the caller's token, or
    `admin@x (as COMP-3)` when an admin uses a company's session; logins and other
    requests without a token are `anonymous`, startup work is `system`. Rows that existed
    before this change have empty audit columns.
  - A new `AuditLog` table keeps the full history: table, record key, action, the changed
    values (`{ old, new }` per changed column on updates), who, role, company, time, IP,
    endpoint and the log `CorrelationId`. It is written in the same transaction as the
    change. Passwords, salts, tenant database credentials, the database validation key, the
    Google Maps key and push tokens are recorded as `***`. Updates that only touch
    last-active times or push tokens are not logged or stamped.
  - New read-only endpoints: `GET /api/AuditLog/paged` (search, filters, `fromDate` /
    `toDate`, newest first) and `GET /api/AuditLog/{tableName}/{recordKey}`, e.g.
    `/api/AuditLog/Company/COMP-12`. Like every other endpoint, they only require a valid
    token (no role check yet).
  - Changes made outside the API (SQL scripts, SSMS) are not captured. `UserSession` and
    `UserActivity` are not audited (they are logs already).
- **Admins can log in through the website login and enter any company.**
  `POST /api/website/auth/login` now checks staff accounts before company accounts.
  - Company accounts behave exactly as before.
  - For a staff account, the response looks like today's multi-company case
    (`requiresCompanySelection: true`) and lists every active company, plus `isAdmin: true`.
    Calling again with a `companyCode` returns a normal **Company-role** token for that
    company (with the database credentials, as for company logins), so apps that only accept
    Company tokens, such as Despatch, work for admins without code changes.
  - That token also carries `ActingStaffCode` / `ActingStaffEmail` claims. Access
    validation checks that admin's account on every request, and the request log records
    `ActingStaffEmail`.
  - New optional request field `includeAdminToken`: when true, an admin login also returns
    `adminToken` (the same token as `/api/staff/auth/login`) for the cross-company admin
    pages of a merged portal. Despatch never sets it.
  - An admin who must change their password gets `mustChangePassword: true` and no tokens.
  - If the password doesn't match the staff account, the company accounts are tried, so a
    company sharing an email with a staff member can still log in.
  - `/api/staff/auth/login` is unchanged and keeps working for the current admin app.
- **Platform Admin account.** On startup, if the `Staff` table is empty, the API creates
  one admin account named "Platform Admin" (`Services/PlatformAdminSeeder/`), so a new
  installation always has someone who can log in and create other accounts. It is a normal
  `Admin` staff account and can be edited or deleted; if every staff account is removed,
  the next startup creates it again. It must change its password on first login. It is not
  created on databases that already have staff (such as the current live one).
  - **Action required (new installs):** set `PlatformAdmin__Email` and
    `PlatformAdmin__Password` (optionally `PlatformAdmin__Name`) as environment variables
    or user-secrets, never in `appsettings.json`. If they are missing and there are no
    staff, the API logs a warning and creates nothing.
- **Structured logging with Serilog** (`Serilog.AspNetCore` 8.0.3), configured from the new
  `Serilog` section of `appsettings.json`.
  - Logs are written to the console and to `logs/cloudverification-YYYYMMDD.json` (compact
    JSON, one file per day, kept 30 days, 100 MB per file). If the API fails to start before
    configuration loads, the reason goes to `logs/startup-YYYYMMDD.log` instead of being lost
    behind an IIS 500.30 page.
  - Each request now produces one log line with method, path, status, duration, endpoint,
    client IP, user agent and the caller's email, role, company, application and staff code.
    A 401/403 from the access check records the reason (`AccessDeniedReason`).
  - Every request has a **correlation ID**, returned in the `X-Correlation-Id` response header,
    added to error response bodies as `correlationId`, and attached to every log line for that
    request. A caller can send its own `X-Correlation-Id` (e.g. the Despatch backend) to link
    both systems' logs.
  - Unhandled exceptions outside controllers are now logged and returned as a normal
    `ApiResponseDto` 500 body instead of an empty response.
  - **Action required (deploy):** the IIS application pool identity needs write permission on
    a `logs` folder inside the site folder (create it if needed). Without it, no log files are
    written; the API still runs.
- `CHANGELOG.md` (this file).
- EF Core migrations folder `Migrations/`, with one subfolder per context: `Application/`
  (`ApplicationDbContext`) and `BluetoothPrinter/` (`BluetoothPrinterDbContext`). Each
  holds an `InitialBaseline` migration and a model snapshot.

### Changed

- Onboarding a user (`POST /api/User/onboard`), replacing a user's subscriptions
  (`PUT /api/User/{userCode}/company/{companyCode}/subscriptions`) and removing a user from a
  company (`DELETE /api/User/{userCode}/company/{companyCode}`) now each run in one database
  transaction: if any step fails, nothing is saved. Previously a failure part-way left a user
  without a company link, or a link without its subscriptions. The onboarding email is now
  sent only after the save succeeds.
- When `ApplicationRepository.CreateAsync` receives no application code, the code now comes
  from a database sequence (`Seq_APP`, `APP-n`), like every other code, instead of reading
  the current highest code, which could give two concurrent creates the same code.
  `POST /api/Application` is unaffected: it still requires `applicationCode`.
- **Staff accounts have a status and a "must change password" flag.**
  - `POST /api/staff/auth/login` refuses accounts that are not `Active`, and its response has
    a new `mustChangePassword` field.
  - Admin tokens are now re-checked on every request, like company and mobile tokens: a
    deleted or deactivated staff account loses access immediately (401/403), and an account
    with `mustChangePassword` gets 403 on everything until it calls
    `POST /api/auth/change-password` with `role: "Admin"`, which clears the flag.
  - `StaffReadDto` now includes `status` and `mustChangePassword`; `PUT /api/Staff/{code}`
    accepts an optional `status`.
- `AuthenticationMiddleware` no longer validates tokens on `/api/auth/*` (forgot, verify,
  reset and change password). Those endpoints are anonymous, and skipping the check lets an
  account that must change its password do so even when the frontend sends its token.
- `ApiResponseDto` has a new `correlationId` field, set on error responses only (it is left
  out of success responses). Errors from `AuthenticationMiddleware` include it too. Existing
  clients are unaffected unless they reject unknown JSON fields.
- `BaseController.HandleError` now logs every error it returns: 401/404 as warnings, 400 as
  warnings with the stack trace, and 500s and database errors as errors. Previously errors
  were only printed to the console, which is discarded on IIS, so production errors were not
  recorded anywhere.
- The old `Logging` section in `appsettings.json` is replaced by `Serilog`; log levels are
  now changed there (`Serilog:MinimumLevel`).
- Log calls across the services were tidied: exceptions are passed to the logger so stack
  traces are kept (previously only `ex.Message` was logged), the multi-line notification
  banner is now one line, and per-token push and session-lookup detail moved to `Debug`.
- `.gitignore` now ignores `logs/`.
- **Project renamed from `Mobile_Cloud_Verification` to `CloudVerification.Api`** to match
  the repository name (`cloudverification-api`; a hyphen is not valid in a C# namespace).
  - Files: `CloudVerification.Api.csproj`, `CloudVerification.Api.sln`,
    `CloudVerification.Api.http` (its host variable is now `CloudVerification_Api_HostAddress`).
  - Every namespace and `using` changed from `Mobile_Cloud_Verification.*` to
    `CloudVerification.Api.*`, including the entity-type names in the EF migration designer
    and snapshot files, so EF still reports no pending model changes. No schema change.
  - The build output is now `CloudVerification.Api.dll`, and the Swagger document title is
    now `CloudVerification.Api`.
  - **Action required (deploy):** publish the full output so the generated `web.config`
    points IIS at `CloudVerification.Api.dll`, and delete the old
    `Mobile_Cloud_Verification.dll` / `.pdb` / `.deps.json` / `.runtimeconfig.json` from the
    site folder. Update any deploy script or publish profile that names the old DLL or project.
  - **Action required (developers):** close Visual Studio and open
    `CloudVerification.Api.sln`. Branches created before this change will conflict on the
    `namespace`/`using` lines of most files; merge or rebase them soon.
- **Repository layout flattened.** Everything that was inside `Mobile_Cloud_Verification/`
  (the `.csproj`, `Program.cs`, `appsettings.json`, `Controllers/`, `Services/`, `Models/`,
  `.config/`, `.vscode/`, ...) now sits directly at the repo root, and that subfolder no
  longer exists. Files were moved with `git mv`, so history follows them. Namespaces and
  the project/assembly name are unchanged.
  - `Mobile_Cloud_Verification.sln` now references `Mobile_Cloud_Verification.csproj`
    beside it.
  - `.gitignore`: `/Mobile_Cloud_Verification/tmp-build-output` became `/tmp-build-output`.
  - **Action required:** close and reopen the solution in Visual Studio; delete any stale
    local `Mobile_Cloud_Verification/` folder left behind after pulling (it will contain
    only old `bin/`/`obj/` output); update any publish profile, deploy script, or IIS path
    that points at the old `Mobile_Cloud_Verification/` subfolder. Branches created before
    this change will see every file as renamed when merged.
- `CLAUDE.md`: describes the flattened layout, documents the migrations workflow, and adds
  the rule to update this changelog with every change.

### Fixed

- A login session message claimed "Session ... revoked" when nothing was revoked (the revoke
  call is commented out). It now says an existing session was found, at `Debug` level.
- If access validation fails because of an error (for example the database is unreachable),
  `AuthenticationMiddleware` still answers "Invalid token.", but the real cause is now logged.
- `dotnet tool restore` and `dotnet ef` now work from the repo root. Previously the tool
  manifest was only discoverable from inside the project subfolder.

### Removed

- `Services/CodeGeneratorService/` (`ICodeGeneratorService`). Its only remaining use,
  application codes, now comes from the `Seq_APP` sequence.
- **Bluetooth printer feature.** It is not used by any app or frontend. Removed: the six
  controllers under `Controllers/BluetoothPrinterController/` (the Document Field, Document
  Type, Font Setting, Print Template, Print Template Element and Printer Hardware Setting
  endpoints, which now return 404), their DTOs, models, repositories and AutoMapper
  profile, `BluetoothPrinterDbContext` and its registration in `Program.cs`, and the
  `Migrations/BluetoothPrinter/` baseline. Swagger drops from 121 to 81 paths.
  The tables are **not** dropped (see **Database**).
- The duplicate `Mobile_Cloud_Verification/Mobile_Cloud_Verification.sln`. It was a
  byte-identical copy of the root solution whose project path did not resolve from that
  location, so `dotnet build` inside the project folder failed.

### Security

- The website login can stop sending decrypted tenant database credentials to browsers.
  New setting `WebsiteLogin:ServerClientKeys`: when it lists keys, only callers sending one
  of them in the `X-Client-Key` header receive `databaseCredential`. It is empty by default,
  which keeps the old behaviour (everyone receives them), so nothing breaks before rollout.
  The company web portal never uses the credentials; only the Despatch backend does.
  **Action required (to turn it on):** generate a long random key, add it to the Despatch
  backend's calls to `website/auth/login` as `X-Client-Key`, then set it here as
  `WebsiteLogin__ServerClientKeys__0` (environment variable, not `appsettings.json`).
- Removed console output that printed secrets on every call: password salts and hashes
  (`PasswordService`), and the salt, raw key and resulting hash of the VB6 database
  validation (`DatabaseValidationService.VB6Hashing`). Anyone with access to the server's
  console or stdout log could read them.
- Full Firebase push (FCM) tokens are no longer written to logs (session creation, forced
  logout, failed sends); only a truncated token or a yes/no flag is logged.

### Database

- New migration `20261117093709_AddUniqueIndexesAndApplicationCodeSequence`: **Not applied.**
  - Creates sequence `Seq_APP` (starting after the highest existing `APP-n`) and the
    default constraint `DF_Application_ApplicationCode`.
  - Does not change any column (corrected on 2026-11-18; see **Fixed** there).
  - Creates the unique indexes `UX_User_UserEmail`, `UX_Staff_StaffEmail`,
    `UX_Device_DeviceId_CompanySubscriptionCode`, `UX_UserCompany_UserCode_CompanyCode` and
    `UX_UserSubscription_UserCompanyCode_CompanySubscriptionCode`.
  - **Action required:** first run `Scripts/Sql/002_CheckBeforeUniqueIndexes.sql` (read-only)
    on the live database and clean up anything it reports. The migration fails as a whole if
    duplicates exist or an indexed column is stored as `(max)`. It can be applied later than
    the other two migrations when applying them from the SQL script: until
    it is, the API simply runs without the duplicate protection.
- New migration `20261117093013_AddAuditTrail`: adds the audit columns above (all nullable, no existing data
  changed) and creates the `AuditLog` table with indexes on (`TableName`, `RecordKey`,
  `ChangedDateTime`), `ChangedDateTime` and `ChangedBy`. **Not applied.**
  **Action required:** apply it before deploying this code; without the new columns and
  table, every read and write of those eight tables fails. `Down` drops the table and
  columns (and the audit history with them).
- New migration `20261117092133_AddStaffStatusAndMustChangePassword` adds `Staff.Status` (`nvarchar(20)`, existing rows set to
  `Active`) and `Staff.MustChangePassword` (`bit`, default false). **Not applied.**
  **Action required:** apply it before deploying this code. Without the columns, staff login
  and every admin request fail. Generate the SQL with
  `dotnet ef migrations script --context ApplicationDbContext --idempotent`.
- No schema change. The `InitialBaseline` migration (`ApplicationDbContext`) is
  intentionally empty: it marks the existing database-first schema as the starting point.
  Applying it only creates `__EFMigrationsHistory` and inserts one row. It has **not** been
  applied to any database yet. (The `BluetoothPrinterDbContext` baseline was removed with
  the printer feature before it was ever applied.)
- The printer tables `Document_Field`, `Document_Type`, `Font_Setting`, `Print_Template`,
  `Print_Template_Elements` and `Printer_Hardware_Setting` are still in the database; the API
  no longer reads or writes them. Dropping them is a separate, deliberate step (back up the
  data first); no migration does it.

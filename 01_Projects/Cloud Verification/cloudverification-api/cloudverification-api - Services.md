---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/services.md
---

> [!info] Mirrored from [Docs/services.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/services.md) at `031578a`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Services

The cross-cutting services: what each does, its settings and the errors it raises. Sign-in services are in [[cloudverification-api - Authentication]]; push, inbox and the background jobs in [[cloudverification-api - Notifications]]; logging in [[cloudverification-api - Error Handling and Logging]].

| Service | Folder | Lifetime |
|---|---|---|
| Encryption | `Services/EncryptionService/` | scoped |
| Passwords and the hash gate | `Services/PasswordService/` | scoped; the gate is a singleton |
| Login attempt limiter, per-IP limit | `Services/LoginProtectionService/`, `Extensions/LoginProtectionExtensions.cs` | singleton |
| Email | `Services/EmailService/` | scoped |
| OTP | `Services/OtpService/` | singleton |
| Staff invitations | `Services/StaffInvitationService/` | scoped |
| Platform admin seeder | `Services/PlatformAdminSeeder/` | runs once at start-up |
| Application hierarchy | `Services/ApplicationHierarchyService/` | scoped |
| Devices | `Services/DeviceService/` | scoped |
| Users (onboarding, removal) | `Services/UserService/` | scoped |
| Image uploads | `Services/ImageUploadService/` | scoped |
| Health check | `Services/HealthCheckService/` | per check |
| Audit actor | `Services/AuditService/` | scoped |

## Encryption

`IEncryptionService` (`Services/EncryptionService/EncryptionService.cs`), scoped.

- AES-256-GCM, 12-byte random nonce, 16-byte tag; output Base64 of `nonce | ciphertext | tag`. Optional associated data (not used by callers).
- Key = SHA-256 of the UTF-8 `SecureKey` setting. Missing `SecureKey` → `InvalidOperationException` in the constructor (start-up already refuses it).
- `DecryptString` throws (`FormatException` / `CryptographicException`) on a non-Base64 or tampered value, or with a different `SecureKey`; callers don't catch, so a request touching a bad credential gets 500.
- Unused helpers: `FromPassphrase` (PBKDF2-SHA512, 600 000 iterations), `GenerateKey`, `SecureEquals`. `Dispose()` exists but the class does not implement `IDisposable`, so DI never calls it.
- Used for the per-company tenant DB credentials (encrypt on save, decrypt in mobile/web login responses and VB6 validation).
- Gotcha: changing `SecureKey` makes every stored credential undecryptable.

## Passwords

`IPasswordService` (`PasswordService.cs`, scoped), `Argon2Service.cs` (static) and `PasswordHashGate.cs` (singleton), in `Services/PasswordService/`.

- Parameters (Isopoh.Cryptography.Argon2 2.0.0): `Type = Argon2Type.DataIndependentAddressing`, `Version = 19`, `TimeCost = 4`, `MemoryCost = 65536` KiB (64 MB), `Lanes = 4`, `Threads = 1`, `HashLength = 32`; salt 16 random bytes; hash and salt stored Base64. **`DataIndependentAddressing` is Argon2i** in this library (Argon2id is `HybridAddressing`), although the code comment (and earlier versions of `CLAUDE.md`) say Argon2id. It can't be changed without breaking every stored hash; `PasswordHashVectorTests` pins the output.
- `VerifyPassword`: recomputes and compares the Base64 strings with `FixedTimeEquals`; any exception (bad Base64 salt etc.) is logged as an error and returned as `false` (wrong password).
- `HashPassword(password, out salt)` and `HashDatabaseValidation` take a gate slot synchronously (`Enter()`); `VerifyPasswordAsync` waits asynchronously (`EnterAsync()`).
- `PasswordHashGate`: a `SemaphoreSlim` with `Capacity = PasswordHashing:MaxConcurrentHashes` (0 → `Environment.ProcessorCount`). Waiting longer than `PasswordHashing:QueueTimeoutSeconds` (default 10) throws `ServiceUnavailableException("SERVICE_BUSY", …, retryAfter 5)` → 503.
- `GenerateResetToken(32)`: 32 random bytes, base64url without padding — used for mobile refresh tokens.

## Login protection

`AddLoginProtection(configuration)` registers: options `PasswordHashingSettings` (`PasswordHashing`), `LoginProtectionSettings` (`LoginProtection`), `DatabaseValidationSettings` (`DatabaseValidation`); singletons `IPasswordHashGate`, `ILoginAttemptLimiter`; scoped `Vb6KeyVerifier`; and `AddRateLimiter` with policy `login-per-ip` (`LoginProtectionExtensions.PerIpPolicy`).

| Setting | Code default | appsettings.json |
|---|---|---|
| `LoginProtection:MaxFailedAttempts` (0 = off) | 10 | 10 |
| `LoginProtection:FailedAttemptWindowMinutes` (min 1) | 15 | 15 |
| `LoginProtection:PerIpPermitLimit` (0 = off) | 0 | 0 |
| `LoginProtection:PerIpWindowSeconds` (min 1) | 60 | 60 |
| `PasswordHashing:MaxConcurrentHashes` | 0 (cores) | 0 |
| `PasswordHashing:QueueTimeoutSeconds` | 10 | 10 |

- `LoginAttemptLimiter` (singleton over `IMemoryCache`): key `login-attempts:{scope}:{lower(trim(email))}`, scopes `user`, `staff`, `company`, `change-password`. The window starts at the first failure (absolute expiry); at `MaxFailedAttempts` failures the email is refused with `TooManyRequestsException("TOO_MANY_ATTEMPTS", …, retryAfter = seconds left)` → 429 until the window ends. `Reset` on success. Per process.
- Per-IP limiter: settings read once at start-up; a fixed window per `RemoteIpAddress`, `QueueLimit = 0`. `OnRejected` → 429 `RATE_LIMITED` envelope with `Retry-After`, and sets `AccessDeniedReason`. Off by default because the Despatch and Warehouse backends sign in everyone from one IP. No forwarded-headers handling.
- Endpoints carrying `[EnableRateLimiting(PerIpPolicy)]`: mobile `login`, `switch-company`; salesman `Salesman-login`; web `company/login`, `staff/login`; the whole `api/auth` controller. Not on `api/staff-invitations/accept`, which also hashes a caller-supplied password.

## Email

`Services/EmailService/`.

- `IEmailService` → `EmailService` (Scoped): **`System.Net.Mail.SmtpClient`**, one connection per message, HTML body, `NetworkCredential(Username, Password)`, `EnableSsl`. MailKit/MimeKit are package references but unused.
- Settings `SmtpOptions` bound from `SmtpSettings`: `Host`, `Port`, `Username`, `Password` (secret), `EnableSsl`, `FromEmail`, `FromName`.
- `EmailTemplateService` (static HTML): `PasswordResetOtp`, `NewDeviceLogin`, `PasswordResetConfirmation`, `StaffInvitation`, `UserOnboarded`.
- Callers: forgot-password (synchronous), reset/change confirmations, new-device email, onboarding email (all fire-and-forget `Task.Run` capturing the scoped `IEmailService`), staff invitations (synchronous, inside the transaction).
- Gotcha: the onboarding email (`UserService.SendOnboardingEmail`) puts the new user's initial password in the email body.

## Staff invitations

`Services/StaffInvitationService/` (scoped) and `Controllers/StaffInvitationController.cs`. The flow from the web portal's side is in cloudverification-web's `docs/auth.md`.

- Constants: lifetime 72 hours, `MaxFailedAttempts = 5`, code `INVITATION_INVALID`, message "This invitation is invalid or has expired.", subject "You're invited to Cloud Verification".
- Codes (`InvitationCodes`): 6 digits from `RandomNumberGenerator.GetInt32(0, 1_000_000)` (`D6`), stored as Base64(SHA-256(trimmed code)), compared fixed-time.
- `InviteAsync` (`POST /api/Staff/invite`, admin): staff email must be on `greenstem.com.my` (`EmailDomainRules`, 400); existing email → 400; in one transaction: `Invited` staff row + `StaffInvitation`, then the email; an email failure → `InvalidOperationException` "The invitation email could not be sent." (400) and the rollback.
- `ResendAsync`: only for `Invited` rows with an invitation; new code, fresh 72 h, attempts reset; transactional with the email.
- `VerifyAsync` / `AcceptAsync` (public `POST /api/staff-invitations/verify` and `accept`, `[AllowAnonymous]`, middleware-bypassed): `CheckAsync` finds an `Invited` row with an unexpired, unlocked invitation; a wrong code increments `FailedAttempts` (saved) — every refusal is the same 400 `INVITATION_INVALID`. Accept re-checks the code, enforces `PasswordRules.EnsureStrong`, hashes, sets `Active`, deletes the invitation.
- Accept link: `{WebPortal:BaseUrl}/admin/accept-invite?email=…&code=…` (code in the link; null without BaseUrl).

## Platform admin seeder

Static extension `app.SeedPlatformAdminAsync()` called once in `Program.cs` after `Build()`:
- Reads `PlatformAdmin:Email` (trimmed), `PlatformAdmin:Name` (default "Platform Admin"); warns if `PlatformAdmin:Password` is set (ignored).
- Does nothing if any staff is `Active`. No email configured → warning. Otherwise `StaffInvitationService.SeedPlatformAdminAsync`: creates an `Invited` Admin row (domain rule applies), or renews an `Invited` row (fresh code each restart), or skips a non-invited row (warning). Saved before emailing; if the email fails the code is written to the log (warning) for 72-hour use.
- Any exception is logged as an error; start-up continues.
- The settings are read from `IConfiguration`, so `appsettings.Server.json` works as well as environment variables.

## Applications and modules

`IApplicationHierarchyService` (`Services/ApplicationHierarchyService/`, scoped). An application that other applications name as their `ParentApplicationCode` has **modules** and is only a sign-in context: phones sign in with its code, and companies subscribe to its modules, never to it. Modules are one level deep. `ApplicationReadDto.IsParent` tells clients which applications can't be subscribed to.

Rules (each refusal is a `CodedBadRequestException`; see [[cloudverification-api - Error Handling and Logging#Error codes|error codes]]):

- `GetParentCodesAsync`: codes named by any application's `ParentApplicationCode` (case-insensitive set).
- `EnsureSubscribableAsync(codes)`: a parent → `CodedBadRequestException("APPLICATION_HAS_MODULES")` 400.
- `PrepareParentAsync(appCode?, parentCode, moveParentSubscriptions)`: own parent / parent is a module / app already has modules → `INVALID_PARENT`; parent missing → 404; parent has subscriptions and not moving → `PARENT_HAS_SUBSCRIPTIONS`; moving into an app that has its own → `MODULE_HAS_SUBSCRIPTIONS`. Returns the tracked subscriptions to move.
- `SaveAndMoveAsync(save, subscriptions)`: in `InTransactionAsync`, saves the application and repoints the subscriptions' `ApplicationCode`.

Endpoints: `POST`/`PUT /api/Application` with `parentApplicationCode` and `moveParentSubscriptions`; `POST /api/CompanySubscription` refuses an application with modules. When an application gets its first module with `moveParentSubscriptions: true`, its subscriptions move to the module; devices and user assignments follow because they point at the subscription code. `Scripts/Sql/006_RemoveParentApplicationSubscriptions.sql` cleans up subscriptions left on parents from before the rule.

## Devices

`IDeviceService` (`Services/DeviceService/`, scoped).

- A phone gets one `Device` row per subscription it signs in under (`UX_Device_DeviceId_CompanySubscriptionCode`). The mobile login creates missing rows as `Pending` with `DeviceRepository.CreateIfMissingAsync`, which treats a duplicate-key error as "someone else created it" and reuses the row.
- New pending devices are announced once per sign-in by `NotifyNewDevicesAsync`: an inbox item and web push for the company and every active staff member, and a push to the old admin app's staff tokens ([[cloudverification-api - Notifications]]). The login also emails the user "New Device Registered".
- `UpdateStatusAsync` (`PUT /api/Device/{code}/status`, `PUT /api/Device/status`) refuses an unchanged status and calls `ForceLogoutService.HandleDeviceStatusChangedAsync`, which signs the phone out when it leaves `Active` ([[cloudverification-api - Authentication#Sessions and force-logout]]).
- A phone can sign in only when one of its rows is `Active`; until then the login answers `RequiresDeviceApproval`.

## Users: onboarding and removal

`IUserService` (`Services/UserService/`, scoped).

- **Onboarding** (`POST /api/User/onboard`): creates the user when the email is new (name, contact and password required), links them `Active` to the company, and assigns the chosen subscriptions, all in one transaction. A Company token can onboard only into its own company and is held to each subscription's `NumberOfEmailAccounts` seats; staff may go over. An email that already belongs to a user elsewhere links that account (`accountExisted` in the response), and the person keeps their password. `UserCompany.DatabaseValidation` (the salt for the VB6 check) is set here. A new user gets an onboarding email afterwards (fire and forget).
- **Removal from a company** (`DELETE /api/User/{userCode}/company/{companyCode}`): in one transaction deletes the user's subscriptions under that membership and the membership, and the user too when no company is left; then signs the user out of that company's sessions.
- **Assigning subscriptions** (`PUT /api/User/{userCode}/company/{companyCode}/subscriptions`): adds the missing ones and removes the unselected, in a transaction, with the same seat rule.

## Image uploads

`Services/ImageUploadService/ImageUploadService.cs` (scoped), used by the upload endpoints of Application, Company and User.

Settings `ImageUploadSettings`: `DirectoryPath` (appsettings `wwwroot/uploads/images`; code default empty → 400 "…is not configured."), `AllowedExtensions` (appsettings `.jpg .jpeg .png .gif .webp .bmp`; empty list → the same built-in set), `MaxFileSizeBytes` (5 MB both; ≤ 0 = no limit). Checks: file present (400), non-empty (400), size, extension, `ContentType` starting `image/` when sent (each 400 via `InvalidOperationException`). Relative directories resolve against `ContentRootPath`. Stored as `{Guid:N}{ext}` (`FileMode.CreateNew`). Returns original/stored name, full path, path relative to wwwroot, content type, size, and `UploadedAtUtc` (actually `DateTime.Now`). Files are served by `UseStaticFiles` anonymously. No content sniffing.

## Health check

`AddHealthChecks().AddCheck<DatabaseHealthCheck>("database")`; `MapHealthChecks("/health")` (anonymous, default writer: plain text `Healthy` / `Unhealthy`, 200 / 503). Healthy when `ApplicationDbContext.Database.CanConnectAsync()`; failures are not returned in the body. The deploy waits on it.

## Audit trail

Every entity implementing `Models/IAuditable.cs` is stamped and logged on save. `AuditLog` is append-only; nothing in the API updates or deletes it. Read it through `GET /api/AuditLog/paged` and `GET /api/AuditLog/{tableName}/{recordKey}` (Admin). Which tables are audited is in [[cloudverification-api - Data Model#Audit trail columns (AuditSaveChangesInterceptor)]].

Rules: new tables that people edit implement `IAuditable` (and get a migration); never set the audit properties by hand; secret columns go in `SecretColumns`, bookkeeping columns in `NoiseColumns`; `ExecuteUpdate`/`ExecuteDelete` and raw SQL bypass the trail, so avoid them on audited tables.

- `ICurrentActor` → `CurrentActor` (Scoped): no HttpContext → `system`; unauthenticated → `anonymous`; `ActingStaffEmail` claim → that email, role `Admin`, `ActingAsCompanyCode` = token company; else email → StaffId → UserCode → CompanyCode → `unknown`, with the role claim. Also IP, path, correlation id. `DisplayName` = `who` or `who (as COMP-x)`.
- `AuditSaveChangesInterceptor` (Scoped, added to `ApplicationDbContext` in `AddDbContext`): for `IAuditable` entries — Insert stamps `CreatedBy`, `ModifiedBy`, `ModifiedDateTime`, and `CreatedDateTime` if empty; Update marks `CreatedBy`/`CreatedDateTime` unmodified, computes real changes (reads database values when the entity was attached with `Update()` and originals equal currents), skips updates touching only noise columns, then stamps `ModifiedBy/ModifiedDateTime`; Delete snapshots originals. Begins its own transaction if none is active, writes the `AuditLog` rows in a second `SaveChanges` after the first (so DB-generated keys are known; insert rows get the key added to `Changes`), commits; a failure rolls back both.
- `SecretColumns` (logged as `***`): `StaffHashedPassword`, `StaffSaltedPassword`, `CodeHash`, `UserHashedPassword`, `UserSaltedPassword`, `CompanyHashedPassword`, `CompanySaltedPassword`, `DatabaseServer`, `DatabaseName`, `DatabaseUsername`, `DatabasePassword`, `DatabaseValidation`, `GoogleMapsApiKey`, `FcmToken`.
- `NoiseColumns`: `LastActiveDateTime`, `LastDeviceUsed`, `FcmToken`.
- `AuditLog` columns written: `TableName`, `RecordKey` (comma-joined PK), `Action` (Insert/Update/Delete), `Changes` (JSON, enums as strings), `ChangedBy`, `ChangedByRole`, `ActingAsCompanyCode`, `ChangedDateTime`, `IpAddress`, `RequestPath`, `CorrelationId`.
- Not captured: `ExecuteUpdate`/`ExecuteDelete`, raw SQL, the separate-scope contexts' non-auditable tables.

## Validation rules

- `PasswordRules` (staff only): at least 8 characters, an ASCII lowercase, an ASCII uppercase, a digit, and any other character (symbol). Message: "A staff password needs at least 8 characters, with a lowercase letter, a capital letter, a number and a symbol." Applied on invitation accept and on staff reset/change password; mirrored in the web's `src/lib/password-rules.ts`. Company and mobile users: only the DTO `[MinLength(8)]` on reset/change.
- `EmailDomainRules`: staff emails must have exactly `greenstem.com.my` after the last `@` (case-insensitive), checked when a staff email is saved (`StaffInvitationService` invite and first-admin seeding, and `Controllers/StaffController.cs` on update, around line 148), never on sign-in. Mirrored in `src/lib/email-domain.ts`.

## Reviewer account

`ReviewerAccount:*` (`Models/ReviewerAccountSettings.cs`) defines a demo account for app-store review. When the configured email and password match, the mobile and salesman logins skip the database, VB6 and device checks and answer from configuration: the company, its database credential and a canned `AvailableModules` list. The password is stored as `ReviewerAccount:PasswordHashed` and `PasswordSalted` (an Argon2 hash and its salt). Every login whose email equals the reviewer email costs one extra hash. Details: [[cloudverification-api - Authentication#Mobile login]].

## Start-up and security helpers

- `Extensions/SecurityExtensions.cs`: `ServesSwagger` = not Production; `SendsHsts` = not Development and not `Testing`. HSTS max-age 365 days, no `includeSubDomains` (`Program.cs`).
- `Extensions/RequiredSecrets.cs`: `ConnectionStrings:DefaultConnection`, `Jwt:Key`, `SecureKey`; any blank → `InvalidOperationException` naming the missing keys and where they go (development file / `CV_API_APPSETTINGS`).
- `Extensions/ServerSettingsFile.cs`: adds `appsettings.Server.json` from the content root when the file exists, **last** (after environment variables and command line), no reload; returns the names (never values) of its keys that are also environment variables (`:` → `__`, or the raw name), which `Program.cs` logs as a warning after `Build()`.

## Unused packages and registrations

`itext.pdfhtml` 6.3.1 is a package reference, but nothing generates a PDF: the only reference is an unused `using iText.Commons.Bouncycastle.Crypto;` in `MobileAuthenticationService.cs`. Other referenced-but-unused packages: `MailKit`, `MimeKit`, `BCrypt.Net-Core`, `Flurl.Http`, `JWT`. `AddSignalR()` is registered but no hub is mapped (`MapHub<DeviceHub>` is commented out).

## Known quirks

Found while writing this page and checked in the code. Nothing was changed.

1. **Argon2i, not Argon2id.** `Argon2Service` uses `Argon2Type.DataIndependentAddressing`, which is Argon2i in Isopoh.Cryptography.Argon2 (Argon2id is `HybridAddressing`). The code comment (and earlier versions of `CLAUDE.md`) say Argon2id. Switching would break every stored password, so it would need a re-hash at the next sign-in.
2. **Email uses `System.Net.Mail.SmtpClient`**, not MailKit as earlier versions of `CLAUDE.md` said; `MailKit` and `MimeKit` are referenced but unused.
3. **OTP codes live in a static `ConcurrentDictionary`**, not in `IMemoryCache` as earlier versions of `CLAUDE.md` said. The OTP's other weaknesses are in [[cloudverification-api - Authentication#Known quirks]].
4. **No PDF reports.** `itext.pdfhtml` is referenced and earlier versions of `CLAUDE.md` mentioned PDF generation, but nothing generates one.
5. **The onboarding email contains the new user's initial password.**
6. **`PlatformAdmin:*` can come from any configuration source**, `appsettings.Server.json` included; earlier versions of `CLAUDE.md` said environment variables or user secrets only, and the project has no user secrets configured.
7. **`EncryptionService.Dispose()`** exists but the class isn't `IDisposable`, so it is never called. A value that fails to decrypt (wrong `SecureKey`, tampered data) is a 500 for the request that touches it, except `GET /api/Company/{code}/database`, which reports it as `Unreadable`.
8. **`ImageUploadResponseDto.UploadedAtUtc` is local time** (`DateTime.Now`), and an uploaded file is checked by extension and declared content type only.
9. Stale comments: `Program.cs` says the seeder runs "when the Staff table is empty" (it runs when no staff is `Active`) and that CORS "must be first" (static files and Swagger run before it, so `/uploads` and Swagger responses carry no CORS headers).

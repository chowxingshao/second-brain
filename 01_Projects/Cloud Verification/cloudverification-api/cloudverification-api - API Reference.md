---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/api-reference.md
---

> [!info] Mirrored from [Docs/api-reference.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/api-reference.md) at `764bd00`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# API reference

Every controller and endpoint, with who may call it and what it takes and returns. Swagger UI (`/swagger`, outside Production) has the full request and response schemas; this page adds what Swagger can't show: roles, company scope, side effects and error codes. How sign-ins work is in [[cloudverification-api - Authentication]].

## Conventions

### Response envelope

Every controller extends `BaseController`. Success responses are HTTP 200 with `ApiResponseDto<T>`; the "Response `Data`" column below is `T`. An action that returns nothing has `Data: null` (`ApiResponseDto<object>`). No action uses `ApiCreated`, so creates also answer 200. Paged endpoints set `Message` to `Page {n} of {pages} — {total} total record(s)`.

Errors are `ApiErrorResponseDto` (the envelope plus `Code` and `CorrelationId`). The exception → status mapping is in [[cloudverification-api - Architecture#Errors exceptions and status codes]] and every error code in [[cloudverification-api - Error Handling and Logging#Error codes]].

The per-IP rate limiter answers 429 with `RATE_LIMITED`. It is off by default (`LoginProtection:PerIpPermitLimit` = 0).

Model validation: `[ApiController]` runs before the action, and `Program.cs` sets no `InvalidModelStateResponseFactory`. An invalid or unbindable body therefore gets ASP.NET's default 400 `ValidationProblemDetails`, not the envelope, and the actions' own `ValidateModel()` calls never get a chance to answer.

JSON: enums are written as strings (`JsonStringEnumConverter`) and null properties are left out (`WhenWritingNull`). Properties marked `[HiddenFromCompanyAccounts]` (the `Database*` fields of `CompanyReadDto`) are left out of responses to Company-role tokens.

### "Who may call" legend

| Label | Meaning |
|---|---|
| **Anonymous** | No `[Authorize]`. |
| **Any token** | `[Authorize]` only: any valid JWT that passes `AuthenticationMiddleware`. That covers Admin (staff), Company (company account, or staff viewing a company), User (mobile session) and the role-less salesman token. |
| **Admin** | `[Authorize(Roles = "Admin")]`. A staff member viewing a company holds a Company token, so these refuse them while they view it. |
| **Admin / Company (scope)** | `[Authorize]` plus `ICompanyScope`: Admin sees every company; Company only its own; any other role gets 403 (`ForbiddenAccessException`). Another company's record gives 404. |
| **Per-IP limit** | `[EnableRateLimiting(LoginProtectionExtensions.PerIpPolicy)]` (`login-per-ip`). |

Paths are case-insensitive.

---

## Pipeline notes

### Paths that bypass `AuthenticationMiddleware`

`AuthenticationMiddleware.AnonymousPaths` matches with `PathString.StartsWithSegments`, so each entry also covers everything below it:

- `/api/mobile/auth`
- `/api/salesmanApp/auth`
- `/api/auth`
- `/api/staff-invitations`
- `/api/web/auth/company/login`
- `/api/web/auth/staff/login`
- `/api/web/auth/refresh`
- `/api/web/auth/logout`

`/api/web/auth/me`, `/api/web/auth/switch-company` and `/api/web/auth/exit-company` are not on the list, so the middleware checks them like any other path.

On every other path, when a request has `Authorization: Bearer ...`, the middleware:

1. validates the JWT (`ITokenService.ValidateJwtToken`). A bad token gets 401 `Token expired.` / `Invalid token.`
2. runs `IAccessValidationService.ValidateAsync`. A web token whose `WebSessionKey` sign-in has ended gets 401. Role `User`, `Company` and `Admin` are checked against live status; a token with **no role claim** (the salesman token) is allowed without checks.
3. answers 503 `DATABASE_UNAVAILABLE` (with `Retry-After`) if the check can't reach the database, and 500 if it fails any other way.

A request with no bearer header passes through, and `[Authorize]` then decides. `UseAuthentication()` (JWT bearer, the default scheme) runs before the middleware. On bypassed paths it still sets `HttpContext.User` from a valid token, without the access check. `Salesman-check-status` relies on this.

### `/health`

`app.MapHealthChecks("/health")` (`Program.cs`), with one check, `DatabaseHealthCheck` (`Database.CanConnectAsync`). It is anonymous and returns plain text `Healthy` (200) or `Unhealthy` (503), not the JSON envelope. The deploy waits for it. It is not in `AnonymousPaths`, so a request that sends an invalid bearer token gets 401 from the middleware.

### Static files

`UseStaticFiles()` serves `wwwroot`. Uploaded images are public at `/uploads/images/{file}` with no authentication. The upload endpoints store the absolute URL, built from the request's scheme and host.

---

## Authentication controllers

### AuthenticationController: `api/auth`

Class attributes: `[ApiController]`, `[Route("api/auth")]`, `[EnableRateLimiting(PerIpPolicy)]` (all actions). No `[Authorize]`. Bypasses `AuthenticationMiddleware`. Service: `PasswordResetService`, which works for User, Company and Staff accounts (Invited staff rows are ignored). The optional `Role` in the body picks the account kind when one email belongs to more than one.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/auth/forgot-password` | Anonymous; per-IP limit | Body `ForgotPasswordRequestDto` (Email, Role?) | `string` | Emails a 6-digit OTP valid for 10 minutes (held in memory by `OtpService`). Always 200, whether the email exists or not; an SMTP failure is 500. |
| POST | `/api/auth/verify-otp` | Anonymous; per-IP limit | Body `VerifyOtpRequestDto` (Email, Otp) | `string` | Checks the OTP; a wrong or expired one is 401. |
| POST | `/api/auth/reset-password` | Anonymous; per-IP limit | Body `ResetPasswordRequestDto` (Email, Otp, NewPassword, Role?) | `string` | Needs an OTP verified with `verify-otp` for this email (the `Otp` in this body isn't checked again), sets a new hash, emails a confirmation. 404 "User not found.". Does not revoke existing sessions. |
| POST | `/api/auth/change-password` | Anonymous; per-IP limit | Body `ChangePasswordRequestDto` (Email, CurrentPassword, NewPassword, ConfirmNewPassword, Role?) | `string` | Checks the current password through the login limiter: 429 `TOO_MANY_ATTEMPTS`, 401 on a wrong password (recorded as a failure). Mismatched confirmation is 400; staff passwords must be strong. Emails a confirmation. |

### MobileAuthenticationController: `api/mobile/auth`

Class attributes: `[ApiController]`, `[Route("api/mobile/auth")]`. No `[Authorize]`. Bypasses `AuthenticationMiddleware`. Service: `MobileAuthenticationService` / `MobileAuthHelperService`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/mobile/auth/login` | Anonymous; per-IP limit | Body `MobileLoginRequestDto` (Email, Password, ApplicationCode, CompanyCode?, DeviceId, DeviceRemarks, FcmToken, ForceLogin) | `MobileLoginResponseDto` | Checks the password (429 `TOO_MANY_ATTEMPTS`, 503 `SERVICE_BUSY`). Can return a step flag instead of tokens: `RequiresCompanySelection` (with `AvailableCompanies`), `RequiresDeviceRemarks`, `RequiresForceLogin`, `RequiresDeviceApproval`. Auto-creates Pending devices for the app's subscriptions; new devices go to staff as an inbox item and a push (`NotifyNewDevicesAsync`). `ForceLogin` revokes the user's other sessions for that subscription and pushes a force-logout to them. Validates against the tenant's VB6 database (401; 503 `COMPANY_DATABASE_UNAVAILABLE` unless the app is in `DatabaseValidation:SkipWhenUnreachableApplications`). On success: creates a `UserSession` and returns an access token, refresh token, session code, decrypted tenant DB credential and connection string, and the available modules. Reviewer-account credentials short-circuit to a canned response. |
| POST | `/api/mobile/auth/refresh-token` | Anonymous | Body `MobileRefreshTokenRequestDto` (RefreshToken) | `MobileRefreshTokenResponseDto` | Re-runs the access validation. On failure, or when the refresh token has expired, it revokes the session and answers 401. Issues a new access token and returns the **same** refresh token (no rotation; `SessionCode` is not filled in). |
| POST | `/api/mobile/auth/switch-company` | Anonymous; per-IP limit | Body `MobileSwitchCompanyRequestDto` (RefreshToken, TargetCompanyCode?, ForceLogin) | `object`: `List<MobileCompanyProfileDto>` when `TargetCompanyCode` is empty, otherwise `MobileLoginResponseDto` | With no target, lists the user's companies for the session's app, each with `RequiresDeviceApproval`. With a target, switches company without a password: same step flags as login, tenant DB validation, then revokes the old session and creates a new one (new refresh token). |
| POST | `/api/mobile/auth/logout` | Anonymous | Body `MobileRefreshTokenRequestDto` | `string` | Revokes the session (404 "Session not found.", 400 "Session is already revoked.") and sets the device's `CurrentUseBy`. An empty `RefreshToken` gets a raw `400 { success, message }`, outside the envelope. |

### SalesmanAppAuthenticationController: `api/salesmanApp/auth`

Class attributes: `[ApiController]`, `[Route("api/salesmanApp/auth")]`. No `[Authorize]`. Bypasses `AuthenticationMiddleware`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/salesmanApp/auth/Salesman-login` | Anonymous; per-IP limit | Body `SalesmanAppAuthRequestDto` (CompanyCode, ApplicationCode? default `SMA`, DeviceId, UserEmail, Password?) | `SalesmanAppAuthResponseDto` (SalesmanJWTToken, isOffline) | Resolves the user by email, auto-creates devices (and new-device notifications), and refuses with 401 until a device is Active. Runs tenant DB validation only when the membership has a validation key; other validation failures are logged and skipped. Issues a JWT valid for 360 days with Email, UserCode, ApplicationCode, CompanyCode and DeviceCode claims and **no Role claim**. Creates no `UserSession`. `Password` is only compared with the reviewer account (see [[#Known quirks\|Known quirks]]). |
| POST | `/api/salesmanApp/auth/Salesman-check-status` | A bearer token in practice: no `[Authorize]`, but it reads claims from `HttpContext.User` | none | `bool` | `true` for the reviewer email; otherwise `AccessValidationService.ValidateAsync(email, companyCode, applicationCode, deviceId)`. A missing claim (no token) is 401 from `PrincipalClaimsService`. |

### WebAuthenticationController: `api/web/auth`

Class attributes: `[ApiController]`, `[Route("api/web/auth")]`. No class-level `[Authorize]`. The refresh token travels in the httpOnly cookie `WebSession:CookieName` (`cv_web_rt`, path `/api/web/auth`, `Secure`, SameSite from `WebSession:CookieSameSite`). A **key caller** is a request whose `X-Client-Key` matches `WebSession:ServerClientKeys` (`ServerClientKey.Matches`; nobody when none are configured). A key caller gets the refresh token in the body and no cookie.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/web/auth/company/login` | Anonymous; per-IP limit; optional `X-Client-Key` | Body `WebLoginRequestDto` (Email, Password, CompanyCode?, RememberMe) | `WebAuthResponseDto` | Hashes against every company with that email (429 `TOO_MANY_ATTEMPTS`, 401 "Invalid credentials", 401 when none is Active). More than one active match and no `CompanyCode` returns `RequiresCompanySelection` + `AvailableCompanies`. Starts a `WebSession` and sets the cookie. A key caller also gets `RefreshToken`, `DatabaseCredential` (decrypted) and the Google Maps fields in the body. |
| POST | `/api/web/auth/staff/login` | Anonymous; per-IP limit | Body `WebStaffLoginRequestDto` (Email, Password, RememberMe) | `WebAuthResponseDto` | Staff sign-in (Invited rows ignored); 401 for bad credentials or an inactive account; 429 `TOO_MANY_ATTEMPTS`. Sets the cookie; X-Client-Key changes nothing here. |
| GET | `/api/web/auth/me` | Any token (`[Authorize]`); goes through the middleware | none | `WebMeDto` | The current web sign-in's identity (Kind, Portal, Name, Email, StaffId?, CompanyCode?, ActingAs?). A token without a web session gets 401. |
| POST | `/api/web/auth/refresh` | Anonymous; header **`X-Requested-With: cv-web`** required (else 403); optional `X-Client-Key` | Optional body `WebRefreshRequestDto` (RefreshToken, read only for a key caller) | `WebAuthResponseDto` | Rotates the refresh token. Reusing a replaced token after `WebSession:ReuseGraceSeconds` revokes the whole chain. On 401 it clears the cookie (unless key caller). Not per-IP limited. |
| POST | `/api/web/auth/logout` | Anonymous; header **`X-Requested-With: cv-web`** required (else 403); optional `X-Client-Key` | Optional body `WebRefreshRequestDto` | `null` | Revokes the sign-in chain, deletes its `WebPushToken`s, clears the cookie (unless key caller). Succeeds with no token. |
| POST | `/api/web/auth/switch-company` | Any token, but only a **staff** web sign-in (else 403) | Body `WebSwitchCompanyRequestDto` (CompanyCode) | `WebAuthResponseDto` | Staff start viewing a company: the new access token is a Company-role token plus `ActingStaffId`/`ActingStaffEmail`. 404 for an unknown company, 400 when it is not Active. No new refresh token. |
| POST | `/api/web/auth/exit-company` | Any token, but only a **staff** web sign-in (else 403) | none | `WebAuthResponseDto` | Back to the staff (Admin) token. |

---

## Resource controllers

### ApplicationController: `api/Application`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize]`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/Application/paged` | Admin | Query `PagedQueryDto` | `PagedResponseDto<ApplicationReadDto>` | `IsParent` is set on each item. |
| GET | `/api/Application` | Any token | none | `List<ApplicationReadDto>` | The whole catalogue; no company filtering. |
| GET | `/api/Application/{code}` | Any token | Route `code` | `ApplicationReadDto` | 404 when missing. |
| POST | `/api/Application` | Admin | Body `ApplicationCreateDto` (ApplicationCode, ApplicationName, ApplicationDescription, ParentApplicationCode?, MoveParentSubscriptions) | `ApplicationReadDto` | With a parent: 404 when the parent is missing, `INVALID_PARENT` (parent is a module), `PARENT_HAS_SUBSCRIPTIONS` (parent has subscriptions and `moveParentSubscriptions` is false). With the flag, moves the parent's company subscriptions to the new module in the same transaction. |
| PUT | `/api/Application/{code}` | Admin | Route `code`; body `ApplicationUpdateDto` | `ApplicationReadDto` | Parent rules apply only when `ParentApplicationCode` changes: `INVALID_PARENT` (self, parent is a module, or this app has modules), `PARENT_HAS_SUBSCRIPTIONS`, `MODULE_HAS_SUBSCRIPTIONS`. |
| POST | `/api/Application/{code}/uploadApplicationIcon` | Admin | Route `code`; multipart form `Image` (`ImageUploadRequestDto`) | `ApplicationReadDto` | Saves to `wwwroot/uploads/images` and stores the absolute URL in `ApplicationIcon`. |
| DELETE | `/api/Application/{code}` | Admin | Route `code` | `null` | 404 when missing. |

### AuditLogController: `api/AuditLog`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize(Roles = "Admin")]`. Reads the `AuditLog` table (written by `AuditSaveChangesInterceptor`).

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/AuditLog/paged` | Admin | Query `PagedQueryDto` | `PagedResponseDto<AuditLogReadDto>` | Newest first by default. Search: table, record key, who, company, correlation ID. Filters: TableName, RecordKey, Action, ChangedBy, ChangedByRole, ActingAsCompanyCode, CorrelationId; FromDate/ToDate on ChangedDateTime. |
| GET | `/api/AuditLog/{tableName}/{recordKey}` | Admin | Route `tableName`, `recordKey` | `List<AuditLogReadDto>` | One record's full history, newest first (e.g. `/api/AuditLog/Company/COMP-12`). |

### CompanyController: `api/Company`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize]`. "Force-logout" below means: revoke the affected mobile `UserSession`s and send them a force-logout push, and only when the status goes from Active to something else (`ForceLogoutService.ShouldForceLogout`).

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/Company/paged` | Admin | Query `PagedQueryDto` | `PagedResponseDto<CompanyReadDto>` | |
| GET | `/api/Company` | Admin | none | `IEnumerable<CompanyReadDto>` | |
| GET | `/api/Company/{code}` | Admin / Company (scope) | Route `code` | `CompanyReadDto` | `EnsureCompany`; 404 for another company. `Database*` fields left out for Company tokens. |
| GET | `/api/Company/email/{email}` | Admin | Route `email` | `IEnumerable<CompanyReadDto>` | Several companies can share an email. |
| POST | `/api/Company` | Admin | Body `CompanyCreateDto` | `CompanyReadDto` | Hashes `CompanyPassword` (Argon2) and encrypts the four DB credential fields. The code comes from the `Seq_*` default. |
| POST | `/api/Company/multiple` | Admin | Body `List<CompanyCreateDto>` | `IEnumerable<CompanyReadDto>` | Same as create, for each item. |
| PUT | `/api/Company/{code}` | Admin | Route `code`; body `CompanyUpdateDto` | `CompanyReadDto` | `Password` and each DB credential field are replaced only when non-empty (re-hashed / re-encrypted). Force-logout of the company's sessions on Active → non-Active. |
| PUT | `/api/Company/multiple` | Admin | Body `List<Company>` (raw entity model) | `IEnumerable<CompanyReadDto>` | Saves the entities as sent: no hashing, no encryption, no force-logout. |
| POST | `/api/Company/{code}/uploadCompanyLogo` | Admin | Route `code`; multipart form `Image` | `CompanyReadDto` | Stores the absolute URL in `CompanyLogo`. |
| DELETE | `/api/Company/{code}` | Admin | Route `code` | `null` | Deletes, then force-logs-out the company's sessions (`HandleCompanyDeletedAsync`). |
| DELETE | `/api/Company/multiple` | Admin | Body `List<string>` (codes) | `null` | 404 if any code is missing (nothing deleted). No force-logout. |
| GET | `/api/Company/GetCompanyFullDetailsByCode` | Any token carrying a `CompanyCode` claim (Company, mobile User, salesman); an Admin token gets 401 "Company code not found in token." | none | `CompanyFullDetailDto` | The token's own company: subscriptions with devices and users, users with user subscriptions, and counts. |
| GET | `/api/Company/GetCompanyFullDetailsByCode/{companyCode}` | Admin / Company (scope) | Route `companyCode` | `CompanyFullDetailDto` | `EnsureCompany`. |
| GET | `/api/Company/{code}/database` | Admin | Route `code` | `CompanyDatabaseReadDto` | Decrypted server, name and username, plus port, `HasPassword` and `Unreadable` (a value that failed to decrypt). The password is never returned. |
| POST | `/api/Company/TestDbConnection` | Admin | Body `TestConnectionDto` (companyCode?, dbCredential {dbServer, dbName, dbUsername, dbPassword, dbPort}) | `null` | With `companyCode`, uses that company's stored (decrypted) credentials (400 listing the missing fields); otherwise the body's. Opens a connection to the tenant DB; 400 "Database connection failed." when it can't. |

### CompanySubscriptionController: `api/CompanySubscription`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize]`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/CompanySubscription/paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<CompanySubscriptionReadDto>` | Filtered to the caller's company. |
| GET | `/api/CompanySubscription/full-paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<CompanySubscriptionFullDetailDto>` | |
| GET | `/api/CompanySubscription` | Admin / Company (scope) | none | `IEnumerable<CompanySubscriptionReadDto>` | |
| GET | `/api/CompanySubscription/{code}` | Admin / Company (scope) | Route `code` | `CompanySubscriptionReadDto` | `EnsureCompany` on the record's company. |
| POST | `/api/CompanySubscription` | Admin | Body `CompanySubscriptionCreateDto` | `CompanySubscriptionReadDto` | 404 for an unknown company or application; 400 `APPLICATION_HAS_MODULES` when the application has modules. |
| POST | `/api/CompanySubscription/multiple` | Admin | Body `List<CompanySubscriptionCreateDto>` | `IEnumerable<CompanySubscriptionReadDto>` | Same checks for each item. |
| PUT | `/api/CompanySubscription/{code}` | Admin | Route `code`; body `CompanySubscriptionUpdateDto` (Status, NumberOfEmailAccounts, ExpirationDate) | `CompanySubscriptionReadDto` | Force-logout of the subscription's sessions on Active → non-Active. |
| PUT | `/api/CompanySubscription/multiple` | Admin | Body `List<CompanySubscription>` (raw entity) | `IEnumerable<CompanySubscriptionReadDto>` | No force-logout; no `APPLICATION_HAS_MODULES` check. |
| DELETE | `/api/CompanySubscription/multiple` | Admin | Body `List<string>` | `null` | No force-logout. |
| DELETE | `/api/CompanySubscription/{code}` | Admin | Route `code` | `null` | Then force-logs-out the subscription's sessions (`HandleCompanySubscriptionDeletedAsync`). |

### DatabaseValidationController: `api/DatabaseValidation`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize(Roles = "Admin")]`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/DatabaseValidation/vb6-hashing` | Admin | Body `Vb6HashRequestDto` (CompanyCode, SecurityKey, Ddns) | `string` | Hashes `"{CompanyCode}-{Ddns}"` with the Base64 `SecurityKey` as the salt (`HashDatabaseValidation`), giving the value for the tenant's `VB6_Company.MobileDBValidation`. 400 when `SecurityKey` is not Base64 of at least 8 bytes. Values are hashed exactly as sent (not trimmed). |

### DeviceController: `api/Device`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize]`. Devices are scoped through their subscription (`EnsureSubscriptionAsync`).

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/Device/paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<DeviceReadDto>` | |
| GET | `/api/Device/full-paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<DeviceFullDetailDto>` | |
| GET | `/api/Device` | Admin / Company (scope) | none | `IEnumerable<DeviceReadDto>` | |
| GET | `/api/Device/{code}` | Admin / Company (scope) | Route `code` (DeviceCode) | `DeviceReadDto` | |
| GET | `/api/Device/id/{deviceId}` | Admin / Company (scope) | Route `deviceId` (hardware id) | `DeviceReadDto` | |
| GET | `/api/Device/companySubscription/{companySubscriptionCode}` | Admin / Company (scope) | Route `companySubscriptionCode` | `IEnumerable<DeviceReadDto>` | |
| POST | `/api/Device` | Admin | Body `DeviceCreateDto` | `DeviceReadDto` | 404 for an unknown subscription; 400 when the `DeviceId` already exists. |
| POST | `/api/Device/multiple` | Admin | Body `List<DeviceCreateDto>` | `IEnumerable<DeviceReadDto>` | Same checks for each item. |
| PUT | `/api/Device/{code}` | Admin | Route `code`; body `DeviceUpdateDto` (Status, DeviceRemarks, CurrentUseBy) | `DeviceReadDto` | Maps and saves. **No force-logout**, even when `Status` changes. |
| PUT | `/api/Device/multiple` | Admin | Body `List<Device>` (raw entity) | `IEnumerable<DeviceReadDto>` | No force-logout. |
| DELETE | `/api/Device/multiple` | Admin | Body `List<string>` | `null` | All or nothing; no force-logout. |
| DELETE | `/api/Device/{code}` | Admin / Company (scope) | Route `code` | `null` | Then force-logs-out sessions on that device (`HandleDeviceDeletedAsync`). |
| PUT | `/api/Device/{code}/status` | Admin / Company (scope) | Route `code`; body `DeviceStatusUpdateRequestDto` (Status) | `DeviceReadDto` | `DeviceService.UpdateStatusAsync`: 400 when the status is unchanged; force-logout on Active → non-Active. |
| PUT | `/api/Device/status` | Admin / Company (scope) | Body `DeviceBulkStatusUpdateRequestDto` (DeviceCodes, Status) | `DeviceBulkStatusUpdateResultDto` (Updated, Failed) | Each device changes on its own, with the same force-logout. Not-found, out-of-scope and unchanged devices go to `Failed`, not an error. |
| POST | `/api/Device/delete` | Admin / Company (scope) | Body `DeviceBulkDeleteRequestDto` (DeviceCodes) | `DeviceBulkDeleteResultDto` (Deleted, Failed) | Each device is deleted on its own, with force-logout; failures go to `Failed`. |

### InboxController: `api/inbox`

Class attributes: `[ApiController]`, `[Route("api/inbox")]`, `[Authorize]`. Recipient: an Admin token reads that staff member's inbox; a Company token (including staff viewing a company) reads the company's. Anyone else gets 403. Another recipient's item is 404.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/inbox/paged` | Admin or Company token | Query `PagedQueryDto` | `PagedResponseDto<InboxItemReadDto>` | Newest first. Filters: `Type`, `Unread=true`. Search: title, body. |
| GET | `/api/inbox/unread-count` | Admin or Company token | none | `InboxUnreadCountDto` | |
| POST | `/api/inbox/{inboxItemId:guid}/read` | Admin or Company token | Route `inboxItemId` | `InboxItemReadDto` | Marks one item read; reading it again keeps the first read time. |
| POST | `/api/inbox/read-all` | Admin or Company token | none | `InboxReadAllResultDto` | |

### NotificationController: `api/Notification`

Class attributes: `[ApiController]`, `[Route("api/[controller]")]`. **No class-level `[Authorize]`, on purpose** (see CLAUDE.md).

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/Notification/send` | Anonymous (Despatch calls it without a token, Warehouse with a User token; a bearer token, if sent, still goes through the middleware) | Body `SendNotificationRequestDto` (Email? or Emails?, CompanyCode, ApplicationCode, Title, Body, Data?) | `NotificationResponseDto` | Finds active sessions for the company + application whose email is in the list, and pushes to their FCM tokens (Firebase). Recorded in `Notification`/`PushDelivery`, source `Api`; emails with no device are recorded as NoDevice. 400 when no email is given. There is no company-scope check. |
| GET | `/api/Notification/paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<NotificationReadDto>` | Newest first. Search: title, body, source, sender. Filters: Source, CompanyCode, ApplicationCode, SentBy; FromDate/ToDate. |
| GET | `/api/Notification/{notificationId:guid}/deliveries` | Admin / Company (scope) | Route `notificationId` | `List<PushDeliveryReadDto>` | Fills in `StaffName`. 404 when not visible. |
| GET | `/api/Notification/deliveries/paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<PushDeliveryReadDto>` | Search: recipient email, title. Filters: RecipientEmail, Status, UserSessionCode, StaffId, NotificationId; FromDate/ToDate. |

### StaffController: `api/Staff`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize(Roles = "Admin")]`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/Staff/paged` | Admin | Query `PagedQueryDto` | `PagedResponseDto<StaffReadDto>` | |
| GET | `/api/Staff` | Admin | none | `IEnumerable<StaffReadDto>` | |
| GET | `/api/Staff/{id:guid}` | Admin | Route `id` | `StaffReadDto` | |
| GET | `/api/Staff/email/{email}` | Admin | Route `email` | `StaffReadDto` | |
| POST | `/api/Staff/invite` | Admin | Body `StaffInviteDto` (StaffEmail, StaffName, RoleCode) | `StaffReadDto` | Creates an `Invited` staff row and a `StaffInvitation` (SHA-256 of a 6-digit code, 72 hours), and emails the code with a link to `/admin/accept-invite` (`WebPortal:BaseUrl`), all in one transaction that rolls back if the email fails. The email domain must pass `EmailDomainRules.EnsureStaffEmail`. |
| POST | `/api/Staff/{id:guid}/invite/resend` | Admin | Route `id` | `StaffReadDto` | Issues and emails a new code (72 hours); the old one stops working. |
| PUT | `/api/Staff/{id:guid}` | Admin | Route `id`; body `StaffUpdateDto` (StaffEmail?, StaffName?, RoleCode?, Status?) | `StaffReadDto` | 400: unknown status; setting or leaving `Invited`; changing your own status; an email in use or outside the allowed domain. |
| DELETE | `/api/Staff/multiple` | Admin | Body `List<Guid>` | `null` | 400 when the list includes yourself. |
| DELETE | `/api/Staff/{id:guid}` | Admin | Route `id` | `null` | 400 for yourself. Deleting an Invited row is how an invitation is revoked. |

### StaffInvitationController: `api/staff-invitations`

Class attributes: `[Route("api/staff-invitations")]`, `[ApiController]`, `[AllowAnonymous]`. Bypasses `AuthenticationMiddleware`. Every refusal is one 400 with `code: "INVITATION_INVALID"`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/staff-invitations/verify` | Anonymous | Body `StaffInvitationVerifyDto` (Email, Code) | `StaffInvitationGreetingDto` (StaffName, StaffEmail) | Checks the code. Five wrong codes lock the invitation. |
| POST | `/api/staff-invitations/accept` | Anonymous | Body `StaffInvitationAcceptDto` (Email, Code, Password) | `null` | Password must be strong (`PasswordRules.EnsureStrong`). Hashes it and makes the staff row Active. No per-IP limit attribute. |

### UserActivityController: `api/UserActivity`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize]`. There is no role check and no company scope. The GET endpoints read **JSON log files** of other backends from `AuditLog:Projects` (or `AuditLog:Path`), including `.zip` archives in the same folder. They do not read the `UserActivity` table. The POST/PUT/DELETE endpoints write the `UserActivity` **table**.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/UserActivity/paged` | Any token | Query `AuditLogQueryDto` (PagedQueryDto + DateFrom, DateTo, Project, UserCode, CompanyCode, ApplicationCode, HttpMethod, StatusCode, EventType, Endpoint, DeviceId, BodySearch) | `PagedResponseDto<UserActivitySummaryDto>` | With no dates, it reads every log file. `BodySearch` matches the sanitised request body (keys containing password/fcmtoken/refreshtoken/token/secret are removed). Newest first. |
| GET | `/api/UserActivity/detail` | Any token | Query `traceId`, `date?` (DateOnly) | `UserActivityDetailDto` | Without `date`, scans the last 7 days. Adds user name, company name, subscription and device from the database. Includes the sanitised request **and response** bodies. |
| GET | `/api/UserActivity/analytics/dashboard` | Any token | Query `TimeSeriesQueryDto` (DateFrom, DateTo, CompanyCode, ApplicationCode, Project, Granularity) | `AnalyticsDashboardDto` | Summary, time series, by application, by company, event distribution, peak hours, top 20 users. |
| GET | `/api/UserActivity/analytics/summary` | Any token | Query `AnalyticsQueryDto` | `AnalyticsSummaryDto` | |
| GET | `/api/UserActivity/analytics/activity-over-time` | Any token | Query `TimeSeriesQueryDto` | `List<TimeSeriesPointDto>` | Daily / Weekly / Monthly buckets. |
| GET | `/api/UserActivity/analytics/by-application` | Any token | Query `AnalyticsQueryDto` | `List<ActivityByApplicationDto>` | |
| GET | `/api/UserActivity/analytics/by-company` | Any token | Query `AnalyticsQueryDto` | `List<ActivityByCompanyDto>` | |
| GET | `/api/UserActivity/analytics/event-distribution` | Any token | Query `AnalyticsQueryDto` | `List<EventDistributionDto>` | |
| GET | `/api/UserActivity/analytics/peak-hours` | Any token | Query `AnalyticsQueryDto` | `List<PeakHoursDto>` | Always 24 rows. |
| GET | `/api/UserActivity/analytics/top-users` | Any token | Query `AnalyticsQueryDto`, `top` (default 20) | `List<TopUserDto>` | |
| POST | `/api/UserActivity/multiple` | Any token | Body `List<UserActivityCreateDto>` | `IEnumerable<UserActivitySummaryDto>` | Inserts `UserActivity` rows (int `IDENTITY` key). |
| PUT | `/api/UserActivity/multiple` | Any token | Body `List<UserActivity>` (raw entity, int key) | `IEnumerable<UserActivitySummaryDto>` | The phone apps send the int ids. |
| DELETE | `/api/UserActivity/multiple` | Any token | Body `List<int>` | `null` | 404 if any id is missing. |

### UserCompanyController: `api/UserCompany`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize]`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/UserCompany/paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<UserCompanyReadDto>` | |
| GET | `/api/UserCompany/full-paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<UserCompanyFullDetailDto>` | |
| GET | `/api/UserCompany` | Admin / Company (scope) | none | `IEnumerable<UserCompanyReadDto>` | |
| GET | `/api/UserCompany/{code}` | Admin / Company (scope) | Route `code` | `UserCompanyReadDto` | `EnsureCompany`. |
| POST | `/api/UserCompany` | Admin | Body `UserCompanyCreateDto` | `UserCompanyReadDto` | |
| PUT | `/api/UserCompany/{code}` | Admin | Route `code`; body `UserCompanyUpdateDto` (UserCode?, CompanyCode?, Status?; nulls ignored) | `UserCompanyReadDto` | When the status changes, force-logout of the user's sessions at that company (Active → non-Active). |
| PUT | `/api/UserCompany/{code}/status` | Admin / Company (scope) | Route `code`; body `UserCompanyStatusUpdateRequestDto` (Status) | `UserCompanyReadDto` | 400 when the status is unchanged; same force-logout. |
| PUT | `/api/UserCompany/{code}/isOffline` | Admin / Company (scope) | Route `code`; body `UserCompanyIsOfflineUpdateRequestDto` (isOffline) | `UserCompanyReadDto` | 400 when unchanged. The value comes back as `IsOffline`/`isOffline` at mobile and salesman login. |
| DELETE | `/api/UserCompany/{code}` | Admin | Route `code` | `null` | Deletes only the membership row: no user-subscription cleanup, no force-logout (compare `DELETE /api/User/{userCode}/company/{companyCode}`). |

### UserController: `api/User`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize]`. Users are scoped through membership (`EnsureUserAsync`: the user must belong to the Company token's company).

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/User/paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<UserReadDto>` | |
| GET | `/api/User/full-paged` | Admin / Company (scope) | Query `PagedQueryDto` | `PagedResponseDto<UserFullDetailDto>` | |
| GET | `/api/User` | Admin / Company (scope) | none | `IEnumerable<UserReadDto>` | |
| GET | `/api/User/{code}` | Admin / Company (scope) | Route `code` | `UserReadDto` | |
| GET | `/api/User/email/{email}` | Admin / Company (scope) | Route `email` | `UserReadDto` | |
| POST | `/api/User` | Admin | Body `UserCreateDto` | `UserReadDto` | 400 when the email exists; hashes `Password`. |
| POST | `/api/User/multiple` | Admin | Body `List<UserCreateDto>` | `IEnumerable<UserReadDto>` | |
| PUT | `/api/User/{code}` | Admin | Route `code`; body `UserUpdateDto` (UserName, UserEmail, UserContactNo, Status, CompanySubscriptionCodes?) | `UserReadDto` | Global account fields. Force-logout of all the user's sessions on Active → non-Active. Sending `CompanySubscriptionCodes` reads `CompanyCode` from the token, which an Admin token lacks (see [[#Known quirks\|Known quirks]]). |
| PUT | `/api/User/multiple` | Admin | Body `List<User>` (raw entity) | `IEnumerable<UserReadDto>` | No force-logout. |
| POST | `/api/User/{code}/uploadProfileImage` | A mobile User token for its own `UserCode` (else 404), or Admin / Company (scope) | Route `code`; multipart form `Image` | `UserReadDto` | Stores the absolute URL in `UserProfileImage`. A User token is accepted on purpose (Despatch). |
| DELETE | `/api/User/{code}` | Admin | Route `code` | `null` | Then force-logs-out all the user's sessions (`HandleUserDeletedAsync`). |
| DELETE | `/api/User/multiple` | Admin | Body `List<string>` | `null` | No force-logout. |
| GET | `/api/User/{code}/subscriptions` | Any token carrying a `CompanyCode` claim (Company, mobile User, salesman); Admin gets 401 | Route `code` | `UserWithSubscriptionsDto` | Uses the token's company; 404 when the user is not in it. No `ICompanyScope`, so a mobile User token can read any user of its company. |
| POST | `/api/User/onboard` | Admin / Company (scope) | Body `UserOnboardRequestDto` (UserName?, UserEmail, UserContactNo?, Password?, CompanyCode?, CompanySubscriptionCode?) | `UserOnboardResultDto` (UserReadDto + AccountExisted) | A Company token can only onboard into its own company (another code is 404); an Admin must send `CompanyCode`. Creates the user if new (name, contact and password required), links them Active to the company, and assigns subscriptions (they must belong to the company). Seat limits are enforced for Company tokens only. All in one transaction; a new user gets an onboarding email afterwards (fire and forget). |
| DELETE | `/api/User/{userCode}/company/{companyCode}` | Admin / Company (scope) | Route `userCode`, `companyCode` | `null` | `EnsureCompany`. In one transaction: deletes the user's subscriptions under that membership and the membership, and deletes the user too when no company is left. Then force-logs-out the user's sessions at that company. |
| PUT | `/api/User/{userCode}/company/{companyCode}/subscriptions` | Admin / Company (scope) | Route `userCode`, `companyCode`; body `List<string>` (company subscription codes) | `null` | Syncs the user's subscriptions under that company (adds missing, removes unselected) in a transaction. 400 for codes of another company, or no seats left (Company tokens only). |

### UserSessionController: `api/UserSession`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize(Roles = "Admin")]`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/UserSession/paged` | Admin | Query `PagedQueryDto` | `PagedResponseDto<UserSessionReadDto>` | Mobile sessions, newest first. Search: code, email, company, application, device, revoke reason. Filters: UserEmail, CompanyCode, ApplicationCode, DeviceId, State (Active/Expired/Revoked); FromDate/ToDate. |
| GET | `/api/UserSession/{code}` | Admin | Route `code` | `UserSessionReadDto` | |

### UserSubscriptionController: `api/UserSubscription`

Class attributes: `[Route("api/[controller]")]`, `[ApiController]`, `[Authorize(Roles = "Admin")]`.

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| GET | `/api/UserSubscription/paged` | Admin | Query `PagedQueryDto` | `PagedResponseDto<UserSubscriptionReadDto>` | |
| GET | `/api/UserSubscription/full-paged` | Admin | Query `PagedQueryDto` | `PagedResponseDto<UserSubscriptionFullDetailDto>` | |
| GET | `/api/UserSubscription` | Admin | none | `IEnumerable<UserSubscriptionReadDto>` | |
| GET | `/api/UserSubscription/{code}` | Admin | Route `code` | `UserSubscriptionReadDto` | |
| GET | `/api/UserSubscription/subscription/{code}` | Admin | Route `code` (company subscription code) | `IEnumerable<UserSubscriptionReadDto>` | |
| POST | `/api/UserSubscription` | Admin | Body `UserSubscriptionCreateDto` | `UserSubscriptionReadDto` | No seat or company checks. |
| PUT | `/api/UserSubscription/{code}` | Admin | Route `code`; body `UserSubscriptionUpdateDto` (UserCode, CompanySubscriptionCode) | `UserSubscriptionReadDto` | Resets `SubscriptionDateTime` to now. |
| DELETE | `/api/UserSubscription/{code}` | Admin | Route `code` | `null` | No force-logout. |

### WebPushTokenController: `api/web/push-tokens`

Class attributes: `[ApiController]`, `[Route("api/web/push-tokens")]`, `[Authorize]`. Needs a web portal sign-in: a token without a `WebSessionKey` claim gets 401 "This endpoint needs a web portal sign-in.".

| Method | Path | Who may call | Request | Response `Data` | Notes |
|---|---|---|---|---|---|
| POST | `/api/web/push-tokens` | Any web-portal token (Admin, Company, or staff viewing a company) | Body `WebPushTokenRequestDto` (Token) | `null` | Upserts the browser's FCM token for the current sign-in (`SessionKey`), with the User-Agent (cut to 512 characters). Safe to repeat on every page load. |
| DELETE | `/api/web/push-tokens` | Any web-portal token | Body `WebPushTokenRequestDto` | `null` | Removes it; another sign-in's token is left alone. |

---

## DTO families

Folders under `Dtos/`, with the class/enum names declared in each:

| Folder | Types |
|---|---|
| `ApplicationDtos` | ApplicationCreateDto, ApplicationReadDto, ApplicationUpdateDto |
| `AuditLogDtos` | AuditLogReadDto |
| `AuthenticationDtos` (root) | ChangePasswordRequestDto, ForgotPasswordRequestDto, ResetPasswordRequestDto, VerifyOtpRequestDto |
| `AuthenticationDtos/MobileAuthenticationDtos` | MobileLoginRequestDto, MobileLoginResponseDto, AvailableModuleDto, MobileRefreshTokenRequestDto, MobileRefreshTokenResponseDto, MobileSwitchCompanyRequestDto, MobileCompanyProfileDto, EnforceSessionResponse, ResolveDevicesResponse |
| `AuthenticationDtos/SalesmanAppAuthenticationDtos` | SalesmanAppAuthRequestDto, SalesmanAppAuthResponseDto |
| `AuthenticationDtos/WebAuthenticationDtos` | WebLoginRequestDto, WebStaffLoginRequestDto, WebAuthResponseDto, WebCompanyOptionDto, WebMeDto, WebRefreshRequestDto, WebSwitchCompanyRequestDto |
| `CompanyDtos` | CompanyCreateDto, CompanyReadDto, CompanyUpdateDto, CompanyFullDetailDto, SubscriptionUnderCompanyReadDto, CompanyUserReadDto, CompanyDatabaseReadDto, TestConnectionDto, CompanyDbCredential |
| `CompanySubsciptionDtos` (sic) | CompanySubscriptionCreateDto, CompanySubscriptionReadDto, CompanySubscriptionUpdateDto, CompanySubscriptionFullDetailDto |
| `DatabaseDtos` | DatabaseCredentialDto |
| `DatabaseValidationDtos` | Vb6HashRequestDto |
| `DeviceDtos` | DeviceCreateDto, DeviceReadDto, DeviceUpdateDto, DeviceFullDetailDto, DeviceStatusUpdateRequestDto, DeviceBulkStatusUpdateRequestDto, DeviceBulkStatusUpdateResultDto, DeviceBulkDeleteRequestDto, DeviceBulkDeleteResultDto, DeviceStatusFailureDto |
| `FileUploadDtos` | ImageUploadRequestDto (`IFormFile Image`), ImageUploadResponseDto |
| `InboxDtos` | InboxItemReadDto, InboxUnreadCountDto, InboxReadAllResultDto |
| `NotificationDtos` | SendNotificationRequestDto, NotificationResponseDto, FailedTokenInfo, NotificationReadDto, PushDeliveryReadDto |
| `Shared` | ApiResponseDto, ApiErrorResponseDto, PagedQueryDto, PagedResponseDto, FilterEntry, FilterMap |
| `StaffDtos` | StaffReadDto, StaffUpdateDto |
| `StaffInvitationDtos` | StaffInviteDto, StaffInvitationVerifyDto, StaffInvitationAcceptDto (extends VerifyDto), StaffInvitationGreetingDto, StaffInvitationReadDto |
| `UserActivityDtos` | UserActivityCreateDto, UserActivitySummaryDto, UserActivityDetailDto, AuditLogQueryDto, AnalyticsQueryDto, TimeSeriesQueryDto, TimeGranularity (enum), ActivityEventType (enum), AnalyticsDashboardDto, AnalyticsSummaryDto, TimeSeriesPointDto, ActivityByApplicationDto, ActivityByCompanyDto, EventDistributionDto, PeakHoursDto, TopUserDto, ActiveUsersTimeSeriesDto, ParsedLogEntry, RawLogEntry |
| `UserCompanyDtos` | UserCompanyCreateDto, UserCompanyReadDto, UserCompanyUpdateDto, UserCompanyFullDetailDto, SubscriptionUnderUserCompanyReadDto, UserCompanyStatusUpdateRequestDto, UserCompanyIsOfflineUpdateRequestDto |
| `UserDtos` | UserCreateDto, UserReadDto, UserUpdateDto, UserFullDetailDto, UserFulDetailDto (sic; outer class), CompanyUnderUserReadDto, SubscriptionUnderUserReadDto, UserWithSubscriptionsDto, UserOnboardRequestDto, UserOnboardResultDto (extends UserReadDto) |
| `UserSessionDtos` | UserSessionReadDto |
| `UserSubscriptionDtos` | UserSubscriptionCreateDto, UserSubscriptionReadDto, UserSubscriptionUpdateDto, UserSubscriptionFullDetailDto |
| `WebPushTokenDtos` | WebPushTokenRequestDto |

### Shared DTOs

**`ApiResponseDto<T>`** (and non-generic `ApiResponseDto : ApiResponseDto<object>`)

| Property | Type | Notes |
|---|---|---|
| `Success` | `bool` | |
| `Message` | `string?` | |
| `Data` | `T?` | |
| `StatusCode` | `int` | Mirrors the HTTP status. |
| `CorrelationId` | `string?` | Error responses only (null, so omitted, on success). |

**`ApiErrorResponseDto : ApiResponseDto<object>`**

| Property | Type | Notes |
|---|---|---|
| (all of the above) | | `Data` is null. |
| `Code` | `string?` | Machine-readable UPPER_SNAKE_CASE code, or omitted. |

**`PagedQueryDto`** (query string)

| Property | Type | Notes |
|---|---|---|
| `Page` | `int` | 1-based, default 1; values below 1 become 1. |
| `PageSize` | `int` | Default 100, clamped to 1–1000. |
| `Search` | `string?` | Fields searched are per entity. |
| `SortBy` | `string?` | Property name; a `-` prefix means descending (via `ApplySortString`). |
| `SortAscending` | `bool` | Default `true`. |
| `Filters` | `List<FilterEntry>?` | `{ Field, Op (eq, neq, gt, gte, lt, lte, contains), Value }`; columns whitelisted per repository with `FilterMap<T>`. |
| `FromDate` | `DateTime?` | Inclusive. |
| `ToDate` | `DateTime?` | Inclusive. |

**`PagedResponseDto<T>`**

| Property | Type | Notes |
|---|---|---|
| `Items` | `IEnumerable<T>` | |
| `Page` | `int` | |
| `PageSize` | `int` | |
| `TotalCount` | `int` | Before paging. |
| `TotalPages` | `int` | Computed. |
| `HasPreviousPage` | `bool` | Computed. |
| `HasNextPage` | `bool` | Computed. |

---

## Known quirks

Found while writing this page and checked in the code. Nothing here was changed; the items that look like security problems are also listed in [[cloudverification-api - Authentication#Known quirks]].

1. **`POST /api/salesmanApp/auth/Salesman-login` never checks the password.** `SalesmanAppAuth` compares `Password` only with the reviewer account; for everyone else it looks the user up by email and issues a token once a device is Active. If the tenant DB validation key is missing, that check is skipped too. The token lasts 360 days, has no Role claim and no session, so `AccessValidationService` allows it on every path without checks. It then works on every endpoint that is only `[Authorize]`: all of `UserActivity` (activity across all companies, including sanitised request/response bodies), `GET /api/Application`, `GET /api/Company/GetCompanyFullDetailsByCode` (the token's company) and `GET /api/User/{code}/subscriptions`. Worth confirming whether this is intended.
2. **`UserActivityController` has no role or company check.** Any valid token (mobile User, Company, salesman) can read activity logs and analytics for every company, and write, update or delete rows in the `UserActivity` table. `PUT multiple` binds the raw `UserActivity` entity.
3. **Raw-entity bulk updates.** `PUT /api/Company/multiple`, `/api/Device/multiple`, `/api/User/multiple` and `/api/CompanySubscription/multiple` bind EF model classes, not DTOs. They skip hashing, encryption, the `APPLICATION_HAS_MODULES` check and force-logout. On Company they could overwrite the stored password hash and encrypted DB credentials with whatever is sent.
4. **Missing force-logouts.** `PUT /api/Device/{code}` (admin, can change `Status`), every `DELETE .../multiple`, `DELETE /api/UserCompany/{code}` and `DELETE /api/UserSubscription/{code}` don't revoke sessions, while their single or status counterparts do. `DELETE /api/UserCompany/{code}` also leaves the user's subscriptions under that membership behind.
5. **`PUT /api/User/{code}` with `CompanySubscriptionCodes`.** It is Admin-only, but this branch calls `GetCompanyCode(User)`, and Admin tokens carry no `CompanyCode`. The result is 401 *after* the user row was saved and force-logout ran (no transaction). The field looks unusable here; `PUT /api/User/{userCode}/company/{companyCode}/subscriptions` does the job.
6. **Mobile refresh does not rotate.** The XML doc on `POST /api/mobile/auth/refresh-token` says "The old session is revoked and a new one is created (token rotation)". The code returns the same refresh token and leaves `MobileRefreshTokenResponseDto.SessionCode` empty.
7. **Stale doc comment.** `MobileAuthenticationController`'s class comment describes `POST /select-company` and `POST /register-device`; neither exists (the picker is `switch-company` with no target).
8. **Envelope exceptions.** `POST /api/mobile/auth/logout` with an empty refresh token returns `{ success, message }` outside `ApiResponseDto`. Model-binding and validation failures return ASP.NET `ValidationProblemDetails`, because `[ApiController]` filters run before `ValidateModel()`. `/health` returns plain text.
9. **`POST /api/staff-invitations/accept` has no `[EnableRateLimiting]`**, although it hashes a caller-supplied password (CLAUDE.md asks for it on such endpoints). The invitation's 5-wrong-codes lock limits guessing. In the other direction, mobile `switch-company` is per-IP limited although it hashes no password.
10. **`Salesman-check-status` has no `[Authorize]`** and sits under a path that bypasses `AuthenticationMiddleware`. It relies on `UseAuthentication` filling `User`; without a token it answers 401 through `PrincipalClaimsService`, not through the authorization pipeline.
11. **`POST /api/Notification/send` is anonymous with no company check.** Anyone who knows a company code, application code and user emails can push to those users' devices (kept on purpose for Despatch, per CLAUDE.md). It is also recorded in history.
12. **`UserActivity` GET endpoints depend on `AuditLog:Projects` paths.** The committed `appsettings.json` points them at developer-machine folders. Unless a server overrides the setting, the endpoints return empty results. They also read whole files into memory per request, and with no date filter they read every file.
13. **`GET /api/Company/GetCompanyFullDetailsByCode` and `GET /api/User/{code}/subscriptions`** read the company from the token instead of `ICompanyScope`. They work for mobile User tokens (and salesman tokens) and refuse Admin with 401, not 403. They may be unused by the web portals, since the `/{companyCode}` variant exists.
14. **`AuthenticationMiddleware` also runs on `/health`**: a request sending an invalid bearer token gets 401 instead of the health status.
15. **Uploaded images** (`/uploads/images/...`) are public static files, and the stored URL embeds whatever host and scheme the upload request arrived on.
16. **Naming:** folder `CompanySubsciptionDtos`, files `UserFulDetailDto.cs` / `UserWithSubsctiptionsDto.cs`, and route casing (`Salesman-login`, `GetCompanyFullDetailsByCode`, `uploadProfileImage`, `TestDbConnection`) differ from the kebab-case used elsewhere. Renaming changes the Swagger operationIds the web client is generated from.

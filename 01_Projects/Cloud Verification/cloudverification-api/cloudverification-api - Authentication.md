---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/Docs/authentication.md
---

> [!info] Mirrored from [Docs/authentication.md](https://github.com/greenstem-web/cloudverification-api/blob/058ed53a44389fa38605d8b5389b6fceab0ad8c4/Docs/authentication.md) at `058ed53`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Authentication and access control

Who can call the API, how each kind of caller signs in, and how every request is re-checked against live status.

| Caller | Signs in at | Token role | Re-checked on every request |
|---|---|---|---|
| Mobile apps (warehouse modules, Despatch) | `POST /api/mobile/auth/login` | `User` | session, user, company, membership, subscription, device |
| Salesman app | `POST /api/salesmanApp/auth/Salesman-login` | none | **no** (the app polls `Salesman-check-status`) |
| Web portal, staff | `POST /api/web/auth/staff/login` | `Admin` | web sign-in still live; staff account `Active` |
| Web portal, company account | `POST /api/web/auth/company/login` | `Company` | web sign-in still live; company `Active` |
| Web portal, staff viewing a company | `POST /api/web/auth/switch-company` | `Company` + `ActingStaffId` | both of the above |
| Despatch backend (key caller) | `POST /api/web/auth/company/login` with `X-Client-Key` | `Company` | as a company account |
| Anyone | `/api/auth/*` (password reset), `/api/staff-invitations/*`, `POST /api/Notification/send` | — | — |

Roles are in `Enums/Role.cs`: `Admin`, `Company`, `User`. Endpoint-by-endpoint access is in [[cloudverification-api - API Reference]].

## The pieces

| Piece | File | Lifetime |
|---|---|---|
| Mobile + SalesmanApp login | `Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs`, helper `MobileAuthHelperService.cs` | Scoped |
| Web portal login | `Services/AuthenticationService/WebAuthenticationService/WebAuthenticationService.cs` (+ `WebAuthenticationClaims.cs`, `ServerClientKey.cs`, `WebAuthenticationResult.cs`) | Scoped |
| JWT create/validate, refresh-token hashing | `Services/TokenService/TokenService.cs` | Scoped |
| Per-request gate | `Services/Middleware/AuthenticationMiddleware.cs` | middleware (resolves scoped services per request) |
| "Still allowed?" checks | `Services/AccessValidationService/AccessValidationService.cs` | Scoped |
| Claim readers | `Services/PrincipalClaimsService/PrincipalClaimsService.cs` | Scoped |
| Company scoping | `Services/CompanyScopeService/CompanyScope.cs`, `Extensions/CompanyScopeQueryExtensions.cs` | Scoped / static |
| Hiding fields from company accounts | `Services/Serialization/HiddenFromCompanyAccounts.cs` | JSON contract modifier (static) |
| Session revocation on status changes | `Services/ForceLogoutService/ForceLogoutService.cs` | Scoped |
| VB6 tenant check | `Services/DatabaseValidationService/DatabaseValidationService.cs`, `Vb6KeyVerifier.cs` | Scoped |
| Password reset / OTP / change password | `Services/PasswordResetService/PasswordResetService.cs`, `Services/OtpService/OtpService.cs` | Scoped / **Singleton** |
| Controllers | `Controllers/AuthenticationController/{MobileAuthenticationController,SalesmanAppAuthenticationController,WebAuthenticationController,AuthenticationController}.cs` | — |

Roles (`Enums/Role.cs`): `Admin`, `Company`, `User`.

## JWT

### Signing and validation (`Program.cs`, `Services/TokenService/TokenService.cs`)

- Signing: HMAC-SHA256 (`SecurityAlgorithms.HmacSha256Signature`) with a symmetric key made from the UTF-8 bytes of `Jwt:Key`.
- Issuer: `TokenService.GenerateJwtToken` writes `Jwt:Issuer` into the token, but **nothing validates it** (`ValidateIssuer = false`).
- Audience: `Jwt:Audience` exists in `appsettings.json` but is **never read** by any code; `ValidateAudience = false`.
- Lifetime: validated, `ClockSkew = TimeSpan.Zero` (no grace). `Expires = DateTime.Now + expiry`, default 8 hours when the caller passes no expiry (every current caller passes one).
- Two validators with identical parameters:
  - the ASP.NET `JwtBearer` handler (`AddAuthentication(JwtBearerDefaults.AuthenticationScheme).AddJwtBearer(...)`), which populates `HttpContext.User` for `[Authorize]`;
  - `ITokenService.ValidateJwtToken(token)` (a `JwtSecurityTokenHandler.ValidateToken` call), used by `AuthenticationMiddleware`. It throws `InvalidOperationException("JWT key not configured.")` if `Jwt:Key` is empty (start-up already refuses that, see `RequiredSecrets`).
- Refresh tokens (mobile and web) are opaque random strings; only `ITokenService.HashToken` = Base64(SHA-256(UTF-8 token)) is stored. `VerifyToken` compares hashes with `CryptographicOperations.FixedTimeEquals`.

### Claim names (`Models/JwtClaims.cs`)

| Constant | Claim type string |
|---|---|
| `Id` | `ClaimTypes.NameIdentifier` (unused by token builders) |
| `Name` | `ClaimTypes.Name` |
| `Email` | `ClaimTypes.Email` |
| `Role` | `ClaimTypes.Role` |
| `UserCode` | `UserCode` |
| `ApplicationCode` | `ApplicationCode` |
| `UserSessionCode` | `UserSessionCode` |
| `DeviceCode` | `DeviceCode` (holds the physical `DeviceId`, not the `Device.DeviceCode` PK) |
| `CompanyCode` | `CompanyCode` |
| `StaffId` | `StaffId` |
| `ActingStaffId` / `ActingStaffEmail` | `ActingStaffId` / `ActingStaffEmail` |
| `WebSessionKey` | `WebSessionKey` |
| `GoogleMapsApiKey` / `GoogleMapsMapId` | `GoogleMapsApiKey` / `GoogleMapsMapId` |

`PrincipalClaimsService` also accepts legacy aliases: `UserEmail` for email, `UserRole` for role, `SessionCode` for the session code. Its `Get*` methods throw `UnauthorizedAccessException` (401) when a claim is missing; `TryGet*` return null. `TryGetRole` returns null for an unparseable role.

Token shapes by login:

| Login | Claims | Access-token lifetime |
|---|---|---|
| Mobile (`/api/mobile/auth/login`, refresh, switch-company) | Email, Role=`User`, UserCode, CompanyCode, ApplicationCode, UserSessionCode, DeviceCode, GoogleMapsApiKey, GoogleMapsMapId | 10 min (`MobileAuthenticationService.AccessTokenExpiry`, hard-coded) |
| Mobile reviewer | UserCode, Email, Role=`User`, CompanyCode, ApplicationCode, GoogleMapsApiKey, GoogleMapsMapId, UserSessionCode (no DeviceCode) | 1 hour (hard-coded) |
| SalesmanApp | Email, UserCode, ApplicationCode, CompanyCode, DeviceCode — **no Role, no session code** | **360 days** (hard-coded) |
| SalesmanApp reviewer | UserCode, Email, Role=`User`, CompanyCode, ApplicationCode, GoogleMaps* (no session code) | 10 min |
| Web staff (admin portal) | Email, StaffId, Name, Role=`Admin`, WebSessionKey | `WebSession:AccessTokenMinutes` (default 15) |
| Web company account | CompanyCode, Name, Email, Role=`Company`, WebSessionKey | same |
| Web staff viewing a company | the company's claims + ActingStaffId, ActingStaffEmail, WebSessionKey | same |

## Mobile login

`POST /api/mobile/auth/login`. Controller: `MobileAuthenticationController.Login` (`[EnableRateLimiting(PerIpPolicy)]`). Body `MobileLoginRequestDto`: `Email` (required, email), `Password` (required), `ApplicationCode` (required; the parent app, e.g. a warehouse app), `CompanyCode` (optional), `DeviceId` (required), `DeviceRemarks`, `FcmToken`, `ForceLogin`.

The whole route prefix `/api/mobile/auth` bypasses `AuthenticationMiddleware`.

Steps in order (`MobileAuthenticationService.LoginAsync`):

1. **Reviewer bypass** (`MobileAuthHelperService.IsReviewerLoginAsync`): if `ReviewerAccount:Email`, `PasswordHashed`, `PasswordSalted` are all set, the email matches (case-insensitive) and the password verifies (Argon2 via `IPasswordService.VerifyPasswordAsync`, so it takes a hash-gate slot). On match, `HandleReviewerLoginAsync` creates a real `UserSession` (company = `ReviewerAccount:CompanyCode`, the request's application/device/FCM token), and returns a fully shaped response from `ReviewerAccount:*` settings (user name/contact, company, database credential, `AvailableModules`). Note: every login whose email equals the reviewer email costs one extra Argon2 hash before the real check.
2. **Wrong-password limit**: `ILoginAttemptLimiter.EnsureAllowed("user", email)` — 429 `TOO_MANY_ATTEMPTS` before touching the database.
3. **Account lookup**: `GetUserFullDetailsByEmailAsync` then `GetByEmailAsync`; missing → **404** "No account found for the provided email." (unlike the web logins, this reveals whether the email exists, and does not count as a failure).
4. **Password**: `VerifyPasswordAsync` (Argon2, gated). Wrong → `RecordFailure` + 401 "Invalid credentials."; right → `Reset`.
5. **Eligible companies** (`ResolveEligibleCompanies`): companies where some subscription is `Active`, for the application or one of its modules (`ParentApplicationCode == ApplicationCode`), not expired; company `Active`; user-company membership `Active`; user `Active`. None → 401 "No active subscription found for application '…'."
6. **Target company** (`ResolveTargetCompany`): `CompanyCode` given but not eligible → 404; one eligible → auto-select; several and no code → **200** `{ RequiresCompanySelection: true, AvailableCompanies: [CompanyReadDto…] }`.
7. **Subscription** (`GetTargetSubscription`): first active subscription for the app or its modules; none → 401. (Result is not used further.)
8. **Devices** (`ResolveOrCreateDevicesForParentAppAsync`): the target subscriptions are the company's valid module subscriptions of this parent app; if none, the app's own subscription — unless the app has modules (then 401 "No active subscription found for application … under company …"). If any target subscription has no `Device` row for this `DeviceId` and `DeviceRemarks` is blank → **200** `{ RequiresDeviceRemarks: true }`. Otherwise missing rows are created `Pending` with `CurrentUseBy = email` via `DeviceRepository.CreateIfMissingAsync` (race-safe). For each row actually created: a fire-and-forget "New Device Registered" email to the user (`Task.Run`), and once per call `DeviceService.NotifyNewDevicesAsync` (inbox item for company + every active staff, queued web push, queued old-admin-app push).
9. **Session policy**:
   - `ForceLogin = true` → `ForceRevokeOtherSessionsAsync`: every active session of this email in this company+application is sent a "Session Ended" FCM push (source `force-logout`, `action=force_logout`) and revoked ("Force-kicked by login from device …"); every active session on this `DeviceId` in that company+app is revoked ("Re-login from same device"); then the device's `CurrentUseBy` is set to this email (401 "No device found to update your email" if the `DeviceId` has no row at all).
   - otherwise `EnforceSessionPolicyAsync`: if this email has an active session in the company+app on a **different** device → **200** `{ RequiresForceLogin: true }`. Same-device sessions are only logged (revocation is commented out), so they stay valid.
   - Gotcha: the force-logout happens **before** the device-approval and VB6 checks below, so a `ForceLogin` attempt that then fails still ends the other device's session.
10. **Device approval**: if none of the device rows is `Active` → **200** `{ RequiresDeviceApproval: true }`.
11. **VB6 database validation**: needs a `UserCompany` with a non-null `DatabaseValidation` key, else 401 "Missing Database Validation Key / UserCompany set up not complete". Then `DatabaseValidationService.DatabaseValidation(company, user, userCompany, ApplicationCode)` (see [[#VB6 database validation|VB6 database validation]]).
12. **Session**: `CreateSessionAsync` — 32 random bytes (base64url) as the refresh token, its SHA-256 hash stored in a new `UserSession` row (`UserEmail`, `CompanyCode`, `ApplicationCode`, `DeviceId`, `FcmToken`, `RefreshTokenExpiryDays = now + lifetime`). Lifetime = `RefreshTokenSettings:LifetimeDaysByApplication[ApplicationCode]` (case-insensitive) else `RefreshTokenSettings:DefaultLifetimeDays` (appsettings: default 1, `SMA` 30). `UserSessionCode` is generated by the database.
13. `User.LastActiveDateTime = now` saved.
14. **Modules**: `AvailableModules` = modules of the logged-in app with an active, unexpired subscription whose device row is `Active` (null when none).
15. **Response** (`MobileLoginResponseDto`): user fields, company code/name, `IsOffline` (from `UserCompany.isOffline`), `AccessToken` (10 min), `RefreshToken` (plain, sent once), `SessionCode`, `ConnectionString`, and `DatabaseCredential` (the company's **decrypted** tenant DB server/name/username/password/port).

Status codes the login can return: 200 (success or one of the four step flags), 400 (`[ApiController]` model validation, before the action), 401 (wrong password, nothing eligible, VB6 failures, missing validation key), 404 (unknown email, company code not eligible), 429 `TOO_MANY_ATTEMPTS` / `RATE_LIMITED`, 503 `SERVICE_BUSY` (hash queue), `COMPANY_DATABASE_UNAVAILABLE` (Retry-After 30), `DATABASE_UNAVAILABLE` (Retry-After 5), 500 otherwise.

Gotcha: `AvailableCompanies` is a list of `CompanyReadDto`, which includes the (encrypted) `DatabaseServer/Name/Username/Port`. `[HiddenFromCompanyAccounts]` only strips them for Company-role callers, and this call is anonymous, so they are sent.

### Other mobile endpoints

- `POST /api/mobile/auth/refresh-token` (`RefreshTokenAsync`): finds the session by token hash (401 if none), 401 if revoked, if `now > RefreshTokenExpiryDays` revokes it ("Refresh token expired") and 401, re-verifies the hash, loads the user, re-runs `AccessValidationService.ValidateAsync(email, company, app, deviceId)`; a denial revokes the session ("Access validation failed on refresh: …") and returns 401. Success: a new 10-minute access token and **the same refresh token** (no rotation; the session row is unchanged and its expiry is not extended).
- `POST /api/mobile/auth/switch-company` (`[EnableRateLimiting]`), body `MobileSwitchCompanyRequestDto { RefreshToken, TargetCompanyCode?, ForceLogin }`:
  - no `TargetCompanyCode` → `GetCompanyProfilesAsync`: eligible companies with `IsCurrentCompany` and `RequiresDeviceApproval` (no active device row for this DeviceId under any of its app subscriptions). Note: it checks only that the session exists, not that it is unrevoked or unexpired.
  - with a target → `SwitchCompanyAsync`: same session guards as refresh; identity/app/device/FCM token come from the session; device remarks are reused from an existing device row; target must be eligible (401 otherwise); device resolution (may return `RequiresDeviceRemarks` / `RequiresDeviceApproval`); session policy (`ForceLogin` / `RequiresForceLogin`); VB6 validation for the target company; then the old session is revoked ("Switched company to …") and a new session created; response shape as login.
- `POST /api/mobile/auth/logout` body `{ RefreshToken }`: empty token → 400 (a plain `BadRequest` object, not the envelope); unknown → 404 "Session not found."; already revoked → 400; else revokes ("User logged out") and sets the device's `CurrentUseBy` to the session's email (401 if the device row is gone).

## Salesman app login

`/api/salesmanApp/auth`. Controller: `SalesmanAppAuthenticationController`. The whole prefix bypasses `AuthenticationMiddleware`.

`POST Salesman-login` (`[EnableRateLimiting]`), body `SalesmanAppAuthRequestDto { CompanyCode, ApplicationCode = "SMA", DeviceId, UserEmail, Password? }` (no data annotations):

1. Reviewer bypass (`IsReviewerLoginAsync`) → `SalesmanReviewerLoginAsync`: 10-minute token with Role=`User` and no session (no `UserSession` row is created).
2. Loads the user by email; missing → 401 "No account found for the provided email."
3. **No password is verified for a normal user.** `Password` is only used for the reviewer check, and no login-attempt limiter runs.
4. Eligible companies → target company → subscription → devices, as mobile, but `DeviceRemarks` is filled with the email (so `RequiresDeviceRemarks` never triggers) and the result flags are not returned.
5. No active device row → 401 "Device is pending approval. Please wait for an administrator to approve your device."
6. VB6 validation only when `UserCompany` and its `DatabaseValidation` key exist (otherwise a warning "Database validation bypassed"); any exception from it other than 401 and `RetryLaterException` (503) is logged and ignored.
7. No session-policy check, no `UserSession`, no `LastActiveDateTime` update.
8. Token: Email, UserCode, ApplicationCode, `CompanyCode` = **the request's** `CompanyCode`, DeviceCode; 360 days. Response `SalesmanAppAuthResponseDto { SalesmanJWTToken, isOffline }`.

Consequences:
- The token has no Role, so `AccessValidationService.ValidateAsync(principal)` returns Allow for it: the per-request status checks never run for SalesmanApp tokens, and they cannot be revoked server-side. The app is expected to poll `POST Salesman-check-status`.
- `POST Salesman-check-status`: reads email/company/app/device from the token (via `HttpContext.User` populated by `UseAuthentication`, since the middleware is bypassed; 401 if a claim is missing). Returns `true` straight away for the reviewer email; otherwise `ValidateAsync(email, company, app, deviceId)` (user/company/membership/subscription/device chain) → `IsAllowed` as `bool` in a 200.
- Crash paths (see [[#Known quirks|Known quirks]]): if `UserCompany` is null the final `userCompany.isOffline` throws `NullReferenceException` (500); if `CompanyCode` is omitted and the user has several eligible companies, `ResolveTargetCompany` returns null and the next line throws (500); a null `CompanyCode` with one company produces `new Claim(…, null)` → `ArgumentNullException` (400).

## Web portal sign-in

`/api/web/auth`, used by the web portal (staff and company accounts) and by the Despatch backend as a key caller. Controller: `WebAuthenticationController`. Service: `WebAuthenticationService`. Settings class `Models/WebSessionSettings.cs`, section `WebSession` (no `WebSession` section in `appsettings.json`; code defaults apply):

| Setting | Default | Use |
|---|---|---|
| `WebSession:AccessTokenMinutes` | 15 | access-token lifetime |
| `WebSession:RememberMeDays` | 30 | sign-in (and cookie) lifetime with Remember me |
| `WebSession:SessionHours` | 12 | server-side sign-in limit without Remember me (cookie is a browser-session cookie) |
| `WebSession:ReuseGraceSeconds` | 30 | grace for a replaced refresh token presented again |
| `WebSession:CookieName` | `cv_web_rt` | refresh cookie name |
| `WebSession:CookieSameSite` | `Lax` | parsed with `Enum.Parse<SameSiteMode>` (an invalid value throws at cookie time) |
| `WebSession:ServerClientKeys` | empty array | trusted server keys (`X-Client-Key`) |

Cookie: `HttpOnly`, `Secure`, `IsEssential`, `Path = /api/web/auth`, SameSite per setting, `Expires = WebSession.ExpiresDateTime` when Remember me, else none (session cookie). Cleared with the same options.

Bypassing `AuthenticationMiddleware`: exactly `/api/web/auth/company/login`, `/api/web/auth/staff/login`, `/api/web/auth/refresh`, `/api/web/auth/logout`. `me`, `switch-company`, `exit-company` are **not** bypassed and carry `[Authorize]`.

### Staff login `POST /api/web/auth/staff/login` (`[EnableRateLimiting]`)

Body `WebStaffLoginRequestDto { Email, Password, RememberMe }`.
1. `EnsureAllowed("staff", email)` (429 `TOO_MANY_ATTEMPTS`).
2. Staff by email; none or no password yet (an `Invited` row) → 401 "Invalid credentials" (no hash, not counted).
3. Argon2 verify; wrong → `RecordFailure` + 401 "Invalid credentials"; right → `Reset`.
4. Status not `Active` → 401 "This staff account is not active." (checked after the password).
5. `StartSessionAsync(Staff, …)`: new `WebSession` row (new `SessionKey` GUID, refresh-token hash, `RememberMe`, `ExpiresDateTime = now + RememberMeDays` or `+ SessionHours`, user agent truncated to 512), then `IssueAsync`.

### Company login `POST /api/web/auth/company/login` (`[EnableRateLimiting]`)

Body `WebLoginRequestDto { Email, Password, CompanyCode?, RememberMe }`.
1. `EnsureAllowed("company", email)`.
2. Every company with that email is a candidate; the password is hashed once per candidate (one email can have several companies, each with its own password).
3. None matches → `RecordFailure` only if there was at least one candidate; 401 "Invalid credentials".
4. Of the matching ones, only `Active` (ordered by name) count; none → 401 "Access denied. Your company account is no longer active. Please contact support."
5. `CompanyCode` given → must be among them (401 "Invalid company selection"); exactly one → it; several → **200** `{ RequiresCompanySelection: true, AvailableCompanies: [{CompanyCode, CompanyName, CompanyLogo}] }` (no cookie). The client re-posts with `CompanyCode`.
6. Key caller only: the tenant credential is decrypted **before** the session starts (so a broken credential leaves no session), and the body gets `DatabaseCredential`, `GoogleMapsApiKey`, `GoogleMapsMapId`.
7. `StartSessionAsync(Company, …)`.

### Issuing (`IssueAsync` / `BuildIdentityAsync`)

Every issue re-reads the account: staff must exist and be `Active` (else 401 "This staff account can no longer sign in."); a company session's company must exist and be `Active` (401 "This company account is no longer active."). For staff viewing a company that is no longer active, the session's `CompanyCode` is cleared and an admin token is issued instead (back to the admin portal). Body `WebAuthResponseDto { AccessToken, AccessTokenExpiresAt (UTC), Me }`, where `Me` is `WebMeDto { Kind: "Staff"|"Company", Portal: "admin"|"company", Name, Email, StaffId?, CompanyCode?, ActingAs? }`.

### Refresh `POST /api/web/auth/refresh`

1. Requires header `X-Requested-With: cv-web` (ordinal match) → otherwise 403 "Missing X-Requested-With header." (applies to key callers too).
2. Token: key caller with a non-blank body `RefreshToken` → that; otherwise the cookie.
3. `RefreshAsync`: blank, unknown or revoked → 401 "Your session has ended. Please sign in again."; expired → revoke the chain ("Expired") + 401.
4. **Reuse detection**: if the presented row was already replaced (`ReplacedByWebSessionId != null`):
   - more than `ReuseGraceSeconds` since that row's `LastUsedDateTime` → revoke the whole chain (`SessionKey`, reason "Replaced refresh token reused"), log a warning, 401;
   - within grace (two tabs) → issue an access token for the chain's current row and **no cookie** (`IssueForCurrentAsync`).
5. Otherwise rotate: new row with the same `SessionKey`, kind, staff/company, email, Remember me and **the same `ExpiresDateTime`** (the sign-in's end never moves), new token hash. `WebSessionRepository.RotateAsync` inserts the new row and, in one transaction, conditionally sets `ReplacedByWebSessionId` on the old one; if another request won the race, the answer is `IssueForCurrentAsync` (no cookie).
6. If issuing fails with 401 (account/company no longer usable) the chain is revoked ("Account can no longer sign in").
7. Controller: any 401 clears the cookie for browsers.

### Logout `POST /api/web/auth/logout`

Same header rule. Unknown or blank token: no-op. Known: revoke the chain ("Signed out") and delete the chain's `WebPushToken` rows. Browser cookie cleared. Always 200 "Signed out".

### Me / switch / exit

- `GET /api/web/auth/me` (`[Authorize]`): needs a `WebSessionKey` claim (401 "This endpoint needs a web portal sign-in.") and a current row (401 session ended).
- `POST /api/web/auth/switch-company` (`[Authorize]`, body `{ CompanyCode }`): session must be `Staff` kind (403 "Only staff can switch to another company's portal."); company not found → 404; not active → 400; sets `WebSession.CompanyCode` on the current row and issues a Company token with `ActingStaffId`/`ActingStaffEmail`. The refresh cookie is unchanged.
- `POST /api/web/auth/exit-company` (`[Authorize]`): staff only; clears `CompanyCode`; issues an admin token.
- After a switch, refreshes keep the viewed company because rotation copies `CompanyCode`.

### Key callers (`X-Client-Key`)

`ServerClientKey.Matches(header, WebSession:ServerClientKeys)`: compares the presented value with every non-blank configured key using `FixedTimeEquals` (checks them all, so timing does not reveal which matched). Empty list → nobody is a key caller. Effects:
- company login: refresh token, decrypted `DatabaseCredential` and Google Maps values in the body; no cookie;
- refresh/logout: token read from the body (`WebRefreshRequestDto.RefreshToken`), falls back to the cookie when blank; refresh returns the new token in the body (absent when another request already rotated it);
- staff login, me, switch, exit: no key-caller behaviour.

## AuthenticationMiddleware

Runs after `UseAuthentication`, before `UseAuthorization`.

1. If the path starts with (segment match, `StartsWithSegments`) any of: `/api/mobile/auth`, `/api/salesmanApp/auth`, `/api/auth`, `/api/staff-invitations`, `/api/web/auth/company/login`, `/api/web/auth/staff/login`, `/api/web/auth/refresh`, `/api/web/auth/logout` → pass through untouched.
2. No `Authorization` header, or it does not start with `Bearer ` (case-sensitive) → pass through (anonymous; `[Authorize]` decides later).
3. `ITokenService.ValidateJwtToken`: `SecurityTokenExpiredException` → **401 "Token expired."**; any other exception → warning log + **401 "Invalid token."**.
4. `context.User = principal`.
5. `IAccessValidationService.ValidateAsync(principal)`: denial → the result's status (401 or 403) and message.
6. An exception from step 5: `DatabaseUnavailable.Is(ex)` → **503**, `Code = DATABASE_UNAVAILABLE`, `Retry-After: 5`, error logged; anything else → **500** "An unexpected error occurred", error logged. Never 401 for a server problem (so apps don't sign users out when the database is busy).
7. Otherwise `_next`.

Every error is written as `ApiErrorResponseDto { Success=false, Message, StatusCode, Code?, CorrelationId }` and `IDiagnosticContext.Set("AccessDeniedReason", message)` puts the message on the request's Serilog summary line (also used by the rate limiter's 429).

## AccessValidationService

`ValidateAsync(ClaimsPrincipal)`:

1. Unauthenticated principal → Allow.
2. **Web sign-in cut-off**: a `WebSessionKey` claim that is not a GUID, or whose chain has no live row (`ReplacedByWebSessionId == null && RevokedDateTime == null && ExpiresDateTime > now`) → **401** "Your session has ended. Please sign in again."
3. No (parseable) role → **Allow** (comment: "Don't break tokens that don't carry roles"). This is what lets SalesmanApp tokens through unchecked.
4. By role:

| Role | Checks in order → denial |
|---|---|
| `Admin` | `StaffId` claim missing → 401 "Token missing StaffId claim." · staff not found → 401 "Staff account not found." · not `Active` → 403 "Access denied. This staff account is no longer active." |
| `Company` | `CompanyCode` missing → 401 "Token missing CompanyCode claim." · company not found → 401 "Company not found." · company not `Active` → 403 "Access denied. Your company account is no longer active." for a company account, but **401** "The company you were viewing is no longer active." when `ActingStaffId` is present (so the portal refreshes back to the admin view) · `ActingStaffId` present: not a GUID → 401 "Invalid ActingStaffId claim.", else the Admin staff checks above |
| `User` | email missing → 401 "Token missing email claim." · session code missing → 401 "Token missing session code claim." · CompanyCode missing → 401 "Token missing CompanyCode claim." · ApplicationCode missing → 401 "Token missing ApplicationCode claim." · session not found → 401 "Session not found. Please log in again." · revoked → 401 "Session has been ended. Please log in again." · session email ≠ token email → 401 "Invalid session. Please log in again." (warning log) · session company/app ≠ token → 401 "Invalid session context. Please log in again." (warning log) · then the chain below with the **session's** DeviceId |

The user/company/subscription/device chain (`ValidateUserCompanySubscriptionAndDeviceAsync`, also used by the 4-argument overload for mobile refresh and Salesman-check-status):

1. user by email missing → 401 "User not found." · not `Active` → 403 "Access denied. Your account is no longer active."
2. company missing → 401 "Company not found." · not `Active` → 403 "Access denied. Your company account is no longer active."
3. `UserCompany` missing → 403 "Access denied. You are no longer registered under this company." · not `Active` → 403 "Access denied. Your user access for this company is no longer active."
4. the user's `UserSubscription` codes under that membership; none → 403 "Access denied. You have no active subscriptions under this company."
5. intersect with `CompanySubscriptionRepository.GetValidSubscriptionsForApplicationContextAsync(company, app)`; empty → 403 "Access denied. No active subscription found for this application."
6. an `Active` device row for the DeviceId under one of those subscriptions; none → 403 "Access denied. Your device is not active for this subscription."

The 4-argument overload first returns 401 "User email is required." / "Company code is required." / "Application code is required." / "Device id is required." for blank inputs.

Note: the session's `RefreshTokenExpiryDays` is **not** checked per request; a 10-minute access token stays usable until it expires even if the refresh token has expired.

Cost: a mobile request runs about 7–8 queries (session, user, company, user-company, user-subscriptions, valid company subscriptions, device), on every request.

## A request, end to end

```
request with  Authorization: Bearer <jwt>
   │
   ├─ CorrelationIdMiddleware, request log ........ X-Correlation-Id assigned
   ├─ rate limiter ................................ only endpoints with [EnableRateLimiting]; 429 RATE_LIMITED
   ├─ UseAuthentication (JwtBearer) ............... fills HttpContext.User from a valid token
   │
   ├─ AuthenticationMiddleware
   │    path is a login/public prefix? ─────────── yes → skip to authorization
   │    no "Bearer " header? ───────────────────── yes → skip (anonymous; [Authorize] decides)
   │    ITokenService.ValidateJwtToken ─────────── expired → 401 "Token expired."; bad → 401 "Invalid token."
   │    AccessValidationService.ValidateAsync
   │       WebSessionKey sign-in ended? ────────── 401
   │       no role claim? ──────────────────────── allowed, unchecked
   │       Admin / Company / User checks (database) → 401 or 403 with the reason
   │       the check throws? ───────────────────── 503 DATABASE_UNAVAILABLE, or 500
   │
   ├─ UseAuthorization ............................ [Authorize], [Authorize(Roles = "Admin")]
   │
   └─ controller (BaseController.ExecuteAsync)
        ICompanyScope checks → 403 / 404
        service / repository work
        HandleError maps exceptions → status + envelope
   │
response: ApiResponseDto<T> or ApiErrorResponseDto, X-Correlation-Id header, one request log line
```

## Company scope

`CompanyScope.CompanyCode()` (`Services/CompanyScopeService/CompanyScope.cs`): no HttpContext → 403; role `Admin` → null (every company); role `Company` → the token's `CompanyCode` (403 "This token has no company." if blank); anything else (User role, no role, anonymous) → `ForbiddenAccessException` 403 "Only admins and company accounts can do this."

- `EnsureCompany(recordCompanyCode, msg)`: limited caller and different company (case-insensitive) → `KeyNotFoundException(msg)` (404, so codes don't leak).
- `EnsureSubscriptionAsync(code, msg)`: limited caller and the subscription is missing or another company's → 404.
- `EnsureUserAsync(userCode, msg)`: limited caller and no `UserCompany` linking the user to that company → 404.

`Extensions/CompanyScopeQueryExtensions.cs` (null company = unchanged query):
- `IQueryable<CompanySubscription>.InCompany(code)` and `IQueryable<UserCompany>.InCompany(code)`: `CompanyCode == code`;
- `IQueryable<Device>.InCompany(context, code)`: via an `EXISTS` on `CompanySubscription`;
- `IQueryable<User>.InCompany(context, code)`: via an `EXISTS` on `UserCompany`;
- `IQueryable<User>.WithMembershipStatus(context, code, status)`: users with a membership in that status (in that company, or any when code is null); unknown status → `ArgumentException` (400).
Use inside repositories, before paging.

`[HiddenFromCompanyAccounts]` (`Services/Serialization/HiddenFromCompanyAccounts.cs`): a System.Text.Json contract modifier added in `Program.cs` (`AddJsonOptions` → `TypeInfoResolver.WithAddedModifier(HiddenFromCompanyAccounts.Apply)`). For a marked property it sets `ShouldSerialize = value != null && caller is not Role.Company` (so nulls are also omitted, keeping the `WhenWritingNull` behaviour). It reads the request through a static `HttpContextAccessor`. Currently used only on `Dtos/CompanyDtos/CompanyReadDto.cs`: `DatabaseServer`, `DatabaseName`, `DatabaseUsername`, `DatabasePort` (encrypted as stored). Admin, User-role and anonymous responses keep them.

## VB6 database validation

Settings `DatabaseValidationSettings`, section `DatabaseValidation` (bound in `AddLoginProtection`):
- `DatabaseValidation:ConnectTimeoutSeconds` — code default 5, appsettings 5 (minimum 1);
- `DatabaseValidation:SkipWhenUnreachableApplications` — code default empty, appsettings `[ "SMA" ]` (configuration replaces, not appends).

`CreateAsync(credential)`: builds a SqlClient connection string (`server,port` when a port is set, SQL auth, `TrustServerCertificate = true`, MARS on, `ConnectTimeout`), opens and closes once to see if the server answers, returns the `DatabaseValidationDbContext` or **null** on any failure (logs only the exception type and SQL error number, because SqlClient messages can name the database user).

`DatabaseValidation(company, user, userCompany, applicationCode)`:
1. Decrypts the company's DB server/name/username/password with `IEncryptionService`.
2. Can't connect → if `applicationCode` is in `SkipWhenUnreachableApplications` (case-insensitive): warning and skip; else warning and `ServiceUnavailableException("COMPANY_DATABASE_UNAVAILABLE", …, retryAfter 30)` → 503.
3. `Mobile_User_tbl` must have a row with `MobileUserName == user.UserEmail` → else 401 "UserEmail not found in server".
4. `VB6_Company.MobileDBValidation` for `MobileCompanyCode == company.CompanyCodeReference && MobileDDNS == decrypted server`; empty → 401 "VB6 setup not complete, set up again".
5. `CompanyCodeReference` or `DatabaseServer` empty → 401 "Missing CompanyCodeReference or DatabaseServer" (checked after the query that uses them).
6. `Vb6KeyVerifier.VerifyAsync(rawKey = CompanyCodeReference + "-" + decryptedServer, storedHash = MobileDBValidation, salt = UserCompany.DatabaseValidation)` (Argon2, gated); false → 401 "Database validation failed".

What it proves: the user's email exists in the tenant's own mobile-user table and the tenant's VB6 setup matches this company. It does **not** check the user's password. `UserCompany.DatabaseValidation` is set at onboarding to the Base64 of the first 10 bytes of the company's password salt (`Services/UserService/UserService.cs` `SaveOnboardingAsync`).

`Vb6KeyVerifier` (scoped, uses the singleton `IMemoryCache`): caches a **match** for 12 hours under `vb6-key-match:` + Base64(SHA-256(rawKey \0 storedHash \0 salt)); mismatches are never cached. Cuts a mobile login from two Argon2 hashes to one.

`VB6Hashing(salt, rawKey)` → `IPasswordService.HashDatabaseValidation` (Argon2 via the gate); exposed by `Controllers/DatabaseValidationController.cs` `POST api/DatabaseValidation/vb6-hashing` (Admin only).

## Sessions and force-logout

`UserSession` (`Models/UserSession.cs`): `UserSessionCode` (DB-generated code), `UserEmail`, `CompanyCode`, `ApplicationCode`, `DeviceId`, `CreatedDateTime`, `RefreshTokenHash`, `RefreshTokenExpiryDays` (a datetime despite the name), `RevokedDateTime`, `RevokedReason`, `FcmToken`, and `ReplacedByUserSessionCode` (+ navigations) under a "NOT IMPLEMENTED YET" comment. **No code sets `ReplacedByUserSessionCode`**: mobile refresh doesn't rotate, and mobile switch-company revokes the old row and creates an unlinked new one. Revocation (`UserSessionRepository.RevokeSessionAsync` / `RevokeSessionsAsync`) sets `RevokedDateTime = now` and `RevokedReason`; rows are never deleted by these paths.

`ForceLogoutService` (scoped). Status-change handlers act only on `Active → anything else` (`ShouldForceLogout`); delete handlers always act.

| Handler | Called from | Sessions revoked | Push data |
|---|---|---|---|
| `HandleDeviceStatusChangedAsync` | `DeviceService.UpdateStatusAsync` | active sessions in the device's subscription's company, for its application + related apps (if a parent: all its modules; if a module: its parent), on that `DeviceId` | `source=device_status_changed`, companyCode |
| `HandleDeviceDeletedAsync` | `DeviceController` | same | `device_deleted` |
| `HandleCompanySubscriptionStatusChangedAsync` | `CompanySubscriptionController` | all active sessions in that company for the subscription's app + related apps | `company_subscription_status_changed` |
| `HandleCompanySubscriptionDeletedAsync` | `CompanySubscriptionController` | same | `company_subscription_deleted` |
| `HandleUserStatusChangedAsync` | `UserController` | all active sessions of the email, every company | `user_status_changed`, userEmail |
| `HandleUserDeletedAsync` | `UserController` | same | `user_deleted` |
| `HandleCompanyStatusChangedAsync` | `CompanyController` | all active sessions in the company | `company_status_changed` |
| `HandleCompanyDeletedAsync` | `CompanyController` | same | `company_deleted` |
| `HandleUserCompanyStatusChangedAsync` | `UserCompanyController` | the email's active sessions in that company | `user_company_status_changed` |
| `HandleUserCompanyRemovedAsync` | `UserService.RemoveUserFromCompanyAsync` (after its transaction commits) | same | `user_company_removed` |

Procedure (`ForceLogoutSessionsAsync`): revoke all first (reason e.g. "Device status changed: Active -> Inactive"), then FCM multicast "Session Ended" to the distinct FCM tokens in chunks of 500 with `data { action=force_logout, reason, source, companyCode?, userEmail? }`; push failures are logged as warnings. These sends pass **no `NotificationContext`**, so their history rows have source `unspecified` and no recipients. It revokes `UserSession` rows only; `WebSession` sign-ins are cut off separately by `AccessValidationService` on their next request, and SalesmanApp tokens are not affected at all (no session).

## Password reset, OTP and change password

`Controllers/AuthenticationController/AuthenticationController.cs`, route `api/auth`, class-level `[EnableRateLimiting(PerIpPolicy)]`, bypassed by `AuthenticationMiddleware` (so an expired/locked token never blocks it). All anonymous.

| Endpoint | Body | Behaviour |
|---|---|---|
| `POST forgot-password` | `{ Email, Role? }` | Resolve role (given, else staff (not `Invited`) → company; a mobile user is never found without `Role: "User"`). Not found → 200 anyway (warning log). Found → `OtpService.GenerateAsync(email, "PasswordReset")`, email "Your Password Reset OTP" sent **synchronously** (an SMTP failure → 500). Always "If this email is registered, an OTP has been sent." |
| `POST verify-otp` | `{ Email, Otp }` | `OtpService.VerifyAsync`: none → 401 "OTP not found or already used."; expired → removed + 401 "OTP has expired. Please request a new one."; wrong → 401 "Invalid OTP."; right → marks verified. |
| `POST reset-password` | `{ Email, Otp, NewPassword (min 8), Role? }` | `EnsureVerifiedAsync` (401 "OTP session not found…", "OTP session expired…", "OTP has not been verified yet."). The `Otp` in this body is **not** checked again; only the verified flag is. Resolve role (404 "User not found."); Admin → `PasswordRules.EnsureStrong` (400); hash; update; `ConsumeAsync`; confirmation email fire-and-forget. |
| `POST change-password` | `{ Email, CurrentPassword, NewPassword, ConfirmNewPassword (min 8 each), Role? }` | mismatch → 400; unknown account → 401 "Current password is incorrect." (same as wrong password); `EnsureAllowed("change-password", email)` → 429; verify (Argon2); wrong → `RecordFailure` + 401; Admin → strong-password rule (after the current password, so it never reveals staff emails); hash + save; confirmation email fire-and-forget. |

`OtpService` (**singleton**, `Services/OtpService/OtpService.cs`): 6 digits from `Random.Shared.Next(100000, 999999)` (not a cryptographic RNG; 999999 never issued), stored as Base64(SHA-256) in a **static `ConcurrentDictionary`** keyed `lower(trim(email)):purpose`, 10-minute expiry, new code overwrites the old. No wrong-attempt counter: a code can be guessed for 10 minutes, limited only by the per-IP policy, which is off by default. The OTP is keyed by email only, not by role, so a verified OTP lets `reset-password` set the password of any account kind sharing that email (the `Role` in the reset body decides). Per process: lost on app-pool recycle and not shared between instances.

Change-password is anonymous (email + current password), not tied to a token.

## Known quirks

Found while writing this page and checked in the code. Nothing was changed; several look like security problems worth raising with the team.

1. **The salesman app login checks no password** for anyone but the reviewer account. A user's email, a company code and an approved device id are enough for a 360-day token. No login-attempt limit runs either.
2. **Tokens without a role skip the per-request checks.** `AccessValidationService` allows any token with no role claim, which is every normal salesman token. Those tokens have no session row, so they can't be revoked, and they work on every endpoint that is only `[Authorize]` (all of `UserActivity`, for example).
3. **Salesman login can crash** (500) when the user has no `UserCompany` row, or when no company code is sent and the user has several eligible companies; a missing company code with one company gives 400 (`new Claim(…, null)`).
4. **Mobile login answers 404 for an unknown email**, which tells a caller which emails exist; the web logins answer the same 401 for both.
5. **`ForceLogin` acts too early.** The other device's session is revoked before the device-approval and VB6 checks, so a login that then fails has still signed the other device out.
6. **Same-device re-login leaves older sessions active** (their revocation is commented out).
7. **Mobile refresh doesn't rotate.** It returns the same refresh token, and its expiry never moves. The controller's comment says it rotates.
8. **`ReplacedByUserSessionCode` is never set** (earlier versions of `CLAUDE.md` said superseded sessions are linked through it). Switch-company creates an unlinked new session.
9. **`POST /api/mobile/auth/switch-company` without a target** (the company list) checks only that the session exists, not that it is unrevoked or unexpired.
10. **The password-reset OTP** comes from `Random.Shared` (not a cryptographic generator), has no wrong-attempt limit (only the per-IP limit, which is off by default), is keyed by email and not by account kind, and lives in a static dictionary, so it is lost on an app-pool recycle and not shared between instances.
11. **`POST /api/staff-invitations/accept`** hashes a caller-supplied password but has no `[EnableRateLimiting]`; the invitation's 5-wrong-codes lock limits guessing.
12. **Force-logout pushes carry no `NotificationContext`**, so their history rows have the source `unspecified` and no recipients.
13. **401 is not only "bad token".** `AccessValidationService` also answers 401 for a missing or revoked session, missing claims, an ended web sign-in, a staff or company that no longer exists, and a viewed company that is no longer active.
14. **`AvailableCompanies` in a mobile login** is a list of `CompanyReadDto`, so it includes the encrypted `Database*` fields: `[HiddenFromCompanyAccounts]` only strips them for Company-role callers, and the login is anonymous.
15. **A key caller's company login** also returns the company's Google Maps values, and key callers need `X-Requested-With: cv-web` on refresh and logout like browsers do.
16. **Not confirmed:** the short claim names actually written in a token (`JwtSecurityTokenHandler` likely maps `ClaimTypes.Email`/`Role`/`Name` to `email`/`role`/`unique_name` on the way out and back on the way in), and whether the reviewer account has a real `User` row (if not, its requests that go through the middleware get 401 "User not found.").

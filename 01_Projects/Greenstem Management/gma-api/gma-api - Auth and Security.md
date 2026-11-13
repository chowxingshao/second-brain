---
created: 2026-11-12
tags: [gma, gma-api, api, auth, security]
---

# gma-api - Auth and Security

How `gma-api` authenticates and authorizes callers: the JWT and refresh-token model, per-platform sessions, roles and policies, SSE auth, account activation and password reset, rate limiting, and where secrets are configured.

Related: [[Greenstem Management]] · [[gma-api]] · [[gma-api - Architecture]] · [[gma-api - Database and Migrations]] · [[gma-api - Deployment]] · [[GMA - Decisions]] · [[GMA - Glossary]]

Last checked against source: 2026-11-12

## Model at a glance

- **Self-contained JWT auth**. No Entra ID or Azure AD. The API issues and validates its own tokens.
- One scheme for both the Flutter app and the web portal: `Authorization: Bearer <accessToken>` on every request. No cookies, so no CSRF surface on the API.
- **Authentication** (who are you): email and password give a short-lived access token plus a long-lived refresh token.
- **Authorization** (are you allowed): role and claims policies on endpoints, plus data scoping inside handlers.
- Modules read the caller only through `ICurrentUser`, never `HttpContext`.
- Login, refresh, logout, sessions, password reset and activation OTP belong to [[gma-api Module - Auth]]; the `User` aggregate belongs to [[gma-api Module - Identity]]. In code the Auth module has been merged into the Identity project (see [[#Open questions]]).
- JWT setup is registered by `AddGmaJwtAuthentication` (`GMA.Modules.Identity/Authentication/JwtAuthenticationExtensions.cs`), called from the host.

## Tokens

| Token | Format | Default lifetime | Config key | Sent as |
| --- | --- | --- | --- | --- |
| Access | JWT signed with HS256 | 15 minutes | `Jwt:AccessTokenMinutes` | `Authorization: Bearer` header on every request |
| Refresh | Opaque random string | 30 days | `Jwt:RefreshTokenDays` | Request **body** of `POST /api/v1/auth/refresh` only |

Other token facts:

- The login response returns `accessToken`, `accessTokenExpiresOn`, `refreshToken`, `refreshTokenExpiresOn` and a `user` summary.
- Refresh tokens and one-time tokens are stored **hashed** (SHA-256). The raw value is shown to the client once.
- Passwords are hashed with ASP.NET Core `PasswordHasher` (PBKDF2).
- Each user has a **security stamp**, rotated on password change or disable, to support invalidating sessions.
- The refresh token is never put in a header or a URL.

### Rotation and reuse detection

1. Every `POST /auth/refresh` returns a **new** pair and revokes the old refresh token. The old and new tokens are linked through `ReplacedByTokenHash`.
2. Clients must overwrite the stored refresh token every time.
3. A refresh token from a **superseded session** (the user signed in again on the same platform) is rejected with `Auth.SessionEnded`. The current session is left alone.
4. A **revoked token reused within the current session** is treated as theft. The whole session ends and the response is `Auth.TokenRevoked`.
5. An unknown token gets `Auth.InvalidToken`.

Client consequence: never run two refreshes with the same token at once. A burst of 401s must queue behind one in-flight refresh (a `Completer` or mutex in Flutter). Implementation: `RefreshSession` in `GMA.Modules.Identity/Features/`.

### Client lifecycle

| Event | Client action |
| --- | --- |
| Login | Store both tokens (access in memory, refresh in secure storage) |
| Each request | Send `Authorization: Bearer <accessToken>` |
| 401 (expired) | `POST /auth/refresh` with the refresh token, store the new pair, retry once |
| Refresh fails | Clear tokens, go to login |
| Logout | Call `POST /auth/logout`, clear tokens, remove the FCM device token |

Storage guidance from the docs:

| Platform | Access token | Refresh token |
| --- | --- | --- |
| Flutter | In memory (09) or secure storage (07) | `flutter_secure_storage` (Keychain or Keystore) |
| Web | In memory | httpOnly cookie via a BFF, or `localStorage` for an internal tool with the XSS trade-off accepted |

### Why HS256 and short access tokens

- One app issues and validates its own tokens, so a symmetric key is enough and simplest.
- Move to RS256 only if an external service must validate GMA tokens.
- Short access tokens bound how long a revoked session can still act. Refresh rotation gives long sessions without long-lived bearer credentials.

## Sessions per platform

A user can be signed in on **web and mobile at the same time**. Each platform has its own session; signing in on one never ends the other. A new login replaces only the **same platform's** previous session.

### How a session is enforced

- The access token carries a `sid` claim: the user's session id for that platform.
- On every request, the JWT handler's `OnTokenValidated` compares `sid` with the user's current session for that platform and **fails the token if they differ**. A superseded session is rejected immediately, not only when its access token expires.
- The session lookup is cached per user for about 60 seconds in `IMemoryCache` and evicted whenever a session changes.

### What a login does

1. Verifies the password.
2. Sends a `session.revoked` FCM push to the same platform's previous device.
3. Revokes that platform's old refresh tokens.
4. Rotates that platform's session id.
5. Removes that platform's previous FCM device token (`IUserDeviceService.RemoveForUserPlatformAsync`) and registers the new one (`RegisterAsync`). Each user keeps one web device token and one mobile device token.

Login accepts optional `deviceToken` and `platform` (`Web`, `Android`, `Ios`). Both clients send their FCM token here.

### What ends sessions

| Action | Effect |
| --- | --- |
| Logout | Ends only the caller's own platform session: revokes its tokens, clears its device, invalidates the access token. Idempotent. |
| Login on the same platform | Ends the previous session on that platform only |
| Change password | Ends sessions (07 says other sessions; 05 says the active session, forcing re-login) |
| Password reset (link or OTP) | Ends the active session |
| Admin disables the user | Ends **all** sessions and clears **all** device tokens (`RemoveAllForUserAsync`) |
| Admin changes the user's role | Ends all sessions and clears all device tokens |

The Auth side calls two ports implemented by [[gma-api Module - Notifications]]: `INotificationService` (the kick push) and `IUserDeviceService` (register, platform-scoped remove, remove all).

Scale-out note: the session cache and the SSE fan-out are in memory. More than one API instance needs a distributed cache such as Redis.

## Auth endpoints (`/api/v1/auth`)

| Endpoint | Purpose | Auth | Rate limit |
| --- | --- | --- | --- |
| `POST /login` | Email and password (plus optional device token and platform) to tokens | Anonymous | `auth-login` |
| `POST /refresh` | Rotate refresh token, new pair, same session | Anonymous, token in body | - |
| `POST /logout` | End the caller's platform session | Bearer | - |
| `GET /me` | Current user profile | Bearer | - |
| `PUT /me/profile-picture`, `DELETE /me/profile-picture` | Set or remove avatar (upload and set in one call) | Bearer | - |
| `POST /change-password` | Change own password; wrong current password gives `Auth.WrongCurrentPassword` | Bearer | - |
| `POST /forgot-password` | Email a reset link; always 204 | Anonymous | `auth-strict` |
| `POST /set-password` | Set password from a one-time token (reset link) | Anonymous | - |
| `POST /forgot-password/otp` | Email a 6-digit reset code (mobile) | Anonymous | `auth-strict` |
| `POST /reset-password/otp` | Reset with email, code and new password | Anonymous | `auth-strict` |
| `POST /activation/verify` | Check an activation OTP | Anonymous | `auth-strict` |
| `POST /activation/complete` | Finish activation with profile and password | Anonymous | `auth-strict` |
| `POST /email/change-request` | Request an email change | Bearer | `auth-strict` |
| `GET /email/verify?token=` | Apply an email change from the emailed link | Anonymous | `auth-strict` |

Wrong email, wrong password, disabled account and not-yet-activated account all return the same `401 Auth.InvalidCredentials`.

## Account provisioning and activation

There is **no public sign-up**. A Super-Admin creates every account.

1. Super-Admin calls `POST /api/v1/users` with email, display name, role and optional department. A duplicate email gives `409 Auth.EmailInUse`.
2. The user is created with status `Invited` and no password.
3. The invitee receives an email with a **6-digit activation OTP** (not a link), valid 7 days, 5 attempts.
4. `POST /auth/activation/verify` with email and code returns the still-incomplete profile for pre-fill. The OTP is **not** consumed yet.
5. `POST /auth/activation/complete` with email, code, profile fields and password. Required: NRIC, birthday (in the past), contact number, password of at least 8 characters. Optional: TIN and EPF numbers. This sets the profile and password, activates the account and consumes the OTP.
6. The user signs in with `POST /auth/login`.

Any OTP failure (unknown email, already active, wrong or expired code, more than 5 failed attempts) returns `401 Auth.InvalidOtp`.

User status lifecycle: `Invited → Active`, and `Disabled` set by an admin. `User.EnsureCanSignIn` blocks login until the account is active.

## Password reset

Two paths, both ending the active session:

| Path | Intended client | Steps |
| --- | --- | --- |
| Link | Web | `POST /auth/forgot-password` with email (always 204, emails a link) → `POST /auth/set-password` with token and new password. Bad token gives `Auth.InvalidToken`. |
| OTP | Mobile | `POST /auth/forgot-password/otp` with email (emails a 6-digit code, valid 10 minutes, 5 attempts) → `POST /auth/reset-password/otp` with email, code and new password. Bad code gives `Auth.InvalidOtp`. |

- Forgot-password returns the same result whether or not the account exists, so it cannot be used to discover accounts.
- Reset and invite links are built from `ClientApp:BaseUrl` in configuration.
- After a successful password change, a "your password was changed" security email is sent. It is best-effort and never fails the change.

## Email change

Added 2026-08-04 (changelog):

1. `POST /auth/email/change-request` (signed in) checks the new address: unchanged gives `Auth.EmailUnchanged`, already used gives `Auth.EmailInUse`.
2. It issues a one-time token with purpose `EmailChange`, storing the target address in a `NewEmail` column, and emails a verification link to the **new** address.
3. `GET /auth/email/verify?token=...` applies the change only if the token is valid and the address is still free, consumes the token, and returns a branded HTML page.
4. The link points at the API itself via `ClientApp:ApiBaseUrl`.

Nothing changes until the link is opened, so a typo or someone else's address cannot take over the account.

## Roles

Defined in `AppRoles` (`GMA.SharedKernel/Identity/AppClaims.cs`), shared by the token issuer and all consumers so names cannot drift.

| Role | What it can do |
| --- | --- |
| `Super-Admin` | Everything, including user provisioning, role and status changes, org-wide lists (all leave, annual summaries, entitlements), ad-hoc push, and most configuration such as work schedules |
| `Admin` | Approve and reject within their department (e.g. leave); set the Home header image |
| `User` | Self-service: own leave, attendance, notifications, media and so on |

Role changes go through `PUT /api/v1/users/{id}/role`; disabling goes through `PUT /api/v1/users/{id}/status` with `{ "disabled": true }`. Both need `Identity.ManageUsers`.

## Policies

| Policy | Requirement | Used by |
| --- | --- | --- |
| `Identity.ManageUsers` | `Super-Admin` | Create, list, role and status of users |
| `Leave.CanApprove` | `Admin` or `Super-Admin` | Leave approve and reject |

Each module declares its own policies in a `<Module>Policies.cs` file (e.g. `LeavePolicies.cs`). Endpoints use:

- `.RequireAuthorization()` for any signed-in user.
- `.RequireAuthorization("<policy>")` for a named policy.
- `.AllowAnonymous()` for public endpoints.

**Authorize at the boundary, scope in the handler**: policies gate by role, and handlers also limit data to the caller ("my notifications", "my media", owner-only cancel returning `Leave.NotOwner`).

## Claims

Inbound claim mapping is **disabled**, so the raw claim names survive. The JWT handler's `NameClaimType` and `RoleClaimType` point at `sub` and `role`. Claim names live in `AppClaims`.

| `ICurrentUser` property | Claim | Notes |
| --- | --- | --- |
| `UserId` | `sub` | GUID |
| `Email` | `email` | |
| `DisplayName` | `name` | |
| `Role` | `role` | One of the three roles |
| `DepartmentId` | `dept` | Optional |
| (session id) | `sid` | Checked on every request for the per-platform session |
| (review flag) | `review` | Only on the app-store review account |

`ICurrentUser` also exposes `IsAuthenticated` and `IsInRole(role)`. The audit interceptor uses `ICurrentUser.Email`, then `UserId`, then `"system"` to stamp who changed a row.

## SSE auth

- The live notification stream is `GET /api/v1/notifications/stream`, used by the web portal.
- Browser `EventSource` cannot set an `Authorization` header, so the JWT handler also accepts the token as `?access_token=` on **any path ending in `/stream`** (the same approach SignalR uses).
- Only the short-lived access token goes in the URL, never the refresh token.
- These URLs can end up in logs, so treat them as sensitive.
- After a token refresh, the client must close and reopen the stream with the new token.
- The Flutter app uses FCM push rather than SSE.

## Rate limiting and lockout

Added 2026-08-04 (changelog), not yet described in `07-security-and-auth.md`:

- ASP.NET Core rate limiting, wired with `AddGmaRateLimiting` and `UseRateLimiter`.
- Fixed window, partitioned by client IP.
- Two named policies in `RateLimitPolicies` (SharedKernel):

| Policy | Applies to | Default limit per IP |
| --- | --- | --- |
| `auth-strict` | Forgot-password, forgot and reset OTP, activation verify and complete, email change request and verify | 5 requests per 5 minutes |
| `auth-login` | Login | 10 requests per 5 minutes |

- Rejections return a localized RFC 7807 **429** with code `Auth.TooManyRequests` and a `Retry-After` header.
- Tunable in the `RateLimiting` config section. `TrustForwardedFor` (default true) reads `X-Forwarded-For` for the real client IP behind the tunnel; the IP is resolved in the partition key rather than with app-wide `UseForwardedHeaders`.

Lockout:

- There is **no account lockout** after failed password logins in the docs. Brute force on login is limited by the per-IP `auth-login` rate limit only.
- OTPs carry their own attempt cap: 5 failed attempts invalidates the code (activation and reset).
- Chat end-to-end encryption docs note no rate limiting on Chat endpoints, including device-link approval; brute force there is mitigated by other means. See [[gma-api Module - Chat]].

## App-store review account

A single built-in account for Apple and Google store reviewers, configured under the `ReviewAccount` section. **Disabled by default**; turn it on only for a review build.

- No database footprint: login is handled before the user lookup and issues a long-lived access token (`ReviewAccount:AccessTokenHours`) with a `review` claim and role `User`. No refresh token, no session row. The session check is skipped and `GET /auth/me` returns a synthetic profile.
- Read-only by default: `ReviewReadOnlyMiddleware` returns 403 for any non-GET request unless `ReviewAccount:AllowWrites` is true. The flag is read live via `IOptionsMonitor`, no restart needed.
- It sees shared content (handbook, announcements, calendar) while its personal lists (my leave, my notifications) are empty.
- Its email and password are set in configuration. Use a strong value and keep it out of committed files.

## Development auth

- No auto-login.
- In Development, the Identity module seeds a Super-Admin on startup so a developer can sign in. The account details are in `07-security-and-auth.md` and `08-developer-guide.md`.
- The production `--migrate` step does **not** seed. The production admin account must have a strong, unique password.
- Change or disable the seeded account in any real environment.

## Configuration and secrets

| Section | What it holds | Secret? |
| --- | --- | --- |
| `Jwt` | `Issuer` (`gma.api`), `Audience` (`gma.clients`), `SigningKey` (at least 32 characters), token lifetimes | `SigningKey` is secret |
| `ClientApp` | `BaseUrl` for invite and reset links, `ApiBaseUrl` for email-verify links | No |
| `Smtp` | Host, port, STARTTLS, username, password, from address and name | Username and password are secret |
| `ReviewAccount` | Enabled flag, email, password, write flag, token hours | Password is secret |
| `RateLimiting` | Window and limits per policy, `TrustForwardedFor` | No |
| `Cors:AllowedOrigins` | Allowed web portal origins (defaults include local dev ports 3000 and 5173) | No |
| `Firebase:CredentialsPath` | Path to the FCM service account file | The file is secret |

Where secret values live:

- Committed `appsettings.json` and `appsettings.Development.json` hold **placeholders only**.
- Local development: `src/GMA.Api/appsettings.Development.local.json` (git-ignored).
- Production: the `APPSETTINGS_PRODUCTION` GitHub secret, written to `appsettings.Production.json` by the pipeline. See [[gma-api - Deployment]].
- `.gitignore` excludes `appsettings.*.local.json`, `secrets.json` and `*.env`.
- The deployment doc records that secrets were once committed and later scrubbed from `appsettings.json`; it asks for those old values to be rotated because they remain in git history.

## Defence in depth

- **No account enumeration**: login and forgot-password respond the same whether or not the account exists.
- **No internals leaked**: unhandled errors return a generic, localized 500.
- **Validation at the edge**: every command and query is validated before its handler runs.
- **Role gate plus data scoping**: policies at the endpoint, caller scoping in the handler.
- **HTTPS** in deployed environments (TLS termination in front of IIS).
- **CORS** only matters for the web portal; mobile clients do not need it.
- **Version guard**: outdated mobile builds get HTTP 426 and are logged (see [[Greenstem Management]]).

## Open questions

- **Which project owns auth?** `07-security-and-auth.md` says `GMA.Modules.Auth`; `02-architecture.md` says Identity absorbed Auth (ADR-001 step 3) and kept separate `identity` and `auth` schemas. There is no `GMA.Modules.Auth` project on disk. The 07 wording looks stale. Does the [[gma-api Module - Auth]] note describe a logical module only?
- **Logout request shape**: `09` shows clients sending `{ refreshToken }` in the body of `POST /auth/logout`; `05` and `07` say logout is bearer-authenticated with no body. Which is current?
- **Change password scope**: `07` says change-password revokes **other** sessions; `05` says it ends the **active** session and forces re-login; the "what ends sessions" list in `07` says password change ends **all** sessions. Which is right?
- **Role spelling**: `AppRoles` uses `Super-Admin`, but the `POST /users` reference lists roles as `SuperAdmin | Admin | User`. Which string does the API accept?
- **Admin department scope**: `07` says Admin approves "within their department", but `Leave.CanApprove` only checks the role. Is department scoping enforced in the handler?
- **Reset link lifetime**: OTP lifetimes are documented (activation 7 days, reset 10 minutes) but the reset-link one-time token lifetime is not.
- **Rate limiting not in 07**: rate limiting exists only in the changelog. `07-security-and-auth.md` should be updated.
- **No login lockout**: is per-IP rate limiting considered enough, given staff may share an office IP behind the tunnel?

## Source docs

- `gma-api/docs/07-security-and-auth.md` - token model, sessions per platform, roles, policies, claims, SSE auth, review account, configuration
- `gma-api/docs/09 — Client Integration (React & Flutter).md` - client token lifecycle, rotation rules, storage, SSE token handling
- `gma-api/docs/05-api-reference.md` - auth endpoint shapes, error codes, password reset and activation details (supporting)
- `gma-api/docs/CHANGELOG.md` - 2026-08-04 entry: rate limiting, email change, password-changed email (supporting)
- `gma-api/docs/02-architecture.md` - Identity absorbing Auth, HS256 trade-off (supporting)
- `gma-api/docs/local-setup.md` and `gma-api/docs/deployment.md` - where secrets are configured (supporting)

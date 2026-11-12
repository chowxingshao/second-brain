---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Auth

Auth is the sign-in and account-recovery part of `gma-api`: login, token refresh, logout, per-platform sessions, password reset by OTP, account activation by OTP, and verified email change. Every employee touches it on every launch of the app; Super-Admins start the flow by inviting new accounts (see [[GMA Module - Identity]]). Since 2026-09-10 Auth is no longer a separate project: its code lives inside the Identity module under `GMA.Modules.Identity/Auth/`, but it keeps its own namespace (`GMA.Modules.Auth.*`) and its own `auth` database schema.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA - Auth and Security]] · [[GMA Module - Identity]] · [[GMA Module - Notifications]] · [[GMA Module - Profile]] · [[GMA Module - Department]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Slice (`Auth/Features/` unless noted) |
| --- | --- | --- |
| Log in with email and password, optionally registering an FCM device token | Anyone (anonymous) | `Login` |
| Refresh the session (rotates the refresh token) | Holder of a refresh token | `RefreshSession` |
| Log out (end this platform's session) | Signed-in user | `Logout` |
| Request a password-reset OTP by email | Anyone (anonymous) | `ForgotPasswordOtp` |
| Reset the password with the OTP | Anyone holding the code | `ResetPasswordWithOtp` |
| Validate an activation OTP and see the pre-filled account | Invitee | `VerifyActivationOtp` |
| Complete activation (personal info + password) | Invitee | `CompleteActivation` |
| Request an email change (link sent to the new address) | Signed-in user | `RequestEmailChange` |
| Confirm an email change by opening the link | Anyone with the link | `VerifyEmailChange` |
| Set a password from a one-time token (legacy activation/reset path) | Anyone with a token | `Features/SetPassword` (Identity) |
| Sign in as the app-store review account | Store reviewers | handled inside `Login` |

Self-service profile endpoints that sit under the `/auth` route prefix (`GET /auth/me`, `PUT /auth/me`, change password, profile picture, preferences) belong to the Identity side of the project and are covered in [[GMA Module - Identity]].

There is no public sign-up. Every account is created by a Super-Admin and the invitee activates it here.

## Domain rules

### Tokens

- **Access token**: JWT signed with HS256, 15 minutes by default (`Jwt:AccessTokenMinutes`). Sent as `Authorization: Bearer` on every request, web and mobile alike.
- **Refresh token**: opaque random value, 30 days by default (`Jwt:RefreshTokenDays`). Sent in the request body to `POST /auth/refresh`.
- Refresh tokens and one-time tokens are stored **hashed** (SHA-256). The raw value is shown to the client once. Passwords use ASP.NET `PasswordHasher` (PBKDF2).
- **Rotation with reuse detection**: every refresh issues a new refresh token and revokes the old one, linked through `ReplacedByTokenHash`.
  - A token from a session that was superseded (the user signed in again on the same platform) fails with `Auth.SessionEnded` and does not disturb the current session.
  - Reuse of an already-revoked token inside the current session is treated as theft and ends the whole session (`Auth.TokenRevoked`).
- **Security stamp** on `User` rotates on password change and disable.
- Claims carried: `sub` (user id), `email`, `name`, `role`, `dept` (optional), `sid` (session id). Inbound claim mapping is off so these raw names survive.

### One session per platform

- A user has two independent session buckets, `SessionPlatform.Web` and `SessionPlatform.Mobile`, stored as `WebSessionId` and `MobileSessionId` on the `User` aggregate.
- Only a client platform of exactly `Web` counts as web. `Android`, `Ios`, null or anything unknown counts as mobile.
- A new login on a platform:
  1. pushes a `session.revoked` FCM message to that platform's previous device only (scoped since 2026-08-22; before that it leaked to the other platform),
  2. revokes that platform's refresh tokens,
  3. starts a new session id for that platform,
  4. clears that platform's old device token and registers the new one, so each platform holds exactly one FCM token.
- The JWT handler compares the token's `sid` with the user's current session on **every request** and rejects a mismatch immediately, not at token expiry. The lookup is cached per user for about 60 seconds and evicted on any session change.
- **Logout** ends only the caller's own platform session.
- **Disable user**, **password change**, **password reset** and **role change** end all sessions and clear all device tokens. A department change through `EditUser` or `SetUserDepartment` also ends sessions, because role and department are baked into the token. An office-location change does not.

### OTP codes and one-time tokens

- `OtpCode`: 6-digit numeric code, stored hashed, at most 5 attempts (`OtpCode.MaxAttempts`).
  - Invite OTP: valid 7 days (`AccountSecurityService.InviteLifetime`).
  - Password-reset OTP: valid 10 minutes (`ForgotPasswordOtp.LifetimeMinutes`).
  - A re-invite issues a fresh code and the old one stops working, because verification always reads the newest invite OTP.
- `OneTimeToken` purposes (`OneTimeTokenPurpose`): `Invite`, `PasswordReset`, `EmailChange`. The email-change token carries the target address in a `NewEmail` column and lives 1 hour.

### Activation

- An invitee is `Invited` with no password. Activation is two steps:
  1. `POST /auth/activation/verify` checks the code and returns the still-incomplete record for display. It does **not** consume the code.
  2. `POST /auth/activation/complete` sets display name, NRIC, birthday (must be in the past), contact number, optional TIN and EPF, and a password of at least 8 characters, then flips the account to `Active` and consumes the code.
- `User.EnsureCanSignIn` blocks login until the account is active and while it is disabled.
- **Since 2026-11-10, activation is the only way out of `Invited`.** Before that, setting a password by reset also activated the account and left it `Active` with no personal info.
  - `POST /auth/forgot-password/otp` still answers `204` for an invited account but stores and sends nothing.
  - `POST /auth/reset-password/otp` rejects an un-activated account with the same `401 Auth.InvalidOtp` as a wrong code.
  - `POST /auth/set-password` rejects it with `403 Auth.AccountNotActivated`.
  - Accounts already left in the bad state were not cleaned up.

### Password reset and email change

- Reset is OTP only since 2026-08-18. The old link flow (`POST /auth/forgot-password`) was removed.
- Reset and change-password both end the active session and force a fresh login. A successful change-password also sends a "your password was changed" email (best-effort).
- Email change: the new address must differ (`Auth.EmailUnchanged`) and be free (`Auth.EmailInUse`). A verification link goes to the **new** inbox. The change applies only when the link is opened, and the address is re-checked at that moment, so a typo or someone else's address cannot take over the account. The link returns a branded HTML page, not JSON.

### No enumeration and rate limits

- Login and forgot-password return the same result whether or not the account exists. Wrong password, disabled and not-activated all return `401 Auth.InvalidCredentials`.
- IP-partitioned fixed-window rate limits (added 2026-08-04):
  - `auth-login` on login: 10 requests per 5 minutes per IP.
  - `auth-strict` on forgot/reset OTP, activation verify/complete and the email-change endpoints: 5 requests per 5 minutes per IP.
  - Rejections return a localized `429 Auth.TooManyRequests` with `Retry-After`. Tunable in the `RateLimiting` config section; `TrustForwardedFor` reads the real client IP behind the tunnel.

### App-store review account

- One account for Apple and Google reviewers, configured under `ReviewAccount` and **disabled by default**. Credentials are configuration values and are not recorded here.
- No database footprint: login is handled before the user lookup and issues a long-lived access token (hours, set in config) with a `review` claim and role `User`. No refresh token, no session row, and the single-session check is skipped.
- Read-only by default: `ReviewReadOnlyMiddleware` rejects every non-GET request from a review token with `403`, unless `ReviewAccount:AllowWrites` is turned on (picked up live).
- It can read shared content (handbook, announcements, calendar) but its personal lists are empty. `GET /auth/me` returns a synthetic profile.

### Mobile app version on login

- Since 2026-11-10 the mobile app sends `X-App-Platform`, `X-App-Build` and `X-App-Version` on every request. An outdated build gets `426 App.UpdateRequired` before authentication runs, so an expired token still sees 426, not 401.
- Login and refresh record the reporting build into `identity.user_mobile_apps` (mobile sessions only; a bad header never fails the request). Super-Admins see it as `mobileApp` on `GET /users`.

### Error codes worth knowing

| Code | Status | When |
| --- | --- | --- |
| `Auth.InvalidCredentials` | 401 | Wrong email or password, disabled, or not activated |
| `Auth.InvalidToken` | 401 | Unknown refresh or one-time token |
| `Auth.SessionEnded` | 401 | Refresh token from a superseded session |
| `Auth.TokenRevoked` | 401 | Refresh token reuse detected; session ended |
| `Auth.InvalidOtp` | 401 | Unknown email, wrong or expired code, too many attempts, or wrong account state |
| `Auth.AccountNotActivated` | 403 | `set-password` on an invited account |
| `Auth.EmailInUse` / `Auth.EmailUnchanged` | 409 / 400 | Email change or user creation |
| `Auth.TooManyRequests` | 429 | Rate limit hit |

## API

Base route: `/api/v1/auth`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/auth/login` | Anonymous, `auth-login` limit | Email + password, optional `deviceToken` and `platform` (`Web`, `Android`, `Ios`). Starts or rotates that platform's session |
| POST | `/auth/refresh` | Anonymous (token in body) | `{ refreshToken }` in, a new token pair out, same session |
| POST | `/auth/logout` | Bearer | Ends this platform's session, clears the device. No body. `204`, idempotent |
| POST | `/auth/forgot-password/otp` | Anonymous, `auth-strict` | `{ email }`. Always `204` |
| POST | `/auth/reset-password/otp` | Anonymous, `auth-strict` | `{ email, code, newPassword }` |
| POST | `/auth/activation/verify` | Anonymous, `auth-strict` | `{ email, code }`, returns the incomplete account for pre-fill |
| POST | `/auth/activation/complete` | Anonymous, `auth-strict` | Personal info + password, activates the account, `204` |
| POST | `/auth/email/change-request` | Bearer, `auth-strict` | `{ newEmail }`; emails a verification link to the new address |
| GET | `/auth/email/verify?token=` | Anonymous (link) | Applies the change, returns an HTML page |
| POST | `/auth/set-password` | Anonymous | `{ token, password }` from a one-time token. See open questions |

Login and refresh return `accessToken`, `accessTokenExpiresOn`, `refreshToken`, `refreshTokenExpiresOn` and a `user` summary (`id`, `email`, `displayName`, `role`, `departmentId`).

The SSE endpoints (any path ending in `/stream`, such as `/notifications/stream`) also accept the access token as `?access_token=`, because the browser `EventSource` cannot set headers. Only the short-lived access token travels this way.

## Data

- Schema `auth`, `AuthDbContext` (separate migration history from Identity even though both live in one project):
  - `refresh_tokens`: hashed, rotated, linked by `ReplacedByTokenHash`.
  - `one_time_tokens`: hashed token, purpose, nullable `NewEmail` for email change.
  - `otp_codes`: hashed 6-digit code, purpose, expiry, attempt count, consumed time.
- The `User` aggregate (password hash, status, security stamp, `WebSessionId`, `MobileSessionId`) lives in `identity.users`, owned by [[GMA Module - Identity]].
- Device tokens live in `notification.device_tokens`, owned by [[GMA Module - Notifications]]. Auth reaches them only through the shared ports `IUserDeviceService` and `INotificationService`.
- `identity.user_mobile_apps` is written on login and refresh.

## Mobile

Slice `lib/features/auth/`, the sanctioned cross-cutting identity slice.

- **Screens**:
  - `LoginScreen`: email and password, plus biometric sign-in.
  - `SignUpScreen`: despite the name, the two-step **activation** flow. Step 1 verifies email and code and shows admin-set fields (email, role, department) as read-only; step 2 collects the rest and the password.
  - `ForgotPasswordScreen`: requests a reset OTP. Shows a hint and an "Activate your account" link because the backend silently ignores invitees.
  - `OtpVerificationScreen`: shared code-entry UI for activation and reset.
  - `ResetPasswordScreen`: sets a new password with the code; the backend validates the code in the same call.
- **State**: `AuthController` (keep-alive) owns `CurrentUser` and hydrates it from `/auth/me` when a stored session is restored. A failed hydration clears the session so the router sends the user to login. `currentUserProvider` exposes just the user.
- **Roles**: `Role` enum (`user`, `admin`, `superAdmin`) with one `canX` getter per backend policy. `Role.fromApi` accepts both `SuperAdmin` (users list) and `Super-Admin` (`/auth/me`). `RoleGate` hides role-gated entry points across the app.
- **Tokens**: both tokens live only in `flutter_secure_storage`. `AuthInterceptor` attaches the bearer token and refreshes once on a `401`, storing the rotated pair. `SessionManager` drives go_router redirects by session status only; there is no per-route role guard, so a role-gated screen opened directly still renders and its calls fail with `403`.
- **Biometric sign-in** is a convenience over the same email/password login. It re-uses a credential set saved in secure storage (`CredentialStore`); it is not a separate backend auth method. After an explicit sign-out, `BiometricAutoPromptGate` stops the login screen from auto-prompting straight away.
- **Logout**: best-effort unregisters the FCM token, calls logout, then clears the local session. Saved biometric credentials are kept.
- Anonymous calls (activation, reset) pass `BaseApi.skipAuth`.
- Endpoints used: `/auth/login`, `/auth/me`, `/auth/logout`, `/auth/forgot-password/otp`, `/auth/reset-password/otp`, `/auth/activation/verify`, `/auth/activation/complete`.

## Status and gaps

- **Implemented.** Physically part of the Identity project since the ADR-001 merge on 2026-09-10; the `GMA.Modules.Auth` folder in `src/Modules/` now holds only stale build output.
- Session cache and SSE fan-out are in-memory, so the API assumes a single instance. Scaling out needs a distributed cache or Redis.
- Converting `IUserDeviceService` to fire-and-forget domain events was left as a deliberate follow-up (2026-09-10 audit).
- Recent changes:
  - 2026-11-10: password reset no longer activates an invited account; `User.SeedSuperAdmin` used for the dev seed account.
  - 2026-11-10: mobile version guard (426) and mobile app recording on login and refresh.
  - 2026-09-10: Auth merged into Identity (code only, no database change).
  - 2026-08-22: `session.revoked` push scoped to the re-signed-in platform.
  - 2026-08-18: link-based password reset removed; OTP is the only reset path.
  - 2026-08-04: rate limiting, verified email change, password-changed email.

## Open questions

- `01-overview.md` and the status table in `04-modules.md` still list Auth as its own platform module, and the repo map in `01-overview.md` points at old paths. `ApplicationModules.cs` registers no Auth module; it is inside `IdentityModule` (CHANGELOG 2026-09-10). The overview docs are stale.
- `07-security-and-auth.md` still lists `POST /forgot-password` (link) and describes `set-password` as the activation or reset path. `05-api-reference.md` still documents the link reset. Both were superseded on 2026-08-18. With invites now OTP-based and the link reset removed, what still issues tokens for `POST /auth/set-password`? It may be dead code.
- `OtpCode`'s doc comment still calls it the "second option" next to the link-based token. Stale after 2026-08-18.
- `07-security-and-auth.md` says change-password "revokes other sessions". Source (`ChangePassword` calls `user.EndAllSessions()` and revokes all sessions) ends **every** session, including the caller's, which matches `05` ("force re-login"). The `07` wording is stale.
- The mobile docs say logout calls `AuthRepository.logout(refreshToken)` and revokes the refresh token server-side; the API's `POST /auth/logout` takes no body and ends the session from the bearer token. Probably the same effect; the wording could not be confirmed.

## Source docs

- `gma-api/docs/07-security-and-auth.md` — token model, per-platform sessions, roles, review account
- `gma-api/docs/05-api-reference.md` — "Identity — Auth" section, request and response shapes
- `gma-api/docs/04-modules.md` — Identity section (still describes the pre-split shape)
- `gma-api/docs/01-overview.md` — platform module table
- `gma-api/docs/CHANGELOG.md` — entries dated 2026-11-10, 2026-09-10, 2026-08-22, 2026-08-18, 2026-08-04
- `gma-api/src/Modules/GMA.Modules.Identity/Auth/` — Auth features, domain (`OtpCode`, `OneTimeToken`, `RefreshToken`), `AuthDbContext`
- `gma-api/src/Modules/GMA.Modules.Identity/Domain/User.cs`, `SessionPlatform.cs` — session buckets
- `gma_mobile/docs/features/auth.md` — mobile auth slice
- `gma_mobile/docs/06-security-and-auth.md` — mobile token storage, RBAC, biometrics, logout

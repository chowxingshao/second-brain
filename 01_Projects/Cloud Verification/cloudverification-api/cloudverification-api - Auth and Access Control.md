---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, api, auth, security]
---

# cloudverification-api - Auth and Access Control

How `cloudverification-api` authenticates callers and decides, on every request, whether they may continue: the four login surfaces, tokens and claims, the live access check, sessions, force logout, password handling, the encryption of tenant credentials, and the reviewer account.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-api - Mobile Login Flow]] · [[cloudverification-api - Data Model]] · [[cloudverification-api - Architecture]] · [[cloudverification-api - API Reference]]

Last checked against source: 2026-11-13

## Model at a glance

- **Self-issued JWT.** The API signs its own tokens with one symmetric key (`Jwt:Key`, HS256). No external identity provider.
- **Four login surfaces**, one per kind of caller, each with its own controller and service.
- **Authentication is not the gate.** A valid token is only the start: a custom middleware re-checks live status in the database on every request.
- **Authorization by role is almost absent.** One endpoint checks a role. See [[#Authorization gaps]].
- Claims are read through `IPrincipalClaimsService`, never from `HttpContext` directly.

## Login surfaces

| Surface | Route | Identity table | Password checked | Token lifetime | Role claim | Refresh token |
| --- | --- | --- | --- | --- | --- | --- |
| Mobile | `POST /api/mobile/auth/login` | `User` | yes | 10 minutes | `User` | yes, 1 day |
| Salesman app | `POST /api/salesmanApp/auth/Salesman-login` | `User` | **no** | 360 days | none | no |
| Staff | `POST /api/staff/auth/login` | `Staff` | yes | 8 hours | `Admin` | no |
| Website | `POST /api/website/auth/login` | `Company` | yes | 8 hours | `Company` | no |

Eight hours is the default in `TokenService.GenerateJwtToken` when no expiry is passed.

### Staff login

`StaffAuthenticationService.LoginAsync`:

1. Find staff by email. Not found or wrong password: 401 "Invalid credentials" for both.
2. If the request carries an `FcmToken`, store it on the staff row. This is how the admin app registers for "new device pending" pushes.
3. Issue a token with email, `StaffCode`, name and role `Admin`.

Response: `StaffCode`, `StaffName`, `StaffEmail`, `RoleCode`, `Token`. `RoleCode` is informational; nothing in the API reads it.

### Website login

`WebsiteAuthenticationService.LoginAsync`, for the customer portal:

1. Find every company with that `CompanyEmail`. None: 401.
2. Verify the password against the **first** company found. If several companies share an email but have different passwords, only the first one's password works.
3. One company: select it. Several: without `CompanyCode` in the request, return `RequiresCompanySelection` with the list; with it, select that one.
4. The selected company must be `Active`, otherwise 401.
5. Issue a token with `CompanyCode`, name, email and role `Company`.

Response: the company, the token, and the **decrypted tenant database credentials** including the password.

### Mobile and salesman login

Long enough to have their own note: [[cloudverification-api - Mobile Login Flow]].

## Tokens

| Token | Format | Where it is checked |
| --- | --- | --- |
| Access | JWT, HS256, signed with `Jwt:Key` | Standard JWT bearer handler, then `AuthenticationMiddleware` |
| Refresh (mobile only) | 32 random bytes, URL-safe base64 | Looked up by SHA-256 hash in `UserSession` |

Validation settings, identical in `Program.cs` and `TokenService.ValidateJwtToken`:

- Signature and lifetime are validated. Clock skew is zero.
- **Issuer and audience are not validated.** `Jwt:Issuer` is written into tokens; `Jwt:Audience` exists in config and is unused.

Refresh tokens are stored hashed. The plain value is returned once, at login. Comparison is constant-time.

### Claims

Defined in `Models/JwtClaims.cs`.

| Claim | Mobile | Salesman | Staff | Website |
| --- | --- | --- | --- | --- |
| Email (`ClaimTypes.Email`) | yes | yes | yes | yes |
| Role (`ClaimTypes.Role`) | `User` | - | `Admin` | `Company` |
| Name (`ClaimTypes.Name`) | - | - | yes | yes |
| `UserCode` | yes | yes | - | - |
| `CompanyCode` | yes | yes | - | yes |
| `ApplicationCode` | yes | yes | - | - |
| `UserSessionCode` | yes | - | - | - |
| `DeviceCode` | yes | yes | - | - |
| `StaffCode` | - | - | yes | - |
| `GoogleMapsApiKey`, `GoogleMapsMapId` | yes | - | - | - |

- `DeviceCode` holds the device **id** the app sent, not the `DLK-` code.
- The Google Maps key and map id of the company travel inside the mobile token, readable by anyone who decodes it.
- `IPrincipalClaimsService` also accepts the older claim names `UserEmail`, `UserRole` and `SessionCode`.

The mobile access token is also what the apps present to the other Greenstem backends. That is an inference: the audit log viewer in this repo decodes these claims out of the request logs of `WarehouseBackend` and `SparepartsManagementBackend`.

## Per-request access check

`AuthenticationMiddleware` (`Services/Middleware/`) runs after `UseAuthentication` and before `UseAuthorization`.

```
request
  ├─ path starts with /api/mobile/auth or /api/salesmanApp/auth ──> skip, continue
  ├─ no "Authorization: Bearer" header ──> continue ([Authorize] decides later)
  └─ bearer token present
       ├─ invalid or expired ──> 401 "Invalid token." / "Token expired."
       └─ valid ──> AccessValidationService.ValidateAsync(principal)
                      ├─ no role claim ──> allow
                      ├─ Admin ──> allow
                      ├─ Company ──> company exists and is Active
                      └─ User ──> session checks, then the full chain below
```

Denials are written directly as `{ "success": false, "message": "..." }`, not in the standard envelope.

### The chain for a mobile user

`ValidateMobileUserAsync`, then `ValidateUserCompanySubscriptionAndDeviceAsync`. First failure wins.

| # | Check | On failure |
| --- | --- | --- |
| 1 | Token has email, session code, company code and application code | 401 |
| 2 | Session exists | 401 "Session not found" |
| 3 | Session is not revoked | 401 "Session has been ended" |
| 4 | Session email equals token email | 401, logged as a mismatch |
| 5 | Session company and application equal the token's | 401, logged as a mismatch |
| 6 | User exists | 401 |
| 7 | User is `Active` | 403 |
| 8 | Company exists | 401 |
| 9 | Company is `Active` | 403 |
| 10 | The user is a member of the company | 403 |
| 11 | That membership is `Active` | 403 |
| 12 | The member has at least one assigned subscription | 403 |
| 13 | At least one assigned subscription is valid for this application (the app itself or one of its modules, `Active`, not expired) | 403 |
| 14 | The session's device has an `Active` device row under one of those subscriptions | 403 |

Consequences:

- Every authenticated mobile request costs seven database queries before the controller runs.
- Access ends on the next request after any status change. No token blacklist is needed.
- The check does **not** look at refresh-token expiry. An access token minted just before expiry works until it expires itself, ten minutes later.

The same chain, from step 6 on, is reused with explicit arguments by the refresh endpoint and by the salesman status check.

### What skips the check

- Everything under `/api/mobile/auth` and `/api/salesmanApp/auth`, so login is reachable without a session.
- Staff tokens (`Admin`): no check that the staff row still exists.
- Tokens with no role claim, which is every salesman token. The comment in the code says this is so staff tokens are not broken, but staff tokens do carry a role.

## Sessions

One `UserSession` row per mobile login. Fields are in [[cloudverification-api - Data Model#UserSession]].

- Created at the end of a successful login or company switch.
- Bound to one user, company, application and device.
- Expires one day after creation. Refresh does not move the expiry.
- "Active" everywhere in the code means `RevokedDateTime == null`. Expiry alone does not make a session inactive.

A session is revoked, with a reason string, when:

| Trigger | Reason recorded |
| --- | --- |
| Logout | `User logged out` |
| Refresh attempted after expiry | `Refresh token expired` |
| Access validation fails on refresh | `Access validation failed on refresh: ...` |
| Company switch | `Switched company to COMP-n` |
| Login with `ForceLogin` from another device | `Force-kicked by login from device ...` |
| Login with `ForceLogin`, same device | `Re-login from same device` |
| Status change or deletion | see force logout below |

`UserSessionController` exposes sessions read-only (paged list and by code) for the admin app.

## Force logout

`ForceLogoutService` ends sessions when something they depend on stops being valid. It revokes the session rows, then sends an FCM data message so the app logs out at once instead of on its next request.

**Rule**: only a change from `Active` to anything else triggers it. Deletions always trigger it.

| Event | Sessions ended | Called from |
| --- | --- | --- |
| User status change or delete | all of that user's | `UserController` |
| Company status change or delete | all under that company | `CompanyController` |
| Membership status change | that user's sessions in that company | `UserCompanyController` |
| Subscription status change or delete | that company's sessions for the app, its modules, or its parent | `CompanySubscriptionController` |
| Device status change | sessions on that device for the subscription's app family | `DeviceService.UpdateStatusAsync` |
| Device delete | same | `DeviceController` |

The push payload:

- Title `Session Ended`, with a body naming the cause.
- Data: `action = force_logout`, `reason`, `source` (for example `device_status_changed`, `company_deleted`).
- Tokens are sent in chunks of 500, the FCM multicast limit. A push failure is logged and does not undo the revocation.

Gaps:

- `PUT /api/Device/{code}` maps `Status` from the update DTO and saves without calling the service. Use `PUT /api/Device/{code}/status` to change a device's status.
- The `multiple` update and delete endpoints do not call force logout.
- Removing a user from a company (`DELETE /api/User/{userCode}/company/{companyCode}`) does not call it either. The access check still denies that user's next request.

## Passwords

- All three identity tables store a hash and a salt in separate columns.
- Hashing is Argon2 through `Isopoh.Cryptography.Argon2`: time cost 4, memory 64 MB, 4 lanes, threads equal to the processor count, 32-byte hash, 16-byte random salt, both base64.
- Verification recomputes the hash and compares in constant time.
- The code comment says Argon2id. The configured type is the library's data-independent one, which is Argon2i.
- `PasswordService` writes the salt and the hash to the console on every hash.

Cost matters here: each verification allocates 64 MB and uses every core. One mobile login runs at least one, and tenant validation runs another. `POST /api/mobile/auth/vb6-hashing` was put behind `[Authorize]` in September 2026 because an anonymous caller could exhaust the server with it. Three unmerged branches work on login cost and resilience.

### Forgot and reset

`AuthenticationController` at `/api/auth`, all anonymous. Each request names a `Role`, which selects the table: `Admin` is staff, `Company` is company, `User` is user. The default is `Admin`.

1. `POST forgot-password` - if the email exists, generate an OTP and email it. Always answers "If this email is registered, an OTP has been sent."
2. `POST verify-otp` - marks the OTP as verified.
3. `POST reset-password` - requires a verified OTP, sets the new password (minimum 8 characters), consumes the OTP, emails a confirmation.

`POST change-password` takes email, role, current password and the new one twice. It needs no token, only the current password.

**OTP store** (`OtpService`, the one singleton):

- 6 digits from `Random.Shared`, hashed with SHA-256, valid 10 minutes.
- Held in a static in-process dictionary keyed by email and purpose.
- No limit on verification attempts and no rate limit on requests.
- Lost on restart; not shared if the API ever runs as more than one instance.

Resetting a password does not revoke existing sessions.

## Encryption of tenant credentials

`EncryptionService` protects the four database columns on `Company`.

- AES-256-GCM. A fresh 12-byte nonce per value, 16-byte tag. Stored as base64 of nonce, ciphertext, tag.
- The key is the SHA-256 of `SecureKey` from configuration.
- Tampered or wrongly keyed values throw on decrypt.

Where values are encrypted: company create and update. Where they are decrypted: tenant validation at login, `TestDbConnection`, and the mobile and website login responses.

Two things follow:

- **`SecureKey` is the master secret.** Anyone with it and a database dump can read every customer's database credentials. It is committed in `appsettings.json`.
- Changing `SecureKey` makes every stored credential undecryptable. Rotating it needs a re-encryption pass.

`CompanyReadDto` returns `DatabaseServer`, `DatabaseName` and `DatabaseUsername` as stored, which is the ciphertext. It never returns the password column. A comment in the DTO says these should not be exposed.

The service also has passphrase-based constructors (PBKDF2, SHA-512, 600,000 iterations) that nothing calls.

## Reviewer account

A fixed demo account for app-store review, configured under `ReviewerAccount`.

- Checked **first** in mobile and salesman login, before any database lookup. It matches when the email equals the configured one and the password verifies against the configured hash and salt.
- Mobile: creates a real session, issues a 1-hour token with role `User`, and returns the configured user profile, company, database credentials and a canned module list (seven `WMA-` modules).
- Salesman: issues a 10-minute token. `Salesman-check-status` returns true for this email without checking anything.
- No device approval, no company or subscription lookup, no tenant validation.

Unless a real `User` row exists with the reviewer's email, the reviewer token fails the per-request check on this API ("User not found") and its refresh fails the same way. Whether such a row exists is a data question the repo cannot answer.

The reviewer's database credentials sit in `appsettings.json` in plain text, not encrypted like a company's.

## Authorization gaps

What the code does today, stated plainly. See also the list in [[cloudverification-api#Possible issues]].

- `[Authorize]` appears on 11 controllers, plus the `vb6-hashing` action, and means "any valid token".
- `[Authorize(Roles = "Admin")]` appears once, on `GET /api/Application/paged`.
- Nothing scopes a `Company` token to its own company. `GetCompanyFullDetailsByCode` without a parameter reads the code from the token, but the variant with `{companyCode}` in the path accepts any code.
- Seven controllers have no `[Authorize]`: the six under `/api/bluetooth-printer` and `NotificationController`.
- The password endpoints under `/api/auth` are anonymous by design.

Since all tokens share one signing key and neither issuer nor audience is checked, a token from any surface is accepted everywhere a token is required.

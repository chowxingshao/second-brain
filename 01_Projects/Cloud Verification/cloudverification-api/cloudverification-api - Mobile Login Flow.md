---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, api, auth, mobile]
---

# cloudverification-api - Mobile Login Flow

What happens when a mobile app logs in to `cloudverification-api`: the single `login` call and its step flags, device registration and approval, the one-session rule, validation against the customer's own database, then refresh, company switching, logout and the salesman app's variant.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-api - Auth and Access Control]] · [[cloudverification-api - Data Model]] · [[cloudverification-api - API Reference]]

Last checked against source: 2026-11-13

Code: `Controllers/AuthenticationController/MobileAuthenticationController.cs`, `Services/AuthenticationService/MobileAuthenticationService/` (`MobileAuthenticationService` orchestrates, `MobileAuthHelperService` holds the steps).

## The idea

The app calls **one endpoint repeatedly**. Each call either succeeds or returns a flag saying what the user must do next. The app shows the matching screen, then calls again with more information.

`POST /api/mobile/auth/login`

| Request field | Required | Purpose |
| --- | --- | --- |
| `Email`, `Password` | yes | credentials |
| `ApplicationCode` | yes | the **parent** app the user is opening, for example `WMA` |
| `DeviceId` | yes | the device's identifier |
| `CompanyCode` | no | sent after the user picks a company |
| `DeviceRemarks` | no | a friendly device name, sent when the device is new |
| `FcmToken` | no | where to push to this session |
| `ForceLogin` | no | sent after the user agrees to end their other session |

### Step flags

All four come back as HTTP 200 with only the flag set. No token is issued.

| Flag | Meaning | What the app does |
| --- | --- | --- |
| `RequiresCompanySelection` | The user is eligible under more than one company. `AvailableCompanies` lists them | Show a picker, call again with `CompanyCode` |
| `RequiresDeviceRemarks` | This device is new for this company and no name was sent | Ask for a device name, call again with `DeviceRemarks` |
| `RequiresForceLogin` | The user has an unrevoked session on a different device | Ask to confirm, call again with `ForceLogin = true` |
| `RequiresDeviceApproval` | The device exists but no row for it is `Active` yet | Show "waiting for approval" and retry later |

The class comment on the controller describes separate `/select-company` and `/register-device` endpoints. They do not exist; only the single-call form was built.

## Login, step by step

`MobileAuthenticationService.LoginAsync`:

**0. Reviewer bypass.** If the credentials match the configured reviewer account, return a canned success. See [[cloudverification-api - Auth and Access Control#Reviewer account]].

**1. Credentials.** Load the user by email. Unknown email: 404 "No account found for the provided email." Wrong password: 401 "Invalid credentials." The two cases are distinguishable, so the endpoint reveals which emails are registered.

**2. Eligible companies.** From the user's full detail (companies, memberships, subscriptions), keep each company where:

- the user is `Active`, the company is `Active`, the membership is `Active`, and
- the member holds a subscription that is `Active`, not expired, and is for `ApplicationCode` itself or for a module whose parent is `ApplicationCode`.

None: 401 "No active subscription found for application '...'."

**3. Target company.**

- `CompanyCode` sent: it must be in the eligible list, else 404.
- Not sent and exactly one eligible: use it.
- Not sent and several: return `RequiresCompanySelection`.

**4. Devices.** `ResolveOrCreateDevicesForParentAppAsync`:

- Find the company's valid subscriptions to the app's **modules**. If there are none, fall back to the direct subscription to the app.
- If any of those subscriptions has no device row for this `DeviceId`, the device is new. New and no `DeviceRemarks`: return `RequiresDeviceRemarks`.
- Create a `Pending` device row for each subscription that lacks one. For each row created:
  - email the user "New Device Registered to Your Account" (fire-and-forget), and
  - push "New Device Pending Approval" to every staff member with an FCM token.

A new phone on a seven-module app therefore creates seven pending rows, seven emails and seven staff pushes in one request.

**5. Session policy.**

- With `ForceLogin`: revoke every unrevoked session of this user in this company and application, pushing `force_logout` to each one that has an FCM token. Also revoke any session on this device. Set the device's `CurrentUseBy` to this user.
- Without it: if this user has an unrevoked session on a **different** device in this company and application, return `RequiresForceLogin`.

**6. Device approval.** If none of the device rows from step 4 is `Active`, return `RequiresDeviceApproval`.

**7. Tenant database validation.** See the next section. Any failure is a 401.

**8. Session.** Create the `UserSession`: a random refresh token (stored as a hash), expiry one day ahead, the FCM token.

**9. Bookkeeping.** Set the user's `LastActiveDateTime`.

**10. Modules.** `AvailableModules` lists each module the user can open: parent is `ApplicationCode`, the subscription is `Active` and not expired, **and this device is `Active` for that module's subscription**. Approving a device for some modules and not others is how staff limit what one phone can do.

**11. Response.** A 10-minute access token, the refresh token, `SessionCode`, the user and company profile, `AvailableModules`, and the tenant database details.

### Order matters

The session check (step 5) runs before the approval check (step 6). A user on a not-yet-approved second device is asked to force-logout their first device before being told to wait for approval. With `ForceLogin` set, the first device's session is ended even though the second device cannot log in yet.

## Tenant database validation

The last gate, in `DatabaseValidationService.DatabaseValidation`. It proves that the customer's own system agrees this user and this cloud company record belong together.

Preconditions: the membership row exists and has a `DatabaseValidation` value. Otherwise 401 "Missing Database Validation Key / UserCompany set up not complete".

1. Decrypt the company's server, database name, username and password.
2. Open a connection to that database. **If the connection cannot be opened, validation returns without error and login continues.** The check is skipped, not failed.
3. `Mobile_User_tbl` must contain a row whose `Mobile User` equals the user's email. Otherwise 401 "UserEmail not found in server".
4. `Mobile_Conn_tbl` must contain a row whose `Mobile CompanyCode` equals the company's `CompanyCodeReference` and whose `Mobile DDNS` equals the decrypted server. Its `Mobile DBValidation` value must be present. Otherwise 401 "VB6 setup not complete, set up again".
5. Compute Argon2 over `CompanyCodeReference + "-" + server`, salted with the membership's `DatabaseValidation`, and compare with the stored `Mobile DBValidation`. Mismatch: 401 "Database validation failed".

### How the stored hash gets there

- At onboarding, `UserService.OnboardUserAsync` sets the membership's `DatabaseValidation` to the first 10 bytes of the **company's** password salt, base64-encoded. Every member of a company gets the same value.
- Staff call `POST /api/mobile/auth/vb6-hashing?CompanyCode=...&SecurityKey=...&DDNS=...`. It returns the Argon2 hash of `CompanyCode + "-" + DDNS` salted with `SecurityKey`. Here `CompanyCode` is the VB6 reference code and `SecurityKey` is that 10-byte value.
- The hash is then entered into the customer's `Mobile_Conn_tbl` by hand, on the VB6 side.

Consequences:

- Changing a company's password changes its salt for **future** members only. Existing members keep the old value, so a company can end up with members who validate against different hashes.
- Changing the company's database server address invalidates the hash, since the server is part of the hashed text.
- The endpoint writes the salt, the raw key and the hash to the console.

## What the app receives

On success, `MobileLoginResponseDto` carries:

- `AccessToken` (10 minutes), `RefreshToken` (1 day), `SessionCode`
- `UserCode`, `UserName`, `UserEmail`, `UserContactNo`, `UserProfileImage`
- `CompanyCode`, `CompanyName`, `ApplicationCode`
- `AvailableModules` - omitted when empty
- `DatabaseCredential` - server, database, username, **password** and port of the customer's database, decrypted
- `ConnectionString` - built from the **encrypted** column values, so not usable as it stands

The design is that the app, or the backend it talks to, connects to the customer's database with these details. Every logged-in device therefore holds that database's credentials.

## Refresh

`POST /api/mobile/auth/refresh-token` with `{ RefreshToken }`.

1. Find the session by the token's hash. Not found: 401.
2. Revoked: 401 "Session has been ended."
3. Past expiry: revoke the session and return 401 "Refresh token has expired."
4. Re-run the access chain (user, company, membership, subscription, device). On failure, revoke the session and return 401 with the reason.
5. Issue a new 10-minute access token with the same claims, refreshed from the database.

**The refresh token is returned unchanged and the expiry does not move.** A session lives at most one day from login; after that the user logs in again with a password. The controller's comment describes rotation, which the code does not do.

## Switch company

`POST /api/mobile/auth/switch-company` with `{ RefreshToken, TargetCompanyCode?, ForceLogin? }`. Identity, application, device and FCM token all come from the session, never from the request.

**Without `TargetCompanyCode`**: returns the picker list. One entry per eligible company with `CompanyCode`, `CompanyName`, `CompanyLogo`, `IsCurrentCompany` and `RequiresDeviceApproval` (true when this device has no `Active` row under that company's subscriptions for the app). This path does not check that the session is unrevoked or unexpired.

**With it**: the same steps as login without the password:

1. Validate the session (not revoked, not expired).
2. The target must be in the user's eligible list, else 401.
3. Resolve or create devices in the target company, reusing the device's existing remarks. No active device: `RequiresDeviceApproval`, and the pending rows and notifications have already been created.
4. Session policy for the target company, honouring `ForceLogin`.
5. Tenant database validation against the target company.
6. Revoke the current session with reason `Switched company to ...` and create a new one.
7. Return the same shape as login, with a new access token and a **new** refresh token.

Here the device approval check runs before the session policy, the reverse of login.

## Logout

`POST /api/mobile/auth/logout` with `{ RefreshToken }`.

- Session not found: 404. Already revoked: 400.
- Revokes the session with reason `User logged out`.
- Then sets the device's `CurrentUseBy` to the user who just logged out. If no device row has that `DeviceId`, the call returns 401 even though the session was revoked.

Logout needs only the refresh token, not the access token.

## Salesman app variant

`POST /api/salesmanApp/auth/Salesman-login`, handled by `MobileAuthenticationService.SalesmanAppAuth`. Request: `CompanyCode`, `ApplicationCode` (default `SMA`), `DeviceId`, `UserEmail`, `Password`.

Differences from mobile login:

| Aspect | Mobile | Salesman |
| --- | --- | --- |
| Password | verified | **not verified**; only used to detect the reviewer account |
| Company | may be chosen later | `CompanyCode` must be sent; an unset code with several companies fails |
| Device remarks | asked from the user | the user's email is used as the remarks |
| Step flags | four | none; pending device is a 401 |
| Session policy | one session per user | none; no `UserSession` is created |
| Tenant validation | required, failure is 401 | skipped with a warning when the membership has no key or the check cannot run |
| Token | 10 minutes, role `User` | **360 days**, no role claim |
| Response | full profile and database details | `SalesmanJWTToken` and `isOffline` |

Because the token is long-lived and skips the per-request check, the app is expected to poll:

`POST /api/salesmanApp/auth/Salesman-check-status` (no body, bearer token). It reads email, company, application and device from the token and returns `true` or `false` from the same user, company, membership, subscription and device chain. The reviewer email always gets `true`.

`isOffline` comes from the membership row and is toggled by `PUT /api/UserCompany/{code}/isOffline`.

Whether skipping the password is intended is an open question recorded in [[cloudverification-api#Open questions]].

## Messages a user can see

Useful when a support case quotes one.

| Message | Cause |
| --- | --- |
| No account found for the provided email. | Unknown email |
| Invalid credentials. | Wrong password |
| No active subscription found for application '...'. | No eligible company |
| Company '...' not found or has no active subscription. | `CompanyCode` not in the eligible list |
| Missing Database Validation Key / UserCompany set up not complete | Membership has no validation key |
| UserEmail not found in server | Email missing from the customer's `Mobile_User_tbl` |
| VB6 setup not complete, set up again | No matching row or empty hash in `Mobile_Conn_tbl` |
| Database validation failed | Hash mismatch |
| Access denied. Your device is not active for this subscription. | Device row not `Active`, from the per-request check |
| Session has been ended. Please log in again. | Session revoked |
| Refresh token has expired. Please log in again. | More than one day since login |

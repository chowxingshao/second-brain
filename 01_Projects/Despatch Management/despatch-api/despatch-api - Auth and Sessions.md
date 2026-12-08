---
created: 2026-11-14
updated: 2026-12-08
status: active
tags: [despatch, despatch-api, authentication, cloud-verification]
---

# despatch-api - Auth and Sessions

despatch-api forwards every login to [[Cloud Verification]], then keeps the returned tenant-database credential in memory under a random **session id** that the client sends back on every request. Phones and the website sign in through different Cloud Verification endpoints:

- **Phones** (dispatchers, role `User`) use `mobile/auth/login`. The phone holds the access and refresh tokens; an expired access token is refreshed with a `409` retry.
- **The website** (company accounts, role `Company`) uses `web/auth/company/login` as a **key caller** (`X-Client-Key`). The backend keeps the access token, its expiry and the refresh token in the session and refreshes them itself. The browser holds only the session id.

despatch-api validates Cloud Verification's JWTs itself, with a symmetric key it shares with Cloud Verification.

Related: [[despatch-api]] · [[despatch-api - Architecture]] · [[Despatch Management - Cloud Verification Integration]] · [[cloudverification-api - Authentication#Mobile login]] · [[cloudverification-api - Authentication#Key callers (X-Client-Key)]] · [[Cloud Verification - Decisions]] · [[despatch-mobile Feature - Auth]] · [[despatch-web - Auth and Customer Access]]

Last checked against source: 2026-12-08, commit `aee87f9`. The website sign-in changed on 2026-11-27 (`a61e010`, `4c11514`, `5654eb5`); the phone path did not.

Source: [AuthController](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Controllers/AuthController.cs) · [AuthenticationMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) · [CompanySessionTokens](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/CompanySessionService/CompanySessionTokens.cs) · [CloudVerificationWebAuthClient](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/WebAuthClient/CloudVerificationWebAuthClient.cs) · [UserMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/Middleware/UserMiddleware.cs) · [CompanyMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/Middleware/CompanyMiddleware.cs) · [ConnectionSessionService](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [ConnectionSession](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Models/ConnectionSession.cs) · [TokenService](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/TokenService/TokenService.cs) · [Program.cs](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Program.cs) · [app-pool-env.example.txt](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/app-pool-env.example.txt)

## Endpoints (`api/auth`, no auth required)

| Route | Calls Cloud Verification | Notes |
| --- | --- | --- |
| `POST mobile-login` | `mobile/auth/login` | `ApplicationCode` defaults to `DPA` |
| `POST mobile-auto-login` | `mobile/auth/refresh-token` | Headers `X-Session-Id`, `X-Refresh-Token` |
| `POST mobile-logout` | `mobile/auth/logout` | Headers `X-Session-Id`, `X-Refresh-Token`; removes the session |
| `POST company-login` | `web/auth/company/login` with `X-Client-Key` | Company accounts of the website. Replaced `website-login` |
| `POST company-logout` | `web/auth/logout` with `X-Client-Key` and `X-Requested-With: cv-web` | Header `X-Session-Id`; always succeeds locally |
| `POST forget-password`, `verify-otp`, `reset-password` | `auth/...` | Passed through with Cloud Verification's status code |

`website-login` and its DTOs were removed in `5654eb5`. The rebuilt Cloud Verification API no longer has `website/auth/login`.

## Mobile login

1. Forward the request. If Cloud Verification asks for a step (`RequiresCompanySelection`, `RequiresDeviceRemarks`, `RequiresForceLogin`, `RequiresDeviceApproval`), return its response unchanged; the phone resends with the answer.
2. On full success, `DatabaseCredential` must be present (exception otherwise).
3. `CreateSession(credential)` stores it under a new GUID session id. The session has no web tokens.
4. **Ensure dispatcher:** if no `Dispatcher` row has the user's email, insert one (code = user code, name, email, contact). A failure is only logged; login still succeeds.
5. Return `{ sessionId, accessToken, refreshToken, user }`. `user` has code, name, email, contact, profile image, company code and name, and application code. The database credential is never returned.

## Mobile auto login

Refreshes the access token with the refresh token, then checks the session is still alive. It returns `{ sessionId, accessToken, refreshToken }`, keeping the old refresh token when Cloud Verification does not rotate it (mobile refresh never rotates). A refresh failure removes the session (`401`). If Cloud Verification is unreachable, it returns `502`. It does not check that the refresh token belongs to the same user as the session.

## Company login (website)

`POST api/auth/company-login` with `{ email, password, companyCode? }`. The web-auth client sends `X-Client-Key` from the setting `CloudVerification:ClientKey`; if that setting is blank it throws before calling anything.

1. Call `web/auth/company/login` as a key caller. No `rememberMe` is sent.
2. An error, or `requiresCompanySelection` with `availableCompanies` (`{ companyCode, companyName, companyLogo }`), passes through unchanged. The browser re-posts with the chosen `companyCode`.
3. On success the reply must carry `DatabaseCredential`, `RefreshToken`, `AccessTokenExpiresAt` and `Me`. If any is missing, Cloud Verification did not treat Despatch as a key caller, and the endpoint throws ("Check CloudVerification:ClientKey against WebSession:ServerClientKeys").
4. Create a session holding the credential plus `CompanyWebTokens(accessToken, accessTokenExpiresAt, refreshToken)`.
5. Return `{ sessionId, company: { companyCode, companyName, email, googleMapsApiKey, googleMapsMapID } }`. The Maps values are not kept in the session; the browser gets them once, here. No token reaches the browser.

Because no `rememberMe` is sent, Cloud Verification ends the sign-in **12 hours** after login (`WebSession:SessionHours`), however active the user is. The next refresh after that gets `401` and the Despatch session is removed.

## Company logout

`POST api/auth/company-logout` with `X-Session-Id`. If the session has web tokens, call `web/auth/logout` with its refresh token (a failure is logged and ignored). Remove the session. Always `200 "Signed out"`.

## Every other request

Paths outside `/api/auth` and `/swagger` run, in order:

1. **`AuthenticationMiddleware`** looks up the session named by `X-Session-Id` (unknown or idle more than 8 hours counts as none).
   - **Session with web tokens (website):** get the access token from `CompanySessionTokens` (below) and write it into the request's `Authorization` header, replacing anything the browser sent. Session ended → `401 "Session expired. Please log in again."`; Cloud Verification unavailable → `502 "Sign-in service unavailable. Please try again."`.
   - **Otherwise (phones):** needs `Authorization: Bearer <token>` (`401 "Missing access token."`) and a live session (`401 "Missing or expired session. Please log in again."`).
   - Then it validates the JWT **signature** with `Jwt:Key`, ignoring expiry, and reads the role claim (`401` without one).
2. Role `User` (phone) → **`UserMiddleware`**:
   - Token valid: continue.
   - Token invalid but not expired: `401`.
   - Expired with no `X-Refresh-Token` header: `401 "Access token expired"`.
   - Expired with one: call Cloud Verification `mobile/auth/refresh-token`. On success, reply **`409`** with header `X-New-Access-Token` and stop; the phone retries with the new token. On failure, remove the session and return `401 "Session expired"`.
3. Role `Company` (website) → **`CompanyMiddleware`**: an expired token is `401 "Session expired. Please log in again."`. In practice the token is never expired here, because step 1 refreshed it.
4. ASP.NET Core JWT bearer authentication then validates the token again for `[Authorize]`.

Only the new **access** token is returned on a mobile refresh; Cloud Verification returns the same refresh token anyway.

## Website token refresh

Class `CompanySessionTokens`, called from `AuthenticationMiddleware`.


1. If the access token has more than **60 seconds** left, use it.
2. Otherwise take the session's `RefreshLock` (a `SemaphoreSlim`, one per session) and check again: another request may have refreshed while this one waited.
3. Call `web/auth/refresh` with `{ refreshToken }`, `X-Client-Key` and `X-Requested-With: cv-web`.
   - Success: replace the session's tokens. Keep the current refresh token when the reply has none (Cloud Verification already rotated it for a concurrent request).
   - `401`: remove the session; the request gets `401`.
   - Any other failure, or no answer: log it, keep the session, answer `502`.

Cloud Verification rotates the web refresh token on every refresh and revokes the whole sign-in if a replaced token is presented again more than 30 seconds later. The per-session lock keeps Despatch from tripping that check.

## Sessions

- `ConcurrentDictionary<sessionId, ConnectionSession>`, a singleton in memory. A session holds `DatabaseCredential`, `CreatedAt`, `LastAccessedAt`, and for website sign-ins `WebTokens` and a `RefreshLock`.
- **8-hour sliding timeout**, checked on every request. An expired session is removed and the client must log in again.
- Lost on API restart (every signed-in user signs in again). Cannot be shared across instances.
- For phones, the session id alone picks the tenant database; the JWT's company claim is not compared with the session's database. For the website, the token comes from the session, so the two always match.

## Settings

| Setting | Use |
| --- | --- |
| `CloudVerification:BaseUrl` | Cloud Verification API, ending in `/api/`. `appsettings.json` holds preprod |
| `CloudVerification:ClientKey` | Sent as `X-Client-Key`. Must equal `WebSession:ServerClientKeys:0` on the Cloud Verification API of the same environment |
| `Jwt:Key` | Checks every Cloud Verification token and signs customer-page link tokens. Must equal Cloud Verification's signing key of the same environment. `Issuer` and `Audience` were removed |

`appsettings.json` in git holds the **preprod** values. Production must set all three on the IIS app pool (`CloudVerification__BaseUrl`, `CloudVerification__ClientKey`, `Jwt__Key`), or it signs in against preprod with preprod's keys. `app-pool-env.example.txt` lists the names.

## Claims used

`UserCode` (dispatcher code), `CompanyCode`, `Role`, `ApplicationCode`, `UserSessionCode`, `DeviceCode`, `StaffCode`, and on phone tokens the company's **`GoogleMapsApiKey`** and `GoogleMapsMapId`. A JWT is only signed, not encrypted, so a dispatcher can read the company's Maps key from their own token. The website gets the same key in the login reply; it is a browser key.

## Security findings

1. **Preprod keys are committed.** `Jwt:Key` (`d7b87be`, the preprod Cloud Verification signing key; committing it was a deliberate choice) and `CloudVerification:ClientKey` (`417b4d5`) are in `appsettings.json`. With the signing key, anyone who can read the repository can mint tokens that preprod Cloud Verification accepts. With the client key plus a company's email and password, they get that company's decrypted tenant database credential. Production values must come from the app pool only.
2. **The key committed before 2026-11-27 is still in git history.** At `ef73391` `Jwt:Key` held the same value as Cloud Verification's key at the time (compared by hash on 2026-11-17). Nothing in the vault records whether that key was rotated.
3. **Phone sessions and tokens are not tied together.** A valid phone token from one company plus a session id from another reaches the second company's database. Session ids are random GUIDs, so this needs a leaked id. Website sessions are not affected.
4. **No authorisation by role** on business endpoints (see each module note). The role only picks the middleware.
5. **The MQTT broker password stays exposed.** The backend's unused MQTT code and its `Mqtt` settings were removed (`8cc1eaf`, `d7b87be`), but the password is in git history and still hard-coded in the website (see [[despatch-web#Possible issues]]).
6. Swagger UI is enabled in Production (not rechecked on 2026-12-08).
7. Production CORS allows `despatch-api` and `despatch-web` on `greenstem.com.my`, and the production settings now use the same hosts (`1092e4a`). The old `onlinestar.com.my` URLs are gone.

## Known quirks

- A refresh refused with a status other than `401` (for example `403` for a missing `X-Requested-With`) answers `502` and keeps the session, so the user sees "service unavailable" on every request until the 8-hour idle timeout. The design spec expected any refused refresh to end the session.

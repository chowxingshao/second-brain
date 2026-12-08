---
created: 2026-11-14
status: active
tags: [despatch, despatch-api, authentication, cloud-verification]
---

# despatch-api - Auth and Sessions

despatch-api forwards every login to [[Cloud Verification]], then keeps the returned customer-database credential in memory under a random **session id** that the client sends back on every request. It validates Cloud Verification's JWTs itself, using a symmetric key it shares with Cloud Verification. Mobile (dispatcher, role `User`) tokens are refreshed by the API with a `409` retry. Website (company, role `Company`) tokens are not refreshed. This follows the company-wide rule in [[Cloud Verification Ecosystem]].

Related: [[despatch-api]] · [[despatch-api - Architecture]] · [[Despatch Management - Cloud Verification Integration]] · [[cloudverification-api - Authentication#Mobile login]] · [[despatch-mobile Feature - Auth]] · [[despatch-web - Auth and Customer Access]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [AuthController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) · [AuthenticationMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) · [UserMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/UserMiddleware.cs) · [CompanyMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/CompanyMiddleware.cs) · [ConnectionSessionService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [TokenService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/TokenService/TokenService.cs) · [JwtClaims](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/JwtClaims.cs) · [Program.cs](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs)

## Endpoints (`api/auth`, no auth required)

| Route | Forwards to Cloud Verification | Notes |
| --- | --- | --- |
| `POST mobile-login` | `mobile/auth/login` | `ApplicationCode` defaults to `DPA` |
| `POST mobile-auto-login` | `mobile/auth/refresh-token` | Headers `X-Session-Id`, `X-Refresh-Token` |
| `POST mobile-logout` | `mobile/auth/logout` | Headers `X-Session-Id`, `X-Refresh-Token`; removes the session |
| `POST website-login` | `website/auth/login` | Company users of the website |
| `POST forget-password`, `verify-otp`, `reset-password` | `auth/...` | Passed through with Cloud Verification's status code |

## Mobile login

1. Forward the request. If Cloud Verification asks for a step (`RequiresCompanySelection`, `RequiresDeviceRemarks`, `RequiresForceLogin`, `RequiresDeviceApproval`), return its response unchanged; the phone resends with the answer.
2. On full success, `DatabaseCredential` must be present (exception otherwise).
3. `CreateSession(credential)` stores it under a new GUID session id.
4. **Ensure dispatcher:** if no `Dispatcher` row has the user's email, insert one (code = user code, name, email, contact). A failure is only logged; login still succeeds.
5. Return `{ sessionId, accessToken, refreshToken, user }`. `user` has code, name, email, contact, profile image, company code and name, and application code. The database credential is never returned.

## Mobile auto login

Refreshes the access token with the refresh token, then checks the session is still alive. It returns `{ sessionId, accessToken, refreshToken }`, keeping the old refresh token when Cloud Verification does not rotate it. A refresh failure removes the session (`401`). If Cloud Verification is unreachable, it returns `502`. It does not check that the refresh token belongs to the same user as the session.

## Website login

Forward to `website/auth/login`. On success with no company choice pending, create a session and return `{ sessionId, token, company }`. Website tokens have no refresh path.

## Every other request

Paths outside `/api/auth` and `/swagger` run, in order:

1. **`AuthenticationMiddleware`**: needs `Authorization: Bearer <token>` (`401 "Missing access token"`) and `X-Session-Id` naming a live session (`401 "Missing or expired session"`). It validates the JWT **signature** with `Jwt:Key`, ignoring expiry, and reads the role claim (`401` without one).
2. Role `User` (phone) → **`UserMiddleware`**:
   - Token valid: continue.
   - Token invalid but not expired: `401`.
   - Expired with no `X-Refresh-Token` header: `401 "Access token expired"`.
   - Expired with one: call Cloud Verification `mobile/auth/refresh-token`. On success, reply **`409`** with header `X-New-Access-Token` and stop; the phone retries with the new token. On failure, remove the session and return `401 "Session expired"`.
3. Role `Company` (website) → **`CompanyMiddleware`**: an expired token is `401 "Session expired. Please log in again."`, with no refresh.
4. ASP.NET Core JWT bearer authentication then validates the token again for `[Authorize]`.

Only the new **access** token is returned on a mobile refresh; a rotated refresh token from Cloud Verification is dropped.

## Sessions

- `ConcurrentDictionary<sessionId, { credential, createdAt, lastAccessedAt }>`, a singleton in memory.
- **8-hour sliding timeout**, checked on every request by `ValidateSession`. An expired session is removed and the client must log in again, even with a valid token.
- Lost on API restart. Cannot be shared across instances.
- The session id alone picks the tenant database. The JWT's company claim is not compared with the session's database.

## Claims used

`UserCode` (dispatcher code), `CompanyCode`, `Role`, `ApplicationCode`, `UserSessionCode`, `DeviceCode`, `StaffCode`, and the company's **`GoogleMapsApiKey`** and `GoogleMapsMapId`. Because a JWT is only signed, not encrypted, any user can read the company's Maps API key from their own token.

## Security findings

1. **Cloud Verification's JWT signing key is committed in this repo.** `Jwt:Key` in `appsettings.json` is the same value as Cloud Verification's own key (compared by hash on 2026-11-17). Anyone with read access to this repository can mint tokens that Cloud Verification and every product trusting that key will accept. Rotate the key in both places and move it out of git.
2. **Session and token are not tied together.** A valid token from one company plus a session id from another reaches the second company's database. Session ids are random GUIDs, so this needs a leaked id, but nothing checks the pairing.
3. **No authorisation by role** on business endpoints (see each module note). The role only picks the refresh middleware.
4. **The MQTT broker password is committed** (see [[despatch-api Module - MQTT]]).
5. Swagger UI is enabled in Production.
6. Production CORS allows only `dispatched-api` and `dispatched-web` on `greenstem.com.my`. The website calls `dispatched-api.greenstem.com.my`, so that matches. `appsettings.Production.json` still names `onlinestar.com.my` hosts for its own URLs (front-end link, upload URL), which look stale.

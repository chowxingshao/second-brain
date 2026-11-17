---
created: 2026-11-16
status: active
tags: [warehouse, warehouse-backend, authentication, cloud-verification]
---

# Warehouse-Application-Backend - Authentication and Tenant Sessions

The warehouse API does not authenticate anyone itself. It forwards login to [[Cloud Verification]], which checks the user, company, subscription and device. On a completed login it receives the tenant's database credential, which it keeps in memory keyed by the access token. Every later request finds its tenant database through that token. Token refresh happens inside a middleware that answers `409` with new tokens in headers. This follows the company-wide rule in [[Cloud Verification Ecosystem]]: an app logs in through its own backend, never directly with Cloud Verification.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend - Architecture]] · [[Cloud Verification Ecosystem - Login Handoffs]] · [[Cloud Verification Ecosystem - Sessions and Refresh]] · [[cloudverification-api - Mobile Login Flow]] · [[warehouse_application Feature - Authentication]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [AuthController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/AuthController.cs) · [Middleware](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/Middleware/Middleware.cs) · [ConnectionSessionService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ConnectionSessionService/ConnectionSessionService.cs) · [BaseController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/BaseController.cs) · [ApiClient](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ApiClient/ApiClient.cs) · [UserActionLogFilter](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Filters/UserActionLogFilter.cs)

## Endpoints

Route prefix `api/Auth`.

| Method and route | Forwards to Cloud Verification | Notes |
| --- | --- | --- |
| `POST mobile-login` | `mobile/auth/login` | Creates the tenant session on full success |
| `POST mobile-logout` | `mobile/auth/logout` with the refresh token | Removes the tenant session |
| `POST forget-password` | `auth/forgot-password` | Passes status code through |
| `POST verify-otp` | `auth/verify-otp` | Passes status code through |
| `POST reset-password` | `auth/reset-password` | Passes status code through |
| `HEAD auto-login` | — | `200` when the middleware lets the token through |

Cloud Verification's base URL is `MobileCloudVerificationUrl:BaseUrl` in `appsettings.json` (the production Cloud Verification host). The typed `HttpClient` has a 30-second timeout and retries transient failures 3 times with 2, 4 and 8 second waits.

## Login

1. The phone posts `MobileLoginRequestDto` (email, password, company, device fields, `ApplicationCode = WMA`) to `mobile-login`.
2. The API forwards it unchanged.
3. If Cloud Verification answers with a step to finish (`RequiresCompanySelection`, `RequiresDeviceRemarks`, `RequiresDeviceApproval` or `RequiresForceLogin`), the API returns Cloud Verification's response **as is** and opens no database. The phone repeats the call with the missing input.
4. On full success, `DatabaseCredential` must be present. `AuthController` does not use the `Execute` helpers, so this and every failure below is an unhandled exception and reaches the phone as a bare `500`. `CreateSession`:
   - builds a connection string and checks `CanConnectAsync` (exception → `500` if the database is unreachable);
   - loads the user's row from `Mobile_User_tbl` where `MobileUser = email` (exception → `500 "User not found"` if missing);
   - reads `Company.[Shelf Qty Control]` into `BinControl`;
   - stores `{ credential, userInfo, createdAt, lastAccessedAt }` in a singleton `ConcurrentDictionary` keyed by the **access token**.
5. The response carries `accessToken`, `refreshToken`, `availableModules` and `user`: Cloud Verification fields (user code, name, email, contact, company code and name, application code) plus warehouse fields (`MobileUser`, `CheckBy`, `GUser_Id`, `ZoneCode`, `BranchCode`, `IssueBy`, `BinControl`). The database credential is **not** returned to the phone.

## Every other request

1. The phone sends `AccessToken` and `RefreshToken` as plain headers. Not `Authorization: Bearer`.
2. `Middleware` skips `/api/Auth/*` except `mobile-logout` and `auto-login`. Elsewhere, both headers are required (`401`).
3. It **reads** the JWT without validating its signature. If `ValidTo` is in the future, the request continues.
4. If it has expired, see [[#Refresh]].
5. `BaseController.CreateDbContext()` looks up the credential by the `AccessToken` header. No session gives `401 "Session expired or invalid"`. Each request gets a fresh `ApplicationDbContext`.

A forged but well-formed JWT with a future expiry passes the middleware. It still cannot reach data, because the session lookup needs a token that was really issued at login.

## Refresh

When the access token has expired:

1. A per-token `SemaphoreSlim` stops several parallel requests from refreshing at once.
2. If another request refreshed this token in the last 30 seconds, the cached new pair is reused.
3. Otherwise it calls Cloud Verification `mobile/auth/refresh-token` with the old access token as `Bearer` and the refresh token in the body.
4. On success, it re-keys the session to the new access token and replies **`409`** with `X-New-Access-Token` and `X-New-Refresh-Token`. The phone stores them and retries.
5. On failure, it replies `401 "Session has been ended. Please log in again."` and removes the session.

Business conflicts also use `409` (`ConflictException` in Packing Check and the Progress Tracker). The phone treats a `409` as a token rotation only when the `x-new-access-token` header is present.

## Check By

`BaseController.CurrentCheckBy` returns the session user's `CheckBy` code. It throws `401 "Your account has no 'Check By' code assigned..."` when the code is empty or the placeholder `No Available`. Picking `take`, Packing Check and the Progress Tracker stamp this server-side identity and ignore any name sent by the phone. Picking Return, Stock Check and Stock Take still take the user name from the request body.

## Session lifetime

- Sessions live only in process memory. **Restarting the API logs everyone out of the database side.** The phone then gets `401` and must log in again, even though its Cloud Verification tokens are still valid.
- Running more than one API instance behind a load balancer would break sessions unless requests stick to one instance.
- An 8-hour sliding timeout is declared, but `ValidateSession` and `CleanupExpiredSessions` are never called. Sessions stay until logout, a failed refresh or a restart.
- The refresh lock and refresh cache dictionaries are never pruned and grow with every expired token.

## Security findings

1. **Tokens in logs.** `ConnectionSessionService` logs every access token on create, update and remove. `UserActionLogFilter` writes the access token, refresh token, full request body and full response body of every `POST`/`PUT`/`DELETE` to `Logs/user-actions-WarehouseBackend-<date>.json`. `LogCompressionService` zips each day's file after midnight and deletes the original, and nothing ever deletes the zips. Anyone who can read the log folder can replay sessions.
2. **No signature check** in the middleware (see above).
3. **Login fails as `500`, not `401`/`404`,** when the user has no `Mobile_User_tbl` row or the tenant database is unreachable.
4. **Swagger UI is on in every environment,** including Production.
5. **CORS policies `DevelopmentCORS` and `AllowReactApp` are used but never defined,** so no CORS headers are sent. This does not affect the phone but would block a browser client.

No secrets are committed: `appsettings.json` holds only the Cloud Verification URL and settings, and tenant credentials come from Cloud Verification at runtime.

## Dead code

`TokenService`, `PrincipalClaimsService` and a fully commented-out `AuthenticationMiddleware` are left from an earlier design that used `Authorization` and `X-Session-Id` headers. They are not registered. The live middleware's namespace is `Spareparts_Management_Backend.Middleware`, and an unused `Role` enum sits in namespace `DispatchAPI.Enums`. Both were copied from sibling backends.

---
created: 2026-11-16
status: active
tags: [warehouse, backend, authentication, cloud-verification]
---

# Warehouse-Application-Backend - Authentication and Tenant Sessions

Cross-project diagrams and the Despatch comparison: [[Cloud Verification Ecosystem]], [[Cloud Verification Ecosystem - Login Handoffs]], [[Cloud Verification Ecosystem - Sessions and Refresh]].

Cloud Verification authenticates the user and chooses a company. The warehouse API turns a completed Cloud Verification login into a warehouse database session. Related: [[Warehouse-Application-Backend - Architecture]], [[warehouse_application - Architecture]], [[Cloud Verification]].

## Login sequence

1. Mobile calls `POST /api/Auth/mobile-login` with the login request. The backend forwards it to Cloud Verification's `mobile/auth/login`.
2. Cloud Verification can require company selection, device remarks, device approval or force-login handling. The backend returns those intermediate responses without opening a warehouse database.
3. A completed response must contain a database credential and token pair. `ConnectionSessionService.CreateSession` tests the SQL connection, loads the matching `MobileUserTbl` profile and the company's shelf/bin-control setting, then stores the credential in a singleton dictionary keyed by access token.
4. The response to mobile includes access/refresh tokens, available modules and a combined user profile. Mobile uses fields such as `CheckBy`, `IssueBy` and `BinControl` to populate later warehouse requests.

[Auth controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs) · [Session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)

## Authenticated requests and rotation

The active middleware requires `AccessToken` and `RefreshToken` headers for protected routes. A readable, unexpired JWT proceeds; an expired one triggers a Cloud Verification refresh request. The middleware serializes concurrent refreshes for the old token, caches the new pair briefly, changes the session dictionary key, then returns HTTP `409` and `X-New-Access-Token`/`X-New-Refresh-Token`. The client stores these and retries. A refresh failure removes the old session and returns `401`. This `409` is distinct from a warehouse business conflict. [Middleware](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/Middleware/Middleware.cs) · [Mobile retry logic](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/services/base_api_service.dart)

`POST mobile-logout` forwards logout to Cloud Verification and removes the local session. `HEAD auto-login` is a lightweight protected check. Forgot password, OTP verification and reset password are forwarded to Cloud Verification. [Auth controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs)

## Trust boundary

The database credential is kept server-side; the app receives identity and tokens, not a direct SQL connection. `BaseController` obtains the credential via the access token and opens the matching tenant context. The active path does not call the session service's eight-hour timeout checker, so do not assume that timeout is enforced. Token JWT parsing in middleware is not itself a database-session lookup; the controller performs that later. [Base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs) · [Session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)

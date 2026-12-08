---
created: 2026-11-16
updated: 2026-12-08
status: active
tags: [full-stack, cloud-verification, sessions, authentication]
---

# Cloud Verification Ecosystem - Sessions and Refresh

We keep two session layers after a successful mobile login. In Cloud Verification, we store the central `UserSession` used to issue and refresh tokens. In **each product's own backend**, we store the mapping to that product's selected tenant database credential. We require a usable token and the product backend's tenant session before we serve product data. Our mobile app talks only to its product backend; that backend calls Cloud Verification when it needs centralized authentication or refresh. A product website follows the same two layers, but its backend also holds the Cloud Verification tokens, so the browser carries only the product session handle. Related: [[Cloud Verification Ecosystem]], [[Cloud Verification Ecosystem - Login Handoffs]], [[cloudverification-api - Authentication]], [[cloudverification-api - Configuration]].

Last checked against source: 2026-12-08. Cloud Verification at `031578a`, Despatch Backend at `aee87f9`, Despatch Web at `2fd06bf`; the Warehouse and Despatch Mobile links are from the 2026-11-16 check.

## How we distinguish the session handles

| Object | How we use it |
| --- | --- |
| Cloud `UserSession` / `SessionCode` | We create it in Cloud Verification after full mobile login. We use it for central access policy, revoke and refresh; its code is not a product tenant-session handle. |
| Cloud access token | We issue it centrally and return it through the product backend to the app for later product API calls. |
| Cloud mobile refresh token | We issue it centrally; the mobile app presents it to its **product backend**, which asks Cloud Verification for a new access token. |
| Product tenant session | We create it separately in each product backend to hold that product's selected tenant credential. We choose the client handle and storage key within the product backend. |

[Cloud mobile session and response](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch session](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Warehouse session](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ConnectionSessionService/ConnectionSessionService.cs)

## The protected-request and refresh flow we repeat

```mermaid
sequenceDiagram
    autonumber
    participant App as Any product mobile app
    participant Backend as Its own product backend - required
    participant Store as Product tenant-session store
    participant Cloud as Central Cloud Verification API
    participant Tenant as Selected product tenant database
    App->>Backend: MUST send protected request to own backend
    Backend->>Backend: Check token and product session contract
    alt We can serve the request
        Backend->>Store: Resolve selected tenant credential
        Backend->>Tenant: Execute product operation
        Backend-->>App: Return business response
    else Access token expired and refresh is allowed
        Backend->>Cloud: MUST request mobile/auth/refresh-token
        Cloud->>Cloud: Recheck central session and access policy
        Cloud-->>Backend: Return fresh access token
        Backend->>Store: Update product mapping if token-keyed
        Backend-->>App: Return product refresh signal and new token
        App->>App: Save returned token values
        App->>Backend: Replay original request once
        Backend->>Store: Resolve tenant credential
        Backend->>Tenant: Execute product operation
        Backend-->>App: Return business response
    else Session missing or central refresh denied
        Backend-->>App: Require login again
    end
```

We keep the app → own backend → Cloud Verification boundary even when an access token expires. We do not let the mobile app call the central refresh endpoint directly. We can vary the product backend's header names, validation order and session key, but we still ask Cloud Verification for the central refresh and return the result through that backend. [Product middleware example 1](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/Middleware/UserMiddleware.cs) · [Product middleware example 2](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/Middleware/Middleware.cs)

## Current product contracts we compared

| Path | Despatch Mobile example | Warehouse Mobile example | Despatch Web example |
| --- | --- | --- | --- |
| Normal request | We send `Authorization: Bearer`, `X-Session-Id`, `X-Refresh-Token`. | We send `AccessToken`, `RefreshToken`. | We send `X-Session-Id` only. The backend adds the access token it keeps in the session. |
| Expired access token | We ask Cloud to refresh, return HTTP `409` with `X-New-Access-Token`, then save and replay once in Mobile. | We ask Cloud to refresh, re-key the tenant session, return HTTP `409` with new access and refresh headers, then save and replay once in Mobile. | The browser sees nothing. With under 60 s left, the backend calls `web/auth/refresh` as a key caller, one refresh at a time per session, stores the rotated tokens and continues. A refused refresh ends the session (`401`). |
| Product session lookup | We use a separate Despatch `SessionId` and enforce an eight-hour idle limit. | We use the access token as the in-memory key. We define an eight-hour timeout helper but do not call it on the active request path in the source we checked. | We use the same Despatch `SessionId` store as Mobile; the session also holds the Cloud tokens. |
| Backend restart | We lose the Despatch mapping; auto-login checks both Cloud refresh and the local session. | We lose the warehouse mapping; a later tenant database call fails until we create it through a new login. | We lose the mapping and the Cloud tokens. The next request gets `401` and the browser goes to sign-in. |

[Despatch mobile interceptor](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/network/interceptors/auth_interceptor.dart) · [Despatch auto-login controller](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Controllers/AuthController.cs) · [Despatch web token refresh](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/CompanySessionService/CompanySessionTokens.cs) · [Despatch web API wrapper](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/services/baseapi.js) · [Warehouse base API service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/services/base_api_service.dart) · [Warehouse base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/BaseController.cs)

## How we refresh in Cloud Verification

**Mobile.** We issue mobile access tokens for 10 minutes. At login the central refresh-token record gets a lifetime from `RefreshTokenSettings`: `LifetimeDaysByApplication[<code>]` when the application has an entry, otherwise `DefaultLifetimeDays`. The shipped settings give 1 day by default and 30 days for `SMA`. In `RefreshTokenAsync`, we find the central session by the refresh-token hash, reject revoked or expired sessions, and recheck user, company, subscription and device access. We issue a new access token for the **same** central session and return the **same** refresh token. Ordinary refresh does not extend the deadline. We treat company switching as a separate operation that revokes the old session and creates a new one. See [[cloudverification-api - Authentication#Other mobile endpoints]] and [[cloudverification-api - Configuration#Authentication and sessions]]. [Cloud mobile refresh service](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Cloud session creation](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/MobileAuthenticationService/MobileAuthHelperService.cs) · [Lifetime settings](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Models/RefreshTokenSettings.cs)

**Web.** We issue web access tokens for 15 minutes (`WebSession:AccessTokenMinutes`). Every refresh **rotates** the refresh token inside one sign-in chain whose end never moves: 12 hours without "remember me", 30 days with it. A replaced token presented again more than 30 seconds later revokes the whole chain. A key caller sends and receives the refresh token in the body; a browser uses an `HttpOnly` cookie. See [[cloudverification-api - Authentication#Refresh POST /api/web/auth/refresh]]. [Cloud web sign-in service](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/WebAuthenticationService/WebAuthenticationService.cs)

We use Cloud Verification for login and refresh, while we serve ordinary product requests from each product backend and its tenant database. From these request paths, we infer that a central subscription/device change is rechecked at refresh; an already issued access token and live product session may continue until a backend rejects them. We have not measured a revocation delay in a running environment. [Cloud access validation](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Product middleware example 1](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/Middleware/UserMiddleware.cs) · [Product middleware example 2](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/Middleware/Middleware.cs)

## How we handle logout and failures

We send mobile logout through the product backend to Cloud Verification and clear the product tenant session. We inspect central refresh denial separately from a missing product tenant mapping. A failed Cloud refresh points us to central session expiry, revocation or access policy; a failed tenant lookup points us to the product backend and selected database. [Cloud refresh service](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Product auth example 1](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Controllers/AuthController.cs) · [Product auth example 2](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/AuthController.cs)

In our current Despatch mobile flow, we forward logout and remove the separate `SessionId`; auto-login checks both Cloud refresh and that product session. In our Warehouse mobile flow, we remove the token-keyed session and clear stored client authentication even if logout fails. In our Despatch Web flow, the browser calls the backend's `company-logout`; the backend revokes the web sign-in through `web/auth/logout`, removes the session, and the browser clears its values even if the call fails. These are implementation choices inside the shared boundary. [Despatch auth controller](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Controllers/AuthController.cs) · [Warehouse mobile auth service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/services/auth_service.dart) · [Despatch web hook](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/hooks/useAuth.js)

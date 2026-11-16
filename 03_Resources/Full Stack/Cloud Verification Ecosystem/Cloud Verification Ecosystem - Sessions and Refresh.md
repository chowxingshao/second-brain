---
created: 2026-11-16
status: active
tags: [full-stack, cloud-verification, sessions, authentication]
---

# Cloud Verification Ecosystem - Sessions and Refresh

There are two session layers after a successful mobile login. Cloud Verification stores the central `UserSession` used to issue and refresh tokens. Each product backend stores a separate, in-memory mapping from a client-presented handle to the chosen tenant database credential. A request needs the product backend's mapping as well as usable authentication material. Related: [[Cloud Verification Ecosystem]], [[Cloud Verification Ecosystem - Login Handoffs]].

## Session handles are different objects

| Object | Created by | Held or sent by client | Used for |
| --- | --- | --- | --- |
| Cloud `UserSession` / `SessionCode` | Cloud Verification on full mobile login | Session code is embedded in Cloud token claims; the product login DTOs do not return it as their tenant-session handle. | Central revoke/refresh and mobile access policy. |
| Cloud access token | Cloud Verification | Both mobile clients; Despatch Web receives a separate company-role token. | Authenticated calls to the product backend. |
| Cloud mobile refresh token | Cloud Verification | Both mobile clients | Ask Cloud Verification, through the product backend, for a new access token. |
| Despatch `SessionId` | Despatch Backend | Despatch Mobile and Web send `X-Session-Id`. | Look up the selected Despatch tenant credential. |
| Warehouse access-token session key | Warehouse Backend | Warehouse Mobile sends `AccessToken`; there is no additional product session ID. | Look up the selected warehouse tenant credential. |

[Cloud mobile session and response](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch session](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Warehouse session](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)

## Protected request and refresh flow diagram

```mermaid
sequenceDiagram
    autonumber
    participant App as Product mobile app
    participant Backend as Product backend
    participant Store as Backend tenant-session store
    participant Cloud as Cloud Verification API
    participant Tenant as Selected tenant database
    App->>Backend: Protected request with product-specific headers
    alt Despatch
        Backend->>Store: Validate X-Session-Id and read tenant credential
        Backend->>Backend: Validate Bearer signature, role and expiry
    else Warehouse
        Backend->>Backend: Read AccessToken JWT expiry
        Backend->>Store: Later controller looks up AccessToken credential
    end
    alt Access token still usable
        Backend->>Tenant: Execute product operation in selected tenant
        Backend-->>App: Business response
    else Access token expired and refresh is allowed
        Backend->>Cloud: POST mobile/auth/refresh-token
        Cloud->>Cloud: Check central session and current access policy
        Cloud-->>Backend: New access token and same refresh token
        alt Despatch
            Backend-->>App: 409 with X-New-Access-Token
        else Warehouse
            Backend->>Store: Move credential mapping to new access-token key
            Backend-->>App: 409 with both X-New-Access-Token and X-New-Refresh-Token
        end
        App->>App: Save returned token values
        App->>Backend: Replay original request once
        Backend->>Tenant: Execute after successful validation
        Backend-->>App: Business response
    end
```

This diagram condenses two implementations. Despatch validates its explicit session and JWT signature before `UserMiddleware` refreshes an expired mobile token. Warehouse's active middleware checks whether the JWT is readable and expired, refreshes if needed, and its controller later looks up the token-keyed database session. A Warehouse `409` with new-token headers is a refresh instruction; a `409` without them is a business conflict and must not trigger the retry. [Despatch authentication middleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) · [Despatch user middleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/UserMiddleware.cs) · [Warehouse middleware](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/Middleware/Middleware.cs) · [Warehouse client retry](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/services/base_api_service.dart)

## Exact client/backend contracts

| Path | Despatch Mobile | Warehouse Mobile | Despatch Web |
| --- | --- | --- | --- |
| Normal request | `Authorization: Bearer`, `X-Session-Id`, `X-Refresh-Token`. | `AccessToken`, `RefreshToken`. | `Authorization: Bearer`, `X-Session-Id`. |
| Expired access token | Backend calls Cloud refresh; sends HTTP `409` with `X-New-Access-Token`; client saves and replays once. | Backend calls Cloud refresh, re-keys its tenant session, sends HTTP `409` with new access and refresh headers; client saves and replays once. | Company-role token has no mobile refresh flow here; expiry requires website login again. |
| Session lookup | Explicit Despatch `SessionId` in an eight-hour idle-timeout dictionary. | Access token in an in-memory dictionary. An eight-hour timeout method exists but is not called on the active request path at the checked commit. | Same Despatch `SessionId` store as Mobile. |
| Product backend restart | Client may retain tokens, but the Despatch session mapping is gone; auto-login checks both Cloud refresh and the local session. | Client may retain tokens, but the warehouse credential mapping is gone; a later protected database call fails until a new login creates it. | Browser may retain token/session ID, but the Despatch mapping is gone. |

[Despatch mobile interceptor](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/network/interceptors/auth_interceptor.dart) · [Despatch auto-login controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) · [Despatch web API wrapper](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/baseapi.js) · [Warehouse base API service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/services/base_api_service.dart) · [Warehouse base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs)

## What Cloud refresh actually does

At checked commit `57e3864`, mobile access tokens last 10 minutes and the central refresh-token record expires one day after login. `RefreshTokenAsync` finds the central session by the refresh token hash, rejects revoked or expired sessions, and revalidates user/company/subscription/device access. It issues a new access token for the **same** central session and returns the **same** refresh token; ordinary refresh does not extend the one-day deadline. The controller's comment calls this token rotation, but the service does not rotate the refresh token in this path. A company switch is a different operation and creates a new session/token set. [Cloud mobile refresh service](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Cloud session creation](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthHelperService.cs) · [Cloud controller](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Controllers/AuthenticationController/MobileAuthenticationController.cs)

The product backends do not call Cloud Verification for every ordinary product request. Therefore a Cloud-side subscription/device change is rechecked on central refresh, while a still-valid product access token and product session may continue until the product backend rejects them for its own reasons. This is an inference from the checked request paths, not a measured revocation delay. [Cloud access validation](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch middleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/UserMiddleware.cs) · [Warehouse middleware](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/Middleware/Middleware.cs)

## Logout and failure ownership

- **Despatch mobile logout:** backend forwards the refresh token to Cloud logout, then removes its own `SessionId`. `mobile-auto-login` checks Cloud refresh and that Despatch session still exists. [Despatch auth controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs)
- **Warehouse mobile logout:** backend forwards logout to Cloud and removes the token-keyed warehouse session; the app clears its stored authentication even if the call fails. [Warehouse auth controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs) · [Warehouse client auth service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/authentication/services/auth_service.dart)
- **Despatch Web logout:** the checked hook clears browser token/session values. The website flow shown here has no corresponding Cloud refresh token or backend logout call. [Despatch web hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js)
- **Refresh denial:** investigate Cloud central session expiry/revocation or access-policy change first. **Tenant lookup denial:** investigate the product backend's in-memory session and selected tenant database. They are different failure points. [Cloud refresh service](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch session service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Warehouse session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)

---
created: 2026-11-16
updated: 2026-12-08
status: active
tags: [full-stack, cloud-verification, authentication, sequence]
---

# Cloud Verification Ecosystem - Login Handoffs

**We require every product app to log in through its own product backend. We do not let the app call Cloud Verification directly.** Our backend forwards login to the centralized Cloud Verification API, passes any staged response back to the app, and creates its own tenant session only after Cloud Verification returns full success. We use this path for every product we integrate with Cloud Verification, including the current [[Despatch Management]] and [[Warehouse Management]] implementations. Related: [[Cloud Verification Ecosystem]], [[cloudverification-api - Authentication#Mobile login]], [[despatch-api - Auth and Sessions]], [[warehouse-api - Authentication and Tenant Sessions]].

This rule matters because we keep the tenant database credential and product-specific user setup inside the product backend. We give the frontend tokens, identity and the product session handle it needs, while Cloud Verification remains our single place for identity and access decisions. Every new product gets its own backend as the Cloud Verification caller. [Cloud login response](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Dtos/AuthenticationDtos/MobileAuthenticationDtos/MobileLoginResponseDto.cs) · [Product backend example 1](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Controllers/AuthController.cs) · [Product backend example 2](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/AuthController.cs)

## The mobile login flow we use for every product

```mermaid
sequenceDiagram
    autonumber
    participant App as Any product mobile app
    participant Backend as Its own product backend - required
    participant Cloud as Central Cloud Verification API
    participant Policy as Central identity and access store
    participant Tenant as Selected product tenant database
    App->>Backend: MUST send login to own backend
    Backend->>Cloud: MUST forward mobile login and ApplicationCode
    Cloud->>Policy: Check credentials, company, subscription, device and session
    loop While Cloud asks us for another step
        alt We need a company choice, device step or force decision
            Cloud-->>Backend: Step flag and optional company list with no tokens
            Backend-->>App: Return step result through product backend
            App->>Backend: Retry login with the requested input
            Backend->>Cloud: Forward the updated login request
            Cloud->>Policy: Recheck eligibility and device state
        end
    end
    Cloud->>Tenant: Validate mobile tenant setup on full login
    Cloud->>Policy: Create central mobile UserSession
    Cloud-->>Backend: Tokens, identity, modules and tenant credential
    Backend->>Tenant: Run product-specific connection and user setup
    Backend->>Backend: Create product tenant session
    Backend-->>App: Return tokens, profile and product session handle if used
```

We return `RequiresCompanySelection`, `RequiresDeviceRemarks`, `RequiresForceLogin` or `RequiresDeviceApproval` through the product backend without opening a product tenant session. We ask the app to collect the missing choice or wait for approval, then repeat the same product-backend login path. We create the central Cloud session and product tenant session only after all steps succeed. We show the successful path in the diagram and omit final-denial responses for clarity. [Cloud mobile service](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch auth controller](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Controllers/AuthController.cs) · [Warehouse auth controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/AuthController.cs)

## What we send across each boundary

| Boundary | Our required contract |
| --- | --- |
| App → its own backend | We send credentials, device ID and any follow-up company, device-remarks or force-login choice. We never send this login request from the app to Cloud Verification. |
| Product backend → Cloud Verification | We forward the login request with the product's `ApplicationCode`; Cloud Verification checks central identity and access. |
| Cloud Verification → product backend | We receive either a step result without tokens, a denial, or a full result with tokens, identity, modules and tenant database credential. |
| Product backend → app | We relay step results and denials. On full success, we keep the tenant credential server-side and return the tokens, profile and any product session handle needed for later calls. |

We set the application code in each product backend. Current examples default to `DPA` and `WMA`; those names identify products, while the architecture remains the same. [Despatch login request](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs) · [Warehouse login request](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs)

### Current product-specific session results

| Product example | What we return after full success | What our backend adds |
| --- | --- | --- |
| Despatch | We return access/refresh tokens, user profile and a separate Despatch `SessionId`. | We map that ID to the tenant credential and try to create a missing dispatcher row. Dispatcher bootstrap is nonfatal. |
| Warehouse | We return access/refresh tokens, available modules and a warehouse-enriched user profile without a separate product session ID. | We test the tenant connection, load the warehouse user and bin-control setting, and map the credential to the access token. |

[Despatch mobile request](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/data/datasources/auth_remote_data_source.dart) · [Despatch mobile response](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) · [Warehouse mobile request](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/models/mobile_login_request_model.dart) · [Warehouse mobile response](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) · [Client headers](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/services/base_api_service.dart)

We use different product-session keys because each backend owns that implementation. We keep the rule the same: the Cloud-to-backend success payload may include a database password; our backend consumes it and builds a frontend response without it. If our tenant connection or local user setup fails after Cloud accepts login, we fail the product login and investigate that backend's setup. [Cloud response](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Dtos/AuthenticationDtos/MobileAuthenticationDtos/MobileLoginResponseDto.cs) · [Despatch backend response](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Controllers/AuthController.cs) · [Warehouse backend response](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/AuthController.cs)

## How we route a product website login

When a product has a website sign-in, we still send the browser through its own backend first. The backend signs the company in through Cloud Verification's web sign-in (`api/web/auth`) as a **key caller**: it sends `X-Client-Key` with a key Cloud Verification lists in `WebSession:ServerClientKeys`. Only a key caller gets the tenant database credential and the refresh token in the response body. Our current Despatch website is the one example. Related: [[cloudverification-api - Authentication#Key callers (X-Client-Key)]], [[Cloud Verification - Decisions]].

```mermaid
sequenceDiagram
    participant Web as Product web app
    participant Backend as Its own product backend - required
    participant Cloud as Central Cloud Verification API
    participant Tenant as Selected product tenant database
    Web->>Backend: MUST send company login to own backend
    Backend->>Cloud: MUST call web/auth/company/login with X-Client-Key
    opt We need the user to select a company
        Cloud-->>Backend: RequiresCompanySelection and company list
        Backend-->>Web: Return company choices through product backend
        Web->>Backend: Retry own backend with companyCode
        Backend->>Cloud: Call company login again with companyCode
    end
    Cloud-->>Backend: Access token, expiry, refresh token, tenant credential, Maps key
    Backend->>Backend: Create product session holding credential and tokens
    Backend-->>Web: Return session handle and company profile only
    Web->>Backend: Later request with session handle only
    Backend->>Backend: Refresh token through web/auth/refresh if under 60 s left
    Backend->>Tenant: Open selected tenant unit of work
```

For website login, we authenticate a **company account**, select an active company and issue a company-role token. We do not use the mobile device-approval path. The browser never holds a Cloud Verification token: our backend keeps the access and refresh tokens in its session, refreshes them itself and puts the access token on each request. Cloud Verification rotates the web refresh token on every refresh, so the backend refreshes one request at a time per session. The sign-in ends 12 hours after login (no "remember me" is sent), on logout through `web/auth/logout`, or when the backend loses its session. We do not require every product to have a website. [Cloud web sign-in service](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/WebAuthenticationService/WebAuthenticationService.cs) · [Despatch web sign-in client](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/WebAuthClient/CloudVerificationWebAuthClient.cs) · [Despatch token refresh](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/CompanySessionService/CompanySessionTokens.cs) · [Web login example](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/hooks/useAuth.js) · [Web API wrapper](https://github.com/greenstem-web/Despatch_Frontend/blob/2fd06bf/src/services/baseapi.js)

## How we locate a failed handoff

| Where it fails | What we check |
| --- | --- |
| Cloud credentials, subscription, company, device or session policy | We treat this as an incomplete/denied central login and inspect the Cloud step or error before creating a product session. |
| Cloud succeeds; product backend cannot create its tenant session/profile | We inspect the product tenant connection and user setup. We can have a central session without a completed product login. |
| Product backend restarts after login | We check whether its in-memory tenant mapping still exists. We may need a new product login even while the Cloud session remains valid. |

We check central authorization and product tenant-session state separately. We do not treat a valid Cloud token as proof that a product backend still has the credential needed to open its tenant database. [Cloud mobile service](https://github.com/greenstem-web/cloudverification-api/blob/031578a/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch session service](https://github.com/greenstem-web/Despatch_Backend/blob/aee87f9/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Warehouse session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ConnectionSessionService/ConnectionSessionService.cs)

---
created: 2026-11-16
status: active
tags: [full-stack, cloud-verification, authentication, sequence]
---

# Cloud Verification Ecosystem - Login Handoffs

The mobile apps never call Cloud Verification directly in these checked implementations. They ask their product backend to log in; the backend forwards the request, handles Cloud Verification's staged outcome, creates a local tenant session only on full success, and returns a response the frontend can use. Related: [[Cloud Verification Ecosystem]], [[cloudverification-api - Mobile Login Flow]], [[Despatch_Backend - Auth and Sessions]], [[Warehouse-Application-Backend - Authentication and Tenant Sessions]].

## Mobile login flow diagram

```mermaid
sequenceDiagram
    autonumber
    participant App as Despatch or Warehouse Mobile
    participant Backend as Product backend
    participant Cloud as Cloud Verification API
    participant Policy as Cloud identity and policy store
    participant Tenant as Selected tenant database
    App->>Backend: POST mobile-login with credentials and device ID
    Backend->>Cloud: POST mobile/auth/login with DPA or WMA
    Cloud->>Policy: Check user, company, subscription, device, central session
    alt A choice or approval is needed
        Cloud-->>Backend: Step flag and optional company list; no tokens
        Backend-->>App: Pass step outcome to frontend
        App->>Backend: Repeat mobile-login with company, remarks or force choice
        Backend->>Cloud: Repeat mobile/auth/login
        Cloud->>Policy: Re-evaluate the completed input
    end
    Note over App,Cloud: Continue only after Cloud returns full success
    Cloud->>Tenant: Validate mobile tenant database setup
    Cloud->>Policy: Create central mobile UserSession
    Cloud-->>Backend: Tokens, identity, modules, tenant DB credential
    alt Despatch
        Backend->>Backend: Store credential behind new SessionId
        Backend->>Tenant: Try to create dispatcher if absent
        Backend-->>App: Tokens, Despatch SessionId, user profile
    else Warehouse
        Backend->>Tenant: Test connection and load warehouse user/bin-control
        Backend->>Backend: Store credential keyed by access token
        Backend-->>App: Tokens, modules, enriched warehouse user profile
    end
```

The step branch may repeat more than once; the diagram condenses that loop. Cloud Verification's login service resolves eligible companies, subscription and device records, the one-session policy, then validates the tenant setup before creating its central session. The product backend does not open a tenant session for a `RequiresCompanySelection`, `RequiresDeviceRemarks`, `RequiresForceLogin` or `RequiresDeviceApproval` response. [Cloud mobile service](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch auth controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) · [Warehouse auth controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs)

## What the frontend sends and receives

| Step | Despatch Mobile | Warehouse Mobile |
| --- | --- | --- |
| Initial request | Email/password, stable device ID, optional FCM token; Despatch backend supplies default `DPA`. | Email/password, device ID, optional FCM token; Warehouse backend supplies default `WMA`. |
| Incomplete response | Company picker, device name/approval, or force-login decision; client repeats login with the new field. | Same four step flags; client repeats login with the new field. |
| Full response | Access and refresh tokens, **Despatch `SessionId`**, user identity. | Access and refresh tokens, available modules, user identity enriched with tenant `MobileUserTbl` fields and `BinControl`; **no separate session ID in the backend response**. |
| Later protected request | Bearer token plus `X-Session-Id` and `X-Refresh-Token`. | `AccessToken` and `RefreshToken` headers. |

[Despatch mobile request](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/auth/data/datasources/auth_remote_data_source.dart) · [Despatch mobile response](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) · [Warehouse mobile request](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/authentication/models/mobile_login_request_model.dart) · [Warehouse mobile response](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) · [Client headers](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/services/base_api_service.dart)

### What happens after Cloud says yes

- **Despatch:** creates a random product `SessionId` mapped to the tenant credential. It attempts to ensure a dispatcher row exists in the tenant database; that bootstrap is deliberately nonfatal. The same Despatch session mechanism also serves website login. [Despatch controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) · [Session service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs)
- **Warehouse:** tests the tenant SQL connection, finds the mobile user by email, reads the company shelf/bin-control setting, then stores the credential behind the access token. If the connection or user lookup fails, its login fails even though Cloud Verification already accepted the central login. [Warehouse session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Auth controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs)
- **Neither frontend receives the tenant database password** through these product login responses. The credential is present in the Cloud-to-backend success payload and consumed before the backend constructs its own response. [Cloud response](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Dtos/AuthenticationDtos/MobileAuthenticationDtos/MobileLoginResponseDto.cs) · [Despatch response](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) · [Warehouse response](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs)

## Despatch Web has a different Cloud login surface

```mermaid
sequenceDiagram
    participant Web as Despatch Web
    participant Backend as Despatch Backend
    participant Cloud as Cloud Verification API
    participant Tenant as Selected Despatch tenant database
    Web->>Backend: POST api/auth/website-login with email and password
    Backend->>Cloud: POST website/auth/login
    opt Several companies use this email
        Cloud-->>Backend: RequiresCompanySelection and company list
        Backend-->>Web: Show company picker
        Web->>Backend: Retry website-login with companyCode
        Backend->>Cloud: Retry website/auth/login
    end
    Cloud-->>Backend: Company-role token, company profile, tenant credential
    Backend->>Backend: Create Despatch SessionId
    Backend-->>Web: Token, Despatch SessionId, company profile
    Web->>Backend: Later request with Bearer token and X-Session-Id
    Backend->>Tenant: Open selected tenant unit of work
```

Cloud Verification's website login authenticates a **company account**, selects an active company and issues a company-role token. It does not follow the mobile device approval/refresh-token path. The Despatch web hook stores token, Despatch session ID and company profile; its API wrapper sends bearer and `X-Session-Id` on later requests. Warehouse has no comparable web frontend in these two checked repositories. [Cloud website service](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/WebsiteAuthenticationService/WebsiteAuthenticationService.cs) · [Despatch backend](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) · [Despatch web hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js) · [Web API wrapper](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/baseapi.js)

## Failure boundaries

| Where it fails | Frontend meaning |
| --- | --- |
| Cloud credentials, subscription, company, device or session policy | No completed product login. Resolve the returned step/error in Cloud Verification's domain. |
| Cloud succeeds; product backend cannot create its tenant session/profile | Central login may exist, but product login still fails. Check the product tenant connection or user setup. |
| Product backend restarts after login | Cloud's central session can remain valid while the backend's in-memory tenant mapping is gone. A fresh product login may be required. |

These are separate failure layers. A valid Cloud token alone does not prove that the product backend still has the credential needed to open its tenant database. [Cloud mobile service](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch session service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Warehouse session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)

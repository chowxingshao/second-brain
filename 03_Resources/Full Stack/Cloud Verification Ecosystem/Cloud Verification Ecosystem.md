---
created: 2026-11-16
status: active
tags: [full-stack, cloud-verification, authentication, architecture]
---

# Cloud Verification Ecosystem

[[Cloud Verification]] is the shared identity, company, subscription and device authority used by [[Despatch]] and [[Warehouse app]]. Each product backend is the bridge: its client logs in to the product API, the product API asks Cloud Verification whether that user may enter the selected company and app, then the product API keeps the tenant database credential in its own session and returns a client-safe login result. This is a source-backed description of the checked repositories, not a claim about every deployed environment.

Related: [[Cloud Verification Ecosystem - Login Handoffs]] · [[Cloud Verification Ecosystem - Sessions and Refresh]] · [[Despatch - Cloud Verification Integration]] · [[Warehouse-Application-Backend - Authentication and Tenant Sessions]].

## Architecture diagram

```mermaid
flowchart LR
    subgraph Frontends
        DM[Despatch Mobile]
        DW[Despatch Web]
        WM[Warehouse Mobile]
    end
    subgraph Product_APIs[Product APIs]
        DB[Despatch Backend]
        WB[Warehouse Backend]
    end
    subgraph Shared_Identity[Shared identity and access]
        CV[Cloud Verification API]
        ID[(Users, companies, subscriptions, devices, central sessions)]
        CV --> ID
    end
    subgraph Tenant_Data[Tenant databases]
        DD[(Despatch tenant database)]
        WD[(Warehouse tenant database)]
    end
    DM -->|login and business requests| DB
    DW -->|website login and operations requests| DB
    WM -->|login and warehouse requests| WB
    DB -->|mobile and website auth| CV
    CV -->|step outcome or tokens and tenant credential| DB
    WB -->|mobile auth| CV
    CV -->|step outcome or tokens and tenant credential| WB
    DB -->|Despatch session selects tenant| DD
    WB -->|Token-keyed session selects tenant| WD
    CV -.->|Mobile login validates tenant setup| DD
    CV -.->|Mobile login validates tenant setup| WD
```

The solid client-to-product edges carry product login and business traffic. The product backends call Cloud Verification for authentication and refresh, then use their own tenant connections for business APIs. The dotted edges show Cloud Verification's mobile-login database validation; they do not make Cloud Verification the owner of Despatch consignments or warehouse stock. [Cloud mobile login](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Despatch auth controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) · [Warehouse auth controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs)

## Who owns which decision

| Layer | Owns | Does not become the authority for |
| --- | --- | --- |
| Cloud Verification API | Credential check, eligible company, active application/module subscription, approved mobile device, central mobile session, access/refresh token issuance, tenant credential delivery. | Despatch or warehouse business records. |
| Despatch Backend | Despatch tenant connection session, dispatcher bootstrap, role-specific API access, consignments and delivery data. | Cloud subscription/device approval. |
| Warehouse Backend | Warehouse tenant connection session, warehouse user/bin-control lookup, warehouse documents and stock operations. | Cloud subscription/device approval. |
| Despatch Mobile / Web, Warehouse Mobile | UI for staged login, storage of client tokens/session handle, calls to their own product backend. | A direct SQL tenant connection or Cloud Verification policy decisions. |

Cloud Verification's mobile response includes a `DatabaseCredential`, `SessionCode`, tokens, identity and available modules after full success. Both product backends consume the database credential server-side and return a narrower response. Despatch returns its own `SessionId` to Mobile and Web. Warehouse returns the access/refresh pair and a warehouse-enriched user profile; its session dictionary is keyed by access token and does not expose a separate product session ID. Cloud Verification's `SessionCode` is a *third* concept and should not be confused with Despatch's `SessionId`. [Cloud response DTO](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Dtos/AuthenticationDtos/MobileAuthenticationDtos/MobileLoginResponseDto.cs) · [Despatch response DTO](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) · [Warehouse response DTO](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs)

## The shared pattern and its product-specific end

1. **Identify the caller.** Mobile supplies email/password, device ID and optional company/device/force-login fields. Despatch Backend defaults the application code to `DPA`; Warehouse Backend defaults it to `WMA` because its mobile request omits the code. [Despatch request](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs) · [Warehouse request](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs) · [Warehouse mobile request](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/authentication/models/mobile_login_request_model.dart)
2. **Resolve eligibility.** Cloud Verification checks credentials, company, active subscription, device status, session policy and mobile tenant database setup. Incomplete steps return flags to the product backend; it passes them to the client to collect the missing choice. [Cloud mobile service](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs)
3. **Create two levels of session on full success.** Cloud Verification creates a central `UserSession` and issues tokens. The product backend creates an in-memory tenant connection session from the returned credential. The client receives tokens, identity and the product-specific session handle, if any. [Cloud session helper](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthHelperService.cs) · [Despatch session service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Warehouse session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)
4. **Run product work.** Later client calls go to Despatch Backend or Warehouse Backend. The backend uses its session to select that company's tenant database and applies product rules. Cloud Verification is contacted again for refresh/logout or another explicit integration call, not for every consignment or stock request. [Despatch base controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) · [Warehouse base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs)

## Source snapshots

| Repository | Checked commit | Role in this map |
| --- | --- | --- |
| [cloudverification-api](https://github.com/greenstem-web/cloudverification-api/tree/57e3864) | `57e3864` | Central mobile and website authentication. |
| [Despatch_Backend](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391) | `ef73391` | Product auth bridge and Despatch session. |
| [Despatch_Mobile](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be) | `5bff3be` | Dispatcher login and token retry. |
| [Despatch_Frontend](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb) | `92225eb` | Operations website login. |
| [Warehouse-Application-Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d) | `5a2600d` | Product auth bridge and warehouse session. |
| [warehouse_application](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5) | `c26b8a5` | Warehouse mobile login and token retry. |

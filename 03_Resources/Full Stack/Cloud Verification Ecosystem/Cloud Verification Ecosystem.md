---
created: 2026-11-16
status: active
tags: [full-stack, cloud-verification, authentication, architecture]
---

# Cloud Verification Ecosystem

We use [[Cloud Verification]] as the central authentication and authorization system for our products. **Every product app must call its own product backend for login. Every product backend must call Cloud Verification to authenticate the user and check access. We never make a product app call Cloud Verification directly.** This is the required architecture for existing and future products, not just a similarity between [[Despatch]] and [[Warehouse app]].

We give each product its own backend because that backend owns the product API and the connection to its selected tenant database. We let Cloud Verification decide identity, company, subscription and device access. On a complete login, our product backend receives the tenant credential from Cloud Verification, creates its own tenant session and returns only the client data needed by its app. We can change a product's session implementation without changing this boundary.

Related: [[Cloud Verification Ecosystem - Login Handoffs]] · [[Cloud Verification Ecosystem - Sessions and Refresh]] · [[Despatch - Cloud Verification Integration]] · [[Warehouse-Application-Backend - Authentication and Tenant Sessions]].

## Architecture diagram

```mermaid
flowchart LR
    subgraph Product_One[Product 1]
        A1[Product 1 app]
        B1[Product 1 backend]
        T1[(Product 1 tenant data)]
        A1 -->|MUST: login through own backend| B1
        B1 -->|Product business API| T1
    end
    subgraph Product_Two[Product 2]
        A2[Product 2 app]
        B2[Product 2 backend]
        T2[(Product 2 tenant data)]
        A2 -->|MUST: login through own backend| B2
        B2 -->|Product business API| T2
    end
    subgraph Every_Future_Product[Every future product]
        AN[Product N app]
        BN[Product N backend]
        TN[(Product N tenant data)]
        AN -->|MUST: login through own backend| BN
        BN -->|Product business API| TN
    end
    subgraph Central_Auth[Centralized authentication and authorization]
        CV[Cloud Verification API]
        ID[(Users, companies, subscriptions, devices, central sessions)]
        CV --> ID
    end
    B1 -->|MUST: send login and access request| CV
    B2 -->|MUST: send login and access request| CV
    BN -->|MUST: send login and access request| CV
    CV -->|Step result or tokens and tenant credential| B1
    CV -->|Step result or tokens and tenant credential| B2
    CV -->|Step result or tokens and tenant credential| BN
```

**How to read the required boundary:** we draw no app-to-Cloud edge because product apps must not authenticate with Cloud Verification directly. We create one backend per product, and every product backend calls the same Cloud Verification API. We return the Cloud result through that backend. Once login completes, we let the product backend use its tenant connection for business work. We verified this path in the current Despatch and Warehouse implementations; the requirement applies to every product we add. [Cloud mobile login](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs) · [Product backend example 1](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) · [Product backend example 2](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs)

## How we divide responsibility

| Layer                  | What we make it responsible for                                                                                                                                                                           |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Product app            | We collect login input, show Cloud Verification's staged outcome through our backend, store the client token/session handle, and call only our own product backend.                                       |
| Product backend        | We forward authentication to Cloud Verification, create a product tenant session after full success, return a safe frontend response, and run product business APIs against the selected tenant database. |
| Cloud Verification API | We check credentials, eligible company, application/module subscription and mobile device policy; issue central sessions and tokens; and send tenant connection details to the product backend.           |
| Tenant database        | We keep product business records here. The product backend selects the correct tenant using its own session.                                                                                              |

We keep Cloud Verification's `SessionCode` separate from each product backend's tenant-session handle. We keep the tenant database credential on the server side of the product boundary. In our current examples, one backend returns a separate `SessionId`; another keys its tenant session by access token. Both follow the required app → own backend → Cloud Verification path. [Cloud response DTO](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Dtos/AuthenticationDtos/MobileAuthenticationDtos/MobileLoginResponseDto.cs) · [Despatch response DTO](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs) · [Warehouse response DTO](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/AuthenticationDtos/MobileLoginResponseDto.cs)

## The login contract we repeat for every product

1. **We start at the product backend.** Our product app sends login input to its own backend. We set that product's `ApplicationCode` in the backend; current examples use `DPA` and `WMA`. [Despatch request](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs) · [Warehouse request](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs)
2. **We delegate identity and access to Cloud Verification.** Our backend forwards the request. We check credentials, company, active subscription, mobile device, central session policy and tenant setup there. When another choice or approval is needed, we pass the step result back through the product backend to the app. [Cloud mobile service](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthenticationService.cs)
3. **We create a product session only after full Cloud success.** Cloud Verification creates its central session and issues tokens. Our product backend receives the tenant credential, creates its own mapping for that tenant and returns tokens, identity and whichever product session handle the client needs. [Cloud session helper](https://github.com/greenstem-web/cloudverification-api/blob/57e3864/Mobile_Cloud_Verification/Services/AuthenticationService/MobileAuthenticationService/MobileAuthHelperService.cs) · [Despatch session service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Warehouse session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)
4. **We keep product traffic on the product backend.** Our app sends later business requests to its backend. We use the backend's tenant session to open the selected database. We contact Cloud Verification again for refresh, logout or another explicit shared-service operation, rather than routing ordinary product records through central auth. [Despatch base controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) · [Warehouse base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs)

## Source we used to check the rule

| Repository | Commit we read | Example role |
| --- | --- | --- |
| [cloudverification-api](https://github.com/greenstem-web/cloudverification-api/tree/57e3864) | `57e3864` | Central mobile and website authentication. |
| [Despatch_Backend](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391) | `ef73391` | Product auth bridge and Despatch session. |
| [Despatch_Mobile](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be) | `5bff3be` | Dispatcher login and token retry. |
| [Despatch_Frontend](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb) | `92225eb` | Operations website login. |
| [Warehouse-Application-Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d) | `5a2600d` | Product auth bridge and warehouse session. |
| [warehouse_application](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5) | `c26b8a5` | Warehouse mobile login and token retry. |

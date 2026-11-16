---
created: 2026-11-16
tags: [warehouse, mobile, authentication]
status: active
---

# warehouse_application Feature - Authentication

The app logs in to the warehouse backend, which in turn calls Cloud Verification. A completed login gives the app a token pair, available modules and an operator profile; the backend retains the tenant database credential. Related: [[Warehouse-Application-Backend - Authentication and Tenant Sessions]], [[warehouse_application - Architecture]].

## Operator flow

`AuthService.login` sends email/password plus device ID, optional company code and device remarks, force-login choice and Firebase messaging token. The response can require another step before full success: company selection, device remarks/approval or force login. The service stores tokens and user only for a full success. Password reset is exposed as forget-password → OTP verification → reset-password through backend routes. [Auth service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/authentication/services/auth_service.dart) · [Backend auth](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/AuthController.cs)

`AuthenticationStorage` and the shared storage service retain login state across app launches. `BaseApiService` injects the token headers into later requests and handles backend token rotation. Logout calls the backend and clears local auth in a `finally` block. A persisted token alone cannot recreate a backend tenant session after that backend loses its in-memory session dictionary, so auto-login must still confirm server access. [Auth storage](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/authentication/storage) · [Base API service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/services/base_api_service.dart) · [Backend session](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)

Biometric authentication and device metadata help unlock or identify a device; they do not replace the server token/tenant session. The returned profile fields also drive feature behavior, including checker/issuer names and bin-control mode. [Biometric service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/authentication/services/biometric_service.dart) · [Device service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/authentication/services/device_service.dart)

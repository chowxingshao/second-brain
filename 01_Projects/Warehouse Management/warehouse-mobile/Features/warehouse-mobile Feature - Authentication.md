---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, feature, authentication]
status: active
---

# warehouse-mobile Feature - Authentication

Login, the multi-step Cloud Verification handshake (company choice, device remark, force login, device approval), biometric re-login, forgot and reset password with OTP, logout, and what happens at app start. The phone talks only to [[warehouse-api]]. The API forwards to [[Cloud Verification]] and keeps the tenant database credential on the server.

Related: [[warehouse-mobile]] · [[warehouse-mobile - Architecture]] · [[warehouse-api - Authentication and Tenant Sessions]] · [[cloudverification-api - Authentication#Mobile login]] · [[Cloud Verification Ecosystem - Login Handoffs]] · [[warehouse-mobile Feature - Dashboard]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [auth_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/services/auth_service.dart) · [login_flow.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/providers/login_flow.dart) · [auth_flow_handler.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/providers/auth_flow_handler.dart) · [biometric_flow.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/providers/biometric_flow.dart) · [device_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/services/device_service.dart) · [authentication_storage.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/authentication/storage/authentication_storage.dart) · [startup_gate_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/presentation/pages/startup_gate_page.dart)

## Screens

`LoginPage`, `ForgotPasswordPage`, `OtpVerificationPage`, `ResetPasswordPage`, `PendingApprovalScreen`, plus bottom sheets and dialogs from `auth_flow_prompts.dart`.

## API calls

| Call | Route | Notes |
| --- | --- | --- |
| Login | `POST /Auth/mobile-login` | Raw `http`, not `BaseApiService` |
| Auto login | `POST /Auth/auto-login` with `X-Session-Id` and `X-Refresh-Token` | **Does not match the API**, see below |
| Logout | `POST /Auth/mobile-logout` | Then local storage is cleared |
| Forgot password | `POST /Auth/forget-password` | Sends the OTP |
| Verify OTP | `POST /Auth/verify-otp` | |
| Reset password | `POST /Auth/reset-password` | |

## Login, step by step

1. The operator enters email and password. "Remember me" stores both.
2. The request carries email, password, `deviceId`, device info (OS code, brand, model, unique id), and optionally `companyCode`, `deviceRemarks` and `forceLogin`.
3. `LoginFlow` turns the response into a state, checked in this order:

| State | What the app does next |
| --- | --- |
| `requiresCompanySelection` | Bottom sheet of `availableCompanies`; resend with `companyCode` |
| `requiresDeviceRemarks` | Dialog asking for a remark (defaults to "brand model"); resend with `deviceRemarks` |
| `requiresForceLogin` | Confirm dialog, because another device holds the session; resend with `forceLogin = true` |
| `requiresDeviceApproval` | Push `PendingApprovalScreen`; "Login" re-sends the previous request and returns to login if approval is still pending |
| `authenticated` | Save the session, go to the module list |

4. On success, `_saveSession` stores the access token, refresh token, user, available modules and the session id. The warehouse API returns **no** session id, so that key stays empty.

### Device id

`getOrCreateDeviceId()` makes one id per install, `WMA-<microseconds since epoch>`, and keeps it in secure storage. Reinstalling the app creates a new id, which Cloud Verification treats as a **new device** needing approval again. The hardware `uniqueId` (Android id, iOS `identifierForVendor`, Windows or macOS GUID) is sent separately in the device info.

## App start

`StartupGatePage`:

1. If a session id **and** a refresh token are stored, call auto login. On success, go home. On failure with any token stored, go home anyway and let the first API call refresh it. Otherwise go to login.
2. Else, if the stored access token has not expired (decoded locally with `jwt_decoder`), go home.
3. Else clear auth and go to login.

Because the warehouse API never returns a session id, step 1 never runs. **A cold start after the access token expires always lands on the login screen**, even though the refresh token is still valid. Auto login would not work anyway: the app posts `X-Session-Id` / `X-Refresh-Token` to `POST /Auth/auto-login`, but the API exposes `HEAD auto-login` behind the middleware, which demands `AccessToken` / `RefreshToken`. The code comment describes a `POST /api/auth/mobile-auto-login` that does not exist.

## While signed in

Token rotation and dead-session handling live in `BaseApiService` (see [[warehouse-mobile - Architecture#Networking]]). A `force_logout` push from the server signs the device out even in the background, as described in [[warehouse-mobile - Architecture#Notifications and force logout]].

## Biometric login

When enabled, `BiometricFlow` asks the OS for Face ID or fingerprint ("Please authenticate to login"). It then reads the **saved email and password** from secure storage and runs a normal login. Biometrics only unlock stored credentials; they need "remember me" and fail if the password changed.

## Password reset

Forgot password → OTP sent to email → verify OTP → new password. Settings → Change Password opens the same flow with the email filled in ([[warehouse-mobile Feature - Settings]]).

## Known issues

1. Auto login is unusable: wrong method, headers and session id compared with [[warehouse-api - Authentication and Tenant Sessions|the API]].
2. Cold start after the access token expires forces a full login.
3. The plain password is stored for "remember me" and biometrics (secure storage, but still the password).
4. A reinstall changes the device id and triggers device approval again.

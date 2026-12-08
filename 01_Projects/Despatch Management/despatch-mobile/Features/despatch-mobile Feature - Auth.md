---
created: 2026-11-17
tags: [despatch, despatch-mobile, feature, authentication]
status: active
---

# despatch-mobile Feature - Auth

Sign-in for dispatchers. Login goes through [[despatch-api]] to [[Cloud Verification]], which may ask the driver to pick a company, describe a new device, wait for device approval, or force out another device. The app keeps the access token, refresh token and session id in secure storage, refreshes silently at start-up, and offers biometric re-login using the remembered password. Forgot and reset password use an emailed OTP.

Related: [[despatch-mobile]] · [[despatch-api - Auth and Sessions]] · [[cloudverification-api - Authentication#Mobile login]] · [[Despatch Management - Cloud Verification Integration]] · [[despatch-mobile - Architecture]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [auth feature](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/auth) · [auth_remote_data_source.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/data/datasources/auth_remote_data_source.dart) · [auth_repository_impl.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/data/repositories/auth_repository_impl.dart) · [session_manager.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/session/session_manager.dart) · [credential_store.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/session/credential_store.dart) · [device_id_store.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/session/device_id_store.dart) · [splash_screen.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/app/screens/splash_screen.dart)

## Screens

`LoginScreen`, `RegisterDeviceScreen` (device remark), `DeviceApprovalScreen`, `ForgotPasswordScreen`, `OtpVerificationScreen`, `ResetPasswordScreen`. Company choice and force-login confirmation are bottom sheets and dialogs on the login screen.

## API calls

| Call | Route |
| --- | --- |
| Login | `POST /auth/mobile-login` |
| Silent refresh at start | `POST /auth/mobile-auto-login` (`X-Session-Id`, `X-Refresh-Token`) |
| Forgot password | `POST /auth/forget-password` |
| Verify OTP | `POST /auth/verify-otp` |
| Reset password | `POST /auth/reset-password` |

## Login, step by step

1. Body: email, password, `deviceId`, device information, the **FCM token**, and when answering a step, `companyCode`, `deviceRemarks` (expanded with brand and model) or `forceLogin`.
2. The response's step flags come back to the screen as a `LoginOutcome`:

| Flag | Screen does |
| --- | --- |
| `requiresCompanySelection` | Sheet of companies → resend with `companyCode` |
| `requiresDeviceRemarks` | Register-device screen → resend with the remark |
| `requiresForceLogin` | Confirm dialog → resend with `forceLogin` |
| `requiresDeviceApproval` | Device-approval screen; try again later |

3. On success the session (access token, refresh token, session id, user) is saved and the router moves to Home (or Onboarding the first time).

### Device id

`DeviceIdStore` makes one id per install, `DPA-<uuid>`, kept in secure storage. Reinstalling makes a new id, which Cloud Verification treats as a new device needing a remark and approval again.

## Start-up

`bootstrap` restores the cached session. The splash screen then checks whether the access token has expired. If it has, it makes **one** `mobile-auto-login` call with the stored session id and refresh token. On failure it still opens Home, and the interceptors handle the stale token on the first real call: a `409` refresh, or a dead-session `401` back to login. This matches the API (see [[despatch-api - Auth and Sessions#Mobile auto login]]).

## Biometrics and remembered credentials

`CredentialStore` keeps the email and, with "remember me", the **password** in secure storage. Biometric login asks the OS for Face ID or fingerprint, then signs in with the saved credentials. The password survives session expiry and sign-out, so the biometric button keeps working; only turning biometric login off deletes it.

## Sign-out

`signOut()` just expires the local session. It **does not call `POST /auth/mobile-logout`**, so the API session and the Cloud Verification refresh token stay alive until they time out. The next login may hit `requiresForceLogin` because Cloud Verification still sees the old session.

## Known issues

1. Sign-out never tells the server.
2. The plain password stays on the phone for biometric login, even after sign-out.
3. A reinstall triggers device approval again.

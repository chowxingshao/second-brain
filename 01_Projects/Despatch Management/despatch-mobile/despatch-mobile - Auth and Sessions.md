---
created: 2026-11-14
status: active
tags: [despatch, mobile, auth, cloud-verification]
---

# despatch-mobile - Auth and Sessions

Source: [auth feature at `503b7f7`](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/auth), reviewed 2026-11-14. Related: [[despatch-mobile]] · [[despatch-api - Auth and Sessions]] · [[cloudverification-api - Mobile Login Flow]].

Mobile sends credentials, its stable device ID and optional FCM token to [[despatch-api]] at `/auth/mobile-login`. The backend forwards the request to [[Cloud Verification]] with application code `DPA`. The client never calls Cloud Verification directly.

The [login outcome](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/domain/entities/login_outcome.dart) can require company selection, a device name, device approval or confirmation to replace another session. The UI gathers the missing choice and retries the same login path. A fully successful response contains a Despatch session ID, access token, refresh token and user profile; [LoginController](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/presentation/controllers/login_controller.dart) then marks the user authenticated.

[SessionManager](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/session/session_manager.dart) persists the session; the [auth interceptor](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/network/interceptors/auth_interceptor.dart) adds bearer, session and refresh headers to later Despatch API requests. `mobile-auto-login` uses the stored session and refresh token. A backend HTTP 409 carrying `X-New-Access-Token` updates the token and retries the request once; an expired session sends the user back to login. The [Dio client](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/network/dio_client.dart) wires those interceptors.

The [device ID store](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/session/device_id_store.dart) gives the installation a stable `DPA-` identifier. The app also supports password recovery through [auth remote calls](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/data/datasources/auth_remote_data_source.dart). Cloud Verification owns subscription and device approval policy; Despatch Backend owns the tenant connection session. See [[Despatch Management - Cloud Verification Integration]].

## Login UI states

[LoginScreen](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/presentation/screens/login_screen.dart) and the [company-selection sheet](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/presentation/widgets/company_selection_sheet.dart) render the staged outcomes. Device-remarks and device-approval screens communicate the next step; a force-login prompt lets the user decide whether to replace a previous session. These are responses from Cloud Verification through Despatch Backend, not local policy checks. The login controller sends the extra field only after the corresponding step.

The app saves remembered credentials separately from the active token/session in [CredentialStore](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/session/credential_store.dart). [BiometricService](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/security/biometric_service.dart) can reuse those credentials for quick re-login. The [onboarding flow](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/onboarding/presentation/screens/onboarding_screen.dart) handles camera, notification and location permissions separately from identity, though lack of location readiness can block active tracking.

## Session recovery

At startup SessionManager restores saved values; auto-login asks Backend to validate the central refresh token **and** existing Despatch session. A backend restart can invalidate only the latter, so the app must return to login even when it still holds a refresh token. For a protected request, the interceptor adds bearer, `X-Session-Id` and `X-Refresh-Token`. An HTTP 409 with `X-New-Access-Token` updates the token and replays once. Keep this distinct from an operation response with `canRetry`, which asks the user to confirm a business action.

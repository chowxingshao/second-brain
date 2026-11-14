---
created: 2026-11-14
status: active
tags: [despatch, mobile, auth, cloud-verification]
---

# Despatch_Mobile - Auth and Sessions

Source: [auth feature at `5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/auth), reviewed 2026-11-14. Related: [[Despatch_Mobile]] · [[Despatch_Backend - Auth and Sessions]] · [[cloudverification-api - Mobile Login Flow]].

Mobile sends credentials, its stable device ID and optional FCM token to [[Despatch_Backend]] at `/auth/mobile-login`. The backend forwards the request to [[Cloud Verification]] with application code `DPA`. The client never calls Cloud Verification directly.

The [login outcome](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/auth/domain/entities/login_outcome.dart) can require company selection, a device name, device approval or confirmation to replace another session. The UI gathers the missing choice and retries the same login path. A fully successful response contains a Despatch session ID, access token, refresh token and user profile; [LoginController](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/auth/presentation/controllers/login_controller.dart) then marks the user authenticated.

[SessionManager](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/session/session_manager.dart) persists the session; the [auth interceptor](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/network/interceptors/auth_interceptor.dart) adds bearer, session and refresh headers to later Despatch API requests. `mobile-auto-login` uses the stored session and refresh token. A backend HTTP 409 carrying `X-New-Access-Token` updates the token and retries the request once; an expired session sends the user back to login. The [Dio client](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/network/dio_client.dart) wires those interceptors.

The [device ID store](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/session/device_id_store.dart) gives the installation a stable `DPA-` identifier. The app also supports password recovery through [auth remote calls](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/auth/data/datasources/auth_remote_data_source.dart). Cloud Verification owns subscription and device approval policy; Despatch Backend owns the tenant connection session. See [[Despatch - Cloud Verification Integration]].

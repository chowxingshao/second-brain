---
created: 2026-11-17
tags: [despatch, despatch-mobile, feature, onboarding]
status: active
---

# despatch-mobile Feature - Onboarding

A one-time page view after the first sign-in that asks for the permissions the job needs: location, camera and notifications. It then offers biometric sign-in and finishes. The router keeps sending the user here until it is completed or skipped.

Related: [[despatch-mobile]] · [[despatch-mobile Feature - Auth]] · [[despatch-mobile - Tracking and Sync]] · [[despatch-mobile - Architecture]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [onboarding feature](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/onboarding) · [permission_service.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/permissions/permission_service.dart) · [onboarding_gate.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/app/router/onboarding_gate.dart)

## Pages

| Page | Asks for | Why |
| --- | --- | --- |
| Location | `locationWhenInUse` | GPS tracking while delivering |
| Camera | `camera` | QR scanning at collection and proof photos |
| Notifications | `notification` | Push from Cloud Verification (return assignments) |
| Biometrics | Enable Face ID or fingerprint, if available | Quick re-login |
| Done | — | Marks onboarding complete |

A denied-forever permission shows "Open settings". Every page can be skipped.

## Behaviour

- Completion is stored by `OnboardingGate`. The router's redirect reads it, so a returning user never sees onboarding flash.
- Permissions are requested only if not already granted.

## Gotchas

- Only **"while in use"** location is requested. Tracking while the screen is off relies on Android's foreground-service notification; on iOS, background updates may stop when the app is suspended. The tracking controller reports a missing permission as a blocked state, with a Fix button (see [[despatch-mobile - Tracking and Sync#When tracking runs]]).
- Asking for notification permission is pointless today, because the app has no push handlers (see [[despatch-mobile - Architecture#Push notifications]]). The OS still shows background pushes once permission is granted.

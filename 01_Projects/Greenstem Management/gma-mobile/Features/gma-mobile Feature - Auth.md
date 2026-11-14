---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Auth

The `gma-mobile` side of the Auth module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Auth]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Auth]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/auth/`, the sanctioned cross-cutting identity slice.

- **Screens**:
  - `LoginScreen`: email and password, plus biometric sign-in.
  - `SignUpScreen`: despite the name, the two-step **activation** flow. Step 1 verifies email and code and shows admin-set fields (email, role, department) as read-only; step 2 collects the rest and the password.
  - `ForgotPasswordScreen`: requests a reset OTP. Shows a hint and an "Activate your account" link because the backend silently ignores invitees.
  - `OtpVerificationScreen`: shared code-entry UI for activation and reset.
  - `ResetPasswordScreen`: sets a new password with the code; the backend validates the code in the same call.
- **State**: `AuthController` (keep-alive) owns `CurrentUser` and hydrates it from `/auth/me` when a stored session is restored. A failed hydration clears the session so the router sends the user to login. `currentUserProvider` exposes just the user.
- **Roles**: `Role` enum (`user`, `admin`, `superAdmin`) with one `canX` getter per backend policy. `Role.fromApi` accepts both `SuperAdmin` (users list) and `Super-Admin` (`/auth/me`). `RoleGate` hides role-gated entry points across the app.
- **Tokens**: both tokens live only in `flutter_secure_storage`. `AuthInterceptor` attaches the bearer token and refreshes once on a `401`, storing the rotated pair. `SessionManager` drives go_router redirects by session status only; there is no per-route role guard, so a role-gated screen opened directly still renders and its calls fail with `403`.
- **Biometric sign-in** is a convenience over the same email/password login. It re-uses a credential set saved in secure storage (`CredentialStore`); it is not a separate backend auth method. After an explicit sign-out, `BiometricAutoPromptGate` stops the login screen from auto-prompting straight away.
- **Logout**: best-effort unregisters the FCM token, calls logout, then clears the local session. Saved biometric credentials are kept.
- Anonymous calls (activation, reset) pass `BaseApi.skipAuth`.
- Endpoints used: `/auth/login`, `/auth/me`, `/auth/logout`, `/auth/forgot-password/otp`, `/auth/reset-password/otp`, `/auth/activation/verify`, `/auth/activation/complete`.

## Status and gaps

- Recent changes:
  - 2026-11-10: mobile version guard (426) and mobile app recording on login and refresh.

## Open questions

- The mobile docs say logout calls `AuthRepository.logout(refreshToken)` and revokes the refresh token server-side; the API's `POST /auth/logout` takes no body and ends the session from the bearer token. Probably the same effect; the wording could not be confirmed.

## Source docs

- [docs/features/auth.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/auth.md) — mobile auth slice
- [docs/06-security-and-auth.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/06-security-and-auth.md) — mobile token storage, RBAC, biometrics, logout

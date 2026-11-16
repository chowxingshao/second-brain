---
created: 2026-11-16
tags: [flutter-bedrock, flutter, authentication, security]
---

# flutter-bedrock - Auth and Security

Authentication is an optional adapter, disabled in the committed dev/staging/prod files. With `ENABLE_AUTH=true` in mock mode I get a deterministic admin/viewer demonstration: sign in from Settings, restore a session, log out, read Items publicly, and require `items.write` for mutations. This is an example contract, not a production identity system. [Auth guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/authentication.md) · [Mock backend](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_backend.dart)

Related: [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - Optional Capabilities]] · [[Cloud Verification Ecosystem]].

## Demo login path

1. The Settings screen displays Sign in only when auth is enabled. The login screen validates nonempty email/password and calls `authRepositoryProvider`.
2. `DemoAuthRepository.signIn` sends a public `POST /auth/login` through `BaseApi`. On success it hands the opaque token and mapped `CurrentUser` to `SessionManager`.
3. `SessionManager` stores the token through `SecureStorage`, caches it for the auth interceptor and notifies GoRouter. The user profile/roles live only in memory.
4. On startup, demo restoration reads the token and calls `/auth/me`; a rejected token signs out. `App` reloads the secure token on resume, while the repository owns whether a restored session is valid.
5. Demo logout calls `/auth/logout` and clears the local session regardless of the response.

[Settings](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/screens/settings_screen.dart) · [Login](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/auth/presentation/screens/login_screen.dart) · [Demo repository](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/auth/data/demo_auth_repository.dart) · [Session manager](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/session/session_manager.dart)

## Permission boundary

The mock identities carry `items.read` or both `items.read` and `items.write`. The router redirects unauthenticated create/edit attempts to login and disallowed writers to `/forbidden`; `safeReturnPath` restricts where login may return. More importantly, `MockBackend` rejects a write without a valid writer token. A real backend must enforce authorization too: the UI controls visibility and navigation, not access to data. [Route guards](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/route_guards.dart) · [Mock enforcement](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_backend.dart)

## What is deliberately unfinished

`AuthInterceptor` attaches a bearer token and can skip public endpoints, but it has no 401 refresh, token rotation, queued retry or terminal-unauthorized cleanup. `SessionManager` persists only one opaque token; there is no refresh-token/expiry model. `CurrentUser` is not persisted, so the backend-specific restoration call must reconstruct identity after cold start. The route constants for password recovery, OTP and reset exist, but no corresponding registered workflow exists. [Interceptor](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/interceptors/auth_interceptor.dart) · [Session manager](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/session/session_manager.dart) · [Routes](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/routes.dart)

`Env.validate` rejects `ENABLE_AUTH=true` with `API_MODE=remote`. That deliberate guard forces a product to implement `AuthRepository`, provider binding, startup restoration, response mapping, expiry/refresh/logout rules and tests before remote auth is enabled. It is not enough to change the base URL. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart) · [Repository contract](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/auth/domain/auth_repository.dart)

When using this template for a product in [[Cloud Verification Ecosystem]], I send app login/refresh requests to **that product's own backend**. The product backend delegates central identity and authorization to Cloud Verification and returns the product session response. Flutter Bedrock itself has no Cloud Verification client or such product backend integration; I must implement that product adapter and session contract. This keeps the ecosystem rule separate from the template's demo authentication.

## Security choices to retain

- Do not persist account passwords. `SecureStorage` keeps an opaque session token; legacy saved-password/email keys remain only for logout cleanup. [Secure storage](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/storage/secure_storage.dart)
- Never put server secrets in bundled `.env` assets. Production rejects mock transport and requires an HTTPS API URL. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart)
- Request/response/error bodies are off in network logs and sensitive headers are hidden. Keep the same standard if adding a crash reporter. [Network logger](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/interceptors/logging_interceptor.dart)
- Biometrics should unlock an appropriate refresh/session credential after a product designs it, never replay a stored password. [Auth guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/authentication.md)
- When adding refresh-on-401, use a separate bare client or a protected path so the refresh request cannot recurse through the same interceptor; guard retries to once per request and test concurrent failures. [Interceptor guidance](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/interceptors/auth_interceptor.dart)

---
created: 2026-11-16
tags: [flutter-bedrock, flutter, authentication, security]
---

# flutter-bedrock - Auth and Security

Authentication is an optional adapter, disabled in the committed dev/staging/prod files (defaults: [[flutter-bedrock - Optional Capabilities#Flags]]). With `ENABLE_AUTH=true` in mock mode I get a deterministic admin/viewer demonstration: sign in from Settings, restore a session, refresh an expired access token, log out, read Items publicly, and require `items.write` for mutations. This is an example contract, not a production identity system. The same note holds the two opt-in device protections: the privacy screen and certificate pinning. [Auth guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/authentication.md) · [Security guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/security.md) · [Mock backend](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart)

Related: [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Resilience and Connectivity]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Offline and Local Database]] · [[Cloud Verification Ecosystem]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Demo login path

1. The Settings screen displays Sign in only when auth is enabled. The login screen validates nonempty email/password and calls `authRepositoryProvider`.
2. `DemoAuthRepository.signIn` sends a public `POST /auth/login` through `BaseApi` (skipping auth and refresh). On success it hands the access token, the refresh token and the mapped `CurrentUser` to `SessionManager.markAuthenticated`.
3. `SessionManager` stores both tokens through `SecureStorage`, caches them for the interceptors and notifies GoRouter. The user profile and roles live only in memory.
4. On startup, `composeAuth` builds the repository, registers it as the session refresher and then calls `restore()`: it reads the tokens, then calls `/auth/me`. An access token that expired while the app was closed is renewed during that call. A refused session ends; a transient failure keeps it (see [[#Offline cold start]]). `App` also re-reads the secure tokens on resume, in case something outside the widget tree rotated them.
5. Demo logout calls `/auth/logout` (skipping refresh) and clears the local session regardless of the response.

[Settings](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/screens/settings_screen.dart) · [Login](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/auth/presentation/screens/login_screen.dart) · [Demo repository](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/auth/data/demo_auth_repository.dart) · [Auth composition](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/auth_composition.dart) · [Session manager](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/session/session_manager.dart)

## Token refresh

`SessionRefreshInterceptor` renews the session on a 401 and replays the request once. Its place in the chain is stated in [[flutter-bedrock - Networking and API Codegen#Interceptors]]: after `AuthInterceptor`, before retry and error mapping, so it sees the raw 401.

- **One refresh at a time.** Every 401 that arrives while a refresh runs waits for the same one. A counter (the epoch) rises after each successful refresh and is stamped on every request as it is sent. A request stamped with an older epoch already carried the old token, so its 401 is expected: it waits for any refresh in flight and is replayed, without refreshing again.
- **One replay.** A replayed request that is still unauthorised expires the session. Uploads (`FormData`) are replayed with a clone; a stream body is not replayed (the session is renewed, the caller can retry).
- **Requests that pass through untouched**: those marked `skipRefresh` or `skipAuth`, requests made while signed out, and every request when no refresher is registered (auth off).
- **The contract.** The auth repository implements `SessionRefresher`, one method that exchanges the stored refresh token for new tokens or throws an `AppException`. Its own requests must pass `skipAuth` and `skipRefresh`, otherwise its 401 would wait for itself. `SessionRefreshBridge` lets the network layer reach the registered refresher without importing the auth feature; `composeAuth` registers it.

Which failures keep the session and which end it is decided by `isTransientFailure`, used for refresh and for restore:

| Failure | Outcome |
| --- | --- |
| No connection, a dropped connection, a timeout, a cancellation, a server fault (5xx), maintenance, 408, 429, a certificate pin failure | Transient: the session is kept and the original request fails with the refresh error |
| Any other 4xx (the server answered) or an unrecognised failure | Refused: `expireSession` clears both tokens and the user |

A refresher that throws something other than an `AppException` is treated as a bug and expires the session (only the error type is logged). If `expireSession` itself fails on storage, the request still completes with its error. The demo token shape (2-minute access tokens, single-use refresh tokens valid for 7 days, `POST /auth/refresh`) is demo-only. Settings has "expire access token" and "expire whole session" buttons, shown only with the mock backend, to exercise both paths. [Refresh interceptor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/interceptors/session_refresh_interceptor.dart) · [Refresher and bridge](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/session/session_refresher.dart) · [Retry and refresh together](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/error-handling-and-logging.md) · [[flutter-bedrock - Resilience and Connectivity#How retry, refresh and pinning fit together]]

## Session generations

`SessionManager.generation` changes on every sign-in and every sign-out or expiry. Work started for a session captures it first and compares afterwards:

- The interceptor stamps it on each request. A 401 from an earlier session passes through: no refresh, no replay, no expiry, so a request is never replayed as the next user.
- A refresh started for an earlier session is not awaited by the new one, and an expiry never ends a newer session for an older one's failure.
- The refresher captures the generation before its request and passes it to `updateTokens(generation:)`, which ignores tokens from an earlier session. If a stale write lands anyway, the manager writes the current tokens back (or deletes them if signed out).
- `reload()` on resume does nothing while a sign-out runs, so requests never carry the previous account's token.

## Offline cold start

Opening the app offline with a stored token keeps the session: `restore()` treats a transient failure as "not refused". `CurrentUser` is not persisted, so it stays `null` while the status is authenticated. `AuthUserLoader` calls `loadCurrentUser()` when the connection returns or the app resumes, and Settings shows a "Signed in. Your account details will load when you're back online." line meanwhile. Known limit: a permission route opened before the user loads (a deep link to an admin page) is sent to `/forbidden` and stays there; the user navigates again. [User loader](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/auth/data/auth_user_loader.dart)

## Session expired and the return path

After expiry `lastSignOutReason` is `expired` (in memory only). `bedrockRedirect` sends the user to login from any page while it is, remembering the page in `?from=`. The login screen reads the reason once, shows a localized "session expired" notice, and acknowledges it so Back does not redirect again. After signing in, `safeReturnPath` accepts the `from` value only when it is an internal path whose route policy is returnable; anything else goes home. [Route policy](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/route_policy.dart) · [Router](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/app_router.dart)

## Session-end hooks

`SessionManager.addSessionEndHook` registers an async hook that runs every time a session ends (sign-out or expiry). The order inside the end routine matters:

1. Memory is cleared and the generation bumped.
2. Hooks run, one after another. A hook that throws is ignored here, so it must log its own failure.
3. Only then are the stored tokens (and legacy saved credentials) deleted.
4. Listeners, including the router, hear about it last, even if storage failed.

Running hooks before the token delete lets a hook persist a marker: an app killed between the steps still finds the token and the marker, so the next launch finishes the work. The database wipe is the one hook the template registers (with auth on); the wipe, its marker and recovery are in [[flutter-bedrock - Offline and Local Database#Session end]]. The registration order against `composeAuth` is in [[flutter-bedrock - Architecture]].

## Permission boundary

The mock identities carry `items.read` or both `items.read` and `items.write`. The route-policy table lists which routes need sign-in or a permission (create and edit need `items.write`). The router redirects an unauthenticated visit to login and a disallowed one to `/forbidden`; `safeReturnPath` restricts where login may return. More importantly, `MockBackend` rejects a write without a valid writer token (401, or 403 for a viewer). A real backend must enforce authorization too: the UI controls visibility and navigation, not access to data. Route policy detail is in [[flutter-bedrock - State and Routing]]. [Mock enforcement](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart)

## What is deliberately unfinished

`SessionManager` stores an access token and, when the backend issues one, a refresh token; there is no expiry model on the device, the backend's 401 is the signal. `CurrentUser` is not persisted, so the backend-specific restoration call must reconstruct identity after cold start. Password recovery, OTP and reset have no routes or screens: they wait for a backend that defines them. A real backend should also revoke the refresh token on logout; the demo backend does not. [Auth guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/authentication.md)

`Env.validate` rejects `ENABLE_AUTH=true` with `API_MODE=remote`. That deliberate guard forces a product to implement `AuthRepository` and `SessionRefresher`, replace the repository in `composeAuth`, add startup restoration, response mapping, expiry rules and tests before remote auth is enabled. It is not enough to change the base URL. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/env.dart) · [Repository contract](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/auth/domain/auth_repository.dart)

When using this template for a product in [[Cloud Verification Ecosystem]], I send app login/refresh requests to **that product's own backend**. The product backend delegates central identity and authorization to Cloud Verification and returns the product session response. Flutter Bedrock itself has no Cloud Verification client or such product backend integration; I must implement that product adapter and session contract. This keeps the ecosystem rule separate from the template's demo authentication.

## Security choices to retain

- Do not persist account passwords. `SecureStorage` keeps the session and refresh tokens; the legacy saved-password and email keys remain only for logout cleanup. Refresh tokens are never logged. [Secure storage](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/storage/secure_storage.dart)
- Never put server secrets in bundled `.env` assets. Production rejects mock transport and requires an HTTPS API URL. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/env.dart)
- Request/response/error bodies are off in network logs and sensitive headers are hidden. The Dio logger writes straight to Talker, so it bypasses `Redactor`: keep secrets out of URLs and custom headers, and add any custom auth header name to `hiddenHeaders`. [Network logger](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/interceptors/logging_interceptor.dart)
- Biometrics should unlock an appropriate refresh/session credential after a product designs it, never replay a stored password.
- Not included: screenshot blocking, root or jailbreak detection, a biometric app lock and WebView pinning.

## Privacy screen

`ENABLE_PRIVACY_SCREEN` hides app content in the app switcher, on every screen (default: [[flutter-bedrock - Optional Capabilities#Flags]]). Screenshots and screen recording keep working. Startup asks the platform once (`enablePrivacyScreen`); with the flag off no channel call is made and the overlay is not in the tree. A failed call falls back to the overlay with a warning.

| Platform | Mode | How |
| --- | --- | --- |
| Android 13+ (API 33) | native | `setRecentsScreenshotEnabled(false)` in `MainActivity`: the stored Recents snapshot is blank. The launcher can still show the live window in the Overview card until the user leaves Overview; only `FLAG_SECURE` (which also blocks screenshots) hides that |
| iOS | native | `AppDelegate.swift` covers each scene's window with the launch screen when it deactivates and removes it on activation. The cover also shows behind Control Center, the notification shade and the Face ID prompt |
| Android 7-12 (API 24-32) | overlay | `PrivacyOverlay` paints the surface colour over the app while it is inactive, hidden or paused. Best effort: Android may capture the snapshot before that frame |

To also block screenshots, add `FLAG_SECURE` in `MainActivity`; that is a product decision, since it blocks screen recording and some accessibility tools. [Privacy screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/security/privacy_screen/privacy_screen.dart) · [Overlay](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/security/privacy_screen/privacy_overlay.dart) · [Android](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/android/app/src/main/kotlin/com/example/flutterbedrock/MainActivity.kt) · [iOS](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/ios/Runner/AppDelegate.swift) · [Security composition](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/security_composition.dart)

## Certificate pinning

`ENABLE_CERT_PINNING` checks pinned hosts before any request bytes are sent (default: [[flutter-bedrock - Optional Capabilities#Flags]]).

- **What is covered.** Every dart:io `HttpClient` in the main isolate: the main Dio, the reachability probe and `NetworkImage`. `installCertificatePinning` runs in `bootstrap` before `configureDependencies` and sets `PinningHttpOverrides` as `HttpOverrides.global`. Its connection factory opens the TLS socket, lets normal chain validation run, hashes the leaf certificate's public key (SPKI, SHA-256, base64) and hands the socket over only on a match. Hosts not in `CERT_PINS` connect normally.
- **What is not covered.** Native SDKs (Firebase and other plugins), WebViews, platform networking code, plain `http://` URLs, and background isolates: `HttpOverrides.global` is per isolate, so the notification-action handler and FCM background handlers are not pinned. While pinning is on, every dart:io connection is direct (proxies are ignored) and `badCertificateCallback` is not consulted.
- **Configuration.** `CERT_PINS` is `host:pin,pin;host:pin,pin` and `CERT_PINS_EXPIRE` is a `YYYY-MM-DD` date (empty means never). Both are parsed only while the flag is on. Hosts match exactly (no wildcard, port or scheme).
- **Pin count.** Each host needs at least 2 different pins: the current key and a backup key. Startup refuses fewer, a pin that is not a canonical 32-byte base64 hash, a bad date, an empty `CERT_PINS`, and, in remote mode, an `API_BASE_URL` that is not HTTPS or whose host is not pinned. Pins are public-key hashes, not secrets.
- **Expiry.** From `CERT_PINS_EXPIRE`, compared with the Kuala Lumpur calendar date (UTC+8), the app stops enforcing pins and `bootstrap` logs a warning, so a build nobody updated is not locked out by a rotation it never saw. Expiry is checked at startup only.
- **Rotation.** Add the next key's pin beside the current and backup pins, release, wait until most installs have it (the force-update gate can require it), move the server to the new key, then remove the retired pin in a later release. Never fewer than 2 pins. Reusing the key on renewal keeps the pin unchanged.
- **When a pin does not match.** The socket is destroyed before the request is written, so no token or body leaves the device. The request fails with `CertificatePinningException` and `AppErrorView` shows a "can't connect securely" message. It is not retried, the offline banner does not show (the probe counts it as reachable) and a refresh that fails this way keeps the session; see [[flutter-bedrock - Resilience and Connectivity#How retry, refresh and pinning fit together]]. The mismatch is logged as an error with the host and the received hash, never the expected pins. A bad pin in a release locks every install out of that host: test pins against staging and always ship a backup pin. The force-update gate cannot rescue it, because the version-policy check goes through the pinned API host; recovery is `CERT_PINS_EXPIRE` plus store updates.

[Pin set](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/security/pinning/pin_set.dart) · [HTTP overrides](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/security/pinning/pinning_http_overrides.dart) · [Mismatch type](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/security/pinning/certificate_pin_mismatch.dart) · [Retry](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/interceptors/retry_interceptor.dart) · [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/bootstrap.dart)

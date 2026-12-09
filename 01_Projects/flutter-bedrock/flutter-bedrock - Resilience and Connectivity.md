---
created: 2026-12-09
tags: [flutter-bedrock, flutter, resilience]
---

# flutter-bedrock - Resilience and Connectivity

How the template behaves when the network is bad: how it decides it is online, what the offline banner shows, which failed requests it retries, and what happens when the connection returns. Token refresh and certificate pinning meet retry here, so the three are described together and agree with [[flutter-bedrock - Auth and Security]].

Related: [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Offline and Local Database]] · [[flutter-bedrock - App Gates and Product Services]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Online status

"Online" means two things when the reachability check is on: a network interface is up and the backend answers. `ConnectivityService` is the interface-level contract (`isOnline()` and an `onlineChanges` stream). `ConnectivityPlusService` implements it over `connectivity_plus`; an empty or unknown result counts as online, so a platform quirk never shows a false banner. Wi-Fi without internet still reads as online at this level, and requests then fail with `NetworkException`. `AssumeOnlineConnectivityService` is the always-online stand-in for widget tests and the catalog. [Connectivity service](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/connectivity/connectivity_service.dart) · [Providers](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/providers.dart)

`onlineStatus(service)` turns the stream into a `bool` stream with a grace period. Going online is immediate and cancels a pending offline. Going offline waits 2 seconds, because Android briefly reports no network during a Wi-Fi and mobile handoff. It emits only on change. `onlineStatusProvider` exposes it, and `App` feeds it to `OnlineStatusScope`.

## Backend reachability check

With `ENABLE_REACHABILITY_CHECK` on, `configureDependencies` registers `ReachabilityConnectivityService` as the `ConnectivityService`. It wraps the interface service and confirms the backend with `HttpReachabilityProbe`, which requests `API_BASE_URL` plus `HEALTH_CHECK_PATH`. Defaults for both settings are in [[flutter-bedrock - Optional Capabilities#Flags]]. A path must start with a single `/`; `Env` rejects anything else.

- **Any HTTP reply counts as reachable**, including a 404 or 500. A connection error, a timeout or a TLS failure does not. So the default `/` works against any backend; a cheap route such as `/health` keeps the probe light.
- **The probe has its own Dio**: no auth, retry or logging, a 5 second timeout, and `validateStatus` accepting every status. In mock mode it shares the mock adapter, so it probes the mock.
- **When it probes**: at the first read, when the interface comes up, on resume after a pause, and when a real request fails to connect. While unreachable it retries after 2s, 4s, 8s, 16s and 32s, then every 60s. It stops while the app is in the background (`App` calls `pause()` and `resume()` from the lifecycle listener); a resume without a pause does nothing.
- **Real requests help**: `ReachabilityInterceptor`, first in the Dio chain ([[flutter-bedrock - Networking and API Codegen#Interceptors]]), reports any reply (even an error status) as reachable at once and asks for a probe on a connection failure.
- **Stale answers are dropped**: a probe that started before the latest interface change or reported success is ignored, and an interface that returns starts a fresh probe.
- **A pin mismatch is reachable**: something answered on that host, and reporting offline would hide the security error. See [[flutter-bedrock - Auth and Security#Certificate pinning]].

With the flag off, no probe exists (`configureDependencies` registers `ReachabilityConnectivityService` only when the check is on), so online means only that an interface is up. With the flag on, a base URL that does not answer, or an empty one, makes every probe fail, so the banner shows offline and retries are skipped. `.env.prod` ships `API_BASE_URL` empty, which `Env.validate` rejects until a real HTTPS URL is set; dev and staging use the mock adapter, so their probe answers from the mock. [Reachability service](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/connectivity/reachability_connectivity_service.dart) · [Probe](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/connectivity/http_reachability_probe.dart) · [Reachability interceptor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/interceptors/reachability_interceptor.dart) · [Injector](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/injector.dart)

## Offline banner

Every `AppScaffold` shows `AppOfflineBanner` under the app bar while `OnlineStatusScope` reports offline. A screen opts out with `AppScaffold(showOfflineBanner: false)`. The strip uses the warning tone, an offline icon and a localized message; its live region is always in the tree, so screen readers announce it when it appears, and it grows with the house motion tokens (instantly under reduced motion). In mock mode, Settings has "Dev: simulate unreachable backend" (`MockScenario.offline`), which makes every request fail with a connection error so the banner can be seen; "Dev: reset demo" clears it. [Banner](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/feedback/app_offline_banner.dart) · [App root](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/app.dart)

A second, separate banner marks saved data shown from the local cache; that belongs to [[flutter-bedrock - Offline and Local Database#The saved-data banner]].

## Retry

`RetryInterceptor` sits after refresh and before error mapping ([[flutter-bedrock - Networking and API Codegen#Interceptors]]). `RetryPolicy` holds the numbers.

| Setting | Value |
| --- | --- |
| Attempts | at most 2 retries (`maxRetries`) |
| Statuses | 502, 503, 504 |
| Other failures | connection error, connect, send and receive timeouts |
| Default methods | GET and HEAD |
| Backoff | `min(4 s, 400 ms × 2ⁿ)` for retry n from 0, scaled by jitter between 0.5 and 1.0 |

- **Which requests**: GET and HEAD by default. Any other call opts in with `retry: true` on `BaseApi` (do it only for idempotent PUT/DELETE, or a POST with an idempotency key). A GET opts out with `retry: false`. `FormData` bodies and streamed responses (SSE) are never retried.
- **Which failures**: only the transient list above. A 4xx, a parse failure, a cancellation and a certificate pin mismatch are not retried.
- **Waiting**: the computed backoff, or a `Retry-After` header (seconds or an HTTP date) when it is 4 seconds or less. A longer `Retry-After` gives up at once.
- **Offline**: it fails fast while `isOnline` reports offline, using the same `ConnectivityService` as the banner. If that check throws, it assumes online.
- **Cancellation**: it stops if the request's `CancelToken` was cancelled during the wait.
- **Replay**: a retry goes through `Dio.fetch`, re-entering the whole chain, so `AuthInterceptor` attaches the current token. A retry that fails is rejected once, not mapped and logged again.

A 502/503/504 therefore passes the refresh interceptor untouched (it only acts on a 401), is retried up to twice, and then reaches `ErrorInterceptor`. A 503 that survives retries maps to `MaintenanceException`; the app-gate maintenance screen is in [[flutter-bedrock - App Gates and Product Services#App gates]]. [Retry interceptor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/interceptors/retry_interceptor.dart) · [Error handling guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/error-handling-and-logging.md)

## How retry, refresh and pinning fit together

- **Retry and refresh**: refresh handles a 401, retry handles transient failures and statuses; their triggers do not overlap. Each replays through the full chain once per pass. A refresh that fails for a transient reason (offline, timeout, 5xx, 408, 429, a pin failure) keeps the session and fails the original request with that error; the rules are in [[flutter-bedrock - Auth and Security#Token refresh]].
- **Pinning**: a pin mismatch closes the socket before any request bytes are sent. `RetryInterceptor` skips it, `ReachabilityInterceptor` and the probe treat it as "something answered", `mapDioException` turns it into `CertificatePinningException`, and a refresh that fails this way keeps the session. So a pin failure is shown as a secure-connection error, never as offline and never retried.

## When the connection returns

- **Lists**: `PagedListController` listens to `onlineStatusProvider`. On a change from offline to online, if the list is in an error state (or a background revalidation failed) and nothing is loading, it calls `refresh()`. A list that loaded fine is left alone. [Controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/state/paged_list_controller.dart)
- **Signed-in user**: with auth on, `AuthUserLoader` loads the current user on reconnect and on resume if the session was kept without a user (an offline cold start). See [[flutter-bedrock - Auth and Security#Offline cold start]].
- **Probe**: a resume restarts probing; the loader and the lists react to the status that results.
- **Saved data**: how cached reads and the saved-data banner behave offline is in [[flutter-bedrock - Offline and Local Database#ReadCache and freshness]] and [[flutter-bedrock - Offline and Local Database#The saved-data banner]].

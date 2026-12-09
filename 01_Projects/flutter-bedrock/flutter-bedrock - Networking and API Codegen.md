---
created: 2026-11-16
tags: [flutter-bedrock, flutter, networking, api, codegen]
---

# flutter-bedrock - Networking and API Codegen

I keep one configured Dio client for the app. Both the hand-written `BaseApi` route and the generated OpenAPI client use it, so authentication, token refresh, retry, typed errors, logging and mock transport have one policy. The Items feature demonstrates the hand-written adapter; generated-client tests demonstrate the other path without making generated models domain entities. [Dio construction](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/dio_client.dart) · [Generated provider](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/generated_api_provider.dart) · [Items adapter](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/data/item_repository_impl.dart)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - Optional Capabilities]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Configured transport

`buildDio` takes the validated base URL and connect/receive timeouts from `Env` and sets the JSON content type. Its signature is `buildDio(env:, sessionManager:, bridge:, logger:, adapter:, isOnline:, reachability:)`. `bridge` is the `SessionRefreshBridge`: Dio is built before the auth repository exists, so the refresh interceptor reads the registered refresher from the bridge at call time (it is empty when auth is off). `adapter` is the in-process `MockDioAdapter` in mock mode. The swap happens in `bootstrap` and reaches Dio through `configureDependencies(env, adapter:)`, so core does not depend on demo code. `isOnline` and `reachability` come from the connectivity service; see [[flutter-bedrock - Resilience and Connectivity]]. [Dio client](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/dio_client.dart) · [Injector](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/injector.dart) · [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/bootstrap.dart)

## Interceptors

This is the one place that states the order. `buildInterceptors` installs them like this, and every other note links here:

| # | Interceptor | Source | Job |
| --- | --- | --- | --- |
| 0 | `ReachabilityInterceptor` | `interceptors/reachability_interceptor.dart` | Only when the reachability check is on. First, so it sees the raw `DioException`. Any reply marks the backend reachable; a connection failure asks for a probe |
| 1 | `AuthInterceptor` | `interceptors/auth_interceptor.dart` | Adds `Authorization: Bearer <sessionToken>` unless the request skips auth |
| 2 | `SessionRefreshInterceptor` | `interceptors/session_refresh_interceptor.dart` | On a 401, renews the session once and replays the request. Needs the raw 401, so it sits before error mapping |
| 3 | `RetryInterceptor` | `interceptors/retry_interceptor.dart` | Retries transient failures of safe requests |
| 4 | `ErrorInterceptor` | `interceptors/error_interceptor.dart` | Places a typed `AppException` in `DioException.error`; keeps one an earlier interceptor already attached |
| 5 | Logging (`buildLoggingInterceptor`) | `interceptors/logging_interceptor.dart` | Records the possibly mapped outcome last, through the shared Talker timeline; hides `Authorization`, `Cookie`, `Set-Cookie` and `X-Api-Key`, and omits request, response and error bodies |

The order is deliberate:

- Refresh and retry both replay through `Dio.fetch`, so a replay re-enters the whole chain and `AuthInterceptor` attaches the current token again. That is why `AuthInterceptor` is idempotent: flags in `extra` keep a `skipAuth` request unauthenticated on replays and drop a token it attached if the session has ended.
- A replay that fails is rejected once (the nested chain already mapped and logged it), so the outer levels do not map or log it twice.
- The refresh rules are in [[flutter-bedrock - Auth and Security#Token refresh]]; the retry rules, statuses and backoff are in [[flutter-bedrock - Resilience and Connectivity#Retry]]. A certificate pin failure is neither refreshed nor retried; see [[flutter-bedrock - Auth and Security#Certificate pinning]].

[Interceptor order](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/dio_client.dart) · [Interceptors folder](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/lib/core/network/interceptors)

| Piece | What it guarantees | What a product still chooses |
| --- | --- | --- |
| `BaseApi` | Wraps common calls in `Result<T>` with typed failures | Endpoint models, parsers and domain mapping |
| `ErrorInterceptor` | A typed `AppException` on every failure | Backend-specific error body parsing |
| `SessionRefreshInterceptor` | One shared refresh, one replay, session kept or ended by the rules | The backend's refresh call (`SessionRefresher`) |

## Skipping auth and refresh

`BaseApi.skipAuth` (`x-skip-auth`) marks public calls such as login. `BaseApi.skipRefresh` (`x-skip-refresh`) marks calls whose 401 must not trigger a refresh: the refresh call itself, sign-in and sign-out. Where both apply, spread both: `{...BaseApi.skipAuth, ...BaseApi.skipRefresh}`. Each interceptor removes its header before dispatch and remembers the choice in `extra`, so replays keep it. A refresh request that did not skip both would wait on its own 401 and never settle. [BaseApi](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/base_api.dart) · [Session refresher](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/session/session_refresher.dart)

## BaseApi surface and failure boundary

`BaseApi` provides typed JSON GET/POST/PUT/DELETE, multipart POST/PUT, byte downloads and SSE streams. JSON verbs take a parser and return `Future<Result<T>>`; they also take `retry:` to override the retry policy for one call. It turns empty/204 bodies into an empty map for void parsers, and hands lists/primitives to the parser under a `data` key. Dio errors, parse failures and unexpected exceptions become typed failures instead of leaking into a feature screen. Multipart assembly keeps `MultipartFile` out of feature data sources; downloaded bytes retain typed error mapping. [BaseApi](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/base_api.dart)

The SSE helpers are opt-in transport primitives. `sse` yields JSON `data:` objects; `sseEvents` also retains `event:` names. Both use `CancelToken` for actual request cancellation, set a zero receive timeout on the long-lived response, and apply a separate idle timeout (60 seconds by default) to catch a silent stall. Streams are never retried by `RetryInterceptor`. A feature owns reconnect/backoff and business interpretation. [SSE implementation](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/base_api.dart) · [SSE event type](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/sse_event.dart)

## Hand-written and generated paths

The Items `ItemRepositoryImpl` maps raw JSON to `Item`/`ItemPage`, validates the two known status strings and translates drafts back to the sample wire shape. Its contract returns `FutureResult` for list/get/create/update/delete. When the database is on, `CachedItemRepository` wraps it; that is in [[flutter-bedrock - Example Feature and Mocks]]. The transport model cannot dictate what a product's domain entity is. [Domain contract](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/domain/item.dart) · [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/data/item_repository_impl.dart)

`openapi/openapi.yaml` is a sample server contract; it now includes `POST /auth/refresh` (`refreshSession`) next to login, logout and `/auth/me`, and the committed client has the matching `refreshRequest` model. `tool/api_codegen.dart` downloads/checks the pinned OpenAPI Generator JAR (`7.26.0` with SHA-256 lock), generates Dart Dio code in a temporary workspace, and compares committed output in `--check` mode. The client lives in `packages/bedrock_api`; normal app setup uses that committed output and does not need Java merely to run. `generatedApiProvider` passes the already configured Dio and `interceptors: []` so the generated constructor does not add a second auth policy. A generated-client 401 is therefore refreshed and replayed by the shared chain like any other request. [Codegen tool](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/api_codegen.dart) · [Generator lock](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/api_codegen.lock.json) · [OpenAPI guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/openapi-generation.md) · [Generated auth API](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/packages/bedrock_api/lib/src/api/auth_api.dart)

When the backend changes, I replace the sample spec, regenerate, commit spec/config/client together, and map generated response and error shapes in a feature adapter. I verify 204 deletes, validation fields, unknown wire enums and missing records. The client generator's enum fallback prevents a decoding crash, but a mapper still decides how an unknown value appears in the product. [Generated-client tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/core/network/generated_client_test.dart)

## Mobile network constraints

`API_MODE=mock` never opens a socket. Remote mode needs a device-reachable endpoint and platform transport policy; `localhost` on a physical phone means the phone. Production configuration must use HTTPS. Bundled environment values are readable from the app binary, so secrets remain on a backend, not in `.env.prod`. With certificate pinning on, remote mode also needs an HTTPS URL whose host is pinned ([[flutter-bedrock - Auth and Security#Certificate pinning]]). The reachability probe and its path setting are in [[flutter-bedrock - Resilience and Connectivity]]; flag defaults are in [[flutter-bedrock - Optional Capabilities#Flags]]. [Env validation](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/env.dart) · [Networking guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/networking-and-api.md)

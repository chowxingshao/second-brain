---
created: 2026-11-16
tags: [flutter-bedrock, flutter, networking, api, codegen]
---

# flutter-bedrock - Networking and API Codegen

I keep one configured Dio client for the app. Both the hand-written `BaseApi` route and the generated OpenAPI client use it, so authentication, typed errors, logging and mock transport have one policy. The Items feature demonstrates the hand-written adapter; generated-client tests demonstrate the other path without making generated models domain entities. [Dio construction](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/dio_client.dart) · [Generated provider](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/composition/generated_api_provider.dart) · [Items adapter](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/data/item_repository_impl.dart)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Errors Logging and Persistence]].

## Configured transport

`buildDio` takes the validated base URL and connect/receive timeouts from `Env`, sets JSON content type and optionally installs the in-process `MockDioAdapter`. It adds interceptors in source order: bearer auth, typed error mapping, then redacted Talker logging. The adapter swap happens in `bootstrap`, not inside core, so core does not depend on demo code. [Dio client](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/dio_client.dart) · [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart)

| Piece | What it guarantees | What a product still chooses |
| --- | --- | --- |
| `AuthInterceptor` | Adds `Authorization: Bearer <sessionToken>` unless the `x-skip-auth` marker is present | Refresh/expiry/replay protocol |
| `ErrorInterceptor` | Places a typed `AppException` in `DioException.error` | Backend-specific error body parsing |
| Logging interceptor | Uses the shared Talker timeline, hides sensitive headers and omits request/response/error bodies | External reporting transport and redaction policy |
| `BaseApi` | Wraps common calls in `Result<T>` with typed failures | Endpoint models, parsers and domain mapping |

`BaseApi.skipAuth` marks public calls such as login. The auth interceptor removes that marker before dispatch. It does **not** implement 401 refresh; add a backend-specific, guarded refresh flow when adopting a real API. [Auth interceptor](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/interceptors/auth_interceptor.dart)

## BaseApi surface and failure boundary

`BaseApi` provides typed JSON GET/POST/PUT/DELETE, multipart POST/PUT, byte downloads and SSE streams. JSON verbs take a parser and return `Future<Result<T>>`. It turns empty/204 bodies into an empty map for void parsers, and hands lists/primitives to the parser under a `data` key. Dio errors, parse failures and unexpected exceptions become typed failures instead of leaking into a feature screen. Multipart assembly keeps `MultipartFile` out of feature data sources; downloaded bytes retain typed error mapping. [BaseApi](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/base_api.dart)

The SSE helpers are opt-in transport primitives. `sse` yields JSON `data:` objects; `sseEvents` also retains `event:` names. Both use `CancelToken` for actual request cancellation, disable Dio's ordinary receive timeout on the long-lived response, and apply a separate idle timeout to catch a silent stall. A feature owns reconnect/backoff and business interpretation. [SSE implementation](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/base_api.dart) · [SSE event type](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/sse_event.dart)

## Hand-written and generated paths

The Items `ItemRepositoryImpl` maps raw JSON to `Item`/`ItemPage`, validates the two known status strings and translates drafts back to the sample wire shape. Its contract returns `FutureResult` for list/get/create/update/delete. The transport model cannot dictate what a product's domain entity is. [Domain contract](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/domain/item.dart) · [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/data/item_repository_impl.dart)

`openapi/openapi.yaml` is a sample server contract. `tool/api_codegen.dart` downloads/checks the pinned OpenAPI Generator JAR (`7.26.0` with SHA-256 lock), generates Dart Dio code in a temporary workspace, and compares committed output in `--check` mode. The client lives in `packages/bedrock_api`; normal app setup uses that committed output and does not need Java merely to run. `generatedApiProvider` passes the already configured Dio and `interceptors: []` so the generated constructor does not add a second auth policy. [Codegen tool](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/api_codegen.dart) · [Generator lock](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/api_codegen.lock.json) · [OpenAPI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/openapi-generation.md)

When the backend changes, I replace the sample spec, regenerate, commit spec/config/client together, and map generated response and error shapes in a feature adapter. I verify 204 deletes, validation fields, unknown wire enums and missing records. The client generator's enum fallback prevents a decoding crash, but a mapper still decides how an unknown value appears in the product. [Generated-client tests](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/core/network/generated_client_test.dart)

## Mobile network constraints

`API_MODE=mock` never opens a socket. Remote mode needs a device-reachable endpoint and platform transport policy; `localhost` on a physical phone means the phone. Production configuration must use HTTPS. Bundled environment values are readable from the app binary, so secrets remain on a backend, not in `.env.prod`. [Env validation](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart) · [Networking guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/networking-and-api.md)

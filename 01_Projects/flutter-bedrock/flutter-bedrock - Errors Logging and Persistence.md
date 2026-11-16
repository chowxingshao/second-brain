---
created: 2026-11-16
tags: [flutter-bedrock, flutter, errors, logging, storage]
---

# flutter-bedrock - Errors Logging and Persistence

I make failure explicit at the network and repository boundary. `Result<T>` is sealed as `Success<T>` or `Failure<T>` with an `AppException`; presentation must handle both. A Riverpod provider can throw a typed exception to expose `AsyncError`, but a domain repository should return `Result` rather than leak Dio or parser failures. [Result](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/result/result.dart) · [Architecture](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/architecture.md)

Related: [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - Optional Capabilities]].

## Error translation

`ErrorInterceptor` attaches a mapped exception to `DioException.error`. `BaseApi` reads that mapping and wraps it in `Failure`; it also catches parsing and unexpected errors as `UnknownException`. `ErrorMapper` handles timeouts, cancellation, connection/certificate errors and HTTP response classes. It makes only loose assumptions about body shape, so a product adjusts the extraction functions to match its backend. [Interceptor](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/interceptors/error_interceptor.dart) · [Mapper](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/error/error_mapper.dart) · [BaseApi](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/base_api.dart)

| Input | Typed outcome | UI implication |
| --- | --- | --- |
| Timeout/connection/certificate | `TimeoutException` or `NetworkException` | Explain retry/offline state |
| 401 / 403 | `UnauthorizedException` / `ForbiddenException` | Session or permission handling belongs to the product policy |
| 404 / 409 | `NotFoundException` / `ConflictException` | Missing record or conflicting mutation |
| 400 / 422 | `ValidationException` | Bind `errors` field keys to localized control messages |
| 503 / other 5xx | `MaintenanceException` / `ServerException` | Service unavailable or server failure |
| Cancellation / malformed body | `CancelledException` / `UnknownException` | Avoid presenting cancellation as an ordinary server error; investigate bad contracts |

The mapper extracts a human message from `message`, `error`, `detail`, then a non-code `title`; a machine code comes from `code`, `errorCode`, or a dotted code-shaped `title`. It avoids showing HTML error pages as text. Validation fields may be in `errors` or `details.fields`, while additional top-level fields become `details`. This is a starting heuristic, not a universal ASP.NET or Cloud Verification envelope. [Error mapper](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/error/error_mapper.dart)

## Logging and global faults

`AppLogger` wraps one Talker instance, shared with the Dio logger and Riverpod observer. `bootstrap` installs Flutter framework, platform and guarded-zone error handlers. Network bodies are disabled by default because endpoints may include credentials or personal data, and bearer/cookie/API-key headers are hidden. A product that adds Sentry or another transport should keep that redaction policy at the same boundary. [Logger](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/logging/app_logger.dart) · [Network logger](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/interceptors/logging_interceptor.dart) · [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart)

## Storage roles

| Store | Use | Do not use it for |
| --- | --- | --- |
| `KeyValueStore` / SharedPreferences | Small nonsecret preferences such as theme/locale and a background-isolate API URL mirror | Passwords or large offline datasets |
| `SecureStorage` / platform keychain-keystore | Opaque session token; deletes legacy remembered credential keys on logout | A claim that the remote token is still valid |
| Optional Drift `AppDatabase` | One sample `CacheEntries` table with key/value/updated-at; registered only when enabled | Automatic offline sync, conflict resolution or product tables |

[Preference store](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/storage/key_value_store.dart) · [Secure storage](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/storage/secure_storage.dart) · [Drift database](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/storage/app_database.dart)

The theme and locale controllers persist independently. Renaming a package changes preference key prefixes via the setup tool; changing an app/bundle ID creates a separate installed application and does not migrate the old app's storage. `SessionManager` caches a token but needs a product-specific restore/refresh policy to prove a remote session. Drift's sample cache has schema version 1 and upsert/read/delete/clear helpers; real tables and migrations belong to the consuming product. [Local persistence guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/local-persistence.md) · [Session manager](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/session/session_manager.dart)

## A failure-handling rule for features

Translate the wire error at the data boundary, decide UI state in the controller, and show a localized message/retry or field hint in presentation. Do not cast a response body in a widget or show raw backend diagnostics. The Items form is the concrete example: server `VALIDATION_ERROR` fields become localized inline errors; `ITEM_EXISTS` becomes a conflict message. [Item form](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/item_form_screen.dart) · [Mock error shape](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_backend.dart)

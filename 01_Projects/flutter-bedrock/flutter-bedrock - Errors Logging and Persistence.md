---
created: 2026-11-16
tags: [flutter-bedrock, flutter, errors, logging, storage]
---

# flutter-bedrock - Errors Logging and Persistence

The Drift database moved to [[flutter-bedrock - Offline and Local Database]]. This note keeps errors, logging, crash reporting, secure storage and preferences. The name stays so links keep working.

I make failure explicit at the network and repository boundary. `Result<T>` is sealed as `Success<T>` or `Failure<T>` with an `AppException`; presentation must handle both. A Riverpod provider can throw a typed exception to expose `AsyncError`, but a domain repository should return `Result` rather than leak Dio or parser failures. [Result](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/result/result.dart) · [Architecture](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/architecture.md)

Related: [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Resilience and Connectivity]] · [[flutter-bedrock - Offline and Local Database]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Error translation

`ErrorInterceptor` attaches a mapped exception to `DioException.error`, unless an earlier interceptor already attached an `AppException` (the session refresh does, for example "offline" on a 401 whose refresh could not reach the server); that one is kept. `BaseApi` reads the mapping and wraps it in `Failure`; it also catches parsing and unexpected errors as `UnknownException`. `ErrorMapper` (`mapDioException`) handles timeouts, cancellation, connection and certificate errors, pin mismatches and HTTP response classes. It makes only loose assumptions about body shape, so a product adjusts the extraction functions to match its backend. The interceptor's place in the chain is in [[flutter-bedrock - Networking and API Codegen#Interceptors]]. [Interceptor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/interceptors/error_interceptor.dart) · [Mapper](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/error/error_mapper.dart) · [Exceptions](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/error/app_exception.dart) · [BaseApi](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/base_api.dart)

| Input | Typed outcome | UI implication |
| --- | --- | --- |
| Timeout (connect, send, receive) | `TimeoutException` | Explain retry |
| Connection error, bad certificate | `NetworkException` | Explain retry or offline state |
| Pinned host's certificate did not match | `CertificatePinningException` | Not retried, not treated as offline, keeps the session; `AppErrorView` shows "can't connect securely". See [[flutter-bedrock - Auth and Security#Certificate pinning]] |
| 401 / 403 | `UnauthorizedException` / `ForbiddenException` | Session or permission handling belongs to the product policy; the 401 refresh path is in [[flutter-bedrock - Auth and Security]] |
| 404 / 409 | `NotFoundException` / `ConflictException` | Missing record or conflicting mutation |
| 400 / 422 | `ValidationException` | Bind `errors` field keys to localized control messages |
| 503 | `MaintenanceException` | Localized maintenance text in `AppErrorView`; planned maintenance is announced by the version policy instead |
| Other 5xx | `ServerException` | Server failure |
| Cancellation, DioException `unknown`, other statuses | `CancelledException` / `UnknownException` | Avoid presenting cancellation as a server error; investigate bad contracts |

The mapper extracts a human message from `message`, `error`, `detail`, then a non-code `title`; a bare string body counts too, unless it looks like HTML. A machine code comes from `code`, `errorCode`, or a dotted code-shaped `title`. Validation fields may be in `errors` or `details.fields`, while additional top-level fields become `details`. This is a starting heuristic, not a universal ASP.NET or Cloud Verification envelope. Which failures are retried, and how retry meets refresh and pinning, is in [[flutter-bedrock - Resilience and Connectivity]].

## The log pipeline

Every log goes through `AppLogger`, one wrapper around a single Talker instance. That instance is shared with the Dio logger and the Riverpod observer, so one timeline (viewable in app) holds logs, network calls and provider events. The call surface:

```dart
logger.debug(String message, {Map<String, Object?>? context});
logger.info(String message, {Map<String, Object?>? context});
logger.warning(String message, {Map<String, Object?>? context});
logger.error(String message, {Object? error, StackTrace? stackTrace, Map<String, Object?>? context});
logger.handle(Object error, StackTrace? stackTrace, {String? message, Map<String, Object?>? context});
void Function() addTransport(LogTransport transport); // the callback removes it
```

The constructor takes an optional `Talker`, a `Redactor` and a clock. What one call does:

1. The message, the context map and any error are **redacted once** by `Redactor`.
2. The redacted text goes to Talker, so the in-app log viewer never shows a secret.
3. The same data, as a `LogEntry` (level, message, timestamp, context, `errorType`, `errorMessage`, `stackTrace`), goes to each registered `LogTransport` whose `minLevel` is at or below the entry's level. The raw error object is deliberately not in the entry; a transport that needs an exception builds a `RedactedError` from the type and message.

The same error object reported twice (for example by `FlutterError.onError` and the zone) is sent once; a later report at a higher level still goes through. `LogTransport.log` is synchronous: a transport queues or sends internally and never blocks the caller. A transport that throws is isolated from the others and from the logger; the failure is reported with `debugPrint` and the error type only. [AppLogger](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/logging/app_logger.dart) · [LogEntry](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/logging/log_entry.dart) · [LogTransport](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/logging/log_transport.dart) · [Error and logging guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/error-handling-and-logging.md)

### Redactor

`Redactor` works two ways, because most log payloads are strings:

- **Keys.** In a map, a value is replaced with `[REDACTED]` when its key, lower-cased with non-alphanumerics removed, contains `password`, `token`, `authorization`, `cookie`, `secret` or `apikey`. `api_key`, `X-Api-Key` and `apiKey` all match.
- **Text.** Inside any string it replaces `Bearer` credentials, JWT-shaped strings, cookie headers, URL userinfo (`https://user:pass@host` becomes `https://[REDACTED]@host`), `Basic` credentials only when the token looks like one (so "basic settings" is left alone), and `key=value`, `key: value` and JSON pairs with a sensitive key.
- **Limits.** Cycles become `[Circular]`, nesting past 8 levels `[Truncated]`, and anything it cannot process `[unredactable]`. Redaction of values nested more than one bracket level deep under a sensitive key is not guaranteed. Stack traces pass through unredacted; they normally hold file paths and symbols only.

A product adds keys with `AppLogger(redactor: const Redactor(extraKeys: ['national_id']))` where the logger is built in `lib/core/di/injector.dart`. [Redactor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/logging/redactor.dart) · [Injector](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/injector.dart)

### What bypasses it

The Dio Talker logger writes to Talker directly and does not reach transports. It hides `Authorization`, `Cookie`, `Set-Cookie` and `X-Api-Key` and never logs request, response or error bodies, but it logs request URLs as-is, so query parameters are **not** redacted: keep secrets out of query strings. It is the part `ENABLE_LOGGING` turns on or off (defaults in [[flutter-bedrock - Optional Capabilities#Flags]]). The Talker Riverpod observer no longer prints failure data; `AppProviderFailureObserver` routes provider failures through `AppLogger.handle`, so they are redacted and reach transports. [Network logger](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/interceptors/logging_interceptor.dart) · [Provider observer](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/observers/app_provider_observer.dart)

## Global faults and crash reporting

`bootstrap` runs inside a guarded zone and installs `FlutterError.onError` and `PlatformDispatcher.instance.onError`, both calling `logger.handle`. [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/bootstrap.dart)

No crash-reporting SDK ships. `ENABLE_CRASH_REPORTING` (off in all three flavors, see the flag table) makes `bootstrap` call `registerCrashTransports`, which calls `buildCrashTransports(Env)` in `lib/app/composition/crash_reporting.dart` and adds the returned `LogTransport`s to the logger. The template's `buildCrashTransports` returns an empty list. With the flag off the factory never runs, so an SDK never starts. If the factory throws, the failure is logged and the app starts without crash reporting; if it returns nothing, an info line says so.

To add Sentry or Crashlytics: set the flag, add the SDK to `pubspec.yaml` with an exact version, initialise it inside `buildCrashTransports` and return a transport. The repo's guide has copy-paste transports for both; each sends errors with a `RedactedError` and the rest as breadcrumbs, and each needs its native setup (dSYM upload on iOS, the Crashlytics Gradle plugin on Android). Firebase is initialised in `bootstrap` only when push is on, so a Crashlytics setup initialises it itself if needed. [Crash reporting](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/crash_reporting.dart)

## Build errors

`installErrorWidgetBuilder(verbose: kDebugMode)` runs in `bootstrap`. Debug builds keep Flutter's detailed red screen. Release and profile builds replace a widget that threw while building with `AppBuildErrorView`: a calm, localized message with no error details (the error is already logged, redacted). It assumes nothing about its ancestors. With the app theme and localizations it shows `AppErrorView`; without them it shows an English message on the constant light palette; in a slot smaller than 200 by 120 it shows only an error icon with a semantics label, so it cannot overflow. [View](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/states/app_build_error_view.dart) · [Catalog story](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/stories/feedback/app_build_error_view_story.dart)

## Storage roles

| Store | Use | Do not use it for |
| --- | --- | --- |
| `KeyValueStore` / SharedPreferences | Small nonsecret values: theme, font and locale, onboarding flag, the mirrored API URL, the app-gate policy and dismissal, analytics consent, cached remote-config values, review-policy counters, the database wipe flag | Passwords, tokens or large datasets |
| `SecureStorage` / platform keychain-keystore | The session token and the refresh token; deletes legacy remembered-credential keys at session end | A claim that the remote token is still valid |
| Drift `AppDatabase` | Optional cached reads of structured data | See [[flutter-bedrock - Offline and Local Database]] |

`SecureStorageKeys` holds four keys: `flutter_bedrock.session_token` (the access token sent as bearer), `flutter_bedrock.refresh_token` (when the backend issues one; read only by the auth repository's `SessionRefresher`), and the legacy `saved_email` and `saved_password`, kept only so sign-out can delete obsolete values. No account password is persisted. Both tokens are cleared on sign-out and on session expiry, after the session-end hooks run ([[flutter-bedrock - Auth and Security#Session-end hooks]]). `buildSecureStorage` uses default options; sharing items with another process (an iOS extension, an Android background isolate) means configuring a Keychain access group there. [Secure storage](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/storage/secure_storage.dart) · [Session manager](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/session/session_manager.dart)

`PrefKeys` centralises preference keys, all prefixed `flutter_bedrock.`. The setup tool updates that prefix when a package is renamed; changing an app or bundle ID creates a separate installed application and does not migrate the old app's storage. Obsolete unprefixed theme, font and session values are not treated as current identity. The theme and locale controllers persist independently. `SessionManager` caches the tokens but needs a product-specific restore and refresh policy to prove a remote session; storage presence alone is not proof. [Preference store](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/storage/key_value_store.dart) · [Local persistence guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/local-persistence.md)

## A failure-handling rule for features

Translate the wire error at the data boundary, decide UI state in the controller, and show a localized message/retry or field hint in presentation. Do not cast a response body in a widget or show raw backend diagnostics. The Items form is the concrete example: server `VALIDATION_ERROR` fields become localized inline errors; `ITEM_EXISTS` becomes a conflict message. [Item form](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_form_screen.dart) · [Mock error shape](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart)

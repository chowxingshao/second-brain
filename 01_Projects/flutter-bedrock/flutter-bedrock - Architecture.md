---
created: 2026-11-16
tags: [flutter-bedrock, flutter, architecture, template]
---

# flutter-bedrock - Architecture

How the template is laid out: the folders and which may import which, native flavors and the startup sequence, the service graph, validated configuration and the data path from a widget to the network. State and navigation are in [[flutter-bedrock - State and Routing]]; the reference feature is walked through in [[flutter-bedrock - Example Feature and Mocks]].

Related: [[flutter-bedrock]] · [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - Decisions and Source Gaps]] · [[react-bedrock - Architecture]] · [[Flutter]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Layers

Feature-first, with a small shared infrastructure layer.

| Folder | Holds | Rule |
| --- | --- | --- |
| `lib/core` | Config (`Env`, `Flavor`, `AppCapabilities`), DI, network and connectivity, `Result` and errors, session, logging, analytics, remote config, review, security (biometrics, pinning, privacy screen), notifications, key-value and secure storage, cache primitives (`ReadCache`, `FreshnessPolicy`, `Cached`), state helpers (`PagedListController`), navigation helpers | Must not import `features`, `demo` or `catalog` (checked by tool) |
| `lib/shared` | Theme and tokens, `App*` widgets, utilities, `context` extensions | Convention only: no product screens |
| `lib/features/<name>/domain` | Entities and the repository contract | No other feature's `data`/`domain` (checked by tool) |
| `lib/features/<name>/data` | Wire mapping, the repository implementation and, for cached features, `data/local/` tables and DAO | Same |
| `lib/features/<name>/presentation` | Providers, controllers, screens | May import other features' presentation (not checked) |
| `lib/app` | Root `App`, router, shell, Settings, splash, `composition/`, `database/`, provider observers | Composition root: imports everything |
| `lib/demo` | `MockBackend`, `MockDioAdapter`, the mock remote-config source | Wired in by `bootstrap.dart`; `App`, Settings and the catalog read it for the dev switches |
| `lib/catalog` | Standalone widget playground | Own entry point (`main_catalog.dart`) |
| `lib/l10n` | ARB files and committed `generated/` output | See [[flutter-bedrock - Localization and Formatting]] |
| `packages/bedrock_api` | Committed OpenAPI-generated Dio client | Wire types stop at a data adapter |

Three features exist: `items` (the reference CRUD feature), `auth` (the demo sign-in adapter) and `app_gate` (version policy and maintenance gates, in [[flutter-bedrock - App Gates and Product Services]]).

The Drift database is app-owned: `lib/app/database/` lists every table and DAO, and each feature keeps its own tables under `data/local/`. Core holds only the generic pieces. The detail is in [[flutter-bedrock - Offline and Local Database]].

Compared with [[react-bedrock - Architecture]], the boundary set is much smaller. React Bedrock enforces nine lint zones, index-only imports and a wrapper rule for eleven libraries. Flutter Bedrock checks two import rules, bans raw icons and bans a list of raw Material constructors in screens. Everything else is convention.

## How the rules are enforced

| Rule | Mechanism | Runs in |
| --- | --- | --- |
| `core` does not import `features`, `demo`, `catalog` | `tool/check_architecture.dart` (regex over `import`/`export`, skips `.g.dart`/`.freezed.dart`) | CI `verify` job ("Analyze & test") |
| A feature does not import another feature's `data`/`domain` | Same tool | CI `verify` job |
| Icons go through `AppIcon` + `AppIcons` | `tool/check_material_icons.dart` | CI `guards` job |
| Screens use `App*` wrappers, not raw Material controls | `test/tool/shared_widget_usage_test.dart` (33 banned constructors in `lib/app`, `lib/features`, `lib/catalog`) | `flutter test` |
| Strict analysis | `very_good_analysis` 10.2.0 with `--fatal-infos --fatal-warnings` | CI `verify` job |

Not enforced: `shared` importing `app` or `features`, `core` importing `app` or `shared`, a public barrel per feature, and presentation-to-presentation imports between features. A grep at `d2c2187` finds no such imports in `lib/core` or `lib/shared` today. Each tool is described in [[flutter-bedrock - Tooling and Generators]]; the UI ban list is in [[flutter-bedrock - UI Rulebook and Catalog]]; the architecture rules with their Incorrect/Correct examples live in `docs/rules/architecture.md`.

### Analysis options

`analysis_options.yaml` includes `very_good_analysis` and turns off nine rules: `public_member_api_docs`, `lines_longer_than_80_chars`, `flutter_style_todos`, `comment_references`, `discarded_futures`, `sort_pub_dependencies`, `sort_unnamed_constructors_first`, `no_runtimetype_tostring`, `cascade_invocations`. It ignores `invalid_annotation_target` and excludes generated files, `lib/l10n/generated/**`, `packages/bedrock_api/**`, `.tool-cache/**` and the native folders.

## Flavors and entry points

A flavor is a native flavor. `lib/main.dart` is the only app entry point:

```dart
void main() => bootstrap(Flavor.fromAppFlavor(appFlavor));
```

Flutter's `appFlavor` carries the name given to `--flavor`. `Flavor.fromAppFlavor` maps `dev`, `staging` and `prod` to the enum and throws a `StateError` for anything else, including no flavor at all. I want that failure: a prod-id build that silently ran dev settings would ship mocks and dev endpoints to users.

| Command | Flavor |
| --- | --- |
| `flutter run` | dev (`default-flavor: dev` in `pubspec.yaml`) |
| `flutter run --flavor staging` | staging |
| `flutter run --flavor prod --release` | prod |
| `flutter run --flavor dev -t lib/main_catalog.dart` | Widget catalog (`runApp(CatalogApp())`, no `bootstrap`; replaces the dev install) |

Each flavor is an Android product flavor plus three iOS build configurations (Debug, Release, Profile) and a shared scheme. They install side by side with their own application ID suffix, name, icon and deep-link scheme and host (dev `.dev`, staging `.stg`, prod no suffix). `tool/native_contract.json` pins the values and `tool/check_native_config.dart` enforces them. The native side is covered in [[flutter-bedrock - CI and Native Delivery]]; the order for a new product is in [[flutter-bedrock - Starting a New Project]].

## Bootstrap

`bootstrap(flavor)` runs inside `runZonedGuarded`, in this order:

1. `WidgetsFlutterBinding.ensureInitialized()`.
2. `flutter_animate` defaults: `Animate.defaultDuration = AppDuration.moderate` (400 ms), `Animate.defaultCurve = AppCurve.enter` (`easeOutCubic`).
3. `SystemChrome.setEnabledSystemUIMode(edgeToEdge)`.
4. `Env.load(flavor)`: reads the flavor's `.env` asset and validates it. A bad value throws here.
5. `installCertificatePinning(env)`: before any HTTP client exists, so Dio, the reachability probe and `NetworkImage` are all pinned when `ENABLE_CERT_PINNING` is on. See [[flutter-bedrock - Auth and Security]].
6. If `ENABLE_PUSH`: `Firebase.initializeApp()` and `FirebaseMessaging.onBackgroundMessage(firebaseMessagingBackgroundHandler)`. Not wrapped in `try`: a missing Firebase config stops startup.
7. `configureDependencies(env, adapter: …)`: the adapter is a `MockDioAdapter` over `MockBackend(requireAuth: ENABLE_AUTH)` when `API_MODE=mock`, otherwise `null`. In mock mode the backend and adapter are also registered in GetIt, for the Settings dev switches.
8. `registerCrashTransports`: the factory runs only when `ENABLE_CRASH_REPORTING` is on, before the global handlers below, so any handler an SDK installs is replaced and every error still goes through the redacting logger.
9. `registerProductServices`: analytics, remote config and in-app review, each only if its flag is on. A factory that throws is logged and leaves that service off.
10. Installs `FlutterError.onError` and `PlatformDispatcher.instance.onError`, both sending to `AppLogger.handle`, then `installErrorWidgetBuilder(verbose: kDebugMode)`: release and profile builds show `AppBuildErrorView`, debug keeps Flutter's red screen.
11. `composeDatabase(...)`, then `composeAuth(...)`. The order matters: the database registers its session-end wipe hook first, so a restore that expires the session already finds it.
12. `enablePrivacyScreen(env)`: asks the platform once when `ENABLE_PRIVACY_SCREEN` is on.
13. `runApp(ProviderScope(overrides: [...], observers: [...], child: App()))`. The overrides carry the privacy mode and, when auth is on, the repository `composeAuth` built. The observers are `buildProviderObserver(logger)` (Talker) and `AppProviderFailureObserver`.

### Composition functions

The `lib/app/composition/` files keep optional wiring out of `bootstrap`:

| Function | Does | Flag off |
| --- | --- | --- |
| `composeDatabase` | Opens `AppDatabase`, finishes an interrupted wipe, registers the session-end wipe hook (when auth is on), registers the database in GetIt | Returns `null`, constructs nothing |
| `composeAuth` | Builds `DemoAuthRepository`, registers it on the `SessionRefreshBridge` as the session refresher, then restores the stored session | Returns `null`, registers nothing, a 401 reaches callers as is |
| `registerProductServices` | Analytics, remote config, review | Not constructed, nothing read or written |
| `registerCrashTransports` | Adds the transports from `buildCrashTransports` | Factory never called |
| `installCertificatePinning`, `enablePrivacyScreen` | Pinning overrides, privacy screen | No effect, no platform call |

`composeAuth` registers the refresher before `restoreSession` runs, so an access token that expired while the app was closed is renewed during restore. `restoreSession` is `API_MODE == mock`: remote auth is refused by `Env.validate()` until a real adapter replaces the demo. How the refresh itself works is in [[flutter-bedrock - Auth and Security]]; what the database does is in [[flutter-bedrock - Offline and Local Database]].

### Failures are logged, not lost

- Framework and platform errors go to `AppLogger.handle`.
- The zone's handler logs through `AppLogger` when it is registered, else `debugPrint`.
- `AppProviderFailureObserver` sends every Riverpod provider failure through `AppLogger.handle`, so it is redacted and reaches crash transports. The Talker Riverpod observer is configured not to print failure payloads.

Redaction and transports are in [[flutter-bedrock - Errors Logging and Persistence]].

## The root widget

`App` (`lib/app/app.dart`) watches `goRouterProvider`, `localeControllerProvider` and `themeModeControllerProvider` and builds `MaterialApp.router`. Its `builder` wraps every route, outermost first, in an `AnnotatedRegion` (transparent system bars), `PrivacyOverlay`, `OnlineStatusScope`, `AppGate`, `LoadingOverlay` and `AppSkeletonizerScope`.

An `AppLifecycleListener` handles pause and resume: it pauses and resumes the reachability check, reloads the session on resume when auth is on, asks the app gate to re-check and refreshes remote config. After the first frame `App` starts push (so the permission prompt shows over the first screen and the router is already listening for a cold-start tap) and the product services. See [[flutter-bedrock - Deep Links and Notifications]], [[flutter-bedrock - App Gates and Product Services]] and [[flutter-bedrock - Resilience and Connectivity]].

`App` calls `AppTheme.forBrightness(Brightness.light)` and `(Brightness.dark)` with the default `BrandConfig`. A product passes its own brand to both calls. See [[flutter-bedrock - Design System]].

## Service graph (GetIt)

`configureDependencies` in `lib/core/di/injector.dart` registers singletons; `bootstrap` and the composition functions add the rest. Widgets never read `getIt`; they read the Riverpod providers in `lib/core/di/providers.dart`, which tests override.

| Service | Registered by | When | Provider |
| --- | --- | --- | --- |
| `Env` | `configureDependencies` | Always | none (read `Env.instance` / `Env.maybeInstance`) |
| `AppLogger` | `configureDependencies` | Always | `loggerProvider` |
| `SecureStorage` | `configureDependencies` | Always | `secureStorageProvider` |
| `ConnectivityService` | `configureDependencies` | Always: the reachability-checked service when `ENABLE_REACHABILITY_CHECK`, else the interface-only one | `connectivityServiceProvider` (falls back to an always-online stand-in), `onlineStatusProvider`, `reachabilityProvider` |
| `KeyValueStore` | `configureDependencies` | Always (async create) | `keyValueStoreProvider` |
| `AppInfo` | `configureDependencies` | Always (async load) | `appInfoProvider` (falls back to `AppInfo.unknown`) |
| `SessionManager`, `SessionRefreshBridge` | `configureDependencies` | Always | `sessionManagerProvider` |
| `BiometricService` | `configureDependencies` | `ENABLE_BIOMETRICS` | `biometricServiceProvider` |
| `Dio` | `configureDependencies` (`buildDio`) | Always | none |
| `BaseApi` | `configureDependencies` | Always | `baseApiProvider` |
| `PushNotificationService` | `configureDependencies` | `ENABLE_PUSH` | `pushNotificationServiceProvider`, `pushTapSourceProvider` (null when off), tap and resolved stream providers |
| `MockBackend`, `MockDioAdapter` | `bootstrap` | `API_MODE=mock` | `mockBackendProvider`, `mockDioAdapterProvider` |
| `AppDatabase` | `composeDatabase` | `ENABLE_DATABASE` (and the startup wipe did not fail) | `appDatabaseProvider` (null when absent) |
| `AnalyticsService`, `RemoteConfig`, `ReviewPrompter` | `registerProductServices` | Each on its flag | `analyticsProvider`, `remoteConfigProvider`, `reviewPrompterProvider` (each falls back to a disabled implementation) |

Flag defaults per flavor are in [[flutter-bedrock - Optional Capabilities#Flags]].

Two behaviours for a missing service:

- `biometricServiceProvider` and `pushNotificationServiceProvider` throw a GetIt error when their service was not registered. The repo guide calls that a composition error by design.
- The newer providers fall back instead: `appDatabaseProvider` returns `null` and features use the network; analytics, remote config and review return implementations that do nothing.

Feature repositories are not registered in GetIt. `itemsRepositoryProvider` builds `ItemRepositoryImpl(ref.watch(baseApiProvider))` and wraps it in `CachedItemRepository` when `appDatabaseProvider` is not null. `authRepositoryProvider` builds `DemoAuthRepository` by default and `bootstrap` overrides it with the instance `composeAuth` registered as the refresher. `generatedApiProvider` in `lib/app/composition/` builds `BedrockApi` from `getIt<Dio>()`.

`disposeDependencies()` closes Dio, disposes `SessionManager`, the reachability service and the cached remote config, then resets GetIt, which closes the database. Nothing in the app calls it; tests do.

## Configuration

`Env` in `lib/core/config/env.dart` is the only reader of the `.env` assets. `.env.dev`, `.env.staging` and `.env.prod` are bundled assets (listed in `pubspec.yaml`), so every value is readable from the shipped app. They are public configuration, never secrets. `.env.example` lists every key with the defaults a new flavor file should start from. `.env.local` is git-ignored but nothing loads it.

The `ENABLE_*` flags, their defaults per flavor file and the related settings (`HEALTH_CHECK_PATH`, `STORE_URL_*`, the review thresholds, `CERT_PINS`) are in one table: [[flutter-bedrock - Optional Capabilities#Flags]]. The rest of `Env`:

| Key | Parsed as | Default when unset |
| --- | --- | --- |
| `API_MODE` | `mock` or `remote`, else error | `remote` in prod, `mock` otherwise |
| `API_BASE_URL` | Absolute `http(s)` URL | `https://mock.bedrock.invalid` in mock mode, empty in remote |
| `CONNECT_TIMEOUT_MS`, `RECEIVE_TIMEOUT_MS` | Positive int | 20000 |
| `ENABLE_LOGGING` | `true/false/1/0` (case-insensitive), else error | `true` except prod |

Every boolean flag uses the same rule: empty or missing means the default, anything else but `true`/`false`/`1`/`0` throws a `FormatException`.

`Env.validate()` throws a `FormatException` when:

- the flavor is prod and `API_MODE=mock`;
- `ENABLE_AUTH=true` with `API_MODE=remote` (until a real auth adapter replaces the demo);
- `API_BASE_URL` is not an absolute `http`/`https` URL with a host;
- the flavor is prod and the URL is not `https`;
- certificate pinning is on in remote mode and the URL is not `https` or `CERT_PINS` has no entry for its host.

Non-prod flavors accept plain `http`, which suits a LAN development server.

| Flavor | Committed `API_MODE` | `API_BASE_URL` | Logging | What happens at launch |
| --- | --- | --- | --- | --- |
| dev | mock | `https://mock.bedrock.invalid` | on | Items works offline against the mock backend |
| staging | mock | `https://mock.bedrock.invalid` | on | Same as dev until a product changes it |
| prod | remote | empty | off | Startup fails URL validation |

The prod failure is deliberate. CI builds prod release artifacts on every push to `main` (Android AAB and APK) and an unsigned prod iOS build on pull requests; they compile, but an installed prod app throws at `Env.load` until a URL is set. `Env.load` accepts an `overrides` map, which the integration test uses to switch auth and the database on or off.

## Data path

```text
Widget ─ ref.watch ─> Riverpod controller ─> ItemRepository (domain contract)
       ─> CachedItemRepository (when the database is on) ─> ItemRepositoryImpl (data)
       ─> BaseApi ─> configured Dio
       ─> [ReachabilityInterceptor] ─> AuthInterceptor ─> SessionRefreshInterceptor
       ─> RetryInterceptor ─> ErrorInterceptor ─> logging
       ─> MockDioAdapter (mock mode)  |  HTTPS backend (remote mode)
       <─ Result<T>: Success(value) | Failure(AppException) ─> controller state ─> App* widgets
```

Repositories return `FutureResult<T>` (`Future<Result<T>>`) and never throw transport errors. A controller may throw a typed `AppException` inside a provider to surface `AsyncError`; the generated feature scaffold does this. The generated OpenAPI client can implement the same domain contract through the same Dio; its models stay in the data adapter. The interceptor chain is described in [[flutter-bedrock - Networking and API Codegen]] and [[flutter-bedrock - Resilience and Connectivity]]. See also [[flutter-bedrock - Errors Logging and Persistence]].

## Shape of a feature

```text
lib/features/<plural>/
  domain/        entity classes and an `abstract interface class <X>Repository`
  data/          <x>_repository_impl.dart (hand-written) or a generated-client adapter; local/ when cached
  presentation/  controllers/ (providers + Notifier) and screens/
test/features/<plural>/
```

Rules:

- Routes are registered in `lib/app/router/app_router.dart` with a route-policy entry, and shell tabs in `lib/app/shell/main_shell.dart`. A feature does not register itself. See [[flutter-bedrock - State and Routing]].
- Visible text goes into all three ARB files.
- The feature owns its error-code-to-message mapping (Items maps `ITEM_EXISTS` and field errors).
- `tool/generate.dart feature <plural> <singular>` scaffolds a feature (with `--cached` or `--local` for database-backed ones). See [[flutter-bedrock - Tooling and Generators]].

## Leftovers from the source app

The template was extracted from an earlier product app (first commit "Initial commit: App Template Flutter starter"). Some files still describe that app rather than the template:

| Place | Leftover |
| --- | --- |
| `lib/core/network/api_endpoints.dart` | `ApiEndpoints` lists login, logout and the forgot-password, OTP and reset-password paths as placeholders; no code outside doc comments reads it. Items and demo auth use literal paths. |
| `lib/core/network/json_converters.dart` | `DateOnlyConverter` says the backend is .NET and every client runs in Malaysia time (UTC+8) |
| `lib/core/storage/key_value_store.dart` | `PrefKeys.themeColor`, `appFont` and `onboardingComplete` are never read or written |
| `lib/app/screens/splash_screen.dart`, `lib/app/router/splash_gate.dart` | A Lottie splash and its gate exist but are not routed; `/` simply redirects to `/home` |
| `lib/app/shell/tab_reentry.dart` | The shell bumps a per-tab tick on every tab tap; no screen listens to it |
| Doc comments in `base_api.dart`, `app_search_bar.dart`, `shell_branch_container.dart`, `push_action.dart`, `app_scaffold.dart` | Mention leave, Moments, announcements and a dashboard |

None of these break the build. They mislead a reader who takes comments as the contract. The list is repeated as a cleanup item in [[flutter-bedrock - Decisions and Source Gaps]].

## Open questions

- Should `check_architecture.dart` also forbid `shared → features/app` and `core → app/shared`, as React Bedrock's zones do?
- Should the prod artifacts CI builds on `main` give way to staging ones until a product sets its URL, so the artifact actually launches?

## Source

- [lib/main.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/main.dart) · [lib/bootstrap.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/bootstrap.dart) · [lib/app/app.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/app.dart)
- [env.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/env.dart) · [flavor.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/flavor.dart) · [app_capabilities.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/app_capabilities.dart)
- [lib/core/di/injector.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/injector.dart) · [providers.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/providers.dart)
- [lib/app/composition/auth_composition.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/auth_composition.dart) · [database_composition.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/database_composition.dart) · [product_services.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/product_services.dart) · [lib/app/observers/app_provider_observer.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/observers/app_provider_observer.dart)
- [pubspec.yaml](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/pubspec.yaml) · [android/app/build.gradle.kts](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/android/app/build.gradle.kts) · [tool/native_contract.json](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/native_contract.json)
- [.env.dev](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.env.dev) · [.env.staging](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.env.staging) · [.env.prod](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.env.prod) · [.env.example](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.env.example)
- [tool/check_architecture.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_architecture.dart) · [analysis_options.yaml](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/analysis_options.yaml) · [docs/rules/architecture.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/architecture.md)
- [docs/architecture.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/architecture.md) · [docs/deployment.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deployment.md)

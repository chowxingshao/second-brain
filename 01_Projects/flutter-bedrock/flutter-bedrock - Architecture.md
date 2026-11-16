---
created: 2026-11-16
tags: [flutter-bedrock, flutter, architecture, template]
---

# flutter-bedrock - Architecture

How the template is laid out: the folders and which may import which, the startup sequence, the service graph, validated configuration and the data path from a widget to the network. State and navigation are in [[flutter-bedrock - State and Routing]]; the reference feature is walked through in [[flutter-bedrock - Example Feature and Mocks]].

Related: [[flutter-bedrock]] · [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - Decisions and Source Gaps]] · [[react-bedrock - Architecture]] · [[Flutter]]

Last checked against source: 2026-11-16 (commit `82dce9c`)

## Layers

Feature-first, with a small shared infrastructure layer.

| Folder | Holds | Rule |
| --- | --- | --- |
| `lib/core` | Config (`Env`, `Flavor`, `AppCapabilities`), DI, network, `Result` and errors, storage, session, logging, navigation helpers, notifications, biometrics | Must not import `features`, `demo` or `catalog` (checked by tool) |
| `lib/shared` | Theme and tokens, `App*` widgets, utilities, `context` extensions | Convention only: no product screens |
| `lib/features/<name>/domain` | Entities and the repository contract | No other feature's `data`/`domain` (checked by tool) |
| `lib/features/<name>/data` | Wire mapping and the repository implementation | Same |
| `lib/features/<name>/presentation` | Providers, controllers, screens | May import other features' presentation (not checked) |
| `lib/app` | Root `App`, router, shell, Settings, splash, composition, provider observer | Composition root: imports everything |
| `lib/demo` | `MockBackend` and `MockDioAdapter` | Injected by `bootstrap.dart` only |
| `lib/catalog` | Standalone widget playground | Own entry point (`main_catalog.dart`) |
| `lib/l10n` | ARB files and committed `generated/` output | See [[flutter-bedrock - Localization and Formatting]] |
| `packages/bedrock_api` | Committed OpenAPI-generated Dio client | Wire types stop at a data adapter |

Two features exist: `items` (the reference CRUD feature) and `auth` (the demo sign-in adapter).

Compared with [[react-bedrock - Architecture]], the boundary set is much smaller. React Bedrock enforces nine lint zones, index-only imports and a wrapper rule for eleven libraries. Flutter Bedrock checks two import rules, bans raw icons and bans a list of raw Material constructors in screens. Everything else is convention.

## How the rules are enforced

| Rule | Mechanism | Runs in |
| --- | --- | --- |
| `core` does not import `features`, `demo`, `catalog` | `tool/check_architecture.dart` (regex over `import`/`export`, skips `.g.dart`/`.freezed.dart`) | CI `verify` job |
| A feature does not import another feature's `data`/`domain` | Same tool | CI `verify` job |
| Icons go through `AppIcon` + `AppIcons` | `tool/check_material_icons.dart` | CI `guards` job |
| Screens use `App*` wrappers, not raw Material controls | `test/tool/shared_widget_usage_test.dart` (33 banned constructors in `lib/app`, `lib/features`, `lib/catalog`) | `flutter test` |
| Strict analysis | `very_good_analysis` 10.2.0 with `--fatal-infos --fatal-warnings` | CI `verify` job |

Not enforced: `shared` importing `app` or `features`, `core` importing `app` or `shared`, a public barrel per feature, and presentation-to-presentation imports between features. A clean grep at `82dce9c` shows no such imports today. Details of each tool are in [[flutter-bedrock - Tooling and Generators]]; the UI ban list is in [[flutter-bedrock - UI Rulebook and Catalog]].

### Analysis options

`analysis_options.yaml` includes `very_good_analysis` and turns off nine rules: `public_member_api_docs`, `lines_longer_than_80_chars`, `flutter_style_todos`, `comment_references`, `discarded_futures`, `sort_pub_dependencies`, `sort_unnamed_constructors_first`, `no_runtimetype_tostring`, `cascade_invocations`. It ignores `invalid_annotation_target` and excludes generated files, `packages/bedrock_api/**`, `.tool-cache/**` and the native folders.

## Entry points and startup

| Entry point | Calls | Use |
| --- | --- | --- |
| `lib/main.dart` | `bootstrap(Flavor.dev)` | Plain `flutter run` |
| `lib/main_dev.dart` | `bootstrap(Flavor.dev)` | Development |
| `lib/main_staging.dart` | `bootstrap(Flavor.staging)` | Staging |
| `lib/main_prod.dart` | `bootstrap(Flavor.prod)` | Release builds in CI |
| `lib/main_catalog.dart` | `runApp(CatalogApp())` | Widget catalog; no `bootstrap` |

A flavor is a Dart entry point chosen with `-t`. There are no Gradle product flavors and no per-flavor iOS schemes, so all flavors share one app ID and icon.

`bootstrap(flavor)` runs inside `runZonedGuarded`, in this order:

1. `WidgetsFlutterBinding.ensureInitialized()`.
2. Sets `flutter_animate` defaults: `Animate.defaultDuration = AppDuration.moderate` (400 ms), `Animate.defaultCurve = AppCurve.enter` (`easeOutCubic`).
3. `SystemChrome.setEnabledSystemUIMode(edgeToEdge)`.
4. `Env.load(flavor)`: reads the flavor's `.env` asset and validates it. A bad value throws here.
5. If `ENABLE_PUSH`: `Firebase.initializeApp()` and registers `firebaseMessagingBackgroundHandler`. Not wrapped in `try`; a missing Firebase config fails startup.
6. `configureDependencies(env, adapter: …)`: passes `MockDioAdapter(MockBackend(requireAuth: ENABLE_AUTH))` when `API_MODE=mock`, otherwise `null`.
7. Installs `FlutterError.onError` and `PlatformDispatcher.instance.onError`, both sending to `AppLogger.handle`.
8. If auth is on **and** mode is mock: `DemoAuthRepository.restore()` (reads the token, calls `/auth/me`).
9. `runApp(ProviderScope(observers: [TalkerRiverpodObserver], child: App()))`.

The zone's error handler logs through `AppLogger` when it is registered, else `debugPrint`. `FlutterError.onError` replaces Flutter's default presenter, so framework errors go to Talker only; there is no custom `ErrorWidget.builder`, so a build error still renders Flutter's error widget.

`App` (in `lib/app/app.dart`) watches `goRouterProvider`, `localeControllerProvider` and `themeModeControllerProvider` and builds `MaterialApp.router`. Its `builder` wraps every route in an `AnnotatedRegion` (transparent system bars, icon brightness from the theme), then `LoadingOverlay`, then `AppSkeletonizerScope`. An `AppLifecycleListener` calls `SessionManager.reload()` on resume when auth is on.

`App` calls `AppTheme.forBrightness(Brightness.light)` and `(Brightness.dark)` with the default `BrandConfig`. A product passes its own brand to both calls. See [[flutter-bedrock - Design System]].

## Service graph (GetIt)

`configureDependencies` in `lib/core/di/injector.dart` registers singletons. Widgets never read `getIt`; they read the Riverpod providers in `lib/core/di/providers.dart`, which tests override.

| Service | Registered | Provider |
| --- | --- | --- |
| `Env` | Always | none (read `Env.instance` / `Env.maybeInstance`) |
| `AppLogger` | Always | `loggerProvider` |
| `SecureStorage` | Always | `secureStorageProvider` |
| `AppDatabase` | `ENABLE_DATABASE` | `appDatabaseProvider` |
| `KeyValueStore` | Always (async create) | `keyValueStoreProvider` |
| `SessionManager` | Always | `sessionManagerProvider` |
| `BiometricService` | `ENABLE_BIOMETRICS` | `biometricServiceProvider` |
| `Dio` | Always (`buildDio`) | none |
| `BaseApi` | Always | `baseApiProvider` |
| `PushNotificationService` | `ENABLE_PUSH` | `pushNotificationServiceProvider`, plus `pushNotificationTapProvider` and `pushNotificationResolvedProvider` streams |

Reading a provider whose service was not registered throws a GetIt error. The repository guide calls that a composition error by design.

Feature repositories are not registered in GetIt. `itemsRepositoryProvider` builds `ItemRepositoryImpl(ref.watch(baseApiProvider))`; `authRepositoryProvider` builds `DemoAuthRepository`. `generatedApiProvider` in `lib/app/composition/` builds `BedrockApi` from `getIt<Dio>()`.

`disposeDependencies()` closes Dio, disposes `SessionManager`, closes the database and resets GetIt. Nothing in the app calls it; tests do.

## Configuration

`Env` in `lib/core/config/env.dart` is the only reader of the `.env` assets. `.env.dev`, `.env.staging` and `.env.prod` are bundled assets (listed in `pubspec.yaml`), so every value is readable from the shipped app. They are public configuration, never secrets. `.env.example` mirrors `.env.dev`; `.env.local` is git-ignored but nothing loads it.

| Key | Parsed as | Default when unset |
| --- | --- | --- |
| `API_MODE` | `mock` or `remote`, else error | `remote` in prod, `mock` otherwise |
| `API_BASE_URL` | Absolute `http(s)` URL | `https://mock.bedrock.invalid` in mock mode, empty in remote |
| `CONNECT_TIMEOUT_MS` | Positive int | 20000 |
| `RECEIVE_TIMEOUT_MS` | Positive int | 20000 |
| `ENABLE_LOGGING` | `true/false/1/0` (case-insensitive), else error | `true` except prod |
| `ENABLE_AUTH`, `ENABLE_PUSH`, `ENABLE_BIOMETRICS`, `ENABLE_DATABASE`, `ENABLE_MEDIA` | Same boolean rule | `false` |

`Env.validate()` throws a `FormatException` when:

- the flavor is prod and `API_MODE=mock`;
- `ENABLE_AUTH=true` with `API_MODE=remote` (until a real auth adapter replaces the demo);
- `API_BASE_URL` is not an absolute `http`/`https` URL with a host;
- the flavor is prod and the URL is not `https`.

Non-prod flavors accept plain `http`, which suits a LAN development server.

| Flavor | Committed `API_MODE` | `API_BASE_URL` | Logging | What happens at launch |
| --- | --- | --- | --- | --- |
| dev | mock | `https://mock.bedrock.invalid` | on | Items works offline |
| staging | mock | `https://mock.bedrock.invalid` | on | Same as dev until a product changes it |
| prod | remote | empty | off | Startup fails URL validation |

The prod failure is deliberate. CI still builds `main_prod.dart` release artifacts on every push to `main`; they compile, but the installed app throws at `Env.load` until a URL is set. `Env.load` accepts an `overrides` map, which the integration test uses to turn auth on.

## Data path

```text
Widget ─ ref.watch ─> Riverpod controller ─> ItemRepository (domain contract)
       ─> ItemRepositoryImpl (data) ─> BaseApi ─> configured Dio
       ─> AuthInterceptor ─> ErrorInterceptor ─> TalkerDioLogger
       ─> MockDioAdapter (mock mode)  |  HTTPS backend (remote mode)
       <─ Result<T>: Success(value) | Failure(AppException) ─> controller state ─> App* widgets
```

Repositories return `FutureResult<T>` (`Future<Result<T>>`) and never throw transport errors. A controller may throw a typed `AppException` inside a provider to surface `AsyncError`; the generated feature scaffold does this. The generated OpenAPI client can implement the same domain contract through the same Dio; its models stay in the data adapter. See [[flutter-bedrock - Networking and API Codegen]] and [[flutter-bedrock - Errors Logging and Persistence]].

## Shape of a feature

```text
lib/features/<plural>/
  domain/        entity classes and an `abstract interface class <X>Repository`
  data/          <x>_repository_impl.dart (hand-written) or a generated-client adapter
  presentation/  controllers/ (providers + Notifier) and screens/
test/features/<plural>/
```

Rules:

- Routes are registered in `lib/app/router/app_router.dart`, and shell tabs in `lib/app/shell/main_shell.dart`. A feature does not register itself.
- Visible text goes into all three ARB files.
- The feature owns its error-code-to-message mapping (Items maps `ITEM_EXISTS` and field errors).
- `tool/generate.dart feature <plural> <singular>` scaffolds a flatter shape (no `controllers/`/`screens/` subfolders). See [[flutter-bedrock - Tooling and Generators]].

## Leftovers from the source app

The template was extracted from an earlier product app (first commit "App Template Flutter starter", 2026-09-09). Several files still describe that app rather than the template:

| Place | Leftover |
| --- | --- |
| `lib/core/network/api_endpoints.dart` | `ApiEndpoints` lists auth recovery paths and `/examples` for a `features/_template` folder that does not exist. Items and demo auth use literal paths instead. |
| `lib/app/router/routes.dart` | `forgotPassword`, `otpVerification`, `resetPassword`, `example` and `publicRoutes` constants with no registered route and no reader |
| `lib/core/network/json_converters.dart` | `DateOnlyConverter` says the backend is .NET and every client runs in Malaysia time (UTC+8) |
| `lib/core/storage/key_value_store.dart` | `PrefKeys.themeColor`, `appFont`, `onboardingComplete` and `apiBaseUrl` are never written |
| `lib/app/screens/splash_screen.dart`, `lib/app/router/splash_gate.dart` | A Lottie splash and its gate exist but are not routed; `/` simply redirects to `/home` |
| `lib/app/shell/tab_reentry.dart` | The shell bumps a per-tab tick on every tab tap; no screen listens to it |
| Doc comments in `base_api.dart`, `app_search_bar.dart`, `shell_branch_container.dart`, `push_action.dart`, `app_scaffold.dart` | Mention leave, Moments, chat, announcements and a dashboard |
| ARB files | 34 unused keys for home, forgot/OTP/reset, biometric login and font choice |

None of these break the build. They mislead a reader who takes comments as the contract. The list is repeated as a cleanup item in [[flutter-bedrock - Decisions and Source Gaps]].

## Open questions

- Should `check_architecture.dart` also forbid `shared → features/app` and `core → app/shared`, as React Bedrock's zones do?
- Should flavors get distinct application IDs so dev and prod can be installed side by side?
- Should CI build `main_staging.dart` instead of `main_prod.dart` on `main`, so the artifact actually launches before a product sets its URL?

## Source

- [lib/bootstrap.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart) · [lib/app/app.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/app.dart)
- [lib/core/config/env.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart) · [flavor.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/flavor.dart) · [app_capabilities.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/app_capabilities.dart)
- [lib/core/di/injector.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/injector.dart) · [providers.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/providers.dart)
- [.env.dev](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.env.dev) · [.env.prod](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.env.prod)
- [tool/check_architecture.dart](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_architecture.dart) · [analysis_options.yaml](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/analysis_options.yaml)
- [docs/architecture.md](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/architecture.md)

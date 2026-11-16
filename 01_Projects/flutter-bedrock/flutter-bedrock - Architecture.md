---
created: 2026-11-16
tags: [flutter-bedrock, flutter, architecture, template]
---

# flutter-bedrock - Architecture

I use a feature-first Flutter application with a small shared infrastructure layer. The useful boundary is not a folder diagram alone: a widget reads Riverpod state, a controller asks a domain repository, the data adapter translates HTTP into domain values, and `Result<T>` carries success or a typed failure back to presentation. The mock and generated clients are replaceable at the data boundary. [Architecture guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/architecture.md) · [Items repository](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/data/item_repository_impl.dart)

Related: [[flutter-bedrock]] · [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Example Feature and Mocks]] · [[react-bedrock - Architecture]].

## Dependency map

| Boundary | Owns | Direction |
| --- | --- | --- |
| `lib/core` | config, DI, network, Result/errors, storage, session, logging and native adapters | Must not import `features`, `demo` or `catalog` |
| `lib/shared` | semantic theme and reusable controls/utilities | Shared behavior; no product-specific screen composition |
| `lib/features/<name>/domain` | entities and repository contracts | Does not depend on another feature's data/domain |
| `lib/features/<name>/data` | wire mapping and repository implementation | Converts `BaseApi`/generated transport into domain results |
| `lib/features/<name>/presentation` | providers, controllers, screens | Owns UI states and user interactions |
| `lib/app` | root composition, router, shell, Settings and app choices | Wires concrete features and capabilities together |
| `lib/demo` | deterministic in-memory API behavior | Injected into Dio from bootstrap in mock mode, never imported by core |
| `lib/catalog` | standalone shared-widget playground | Separate entry point without the application service graph |
| `packages/bedrock_api` | committed generated Dio transport | Wire types stop in a data adapter |

The import check in `tool/check_architecture.dart` enforces two boundaries: core cannot import examples; one feature cannot import another feature's data/domain. It scans Dart imports/exports, skips generated files and reports violations. It is narrower than an exhaustive architecture linter: it does not enforce every shared/app direction or a public barrel for each feature. The UI wrapper rule has a separate test. [Guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_architecture.dart) · [UI reuse test](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/tool/shared_widget_usage_test.dart)

## Startup and composition

The `main_dev.dart`, `main_staging.dart` and `main_prod.dart` entry points call `bootstrap(Flavor)`. Plain `main.dart` selects dev. `bootstrap` initializes Flutter and global motion defaults, loads the flavor environment, conditionally initializes Firebase push, creates the GetIt graph, installs Flutter/platform/zone error handlers, restores demo auth only when enabled in mock mode, then runs a `ProviderScope` with a provider observer. The catalog entry point has a different startup path. [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart) · [Flavor](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/flavor.dart) · [Catalog main](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/main_catalog.dart)

GetIt owns long-lived objects: validated `Env`, logger, secure/preferences storage, `SessionManager`, configured Dio and `BaseApi`. It registers Drift, biometrics and push only when enabled. `core/di/providers.dart` exposes these objects to Riverpod, so widgets and controllers read providers and tests can override them. Feature repositories may be registered at composition, while the Items reference provider currently builds its own `ItemRepositoryImpl` from `baseApiProvider`. [Injector](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/injector.dart) · [Provider bridge](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/providers.dart) · [Items controller](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/controllers/items_controller.dart)

`App` then watches router, locale and theme-mode providers and builds `MaterialApp.router`. Its builder sets system bar brightness and wraps the route body in loading and skeletonizer scopes. The shared themes are built for light/dark from default `BrandConfig`; a product must pass its chosen brand into both theme calls. [App](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/app.dart) · [Theme](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/app_theme.dart)

## Validated configuration

`Env.load` reads the flavor's bundled `.env` and parses strict booleans, positive millisecond timeouts, `API_MODE`, API URL, logging and capability flags. Dev/staging default to mock; prod defaults to remote. It rejects mock mode in prod, remote auth before a real adapter is supplied, a non-absolute URL and non-HTTPS production URL. `Env.instance` is the typed access point after startup; bundled `.env` values are public application configuration, not secrets. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart)

| Flavor | Committed mode | URL | Logging | Consequence |
| --- | --- | --- | --- | --- |
| dev | mock | `https://mock.bedrock.invalid` | on | Items works through in-process transport |
| staging | mock | `https://mock.bedrock.invalid` | on | Also offline until a product changes it |
| prod | remote | empty | off | Fails URL validation at startup until configured |

The old `docs/deployment.md` describes all three files as `http://localhost:8080` placeholders and says Firebase failure is swallowed; current `.env.*` and `bootstrap.dart` say otherwise. Use the code and [current flavor files](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c) for adoption. The drift is listed in [[flutter-bedrock - Decisions and Source Gaps]].

## What crosses each boundary

```text
App screen -> Riverpod controller -> ItemRepository contract
           -> ItemRepositoryImpl -> BaseApi -> configured Dio
           -> MockDioAdapter in development OR remote HTTPS API
           -> Result<Item/Page> -> controller state -> shared UI controls
```

The generated `bedrock_api` package can replace the hand-written request adapter while keeping the domain contract. Do not let a generated model become a feature entity by accident; a server schema change should be absorbed in the data adapter and its tests. [Generated provider](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/composition/generated_api_provider.dart) · [Domain contract](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/domain/item.dart)

## Adoption boundary

The template is intentionally neutral. It does not decide a real product's account model, backend error envelope, refresh protocol, offline sync, feature flags, or navigation information architecture. I replace those at the auth/data/app boundaries while preserving one transport, typed failures, shared UI and the checks that keep the structure coherent. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

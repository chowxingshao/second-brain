---
created: 2026-11-12
tags: [gma, gma-mobile, mobile, flutter]
---

# gma-mobile - Architecture

How the `gma-mobile` Flutter app is put together below the UI: feature slices,
state and DI, startup, routing, networking, storage, session handling, config
and testing. The design system and screen rules are in
[[gma-mobile - UI and Theme]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-mobile - UI and Theme]] · [[gma-api - Architecture]] · [[gma-api - Auth and Security]] · [[gma-mobile - Release]] · [[GMA - Glossary]] · [[Flutter]]

Last checked against source: 2026-11-12

## Shape of the app

The app is organised feature-first. Each feature is a small Clean Architecture
slice, data access goes through the Repository pattern, and anything shared
lives outside the features.

| Folder | Holds |
| --- | --- |
| `lib/main*.dart` | One entry point per flavor. `main.dart` defaults to dev |
| `lib/bootstrap.dart` | Guarded startup: env, DI, error handlers, session restore |
| `lib/app/` | Root `MaterialApp.router`, router, guards, Riverpod observer, splash |
| `lib/core/` | Infrastructure with no UI: config, DI, error, result, network, storage, session, logging, localization |
| `lib/shared/` | Design system, reusable widgets, context extensions, shared kernel |
| `lib/features/` | One folder per feature, plus `_template` |
| `lib/l10n/` | `.arb` translation files and generated code |

## Feature slices

### Layers

Every feature folder has the same three layers.

| Layer | Subfolders | Contents |
| --- | --- | --- |
| `data/` | `datasources/`, `models/`, `repositories/` | Remote data source calling `BaseApi`, DTOs (Freezed + json_serializable) with `toEntity()`, the `*RepositoryImpl` |
| `domain/` | `entities/`, `repositories/` | Plain Dart business objects and the abstract repository interface |
| `presentation/` | `controllers/`, `screens/`, `widgets/` | `@riverpod` controllers, `ConsumerWidget` screens, feature-only widgets |

The call path for a screen:

```
Screen -> Controller (@riverpod) -> Repository interface (domain)
                                     ^ implemented by RepositoryImpl (data)
                                       -> RemoteDataSource -> BaseApi -> .NET API
```

### Dependency rules

- Dependencies point inward: `presentation -> domain <- data`. The domain layer
  imports nothing from the other two.
- DTOs never leave `data/`. The repository maps them to entities before
  returning.
- Nothing throws across a layer boundary. Data sources and repositories return
  `Result<T>`.
- A feature never imports another feature's `data/` or `domain/`. Features
  cooperate through Riverpod providers or by navigating with go_router.
- Widgets and controllers read Riverpod providers. They never call `getIt`.
- All HTTP goes through `BaseApi`. No raw `Dio` in a feature.

### One backend module, one feature folder

Feature folders mirror the backend modules one to one, matched by module
identity and not by spelling. Mobile folders are singular (`note/`, `moment/`)
while backend modules are still plural (`GMA.Modules.Notes`).

- When the backend adds a module, mobile adds a slice.
- When the backend splits a module, mobile splits too. Attendance was split
  into [[gma-mobile Feature - Work Schedule]], [[gma-mobile Feature - Office Location]],
  [[gma-mobile Feature - Public Holidays]] and [[gma-mobile Feature - Payroll]] on both sides.
- Code is not folded into a neighbouring feature because it feels related.
  [[gma-mobile Feature - Notes]] began inside Moments and moved to its own slice when
  the backend promoted it.

Deliberate exceptions:

- [[gma-mobile Feature - Dashboard]] and [[gma-mobile Feature - Profile]] are presentation-only
  aggregators. They own no backend module and compose other slices' screens.
- [[gma-mobile Feature - Auth]] is the sanctioned cross-cutting slice. Any feature's
  presentation layer may read `currentUserProvider` and `Role` from it.

### Shared kernel

`lib/shared/domain/` holds the few domain types that two or more features need
and that have no natural single owner. It mirrors the backend's
`GMA.SharedKernel`.

| Type | Used by |
| --- | --- |
| `AttendanceType` | Attendance, Payroll |
| `DayType` | Work Schedule, Attendance |
| `WorkTimeMode` | Work Schedule, Attendance |
| `LeaveType` | Leave, Attendance |
| `LeaveDayPortion` | Leave, Attendance |

These enums used to live inside one feature, which coupled Payroll to
Attendance and created an import cycle between Attendance and Work Schedule.
Moving them here removed both problems.

Rule: add a type only when a second feature needs it, never in advance. Types
that merely reference a kernel type stay in their feature.

## State management and DI

Two tools, with a hard boundary between them.

| Tool | Owns | Where |
| --- | --- | --- |
| GetIt | Long-lived services built once at startup: `Dio`, `AppLogger`, `SecureStorage`, `KeyValueStore`, `AppDatabase`, `SessionManager`, `BaseApi` | `lib/core/di/injector.dart` |
| Riverpod | All UI and async state, plus thin providers that expose the GetIt services to the widget tree | `lib/core/di/providers.dart` and each feature's controllers |

- `configureDependencies(env)` registers the singletons. Order matters: storage,
  then session, then Dio, then `BaseApi`.
- `disposeDependencies()` closes the database and resets GetIt.
- Service providers include `loggerProvider`, `sessionManagerProvider`,
  `keyValueStoreProvider`, `baseApiProvider`, `appDatabaseProvider`.
- Controllers are code-generated `@riverpod` notifiers.

Why both: GetIt is a simple locator for wiring infrastructure, Riverpod is the
reactive layer with first-class overrides. Because the UI only ever sees
providers, a test can swap anything with `ProviderScope(overrides: [...])`.

## Errors and `Result<T>`

`Result<T>` is a sealed type with two cases, `Success<T>` and `Failure<T>`. A
`switch` over it is exhaustive, so the compiler forces the failure branch to be
handled. Helpers: `isSuccess`, `isFailure`, `valueOrNull`, `errorOrNull`,
`when`, `map`, `getOrElse`. `FutureResult<T>` is the alias for
`Future<Result<T>>`.

`AppException` is a sealed hierarchy. Every variant carries a user-safe
`message`, an optional backend `code`, the `cause` and a `stackTrace`.

| Variant | Raised for |
| --- | --- |
| `NetworkException` | No connectivity, host unreachable |
| `TimeoutException` | Connect or receive timeout |
| `UnauthorizedException` | HTTP 401 and 403 |
| `ValidationException` | HTTP 400 and 422, with per-field `errors` |
| `NotFoundException` | HTTP 404 |
| `ServerException` | HTTP 5xx, with `statusCode` |
| `CancelledException` | Request cancelled |
| `UnknownException` | Anything unclassified. Treat as a bug |

How a failure travels:

1. The network layer turns a `DioException` into an `AppException`.
2. `BaseApi` and the repository return it inside a `Failure`.
3. The controller rethrows the `AppException` so Riverpod produces an
   `AsyncError`, which the screen renders with `AppErrorView`.
4. Genuine bugs are caught by the global handlers set up in `bootstrap.dart`
   and sent to the logger.

## Bootstrap sequence

`bootstrap(flavor)` runs everything inside `runZonedGuarded`:

1. `WidgetsFlutterBinding.ensureInitialized()`.
2. `Env.load(flavor)` reads the flavor's `.env` file.
3. `configureDependencies(env)` builds the GetIt graph.
4. `FlutterError.onError` and `PlatformDispatcher.onError` are pointed at
   `AppLogger`.
5. `SessionManager.restore()` loads saved tokens before the first frame.
6. `runApp(ProviderScope(observers: [...], child: App()))`.

`app/app.dart` then builds `MaterialApp.router` with the light and dark themes,
`themeMode` from `ThemeModeController`, the locale from `LocaleController`, the
router and the global `LoadingOverlay`. Two gates sit at the app root above the
navigator: `MaintenanceGate` (backend returned 503) and, inside it,
`AppUpdateGate` (build too old).

## Routing and auth redirects

- `app/router/app_router.dart` exposes `goRouterProvider`. Paths and names are
  constants in `routes.dart`.
- `SessionManager` is a `ChangeNotifier` and is passed as the router's
  `refreshListenable`. Any change in auth state re-runs the redirect.
- `guardRedirect` in `route_guards.dart` looks only at `AuthStatus`:

| `AuthStatus` | Behaviour |
| --- | --- |
| `unknown` | Stay on splash while the session restores |
| `unauthenticated` | Public routes (login, sign-up, forgot password, OTP, reset password) are allowed. Everything else goes to login |
| `authenticated` | Splash and public routes go to home. Everything else proceeds |

- `SplashGate` holds the router on splash until the intro animation finishes,
  so a fast restore does not skip it.
- **There is no role guard in the router.** Admin screens are protected only by
  hiding their entry points. A signed-in user who reaches such a route directly
  sees the screen, and its API calls fail with 403. A screen that must fail
  closed needs the check inside the screen itself.

### Swipe back

- Screens pushed over the shell are declared as `SwipeBackRoute`. On iOS the
  user can drag right from anywhere on the screen to go back. Other platforms
  get a normal `MaterialPage`.
- Use a plain `GoRoute` when the screen has its own right-drag gesture, because
  the back swipe would win. Current cases: the chat conversation
  (swipe to reply), the video trimmer, and leave submit and edit (the month
  calendar swipes).
- Full-screen dialogs and the shell tabs also stay plain.
- `PopScope(canPop: false)` blocks the gesture.

## Networking

One configured `Dio` instance, wrapped by `BaseApi`. Data sources depend on
`BaseApi` only.

### Interceptor order

| Order | Interceptor | Job |
| --- | --- | --- |
| 1 | `LocaleInterceptor` | Sends `Accept-Language` so server errors come back localised |
| 2 | `AppClientInterceptor` | Sends `X-App-Platform`, `X-App-Version`, `X-App-Build` on Android and iOS |
| 3 | `AuthInterceptor` | Adds the bearer token. On 401, refreshes once and replays |
| 4 | `ErrorInterceptor` | Attaches the typed `AppException`. Reports 503 to `MaintenanceMonitor` and 426 to `AppUpdateMonitor` |
| 5 | `TalkerDioLogger` | Logs the outcome. `Authorization` is redacted. Off in prod via `Env.enableLogging` |

A second bare `Dio`, the `refreshClient`, performs the refresh call and replays
retried requests so the refresh never loops back through `AuthInterceptor`. It
still sends the `X-App-*` headers.

### `BaseApi`

- Verbs: `get`, `post`, `put`, `delete`, `postMultipart`, `putMultipart`, and
  `sse` for a `text/event-stream`.
- Each call takes a `JsonParser<T>` (usually `Dto.fromJson`) and returns
  `FutureResult<T>`.
- It handles three body shapes: a JSON object, a list or primitive (passed to
  the parser under a `data` key), and an empty body (parsed as `{}`).
- A `DioException` becomes a `Failure`. Anything else becomes an
  `UnknownException` failure. Nothing escapes as a throw.
- Public endpoints such as login pass `headers: BaseApi.skipAuth`.
- Endpoint paths are constants in `api_endpoints.dart`. The base URL already
  includes the API version prefix, so constants do not repeat it.

### Token refresh

```
request -> 401 -> AuthInterceptor
   has a refresh token and not already retried?
     yes -> POST refresh on refreshClient
              ok   -> save new tokens -> replay original request
              fail -> SessionManager.clear() -> pass the 401 on
     no  -> pass the 401 on
```

- `AuthInterceptor` is a `QueuedInterceptor`, so several simultaneous 401s
  trigger a single refresh.
- The client does not track token expiry. It waits for a 401.
- A refresh answered with 426 does not clear the session. The build is too old,
  the update screen shows, and the user is still signed in after updating.

### Error mapping

`mapDioException()` in `error_mapper.dart` is the only place that knows HTTP
details. It picks the `AppException` variant and reads messages and codes from
the ASP.NET Core shapes: ProblemDetails (`title`, `detail`) and ModelState
(`errors`). Validation responses surface with per-field messages.

### Version guard (HTTP 426)

- The backend refuses builds below a per-platform minimum with 426 and code
  `App.UpdateRequired`. The check runs before auth and only applies to requests
  carrying the Android or iOS platform header.
- `AppUpdateMonitor` holds the current prompt. `ErrorInterceptor` reports any
  426, and `check()` calls the anonymous version-policy endpoint at launch and
  on every resume.
- Below the minimum build: `AppUpdateGate` lays a non-dismissible dialog over
  the whole app.
- Below the latest build: Home shows `DashboardUpdateBanner`, which cannot be
  dismissed and opens the store.
- The number compared is the `+N` build number from `pubspec.yaml`. Raising the
  minimum is a backend deploy step. See [[gma-mobile - Release]].

### Uploads and media URLs

- File uploads use `postMultipart` or `putMultipart` with `fields` (nulls
  skipped) and `files` (form field name to list of local paths). Data sources
  never build `FormData` themselves. Callers include
  [[gma-mobile Feature - Leave]] attachments, [[gma-mobile Feature - Moments]] photos and the
  profile picture.
- Screens pick files through `AppMediaPicker`, never `ImagePicker` or
  `FilePicker` directly.
- [[gma-mobile Feature - Media]] returns host-relative paths for public static files.
  `resolveMediaUrl` turns them into absolute URLs against the API base and
  leaves absolute URLs alone, so a later move to a CDN needs no client change.
- Resolve in the DTO's `toEntity()`, not in a widget and not in an interceptor.
  Images load through Flutter's image pipeline, which never touches Dio.

## Local persistence

Pick the store by the kind of data.

| Store | Backed by | Use for | Keys or tables |
| --- | --- | --- | --- |
| `SecureStorage` | `flutter_secure_storage` (platform keystore or Keychain) | Secrets | `SecureStorageKeys`: access and refresh tokens, remembered sign-in email and password, chat end-to-end-encryption device identity |
| `KeyValueStore` | `shared_preferences` | Small non-sensitive preferences | `PrefKeys`: `localeCode`, `themeMode`, `themeColor`, `onboardingComplete`, `apiBaseUrl` |
| `AppDatabase` | Drift on SQLite, file name `gma_cache` | Structured offline data and caches | One table, `CacheEntries` (key, JSON value, `updatedAt`) |

- All three are GetIt singletons created in `injector.dart`.
- Tokens are read and written only through `SessionManager`.
- Secure storage is slow. Do not use it for general preferences.
- `shared_preferences` was chosen over Hive because it is first-party and
  maintained. Drift covers anything relational.

### The Drift cache is scaffolding

`CacheEntries` and its helpers (`putCache`, `readCache`, `deleteCache`,
`clearCache`) demonstrate a pattern. Nothing in the app calls them. Every
repository talks to the network through `BaseApi` and returns fresh data. There
is no cache-first read path and no offline mode.

To add real offline data: add a typed table, list it in `@DriftDatabase`, bump
`schemaVersion` (currently 1), write a migration, run `build_runner`, and make
logout call `AppDatabase.clearCache()`.

## Session handling and secure storage

Detail on the backend side is in [[gma-api - Auth and Security]].

### `SessionManager`

The single source of truth for auth state. It exposes
`AuthStatus { unknown, authenticated, unauthenticated }` and keeps the tokens
in memory.

| Method | Effect |
| --- | --- |
| `restore()` | Loads saved tokens at startup and sets the status |
| `saveSession(...)` | Saves tokens, status becomes authenticated, notifies the router |
| `updateTokens(...)` | Saves the rotated pair after a silent refresh. Does not notify |
| `reload()` | Re-reads saved tokens into memory without changing status |
| `clear()` | Deletes the two token keys, status becomes unauthenticated, notifies |

`reload()` exists because a notification action can refresh tokens from a
background isolate. Calling it on resume stops the foreground from replaying a
refresh token that has already been revoked, which the backend treats as a
breach and answers by killing the session.

### Token model

- Access token: short-lived, about 15 minutes, set by the backend.
- Refresh token: long-lived, about 30 days, rotated on every refresh. The old
  one is revoked.
- Both lifetimes are backend settings. The app neither reads nor enforces them.
- Both tokens live only in secure storage.

### Current user and roles

- `AuthController` is a keep-alive provider. On first build, if a session
  exists, it calls the current-user endpoint and stores the `CurrentUser`. If
  that fails, it clears the session and the router sends the user to login.
- `currentUserProvider` is the read-only view used for role checks.
- The app never decodes the JWT. Role and department come from the login and
  current-user response bodies.
- `enum Role { user, admin, superAdmin }`. `Role.fromApi` accepts both wire
  spellings the backend uses (`SuperAdmin` and `Super-Admin`).
- `Role` has one `canX` getter per backend policy, for example
  `canApproveLeave`, `canManageUsers`, `canManageAttendance`, plus `isAdmin`.
  The authoritative list is in `current_user.dart`.
- `RoleGate(allow: (role) => role.canX, child: ...)` hides a subtree. A one-off
  check reads `ref.watch(currentUserProvider)?.role.canX ?? false`.
- Client role checks are a UX convenience. The backend enforces every policy
  and returns 403.

### Biometric quick re-login

- `CredentialStore` saves the email and password from the last successful
  login into secure storage. There is no toggle and no "forget me" setting.
- `BiometricService` wraps `local_auth` and turns every platform error into
  `false` or `null`.
- On the login screen, a successful scan triggers a normal login call with the
  saved credentials. It is not passwordless auth and needs one prior password
  login on the device.
- The login screen auto-prompts when credentials are saved and biometrics are
  available. `BiometricAutoPromptGate` suppresses the auto-prompt once, right
  after an explicit sign-out. The manual button still works.

### Logout

`AuthController.logout()` does four things in order:

1. Unregisters the device's push token while the session is still valid.
2. Revokes the refresh token on the server.
3. Calls `SessionManager.clear()`, which redirects to login.
4. Sets the one-shot flag that stops the biometric auto-prompt.

Screens call `AuthController.completeSignIn` and `logout`, never
`SessionManager.saveSession` or `clear` directly, so the `CurrentUser` state
stays in step with the tokens.

### Slice boundaries around identity

| Slice | Owns |
| --- | --- |
| [[gma-mobile Feature - Auth]] | Session state, `CurrentUser`, `Role`, sign-in, activation and password-reset screens |
| [[gma-mobile Feature - Identity]] | Users list, invite and edit, departments, self-service profile, password and email changes |
| [[gma-mobile Feature - Profile]] | The account and settings screen. Presentation only, navigates into Identity's screens |

## Config and flavors

- `enum Flavor { dev, staging, prod }`. Each has an entry point:
  `main_dev.dart`, `main_staging.dart`, `main_prod.dart`.
- `Env.load(flavor)` reads `.env.dev`, `.env.staging` or `.env.prod` once at
  startup. Typed getters: `apiBaseUrl`, `connectTimeout`, `receiveTimeout`,
  `enableLogging`.
- The `.env` files are committed and bundled into the binary. They hold
  non-secret config only. `.env.example` documents the keys.
- A plain `flutter run` or build uses the dev flavor.

```bash
flutter run -t lib/main_dev.dart
flutter run -t lib/main_staging.dart
flutter run -t lib/main_prod.dart --release
```

## Logging and localization

- `AppLogger` wraps one Talker instance shared with the Dio logger and the
  Riverpod observer, so logs, HTTP calls and provider events share a timeline.
  The in-app viewer is `TalkerScreen`, opened from the bug icon on Home.
- For a whole category of events, subclass `TalkerLog` and emit it with
  `logger.talker.logCustom(...)` to get its own tag, colour and filter. Push
  notification logs do this.
- `LocaleController` is a keep-alive notifier holding the chosen `Locale?`
  (`null` follows the device) and saves it in `KeyValueStore`. Supported: `en`,
  `ms`, `zh`.
- New strings go into `app_en.arb`, `app_ms.arb` and `app_zh.arb`, then
  `flutter gen-l10n`. Use `context.l10n.key`. No hard-coded UI text.

## Adding a feature from `_template`

`lib/features/_template/` is a complete, compiling slice built around an
`Example` type.

1. Copy it: `cp -r lib/features/_template lib/features/<feature>` and rename
   the `Example*` types.
2. Domain: write the entity and the abstract repository returning
   `FutureResult`.
3. Data: write DTOs, a remote data source on `BaseApi` and the repository
   implementation. Add endpoint constants to `api_endpoints.dart`.
4. Presentation: write a `@riverpod` controller and a `ConsumerWidget` screen
   that handles loading, data and error. Reuse `AppErrorView` and
   `AppEmptyState`.
5. DI: register the repository in `injector.dart`, or compose it in a provider
   beside the controller as the template does.
6. Route: add the path and name to `routes.dart` and a route to
   `app_router.dart`.
7. Run code generation.
8. Test: mock the repository, override its provider, assert on the result.
9. Add a `CHANGELOG.md` entry and write the feature's doc under
   `docs/features/`.

Adding a feature should never require a change in `core/`.

## Code generation

Freezed, json_serializable, riverpod_generator and drift_dev all generate
`*.g.dart` and `*.freezed.dart` files next to their sources.

```bash
dart run build_runner watch -d                              # while developing
dart run build_runner build --delete-conflicting-outputs    # one-off
dart run build_runner clean                                 # stale output after a rename
flutter gen-l10n                                            # translations
```

Run it after touching any `@freezed`, `@JsonSerializable`, `@riverpod` or Drift
table.

## Testing strategy

Every repository is a plain overridable provider and the signed-in user is a
plain `Provider<CurrentUser?>`. A screen test swaps those and runs the real
controllers with no network, no login and no tokens.

- Harness in `test/support/`: `pumpApp(tester, widget, {overrides,
  surfaceSize})` wraps the widget in `ProviderScope`, the app theme and the
  localization delegates, then settles. `fakes.dart` provides `fakeEmployee`
  and `fakeAdmin`.
- Recipe: mock the repository with `mocktail`, stub only the methods the screen
  calls on load, pump with overrides, assert.
- Assert on values passed in or on widget types, not on translated strings.
- Patterns with worked examples: data and empty states, role gating (pump twice
  with each fake user), navigation through a minimal real `GoRouter`, tall
  screens with a larger `surfaceSize`.
- `BaseApi` is tested against a mocked `Dio`. The error mapper has its own
  tests.
- Screen tests live in `test/features/<feature>/`, one per primary screen.

Gotchas:

- `pumpAndSettle()` never returns while a shimmer skeleton or the loading
  spinner is on screen. Use a bounded `pump(duration)` there.
- After tapping an enabled `AppPressable`, call `pumpAndSettle()` so the press
  spring finishes. Skip it when the target is disabled.
- mocktail throws on an unstubbed call. Treat that as a signal the screen hit
  the repository unexpectedly.
- `any()` on a non-primitive needs `registerFallbackValue` once.

```bash
flutter analyze    # must be clean
flutter test       # everything, or pass a folder or file
```

## Tooling and constraints

- Flutter 3.41.6, Dart 3.11.4. Lints: `very_good_analysis`.
- Codegen packages are pinned one minor behind latest because the Flutter SDK
  caps the analyzer version. Never bump one alone. `custom_lint` and
  `riverpod_lint` are left out for the same reason.
- `dart run tool/check_material_icons.dart` fails on raw icons outside
  `AppIcon`.
- `dart run tool/find_unused_dart.dart` reports files unreachable from the
  entry points. Add `--strict` to fail CI. Treat results as candidates and grep
  before deleting.
- Imports are absolute (`package:gma_mobile/...`), single quotes, `dart format`
  before committing.

## Open questions

- `03-core-infrastructure.md` lists `CacheException` as an `AppException`
  variant. `05-local-persistence.md` says no such type exists yet. Which is
  right?
- `05-local-persistence.md` says the remembered email and password are cleared
  on explicit sign-out. `06-security-and-auth.md` says explicit sign-out keeps
  them and nothing in the app ever clears them. The second is more detailed,
  but the code should confirm.
- Storing the user's password on the device with no way to forget it: is that
  the intended long-term design?
- `04-networking-and-api.md` still says the refresh endpoint is "expected" to
  return only an access token and to adjust if the contract differs.
  `06-security-and-auth.md` describes a rotated token pair. The 04 note looks
  stale.
- `07-features.md` says 24 existing features. `02-architecture.md` says 23.
- `02-architecture.md` says feature repositories get registered in GetIt.
  `08-testing.md` says every repository is an overridable Riverpod provider and
  the template composes in a provider. Which is the convention for new
  features?
- `12-developer-guide.md` lists test coverage as core pieces only.
  `08-testing.md` lists screen tests for about fifteen features. The 12 list
  looks stale.
- `12-developer-guide.md` suggests copying `.env.example` to `.env.local` for
  local secrets and overrides. No doc says `Env.load` reads that file.
- `README.md` warns that `flutter test` fails when a project path has an
  apostrophe. Confirm whether this still applies to the current toolchain.
- `README.md` lists `policies` as an implemented feature and links to a
  `docs/09-theming-and-ui.md` that does not exist.
- `06-security-and-auth.md` mentions a "Head-Department" role, while the current API has only User, Admin and Super-Admin. The doc needs checking.
- `Role` still has `canManagePolicies` although the Policies module was
  removed from the backend.
- `PrefKeys` includes `apiBaseUrl`. No doc explains whether the base URL can be
  overridden at runtime. `themeColor` is also still listed although the colour
  picker was removed.
- The shared-kernel type list differs between the folder-map comment (three
  types) and the table in `02-architecture.md` (five).
- `03-core-infrastructure.md` points to docs 05, 06 and 07 for networking,
  persistence and auth. The real numbers are 04, 05 and 06.
- Is the Drift cache meant to become a real offline mode, or should the
  scaffolding be removed?

## Source docs

- [docs/02-architecture.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/02-architecture.md) — layers, folder map, shared kernel, DI
  boundary, startup, navigation and swipe back
- [docs/03-core-infrastructure.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/03-core-infrastructure.md) — `Result<T>`, `AppException`,
  env and flavors, logging, locale, DI files, loading overlay
- [docs/04-networking-and-api.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/04-networking-and-api.md) — Dio client, interceptors,
  `BaseApi`, refresh flow, version guard, uploads, media URLs
- [docs/05-local-persistence.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/05-local-persistence.md) — the three stores and the unused
  Drift cache
- [docs/06-security-and-auth.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/06-security-and-auth.md) — `SessionManager`, token model,
  roles, route guards, biometric re-login, logout
- [docs/07-features.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/07-features.md) — slice anatomy, module mirroring,
  `_template`, steps to add a feature
- [docs/08-testing.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/08-testing.md) — screen-test harness, patterns and gotchas
- [docs/12-developer-guide.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/12-developer-guide.md) — setup, flavors, codegen, dev tools,
  conventions, dependency pins
- [README.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/README.md) — stack summary

---
created: 2026-11-16
status: active
tags: [warehouse, warehouse-mobile, flutter, architecture]
---

# warehouse-mobile - Architecture

How the Flutter handheld app is built below the screens: feature slices, startup and dependency injection, networking and token refresh, local SQLite, storage, notifications, navigation, theming and testing. The app is a thin client for [[warehouse-api]]. It keeps a local working set of claimed documents so operators can keep scanning through patchy warehouse Wi-Fi, then uploads explicitly.

Related: [[warehouse-mobile]] · [[warehouse-api - Architecture]] · [[warehouse-api - Authentication and Tenant Sessions]] · [[Warehouse Management - Core Workflows]] · [[Flutter]]

Last checked against source: 2026-12-08, commit `2bff1be` on `main` (2026-12-03).

Source: [main.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/main.dart) · [injection_container.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/injection_container.dart) · [base_api_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/services/base_api_service.dart) · [database_helper.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/database/database_helper.dart) · [route_config.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/constants/route_config.dart) · [api_config.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/constants/api_config.dart) · [repo CLAUDE.md](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/CLAUDE.md)

## Stack

| Concern | Choice |
| --- | --- |
| Framework | Flutter, Dart SDK `^3.12.0`, app version `2.3.1+41` |
| State | `provider` (`ChangeNotifier`), about 30 providers in `MultiProvider` |
| DI | `get_it` service locator (`sl`) for services, storage and repositories |
| HTTP | `package:http` through `BaseApiService` (`dio` is a dependency but not the client) |
| Local DB | `sqflite`, one database `warehouse.db`, schema version 12 |
| Secure storage | `flutter_secure_storage` for tokens and saved credentials |
| Preferences | Six keys in secure storage through `UserPreferencesStorage`: theme, language, scanner mode and three feature switches |
| Scanning | `mobile_scanner` (camera), ML Kit text recognition (OCR), hardware scanner keyboard input |
| Printing | `print_bluetooth_thermal` + `esc_pos_utils_plus` (ESC/POS), `barcode` |
| Push | Firebase Messaging + `flutter_local_notifications` |
| Biometrics | `local_auth` |
| JSON | `json_serializable` with committed `*.g.dart` files |
| Languages | English (keys), Bahasa Melayu, Simplified Chinese |
| Tests | 68 files under `test/` (widget and unit) |
| CI | None |

`mqtt_client` and `dio` are declared but not used by any code on `main`.

App identifiers: Android `applicationId` and iOS bundle id are both `my.com.greenstem.warehouseApp`. The Cloud Verification application code is `WMA`.

## Feature slices

Each folder under `lib/features/` is a vertical slice:

```text
Service (remote)  →  Repository (remote + SQLite)  →  Provider (state)  →  Page / widget
```

- **Service** extends `BaseApiService`, one per backend controller (`SPService` → `/StockPick`).
- **Repository** wraps the service and extends `GenericRepository<T>` for local CRUD and multi-word search.
- **Provider** is a `ChangeNotifier` with `ViewState` (`initial`, `loading`, `success`, `empty`, `error`) and `errorMessage`. Data-heavy features usually have three: a remote list provider, a `*LocalProvider` for the offline working set, and a `*HistoryProvider`.
- Two-letter prefixes name each feature's classes: SP pick, SC check, SV verification, SM movement, ST take, SI stock information, DI document information, PK packing check, PT progress tracker.

| Folder | Lines | Note |
| --- | --- | --- |
| `core/` | 13,000 | This note |
| `authentication` | 3,300 | [[warehouse-mobile Feature - Authentication]] |
| `dashboard` | 400 | [[warehouse-mobile Feature - Dashboard]] |
| `stock_pick` | 10,000 | [[warehouse-mobile Feature - Picking and Returns]] |
| `stock_check` | 5,400 | [[warehouse-mobile Feature - Stock Check]] |
| `stock_verification` | 11,800 | [[warehouse-mobile Feature - Stock Verification]] |
| `packing_check` | 5,200 | [[warehouse-mobile Feature - Packing Check]] |
| `stock_movement` | 3,300 | [[warehouse-mobile Feature - Stock Movement]] |
| `stock_take` | 2,900 | [[warehouse-mobile Feature - Stock Take]] |
| `progress_tracker` | 4,100 | [[warehouse-mobile Feature - Progress Tracker]] |
| `stock_information` | 700 | [[warehouse-mobile Feature - Stock Information]] |
| `document_information` | 3,500 | [[warehouse-mobile Feature - Document Information]] |
| `scanner` | 2,900 | [[warehouse-mobile Feature - Scanner]] |
| `bluetooth_printer` | 3,500 | [[warehouse-mobile Feature - Bluetooth Printer]] |
| `utility` | 4,000 | [[warehouse-mobile Feature - Utility]] |
| `setting` | 700 | [[warehouse-mobile Feature - Settings]] |

## Startup

`main()` initialises Firebase and the background message handler, runs `initializeDependencies()` (GetIt), starts notifications, then `runApp` with a `MultiProvider`. `SVProvider` is a `ChangeNotifierProxyProvider<UtilityProvider, SVProvider>` because verification reuses utility lookups. The initial route `/` is `StartupGatePage`, which decides between login and the module list from stored tokens. It also has an offline path (`startup_gate_offline_test.dart`).

Pages register in `RouteConfig.getPage(routeName, ...)` through `MaterialApp.onGenerateRoute`, with typed argument classes. `NavigatorService` owns the global navigator key, so services and providers can navigate and show dialogs without a `BuildContext`.

## Networking

`BaseApiService`:

- Base URL from `ApiConfig.baseUrl`, which picks `localUrl` (a tunnel to a developer machine) or `prodUrl` by the constant `isLocal`. **On `main`, `isLocal = true`.** A release built from `main` without flipping it talks to the developer URL.
- Headers: `Content-Type: application/json`, `AccessToken`, `RefreshToken`. Not `Authorization`.
- 30-second timeout for JSON calls, 60 seconds for multipart uploads. A timeout returns `ApiResponse(success: false, message: 'Request timeout')`. Nothing is thrown.
- **Token rotation:** a `409` that carries `x-new-access-token` saves the new pair and retries the request **once**. Any other `409` is a business conflict and is returned to the caller. The code warns never to widen this to every `409`.
- **Dead session:** a `401` whose message contains phrases like "session expired" or "please log in again" clears auth and shows one re-login dialog, guarded so it never stacks.
- Every response is wrapped as `ApiResponse<T>` (`success`, `message`, `data`, `statusCode`). Callers check `success`; they do not catch.
- Each response's `Date` header feeds `ServerClock`, which measures how far the handheld's clock runs ahead of the server. The Progress Tracker timer subtracts it, so a stage started on the server opens at `00:00:00`, not at the clock skew.
- Request logging masks the token headers (`safeHeaders`) but prints bodies in debug output.

## Local database

`DatabaseHelper` opens `warehouse.db`, schema version **12**. A schema change must bump `_databaseVersion` and add an `_onUpgrade` step (`_addColumnIfMissing` for additive columns).

| Table (model) | Holds | Added |
| --- | --- | --- |
| `SCCheckPreMain` / `SCCheckPreDetail` | Taken and self-created stock checks | v1 |
| `ARPickingMainTbl` / `ARPickingDetailTbl` | Taken picking jobs and lines. Each line holds its per-bin split in `bin_allocations`, a nullable JSON column | v1, `bin_allocations` v12 |
| `SCTaggingMain` / `SCTaggingDetail` | Taken returns | v1 |
| `SCPackingMain` / `SCPackingDetail` / `SCPackingCompare` | Stock verifications built on the phone | v1–v5 |
| `ScStockTake` | Pending stock take entries | v6 |
| `PTTaskSession` | Progress Tracker recent activity | v9 |
| `PKJob` / `PKJobLine` | Taken packing-check jobs and counts | v11 |

The database is a **working set**, not a replica. Taking a task downloads that document; uploading removes it. History screens always read the server. The stock movement queue is the exception: it lives only in provider memory (see [[warehouse-mobile Feature - Stock Movement]]).

## Storage

| Store | Keys |
| --- | --- |
| Secure storage (`AuthenticationStorage`) | access token, refresh token, session id, user JSON, device id, available modules, selected module, saved email, **saved password** (when "remember me" is on) |
| Biometric storage | Whether biometric login is enabled |
| Secure storage (`UserPreferencesStorage`) | `theme_mode`, `language_code`, `scanner_input_mode`, `sv_auto_fill_enabled`, `sv_related_grouping_enabled`, `sp_multi_bin_enabled`. See [[warehouse-mobile Feature - Settings]] |
| Shared preferences | The force-logout flag (written by the background isolate, read on resume), plus feature-local data: Document Information history and Stock Check running numbers |

## Modules and navigation

After login, the dashboard lists the modules Cloud Verification returned in `availableModules`, in a fixed order: `WMA-PT`, `WMA-SP`, `WMA-SV`, `WMA-PK`, `WMA-SC`, `WMA-SC-NB`, `WMA-SM`, `WMA-ST`, `WMA-SI`, `WMA-DI`. A module the company does not subscribe to never appears. See [[warehouse-mobile Feature - Dashboard]].

## Notifications and force logout

- `NotificationService` asks for permission, listens to FCM and shows local notifications. It never touches auth or navigation.
- `firebase_background_handler.dart` runs in a separate isolate when the app is closed. For a `force_logout` message it can only write a flag to shared preferences. On the next resume, `ForceLogoutService` sees the flag, clears the session and local storage, goes to `/login` and shows a snackbar.
- `NotificationTray` keeps at most a small number of the app's notifications in the Android tray, well under the 25 that phones allow, and never removes the system summary card.

## Theming, language and shared widgets

Colours and text styles come from custom `ThemeExtension`s (`context.color`, `context.text`), spacing from `AppDimens`, and per-feature accents from `FeatureThemeWrapper`. Strings go through `context.tr('...')`, with translations in `assets/localization/{ms,zh}.json`. English is the key. Shared widgets live in `core/presentation/widgets/`: `AppScaffold` (page frame: search, sort and filter row, date presets, system back handling, keeps the body above Android's navigation bar), `AppDialog`, `AppSnackBar`, `AppButton`, `AppBottomSheet`, `AppCardView` (renders list, empty, error and loading from `ViewState`), `AppDateRangePicker` with `AppDateRangeSheet` (custom range calendar) and form inputs.

## Build and release

- Android release signing reads `android/key.properties`, which is not committed. Firebase client config (`google-services.json`, `GoogleService-Info.plist`) is committed, which is normal for Firebase.
- No CI. Releases are built by hand with `flutter build appbundle` / `flutter build ipa`. Follow [[Mobile Release - Android by Hand]] and [[Mobile Release - iOS by Hand]], and flip `isLocal` to `false` first.
- After editing a `@JsonSerializable` model, run `dart run build_runner build --delete-conflicting-outputs`.
- Files ending in ` 2.dart` are editor duplicates; edit the original.

## Known issues

1. `isLocal = true` on `main` makes every release from `main` risky.
2. The saved password sits in secure storage when "remember me" is on.
3. `dio` and `mqtt_client` are unused dependencies.

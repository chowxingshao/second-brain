---
created: 2026-11-14
status: active
tags: [despatch, despatch-mobile, flutter, architecture]
---

# despatch-mobile - Architecture

How the dispatchers' Flutter app is built: feature-first slices with a light Clean Architecture, Riverpod 3 for state, GetIt for services, Dio through one `BaseApi` returning `Result<T>`, go_router with guards, Drift for the breadcrumb buffer, and a single long-lived tracking controller that owns GPS and MQTT. The app was migrated in 2026 from a `setState` + `get_it` + `http` design onto the company's `app_template` conventions, the same family as [[flutter-bedrock]]. The old code path has been deleted.

Related: [[despatch-mobile]] · [[despatch-mobile - Tracking and Sync]] · [[despatch-mobile - Configuration and Release]] · [[despatch-mobile - UI and Theme]] · [[despatch-api - Architecture]] · [[Flutter]]

Last checked against source: 2026-11-17, commit `503b7f7` on `master` (the latest pushed commit).

Source: [bootstrap.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/bootstrap.dart) · [app_router.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/app/router/app_router.dart) · [routes.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/app/router/routes.dart) · [base_api.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/network/base_api.dart) · [interceptors](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/core/network/interceptors) · [session_manager.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/session/session_manager.dart) · [injector.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/di/injector.dart) · [repo CLAUDE.md](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/CLAUDE.md) · [repo docs](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/docs)

## Stack

| Concern | Choice |
| --- | --- |
| Flutter / Dart | 3.41.6 / 3.11.4, pinned in `.flutter-version` |
| State | `flutter_riverpod` 3 with code generation (`riverpod_generator`) |
| DI | GetIt owns services (`core/di/injector.dart`); Riverpod exposes them (`core/di/providers.dart`) |
| Models | `freezed` + `json_serializable` |
| HTTP | Dio, wrapped by `BaseApi`; results as `Result<T>` |
| Routing | go_router 17 with a 4-tab `StatefulShellRoute` |
| Local data | `flutter_secure_storage`, `shared_preferences`, Drift (breadcrumbs) |
| Logging | Talker (+ Dio and Riverpod loggers) |
| Config | `flutter_dotenv` with `.env.dev` / `.env.prod` |
| Location and live data | `geolocator`, `mqtt_client`, `connectivity_plus` |
| Other | Firebase Messaging, `local_auth`, `qr_code_scanner_plus`, `image_picker`, `map_launcher`, `skeletonizer`, `flutter_animate`, `lottie` |
| Languages | English, Bahasa Melayu, Simplified Chinese (gen-l10n) |
| Lints | `very_good_analysis` (a stale `flutter_lints` include prints one warning); baseline 15 issues |
| Tests | None, by agreement |

App id: `my.com.greenstem.despatch.despatchApp`. Version `3.4.0+15`. Cloud Verification application code `DPA`.

## Folder layout

| Folder | Holds |
| --- | --- |
| `app/` | `MaterialApp.router`, routes, guards, onboarding and splash gates, the tab shell |
| `core/` | config and flavors, DI, errors and `Result`, network, session, security (biometrics), storage, permissions, logging, tracking, MQTT |
| `features/` | `auth`, `onboarding`, `dashboard`, `collect`, `dispatch`, `history`, `profile`, plus `consignment`, the shared consignment data and domain used by the others |
| `shared/` | Theme tokens, widgets, extensions, enums, utilities |
| `l10n/` | ARB files and generated localisations |
| `tool/` | `check_native_config.dart`, `check_release_readiness.dart`, `native_contract.json` |

Each feature has `data/`, `domain/` and `presentation/`. Features talk only through providers or navigation; `features/consignment` is the deliberate shared exception.

## Startup

`main_dev.dart` / `main_prod.dart` → `bootstrap(flavor)`: `runZonedGuarded`, then Firebase (**unguarded**; a missing Firebase config stops the app), the `.env` file for the flavor, DI, error handlers, `SessionManager.restore()`, `runApp`. `main.dart` starts the dev flavor.

## Routes

| Path | Screen |
| --- | --- |
| `/` | Splash gate |
| `/onboarding` | Onboarding and permissions |
| `/login`, `/forgot-password`, `/verify-otp`, `/reset-password` | Auth |
| `/register-device`, `/device-approval` | Device steps of Cloud Verification login |
| `/home`, `/collect-consignment`, `/dispatch`, `/history`, `/profile` | Tabs and the collect screen |
| `/consignment-detail`, `/dispatch-detail` | Pushed detail screens (consignment code passed as `extra`) |

`guardRedirect` combines `SessionManager`, `OnboardingGate` and `SplashGate` as one `refreshListenable`: no session → login; onboarding not done → onboarding.

## Networking

`BaseApi` over Dio, base URL `API_BASE_URL` from the env file, timeouts 30 s by default. Interceptors, in order of effect:

| Interceptor | Job |
| --- | --- |
| `AuthInterceptor` | Adds `Authorization: Bearer`, `X-Session-Id`, `X-Refresh-Token` when a session exists; a header flag skips it for login |
| `TokenRefreshInterceptor` | A `409` with `x-new-access-token` → save the token and retry the request once |
| `SessionExpiredInterceptor` | A `401` whose message says the session is dead → expire the session; the router redirects to login with a "Session Expired" dialog |
| `ErrorInterceptor` | Turns Dio errors into typed `AppException`s |
| `LoggingInterceptor` | Talker log, off in production (`ENABLE_LOGGING`) |

`BaseApi` reads the API envelope: `success = false` becomes a failure carrying `message` and `canRetry`. Screens use `canRetry` to ask "continue anyway?" and resend with `force=true` (see [[despatch-api Module - Consignment#Dispatcher status side effects]]).

The API's own HTTP status is always `500` on failure, so the app depends on the message text and flags, not on status codes (see [[despatch-api - Architecture#Errors]]).

## Session and storage

`SessionManager` keeps the access token, session id, refresh token and user in secure storage, under the **same keys as the pre-migration app** so upgrades stay signed in, and caches them in memory for the interceptors. `CredentialStore` keeps the remembered email and password for biometric re-login. Route suggestions and the confirmed route are stored in secure storage by `route_storage.dart`, so the dispatch list keeps its order across restarts. Details: [[despatch-mobile Feature - Auth]].

## Push notifications

Firebase is initialised, and the FCM token is sent with every login. **There are no message handlers** (`onMessage`, `onBackgroundMessage`, `onMessageOpenedApp`), and the declared `force_logout_pending` storage key is never used. Notifications with a display payload appear only through the operating system while the app is in the background. Pushes cannot refresh lists or force a logout, despite the repository guide saying the app relies on FCM for both.

## Known issues

1. No push handling (above).
2. No tests, by decision.
3. iOS signing is blocked: `project.pbxproj` hard-codes the team and signing style on the Runner target, which overrides the signing settings CI uses (see [[despatch-mobile - Configuration and Release]]).
4. The env files are bundled into the app, including the MQTT password (see [[despatch-mobile - Tracking and Sync#Security]]).

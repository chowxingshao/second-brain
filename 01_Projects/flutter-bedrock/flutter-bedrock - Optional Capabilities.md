---
created: 2026-11-16
tags: [flutter-bedrock, flutter, native, capabilities]
---

# flutter-bedrock - Optional Capabilities

The template carries integration seams for auth, push, biometrics, the local database, media, crash reporting, app gates, the reachability check, analytics, remote config, in-app review, a privacy screen and certificate pinning. `Env` parses every flag before bootstrap, and the composition code registers or runs a service only when its flag is on. A disabled capability does not initialize Firebase, open the database, request a permission or call a platform channel. Flags do not remove package dependencies or native binary weight. [Capabilities](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/app_capabilities.dart) · [Env](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/env.dart) · [Injector](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/injector.dart)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - CI and Native Delivery]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Flags

This is the one place that states flag defaults. Other notes link here. The three default columns are the committed `.env.dev`, `.env.staging` and `.env.prod`. A value in bold differs between flavors.

| Setting | dev | staging | prod | What it turns on | Owning note |
| --- | --- | --- | --- | --- | --- |
| `ENABLE_AUTH` | off | off | off | Demo auth against the mock backend: login route, Settings action, session restore, token refresh registration. Remote mode with auth on is refused by `Env.validate()` | [[flutter-bedrock - Auth and Security]] |
| `ENABLE_PUSH` | off | off | off | `Firebase.initializeApp()`, the background handler, `PushNotificationService`, notification-tap routing | [[flutter-bedrock - Deep Links and Notifications]] |
| `ENABLE_BIOMETRICS` | off | off | off | Registers `BiometricService` and its provider. No screen uses it | This note, [[#Biometrics]] |
| `ENABLE_DATABASE` | **on** | **on** | **off** | Opens the Drift `AppDatabase`; Items reads through the cache; session-end wipe | [[flutter-bedrock - Offline and Local Database]] |
| `ENABLE_MEDIA` | off | off | off | Intent marker only: nothing reads it | This note, [[#Media]] |
| `ENABLE_CRASH_REPORTING` | off | off | off | Runs `buildCrashTransports` and adds the transports to the logger | [[flutter-bedrock - Errors Logging and Persistence]] |
| `ENABLE_LOGGING` | **on** | **on** | **off** | The Dio logging interceptor (request and response logging). Unset: on except in prod | [[flutter-bedrock - Errors Logging and Persistence]] |
| `ENABLE_APP_GATES` | on | on | on | Force-update, update-available and maintenance gates. Unset: on | [[flutter-bedrock - App Gates and Product Services]] |
| `STORE_URL_ANDROID`, `STORE_URL_IOS` | placeholder links | placeholder links | empty | Fallback store links for the gate's Update button | [[flutter-bedrock - App Gates and Product Services]] |
| `ENABLE_REACHABILITY_CHECK` | on | on | on | Backend probe before reporting online. Unset: on | [[flutter-bedrock - Resilience and Connectivity]] |
| `HEALTH_CHECK_PATH` | `/` | `/` | `/` | Path the probe requests on `API_BASE_URL` | [[flutter-bedrock - Resilience and Connectivity]] |
| `ENABLE_ANALYTICS` | **on** | off | off | `AnalyticsService`, screen-view tracking | [[flutter-bedrock - App Gates and Product Services]] |
| `ANALYTICS_CONSENT_DEFAULT` | **true** | false | false | Whether analytics may send before the user chooses in Settings | [[flutter-bedrock - App Gates and Product Services]] |
| `ENABLE_REMOTE_CONFIG` | **on** | off | off | `RemoteConfig` cache and refresh | [[flutter-bedrock - App Gates and Product Services]] |
| `REMOTE_CONFIG_REFRESH_MINUTES` | 720 | 720 | 720 | Minimum time between fetches on resume | [[flutter-bedrock - App Gates and Product Services]] |
| `ENABLE_IN_APP_REVIEW` | **on** | off | off | `ReviewPrompter` and the Settings "Rate this app" row | [[flutter-bedrock - App Gates and Product Services]] |
| `REVIEW_MIN_DAYS`, `REVIEW_MIN_EVENTS`, `REVIEW_COOLDOWN_DAYS` | 3, 3, 90 | 3, 3, 90 | 3, 3, 90 | In-app review thresholds | [[flutter-bedrock - App Gates and Product Services]] |
| `ENABLE_PRIVACY_SCREEN` | **on** | off | off | Hides app content in the app switcher | [[flutter-bedrock - Auth and Security]] |
| `ENABLE_CERT_PINNING` | off | off | off | Checks pinned hosts' leaf keys before any request bytes are sent | [[flutter-bedrock - Auth and Security]] |
| `CERT_PINS`, `CERT_PINS_EXPIRE` | empty | empty | empty | Pins (`host:pin,pin;...`) and the date enforcement stops; parsed only while pinning is on | [[flutter-bedrock - Auth and Security]] |

Notes on the table:

- Every key is present in all three files, so the defaults in `Env` apply only to a key a product deletes. Two differ from the rest: `ENABLE_APP_GATES` and `ENABLE_REACHABILITY_CHECK` fall back to **on** when unset, and `ENABLE_LOGGING` falls back to on except in prod. All other flags fall back to off. The `AppCapabilities` constructor itself defaults every field to off; `Env` is what turns the two core ones on.
- Dev switches on the demo services (analytics, remote config, review, privacy screen) so the template exercises them; staging and prod keep them off.
- `ENABLE_DATABASE` is the one capability on in dev and staging but off in prod. `.env.example` keeps it off.
- `API_MODE`, `API_BASE_URL` and the timeouts are not capability flags; they are in [[flutter-bedrock - Architecture#Configuration]].

Repo guide: [docs/optional-capabilities.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/optional-capabilities.md).

## What each capability still needs

| Capability | Still required before a product uses it | To remove |
| --- | --- | --- |
| Auth | A real `AuthRepository`, token lifecycle, backend authorization and tests for remote mode | Auth feature and provider, login route, Settings action, the `composeAuth` call, tests |
| Push | Firebase files per flavor, Gradle plugin, APNs, a device-registration API, notification behavior (see below) | Firebase and local-notification packages, `core/notifications`, the bootstrap imports and registration, native receivers and permissions |
| Biometrics | A credential-unlock design and platform permission text | `local_auth`, `BiometricService` and its provider, native setup |
| Database | Product tables, migrations, a cache and offline policy; see [[flutter-bedrock - Offline and Local Database]] | `drift` packages, `lib/app/database/`, `database_composition.dart` and its bootstrap call, feature `data/local/` folders, `drift_schemas/` |
| Media | An upload and storage contract, permission messaging, UI owned by a feature | Picker, share and file packages with the shared utilities and native permission text |
| Crash reporting, analytics, remote config, review | Pick an SDK, add it pinned, return it from the factory in `product_services.dart` or `crash_reporting.dart` | The SDK and its factory; see [[flutter-bedrock - App Gates and Product Services]] and [[flutter-bedrock - Errors Logging and Persistence]] |
| Privacy screen, pinning | Real pins per flavor, a backup key and a rotation plan; the privacy screen's limits | See [[flutter-bedrock - Auth and Security]] |

Leaving a flag false only stops registration. When slimming a downstream app, remove the provider and call sites, the plugin dependency, the platform permissions and the tests together. The checklist in [starting a project](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) prevents a partial removal.

## Biometrics

`BiometricService` wraps `local_auth`. `isAvailable()` is true only when the device is supported, can check biometrics and has one enrolled. `availableKind()` returns face or fingerprint for choosing a glyph. `authenticate(reason)` prompts with `biometricOnly` and `stickyAuth`. Every `PlatformException` (no hardware, not enrolled, locked out, cancelled) becomes `false` or `null`, so callers treat "unavailable" and "failed" alike.

With `ENABLE_BIOMETRICS` on, `configureDependencies` registers the service and `biometricServiceProvider` reads it. Nothing else in `lib` calls it: no screen offers a biometric unlock. Without the flag the provider throws a GetIt error, which is the composition error the repo calls by design.

Work left to the product:

- Decide what a scan unlocks. The guidance is to unlock a refresh or session credential, never to replay a saved password. The template stores no account password.
- `Info.plist` already has `NSFaceIDUsageDescription`. I found no `USE_BIOMETRIC` permission in the Android manifest at this commit; a product that adopts biometrics checks the manifest and the permission text.

[lib/core/security/biometric_service.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/security/biometric_service.dart) · [docs/authentication.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/authentication.md)

## Media

`ENABLE_MEDIA` is parsed into `AppCapabilities.media` and nothing reads it. It records project intent only. What exists is a set of caller-triggered helpers in `lib/shared/utils/`:

- `pick_media.dart`: `pickGalleryMedia()` (image or video via `image_picker`) and `pickDocuments()` (via `file_picker`). Each returns an empty list when cancelled.
- `download_media.dart`: `downloadMedia(context, url)` fetches through `BaseApi` and hands the bytes to the OS share or save sheet via `share_plus`.
- `export_file.dart`: `exportFile(...)` for sharing a generated file.

None of them prompts or launches on its own, and no template screen exposes a media action. A product owns the file limits, upload endpoint, cancellation, permission explanations and secure handling of local files. That is why the shared library has no chat composer or attachment card: the component inventory lists them as removed. `Info.plist` already carries camera and photo-library descriptions; the Android manifest does not declare media permissions.

[lib/shared/utils/pick_media.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/utils/pick_media.dart) · [lib/shared/utils/download_media.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/utils/download_media.dart) · [lib/shared/utils/export_file.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/utils/export_file.dart) · [docs/component-inventory.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/component-inventory.md)

## Push setup

Push is not a complete feature. The flag turns on the plumbing; the product supplies the rest.

With `ENABLE_PUSH` true, `bootstrap` calls `Firebase.initializeApp()` before building dependencies and registers `firebaseMessagingBackgroundHandler`. The call is not wrapped in `try`, so a missing or broken Firebase configuration stops startup instead of silently disabling push. The default app and the catalog never initialize Firebase.

To switch push on for a flavor, I need:

1. `android/app/src/<flavor>/google-services.json` and the `com.google.gms.google-services` plugin applied in Gradle (the plugin block carries the steps; nothing is applied by default).
2. `ios/config/<flavor>/GoogleService-Info.plist`; the Runner build phase "Copy Firebase config" copies the built flavor's file and does nothing when it is absent. Plus the push capability, a provisioning profile and the APNs key in Firebase.
3. A device-registration endpoint on my backend. The template has none; `PushPlatform` and `currentPushPlatform()` give the platform in a typical wire shape.
4. The Android 13 `POST_NOTIFICATIONS` permission, which is commented out in the manifest.

The root `.gitignore` ignores both Firebase files by default; most teams commit them (app-specific, not secret) and remove the ignore.

When push starts: `App` calls `PushNotificationService.init()` once after the first frame, so the permission prompt shows over the first screen and the router is already listening for the cold-start tap. A failure there is logged at error level and the app keeps running without push. To show an explanation screen first, move the `_startPush` call to where that screen finishes.

The notification code also holds an action catalog, an executor and background-isolate plumbing. That is infrastructure, not a product's payload contract or permission strategy: I define actions, routes, delivery, deduplication and copy for the real product. How a tap reaches a page, including the cold-start tap, is in [[flutter-bedrock - Deep Links and Notifications]].

`docs/deployment.md` still says the `Firebase.initializeApp()` call is caught and logged. The code in `lib/bootstrap.dart` does not catch it; I follow the code.

[lib/bootstrap.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/bootstrap.dart) · [Push service](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/notifications/push_notification_service.dart) · [Action catalog](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/notifications/notification_action_catalog.dart) · [Action executor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/notifications/notification_action_executor.dart) · [docs/deployment.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deployment.md) · [ios/config/README.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/ios/config/README.md)

## Database

The detail moved to [[flutter-bedrock - Offline and Local Database]]: the Drift `AppDatabase`, `composeDatabase`, migrations, the Items cache, the session-end wipe and what to decide before keeping data on a device. In this note it is one row in the table above and nothing more. [lib/app/composition/database_composition.dart](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/database_composition.dart) · [docs/local-persistence.md](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/local-persistence.md)

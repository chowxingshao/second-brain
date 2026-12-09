---
created: 2026-11-16
tags: [flutter-bedrock, flutter, template, checklist]
---

# flutter-bedrock - Starting a New Project

This is the order I follow when turning Flutter Bedrock into a product. The template gives me a working offline baseline, but it does not choose my backend, real auth, brand, native identity, permission texts, service opt-ins or signing. I keep each change reviewable and run the checks after changing contracts. [Canonical starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) · [Repository README](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/README.md)

Related: [[flutter-bedrock]] · [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - CI and Native Delivery]] · [[flutter-bedrock - Decisions and Source Gaps]] · [[react-bedrock - Starting a New Project]].

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## 1. Choose how to keep template updates

**GitHub “Use this template”** creates independent history. I can review later Flutter Bedrock changes, but I must port them manually. **History-preserving clone** keeps the template remote as `upstream`; I can merge later commits but should expect conflicts in files I customize. Disable pushes to upstream and add the new product's own `origin`. Choose before renaming, because it determines the future update workflow. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md)

```sh
git clone -o upstream https://github.com/chowxingshao/flutter-bedrock.git my_app
cd my_app
git remote set-url --push upstream DISABLE
git remote add origin <new-product-git-url>
```

The command describes a new product workflow; it is not a source checkout reference for these notes. Preserve the product's own changes when merging template updates.

## 2. Prove the untouched baseline

Install the pinned Flutter SDK, Android SDK/JDK and a device/emulator; use macOS and Xcode for iOS. CocoaPods is not needed, because every plugin comes in as a Swift package. Run `flutter doctor -v`, `flutter pub get`, `build_runner`, `flutter gen-l10n`, analysis, tests and a plain `flutter run`. A plain run is the dev flavor (`default-flavor: dev` in `pubspec.yaml`); there is no `-t lib/main_dev.dart` any more. Items should open and work offline without a backend or Firebase project. Commit this baseline before customization. [SDK pin](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.flutter-version) · [pubspec](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/pubspec.yaml) · [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) · [[flutter-bedrock - Architecture#Flavors and entry points]]

## 3. Rename the application

Preview `tool/setup_project.dart` with package name, display name and both reverse-domain IDs; review its file plan; rerun with `--apply`. The tool updates known imports and native files, the ARB title and preference prefixes, and renames all three flavors together: the base IDs change, the suffixes `.dev` and `.stg` follow, the display names become `<Name>`, `<Name> Dev` and `<Name> Stg`, and each deep-link scheme keeps its `dev` or `stg` suffix. It does not set the link hosts. Then run pub get, import-order fix, code generation, l10n, analysis and tests. Replace `assets/logo/app-logo.png` and the ribbon images, then run `dart run flutter_launcher_icons`, which regenerates every flavor's icons. Review launch assets, permission descriptions, README and product/backend registration separately. A bundle/application-ID change does not migrate storage from the old installed app. Keep this as a separate commit if merging upstream later. [Setup tool](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/setup_project.dart) · [Native contract](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/native_contract.json) · [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) · [[flutter-bedrock - Tooling and Generators#Safe project rename]]

## 4. Brand and localize

Pass the product's `BrandConfig` to both `AppTheme.forBrightness` calls in app composition. Choose primary, radius, border, density and optional bundled font; leave OS text scaling on. Use the catalog to inspect actual controls under light/dark, large text and reduced motion. Keep or change the English/Malay/Chinese ARBs and supported locale/options together; regenerate `gen-l10n` after every key change. Format dates/numbers from the resolved locale and choose currency from product rules. [Theme](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/app_theme.dart) · [Localization guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/localization.md) · [[flutter-bedrock - Design System]] · [[flutter-bedrock - Localization and Formatting#Product adoption]]

## 5. Connect the product backend

Set `API_MODE=remote` and a reachable HTTPS `API_BASE_URL` in the intended flavor file. Keep the configured Dio/BaseApi/error/logger boundary; change repository adapters and the error-envelope mapper for the backend. Replace the sample OpenAPI contract and regenerate if using the generated client. Production already rejects mock mode, an insecure or empty URL and remote demo auth. A phone's `localhost` refers to itself, so use a device-reachable development host. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/env.dart) · [Networking guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/networking-and-api.md) · [OpenAPI guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/openapi-generation.md) · [[flutter-bedrock - Networking and API Codegen]]

Endpoints and values the backend side must settle, per flavor file (`.env.dev`, `.env.staging`, `.env.prod`; public config, never secrets):

- **Version policy.** `GET /app/version-policy?platform=android|ios`, public, returns `minimumVersion`, `recommendedVersion`, `maintenance` and an optional `storeUrl`. The gates are on by default, so a remote backend without this route simply keeps the last known policy (none means the user gets in). I set `ENABLE_APP_GATES=false` if the product has no such route yet. Details in [[flutter-bedrock - App Gates and Product Services#The version-policy endpoint]].
- **Store links.** `STORE_URL_ANDROID` and `STORE_URL_IOS` are the fallback for the Update button; prod ships them empty. Only `https`, `market` and `itms-apps` links are used.
- **Reachability.** The probe requests `API_BASE_URL` plus `HEALTH_CHECK_PATH` (default `/`); any HTTP reply counts as reachable. A cheap `/health` route keeps it light. See [[flutter-bedrock - Resilience and Connectivity#Backend reachability check]].
- **Remote config.** The `GET /app/config` route belongs to the demo backend only. A real product returns its own `RemoteConfigSource` from `buildRemoteConfigSource`, or leaves `ENABLE_REMOTE_CONFIG` off.
- **Certificate pins.** With `ENABLE_CERT_PINNING` on, `CERT_PINS` needs at least 2 SPKI pins for every pinned host, including the API host in remote mode, and `CERT_PINS_EXPIRE` sets the date enforcement stops. I test pins against staging first and always ship a backup pin. See [[flutter-bedrock - Auth and Security#Certificate pinning]].

For auth, implement a real `AuthRepository`, return it from `composeAuth` (bootstrap overrides `authRepositoryProvider` with whatever `composeAuth` builds), provide a refresh path and server authorization, and remove the `Env` remote-auth guard only after those paths are tested. If the new app belongs to [[Cloud Verification Ecosystem]], its Flutter client must call **its own product backend** for authentication; that backend calls centralized Cloud Verification. The template's mock demo auth is not that integration. [Auth guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/authentication.md) · [[flutter-bedrock - Auth and Security]]

## 6. Choose which opt-ins to switch on

Every capability is a build-time flag per flavor; the defaults are in [[flutter-bedrock - Optional Capabilities#Flags]]. My checklist:

- **Keep on, with real values:** app gates and the reachability check (on in every flavor, and on when the key is missing), and the offline database if the product caches reads (`ENABLE_DATABASE`, on in dev and staging, off in prod). See [[flutter-bedrock - Offline and Local Database]].
- **Switch on when the product needs it:** auth, push (needs per-flavor Firebase files and, on iOS, APNs; see [[flutter-bedrock - Deep Links and Notifications#Notification taps]]), analytics, remote config and in-app review (each needs a real source or SDK returned from its factory; see [[flutter-bedrock - App Gates and Product Services#Product services]]), the privacy screen, certificate pinning.
- **Turn off in dev what the product will not ship:** dev switches on the four demo services (analytics, remote config, review, privacy screen) so the template exercises them; I decide for each whether staging and prod copy that.
- **Slim down:** a flag only stops initialization. Removing a capability means removing its packages, native declarations and tests together (step 7).

## 7. Create the first real feature

```sh
dart run tool/generate.dart feature notes note
dart format lib/features/notes test/features/notes
```

The generator emits a wired list slice: entity, repository with sample data, `PagedListController`, a screen built from shared widgets, a `?q=` search, a route-policy entry and four ARB keys in every locale, plus tests. I follow its printed next steps: translate the Malay and Chinese strings, link to the screen, optionally add a navigation tab, and replace the sample repository. `--cached` adds a read cache like Items and `--local` a device-only list with a form; both add Drift tables and a migration. Generators never overwrite existing files. Use the Items feature as a richer example of query state, form validation, CRUD and typed errors. [Generator](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/generate.dart) · [Generators guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/generators.md) · [Items reference](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/lib/features/items) · [[flutter-bedrock - Tooling and Generators#Feature and component generators]] · [[flutter-bedrock - Example Feature and Mocks]]

## 8. Remove template examples deliberately

Once a real feature is working, remove Items domain/data/presentation, its tests, demo handlers/fixtures and sample OpenAPI operations/models, then regenerate the client. Replace Home/shell destination, labels, sample permissions and generated-client tests that still depend on Items, and delete the Items `ReadCache` data layer and tables with a migration step if the database stays. Keep generic infrastructure tests. Keep the catalog if it remains useful; otherwise remove `lib/main_catalog.dart`, `lib/catalog/` with its stories, the story-coverage test and `catalog*` translations. Remove auth example/provider/login route/Settings actions/restoration only if the product does not need auth, and revisit SessionManager/AuthInterceptor accordingly. Remove the Settings dev switches that exist for the mock backend. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) · [[flutter-bedrock - UI Rulebook and Catalog#Native catalog]]

Optional native plugins require full removal of dependency, platform declarations, registrations and tests; setting a flag false only prevents initialization. Remove `docs/superpowers` from a downstream product because it records the template's construction, not that product's design. [Optional guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/optional-capabilities.md)

## 9. Prepare native delivery

Per flavor, check and set:

| Item | Where | Notes |
| --- | --- | --- |
| Application ID, display name | `tool/native_contract.json`, Gradle `productFlavors`, iOS xcconfig files | Set by `setup_project`; `check_native_config` fails CI on drift |
| Deep-link scheme and link host | The same three places | The tool sets schemes, not hosts; the template hosts are `example.com` placeholders ([[flutter-bedrock - Deep Links and Notifications#Where the values live]]) |
| Android App Links | `https://<host>/.well-known/assetlinks.json` with the release certificate fingerprint | iOS Universal Links are opt-in and need an entitlements file ([[flutter-bedrock - Deep Links and Notifications#iOS Universal Links (opt-in)]]) |
| Firebase files, only for push | `android/app/src/<flavor>/google-services.json`, `ios/config/<flavor>/GoogleService-Info.plist` | Git-ignored; readiness checks the prod pair as optional |
| Store links | `STORE_URL_ANDROID`, `STORE_URL_IOS` in each `.env.<flavor>` | Empty in prod until I set them |
| Launcher icons | `flutter_launcher_icons-<flavor>.yaml`, `assets/logo/app-logo.png` | Dev and staging keep a ribbon |
| Signing | Git-ignored `android/key.properties`, `ios/Flutter/Signing.xcconfig`, `ios/ExportOptions.plist` or CI secrets | Their absence still allows a build, never a publishable release |

Review permission messages, logging and the remote URL. Run `tool/doctor.dart`, native-config and release-readiness checks, and `flutter build apk --debug --flavor dev`; verify on a real Android device and on macOS/iOS before an iOS release, including large text and offline/error states. Release builds use `--flavor prod`. An unsigned simulator or CI compile does not validate distribution signing, and I found no release run to cite. [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/ci-cd.md) · [Deployment guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deployment.md) · [Readiness tool](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_release_readiness.dart) · [[flutter-bedrock - CI and Native Delivery#Before a real release]]

## 10. Keep the product current

If the product shares Git history, fetch and merge reviewed upstream changes on a branch; if it used GitHub template creation, compare releases/commits and port selected changes. The template has no release tags, so I identify a tested update by its commit and its dated `CHANGELOG.md` entry ([[flutter-bedrock - Decisions and Source Gaps]]). Keep brand, app IDs, backend contract and native signing decisions. After every update, regenerate, analyze, test, build and inspect release-impacting changes. No choice makes downstream updates automatic. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md)

### Upgrading a copy taken before December 2026

This list is for a copy taken at or before `82dce9c` (2026-11-06). It is every "Breaking for custom code" item in the [changelog](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/CHANGELOG.md) up to `d2c2187`, grouped by area, plus the changes below that the changelog does not mark breaking but that stop a November copy from building or running. Each area links the note that explains the behaviour now. Neither merge method does these for me.

**Build and run commands (native flavors, 2026-12-07).** Not marked breaking.

- `-t lib/main_<flavor>.dart` is gone: `lib/main_dev.dart`, `main_staging.dart` and `main_prod.dart` are removed and `lib/main.dart` is the only entry. Run and build with `--flavor dev|staging|prod`; a plain `flutter run` is dev, and a missing or unknown flavor throws at startup.
- Release outputs are flavored (`bundle/prodRelease/app-prod-release.aab`, `flutter-apk/app-prod-release.apk`). Any script of mine that reads the old paths changes.
- The Android `productFlavors`, the iOS schemes and xcconfigs, `flutter_launcher_icons-<flavor>.yaml` files, `tool/native_contract.json` flavor entries and the Firebase slots come from the template. A copy renamed before this has no flavor identity, so I port those files and set suffix, name, scheme and host by hand. Notes: [[flutter-bedrock - Architecture#Flavors and entry points]], [[flutter-bedrock - CI and Native Delivery#Flavors and native identity]], [[flutter-bedrock - Deep Links and Notifications]].

**iOS plugins (2026-12-02).** Not marked breaking. `ios/Podfile`, `Podfile.lock`, the CocoaPods CI cache and the Podfile checks in `check_native_config`, `check_release_readiness` and `doctor` are removed; plugins come in through Swift Package Manager only. A leftover Podfile breaks the iOS build. Note: [[flutter-bedrock - CI and Native Delivery]].

**Environment files.** I add the keys the new features read to each `.env.<flavor>` ([[flutter-bedrock - Optional Capabilities#Flags]]). A key I leave out falls back to its `Env` default, and two core features default to on: the app gates and the reachability probe. Note: [[flutter-bedrock - Optional Capabilities#Flags]].

**Routing and the Items list (2026-12-02).**

- `lib/app/router/route_guards.dart` is `route_policy.dart`, one table of `permission`, `signedIn`, `returnable` and `shellTab`; the feature generator adds its entry above the `route-policies` anchor. Listed as breaking in the changelog; any import or edit of the old file moves.
- `bedrockRedirect` takes a `Uri`.
- `itemsControllerProvider` is `itemsListProvider(query)`; `ItemsState` is removed; `ItemsScreen` takes a `query`.
- `ItemQuery` loses `page` and `pageSize`, and `ItemQuery.toParameters()` requires `page:` and `pageSize:`.
- `ItemPage` is `PageSlice<Item>`; `ItemRepository.list(query)` is `list(query, page:, pageSize:)`.
- `itemForEditProvider` is `itemProvider`.

Notes: [[flutter-bedrock - State and Routing#Route policy]], [[flutter-bedrock - State and Routing#Lists: PagedListController]], [[flutter-bedrock - Example Feature and Mocks]].

**Auth and session (2026-12-04).**

- `currentUser` can be `null` while the status is authenticated (an offline cold start): I decide "signed in" from `authStatusProvider`, not from `currentUser != null`.
- `AuthRepository` gains `loadCurrentUser()`.
- `buildDio` requires `bridge:`.
- `SessionManager.updateTokens` requires `generation:`; I capture `session.generation` before the refresh request.
- Bootstrap builds the auth repository through `composeAuth`, which constructs `DemoAuthRepository` and overrides `authRepositoryProvider` with it. An adopter replaces the repository inside `composeAuth`.
- `MockBackend` no longer accepts the raw `demo-admin` and `demo-viewer` bearer tokens. With auth on, a dead bearer token on a public GET and `/auth/logout` with a dead token now return 401.
- The generated `DemoSession` requires `refreshToken`, so the generated client is regenerated.

Notes: [[flutter-bedrock - Auth and Security#Token refresh]], [[flutter-bedrock - Auth and Security#Session generations]], [[flutter-bedrock - Auth and Security#Offline cold start]], [[flutter-bedrock - Networking and API Codegen#Skipping auth and refresh]], [[flutter-bedrock - Example Feature and Mocks#Demo tokens]].

**Database and cached reads (2026-12-04 and 2026-12-05).**

- `AppDatabase` moved from `lib/core/storage/` to `lib/app/database/`; `appDatabaseProvider` moved to `lib/app/database/database_providers.dart` and returns `AppDatabase?`.
- `configureDependencies` no longer registers the database; `composeDatabase` does.
- `itemProvider` is a `StreamProvider` family of `Cached<Item>`; I read `.value`.
- `PagedList` gains `cachedAt` and `revalidateError`, and `PagedListController.refresh()` always goes to the network.
- `ItemsDao.readItem`, `watchItem`, `saveItem` and `deleteItem` are `readRow`, `watchRow`, `saveRow` and `deleteRow`; `CachedItem` is `StoredRow<Item>`.
- `SavedDataBanner` (Items) is `AppSavedDataBanner` in `lib/shared/widgets/feedback/`.
- `anchors` in `tool/generator/wiring.dart` maps a file to a list of markers.
- Schema changes now ship a migration step and a snapshot in `drift_schemas/`.

Notes: [[flutter-bedrock - Offline and Local Database]], [[flutter-bedrock - Offline and Local Database#Migrations]], [[flutter-bedrock - Tooling and Generators#Anchors]].

**Logging (2026-12-02).** `AppLogger.error` takes `error` and `stackTrace` as named parameters, and `AppLogger.handle`'s message is now `message:`. Note: [[flutter-bedrock - Errors Logging and Persistence#The log pipeline]].

**Moved or removed, not marked breaking.** `storeLauncherProvider` moved to `lib/core/store/store_launcher.dart` ([[flutter-bedrock - App Gates and Product Services#Store URLs]]). `lib/catalog/catalog_examples.dart` is replaced by one story per shared widget under `lib/catalog/stories/` ([[flutter-bedrock - UI Rulebook and Catalog#Stories and showcases]]).

After applying them: regenerate code and l10n, run the four guards, analysis and the full tests, and install each flavor to confirm they sit side by side.

## Final baseline for the first product PR

- [ ] Product name, package IDs, flavor suffixes, launcher assets and translated app title are correct.
- [ ] Dev/staging/prod URLs and mock switches match real intent; production is HTTPS and has no demo transport.
- [ ] Opt-in flags are chosen per flavor ([[flutter-bedrock - Optional Capabilities#Flags]]); anything switched on has its real source, SDK or native setup.
- [ ] Version-policy route, store links, health path and, if used, certificate pins are set and tested against staging.
- [ ] Deep-link hosts, App Links verification and any Firebase files are set per flavor.
- [ ] Real feature domain/data/UI, navigation and permissions replace the sample where appropriate.
- [ ] Auth/refresh and optional services match the product backend and platform setup.
- [ ] Generated output, architecture/UI/icon/native guards, analysis, tests and device cases pass.
- [ ] Signing and release readiness are reviewed before any store-targeted tag.

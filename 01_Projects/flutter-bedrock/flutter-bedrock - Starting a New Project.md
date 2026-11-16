---
created: 2026-11-16
tags: [flutter-bedrock, flutter, template, checklist]
---

# flutter-bedrock - Starting a New Project

This is the order I follow when turning Flutter Bedrock into a product. The template gives me a working offline baseline, but it does not choose my backend, real auth, brand, native identity, permission texts or signing. I keep each change reviewable and run the checks after changing contracts. [Canonical starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md) · [Repository README](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/README.md)

Related: [[flutter-bedrock]] · [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - CI and Native Delivery]] · [[react-bedrock - Starting a New Project]].

## 1. Choose how to keep template updates

**GitHub “Use this template”** creates independent history. I can review later Flutter Bedrock changes, but I must port them manually. **History-preserving clone** keeps the template remote as `upstream`; I can merge later commits but should expect conflicts in files I customize. Disable pushes to upstream and add the new product's own `origin`. Choose before renaming, because it determines the future update workflow. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

```sh
git clone -o upstream https://github.com/chowxingshao/flutter-bedrock.git my_app
cd my_app
git remote set-url --push upstream DISABLE
git remote add origin <new-product-git-url>
```

The command describes a new product workflow; it is not a source checkout reference for these notes. Preserve the product's own changes when merging template updates.

## 2. Prove the untouched baseline

Install the pinned Flutter SDK, Android SDK/JDK and a device/emulator; use macOS/Xcode/CocoaPods for iOS. Run `flutter doctor -v`, `flutter pub get`, `build_runner`, `flutter gen-l10n`, analysis, tests and `flutter run -t lib/main_dev.dart`. Items should open and work offline without a backend or Firebase project. Commit this baseline before customization. [SDK pin](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.flutter-version) · [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

## 3. Rename the application

Preview `tool/setup_project.dart` with package name, display name and both reverse-domain IDs; review its file plan; rerun with `--apply`. The tool updates known imports/native files, ARB title and preference prefixes. Then run pub get, import-order fix, code generation, l10n, analysis and tests. Replace `assets/logo/app-logo.png` and run `flutter_launcher_icons`. Review icons, launch assets, permission descriptions, README and product/backend registration separately. A bundle/application-ID change does not migrate storage from the old installed app. Keep this as a separate commit if merging upstream later. [Setup tool](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/setup_project.dart) · [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

## 4. Brand and localize

Pass the product's `BrandConfig` to both `AppTheme.forBrightness` calls in app composition. Choose primary, radius, border, density and optional bundled font; leave OS text scaling on. Use the catalog to inspect actual controls under light/dark, large text and reduced motion. Keep or change the English/Malay/Chinese ARBs and supported locale/options together; regenerate `gen-l10n` after every key change. Format dates/numbers from the resolved locale and choose currency from product rules. [Theme](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/app_theme.dart) · [Localization guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/localization.md)

## 5. Connect the product backend

Set `API_MODE=remote` and a reachable HTTPS `API_BASE_URL` in the intended flavor file. Keep the configured Dio/BaseApi/error/logger boundary; change repository adapters and the error-envelope mapper for the backend. Replace the sample OpenAPI contract and regenerate if using the generated client. Production already rejects mock mode, insecure/empty URL and remote demo auth. A phone's `localhost` refers to itself, so use a device-reachable development host. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart) · [Networking guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/networking-and-api.md) · [OpenAPI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/openapi-generation.md)

For auth, implement a real `AuthRepository`, provider binding, restore/refresh/logout policy and server authorization; remove the `Env` remote-auth guard only after those paths are tested. If the new app belongs to [[Cloud Verification Ecosystem]], its Flutter client must call **its own product backend** for authentication; that backend calls centralized Cloud Verification. The template's mock demo auth is not that integration. [Auth guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/authentication.md)

## 6. Create the first real feature

```sh
dart run tool/generate.dart feature notes note
dart format lib/features/notes test/features/notes
```

The generator produces sample domain/data/presentation/test files, then I register route/navigation and localized labels, replace the sample repository, and adapt loading/empty/error UI. Its current screen scaffold emits raw controls that the shared-widget guard forbids; convert them to `App*` equivalents before running the full suite. Use the Items feature as a richer example of query state, form validation, CRUD and typed errors. [Generator](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/generate.dart) · [Items reference](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/lib/features/items)

## 7. Remove template examples deliberately

Once a real feature is working, remove Items domain/data/presentation, its tests, demo handlers/fixtures and sample OpenAPI operations/models. Replace Home/shell destination, labels, sample permissions and generated-client tests that still depend on Items. Keep generic infrastructure tests. Keep the catalog if it remains useful; otherwise remove its entry point, tests and `catalog*` translations. Remove auth example/provider/login route/Settings actions/restoration only if the product does not need auth, and revisit SessionManager/AuthInterceptor accordingly. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

Optional native plugins require full removal of dependency, platform declarations, registrations and tests; setting a flag false only prevents initialization. Remove `docs/superpowers` from a downstream product because it records the template's construction, not that product's design. [Optional guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/optional-capabilities.md)

## 8. Prepare native delivery

Check app IDs, display names, launcher assets, platform permissions and HTTPS production config. Add Android upload signing and iOS team/profile/export configuration through ignored local files or CI secrets. Run `tool/doctor.dart`, native-config and release-readiness checks; verify on a real Android device and on macOS/iOS before an iOS release. The absence of signing does not prevent every build; it prevents a publishable release. [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ci-cd.md) · [Readiness tool](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_release_readiness.dart)

## 9. Keep the product current

If the product shares Git history, fetch and merge reviewed upstream changes on a branch; if it used GitHub template creation, compare releases/commits and port selected changes. Keep brand, app IDs, backend contract and native signing decisions. After every update, regenerate, analyze, test, build and inspect release-impacting changes. No choice makes downstream updates automatic. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

## Final baseline for the first product PR

- [ ] Product name, package IDs, launcher asset and translated app title are correct.
- [ ] Dev/staging/prod URLs and mock switches match real intent; production is HTTPS and has no demo transport.
- [ ] Real feature domain/data/UI, navigation and permissions replace the sample where appropriate.
- [ ] Auth/refresh and optional services match the product backend and platform setup.
- [ ] Generated output, architecture/UI/icon/native guards, analysis, tests and device cases pass.
- [ ] Signing and release readiness are reviewed before any store-targeted tag.

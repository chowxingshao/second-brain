---
created: 2026-11-14
status: active
tags: [despatch, despatch-mobile, release, ci]
---

# despatch-mobile - Configuration and Release

Flavors, environment files, the pinned native toolchain, and the tag-triggered GitHub Actions release that builds signed Android and iOS artifacts. Store uploads are wired but switched off. Generic store steps are in [[Mobile Release]]; this note covers what is specific to this repo, including two problems that stop a clean CI release today.

Related: [[despatch-mobile]] · [[despatch-mobile - Architecture]] · [[Mobile Release - Through CI]] · [[Mobile Release - Versioning and Build Numbers]] · [[Mobile Release - iOS by Hand]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [release.yml](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/.github/workflows/release.yml) · [native_contract.json](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/tool/native_contract.json) · [check_release_readiness.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/tool/check_release_readiness.dart) · [build.gradle.kts](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/android/app/build.gradle.kts) · [.env.example](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/.env.example) · [docs/13-deployment.md](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/docs/13-deployment.md) · [docs/15-ci-cd.md](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/docs/15-ci-cd.md) · [docs/ci-secrets/](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/docs/ci-secrets)

## Flavors and env files

| Flavor | Entry point | Env file | Backend |
| --- | --- | --- | --- |
| `dev` | `lib/main_dev.dart` (also `main.dart`) | `.env.dev` | Tunnel to a local API |
| `prod` | `lib/main_prod.dart` | `.env.prod` | Production API |

Keys (see `.env.example`): `API_BASE_URL`, `CONNECT_TIMEOUT_MS`, `RECEIVE_TIMEOUT_MS`, `ENABLE_LOGGING`, `MQTT_URL`, `MQTT_PORT`, `MQTT_USERNAME`, `MQTT_PASSWORD`, and the six `TRACKING_*` values (see [[despatch-mobile - Tracking and Sync#GPS settings]]). `.env.*` is git-ignored except `.env.example`, and both env files are declared as Flutter **assets**, so they ship inside the app.

## Native toolchain contract

`tool/native_contract.json` pins Flutter 3.41.6, Dart 3.11.4, JDK 17, Gradle 8.14, Android Gradle Plugin 8.11.1, Kotlin 2.2.20, `minSdk` 24, Java 17, desugar libs 2.1.5 and iOS deployment target 15.0. `dart run tool/check_native_config.dart` fails on any drift. A deliberate upgrade edits the contract and the native file in one commit.

Android: `compileSdk` 36, `minSdk` max(24, Flutter's), **`targetSdk` 35 on GitHub**. A local, unpushed commit `5bff3be` ("fix: api level", 2026-09-28) raises it to 36, which Google Play now requires for new apps and updates (see [[Mobile Release - Android by Hand]]). Push that commit before the next Play release.

## Release pipeline (`release.yml`)

Trigger: a pushed tag `v*`, or a manual run naming an existing tag. There is no pull-request CI, by agreement.

1. **Prepare:** `build-name` = the tag without `v`; `build-number` = workflow run number + repository variable `VERSION_CODE_OFFSET` (default 0). The offset must exceed the highest version code already published, or Play rejects the upload (see [[Mobile Release - Versioning and Build Numbers]]). Notes come from the newest dated `CHANGELOG.md` section.
2. **Gate:** `dart run tool/check_release_readiness.dart --strict` (missing Firebase config is blocking) and the native-contract check.
3. **Android** (Ubuntu, Temurin 17): decode the upload keystore from `ANDROID_KEYSTORE_BASE64`, write `key.properties`, run `flutter build appbundle` and `flutter build apk` with `-t lib/main_prod.dart` and the build name and number, upload artifacts, delete the keystore.
4. **iOS** (macOS 15): import the certificate and provisioning profile, build `ipa` with an export-options plist (`app-store-connect` by default), upload artifacts.
5. **GitHub Release** with the artifacts.
6. **Store uploads:** Google Play and TestFlight jobs run only when repository variable `ENABLE_STORE_UPLOAD` is `true`. The Play track is left as a per-project choice.

Secrets used: `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, `IOS_CERTIFICATE_BASE64`, `IOS_CERTIFICATE_PASSWORD`, `IOS_PROVISIONING_PROFILE_BASE64`, `IOS_TEAM_ID`, `IOS_EXPORT_METHOD`, `APP_STORE_CONNECT_ISSUER_ID`, `APP_STORE_CONNECT_KEY_ID`, `APP_STORE_CONNECT_PRIVATE_KEY`, `PLAY_SERVICE_ACCOUNT_JSON`. `docs/ci-secrets/` has one runbook per secret: what it is, how to make it, how to set it. **They contain instructions only, no values** (checked 2026-11-17).

## What blocks a release today

1. **No env file on the runner.** `.env.prod` is git-ignored and listed as an asset, and nothing in `release.yml` writes it, so `flutter build` on a clean runner cannot find the asset. Add a step that writes `.env.prod` from repository secrets.
2. **iOS signing is blocked.** `project.pbxproj` hard-codes `DEVELOPMENT_TEAM` and `CODE_SIGN_STYLE` on the Runner target, overriding `ios/Flutter/Signing.xcconfig`. It needs fixing in Xcode (Signing & Capabilities).
3. `targetSdk` 35 on GitHub (above).

## By hand

Use the `prod` entry point: `flutter build appbundle --release -t lib/main_prod.dart`, after creating `.env.prod` and `android/key.properties` from the `.example` files. See [[Mobile Release - Android by Hand]] and [[Mobile Release - iOS by Hand]].

## Firebase

`android/app/google-services.json` and `ios/GoogleService-Info.plist` are committed (normal for Firebase client config). The app cannot start without them because Firebase initialisation is unguarded.

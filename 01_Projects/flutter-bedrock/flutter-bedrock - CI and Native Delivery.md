---
created: 2026-11-16
tags: [flutter-bedrock, flutter, ci, android, ios, release]
---

# flutter-bedrock - CI and Native Delivery

The template builds an Android/iOS app, not a Docker-hosted web service. Its GitHub Actions pipeline is designed to verify a fresh clone with zero repository secrets: signing material adds publishable artifacts, while ordinary PR verification still runs. A tag release is stricter and fails if required signing files cannot be prepared. [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ci-cd.md) · [CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml) · [Release workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/release.yml)

Related: [[flutter-bedrock - Testing]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - Optional Capabilities]] · [[Mobile Release]] · [[react-bedrock - Docker and Deployment]].

## Flavor and native identity

| Entry point | Env file | Current mode | Build meaning |
| --- | --- | --- | --- |
| `lib/main_dev.dart` / plain `lib/main.dart` | `.env.dev` | in-process mock | Development |
| `lib/main_staging.dart` | `.env.staging` | in-process mock | Staging shell until configured |
| `lib/main_prod.dart` | `.env.prod` | remote, blank URL | Requires a real HTTPS API before runtime |

These are Dart entry points selected with `-t`. There are no Android Gradle product flavors or parallel iOS schemes, so the template does not install dev/staging/prod side by side with distinct app IDs. I rename the Android application/namespace, iOS bundle ID and display names for the product; if side-by-side environment installs are required, that is additional native work. [Flavor](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/flavor.dart) · [Current env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.env.prod) · [Setup tool](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/setup_project.dart)

The native contract pins Flutter `3.44.6`, Dart `3.12.2`, JDK 17, Gradle 8.14, AGP 8.11.1, Kotlin 2.2.20, Android minSdk 24, Java target 17, desugar 2.1.4, iOS 15.0 and Swift 5.0. `check_native_config.dart` compares those pins to actual native files; `.flutter-version` is read by CI setup. I upgrade the pin and native declaration together. [Toolchain contract](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/native_contract.json) · [Setup action](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/actions/setup-flutter/action.yml)

## PR and main pipeline

| Job | Pull request | Push to main |
| --- | --- | --- |
| Verify | Regenerate code/l10n and require clean diff; format; architecture + API codegen drift; fatal analysis; tests with coverage | Same |
| Guards | Icon policy; unused Dart report; native contract; doctor; release readiness report | Same |
| Changelog | Requires `CHANGELOG.md` in PR diff | Not run |
| Android | Debug APK and catalog APK | Release AAB/APK; without signing secrets, debug-signed artifact is named `UNRELEASABLE` |
| iOS | Unsigned release compile, Xcode simulator tests; signed IPA only with secrets | PR-only job does not repeat after merge |

[CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml) · [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ci-cd.md)

Actions are pinned by commit SHA and Dependabot covers GitHub Actions, not pub packages. `find_unused_dart` is report-only because the template intentionally ships shared controls the demo does not import. Codegen output is committed; regenerate-then-diff is a gate. On Windows, iOS compilation/signing remains a macOS/Xcode task. [CI](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml) · [Dependabot](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/dependabot.yml)

## Signing and release

Android release builds fall back to a debug key when `android/key.properties` is absent, so a successful local AAB build is not proof it can be published. The readiness tool checks for the signing config and keystore; without `--strict` it reports, with `--strict` it fails. iOS distribution needs a signing xcconfig and export options, with certificate/profile/team supplied on macOS/CI. `ios/Podfile.lock` is currently absent and should be generated/committed from macOS for reproducible pods. [Readiness tool](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_release_readiness.dart) · [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ci-cd.md)

The release workflow triggers on a `v*` tag or manual tag input, validates tag format, derives build name from it and build number from run number plus optional `VERSION_CODE_OFFSET`, extracts the latest dated changelog section and runs strict readiness before builds. It produces Android artifacts and an iOS IPA path, then publishes a GitHub Release. The publish job explicitly allows an iOS failure if Android succeeded, so a product requiring both stores must review that condition. A suffix such as `-rc1` marks the release as prerelease. [Release workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/release.yml) · [Changelog extractor](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/extract_changelog.dart)

Store upload jobs are disabled unless `ENABLE_STORE_UPLOAD=true`. The Google Play job currently checks credentials but only prints a notice: a product must choose and wire an actual upload action/track. The TestFlight job has an `altool` upload path once enabled and configured. A GitHub Release is therefore not the same thing as store delivery. [Release workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/release.yml) · [CI secrets index](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ci-secrets/README.md)

## Before a real release

- Supply a real HTTPS production URL and backend/auth adapter; `.env.prod` is public config and currently blank.
- Replace placeholder native IDs, display names and launcher asset; check platform permissions and optional push files.
- Run doctor/native checks, strict readiness for the platforms being released, analysis/tests and device cases.
- Verify Android signing and iOS archive/signing on the platform that can build them. Do not treat an unsigned simulator build as distribution proof.
- Set store history offset only when a product already has higher published version codes.

[Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md) · [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ci-cd.md)

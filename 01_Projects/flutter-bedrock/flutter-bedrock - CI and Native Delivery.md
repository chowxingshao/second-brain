---
created: 2026-11-16
tags: [flutter-bedrock, flutter, ci, android, ios, release]
---

# flutter-bedrock - CI and Native Delivery

The template builds an Android and iOS app, not a Docker-hosted web service. Its GitHub Actions pipeline is designed so every CI job is green on a fresh clone with zero repository secrets: secrets add signed artifacts, their absence never fails a CI job. The tag release is the opposite: it is allowed to fail, and does, when signing files are missing. [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/ci-cd.md) · [CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/ci.yml) · [Release workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/release.yml) · [Deployment guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deployment.md)

Related: [[flutter-bedrock - Testing]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Starting a New Project]] · [[Mobile Release]] · [[react-bedrock - Docker and Deployment]].

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Flavors and native identity

The app has three native flavors, `dev`, `staging` and `prod`: Android `productFlavors` and one iOS scheme per flavor, with nine iOS build configurations (`Debug`, `Release` and `Profile`, each per flavor). They install side by side. `lib/main.dart` is the only entry point and maps Flutter's `appFlavor` to the `Flavor` enum; see [[flutter-bedrock - Architecture]]. Which flags and URLs each flavor loads is in [[flutter-bedrock - Optional Capabilities#Flags]]. [Flavors section](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deployment.md) · [Flavor enum](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/flavor.dart)

| Flavor | Id suffix | Display name | Icon set | Deep-link scheme and link host |
| --- | --- | --- | --- | --- |
| dev | `.dev` | Bedrock Dev | `AppIcon-dev` | `bedrockdev`, `dev.links.example.com` |
| staging | `.stg` | Bedrock Stg | `AppIcon-staging` | `bedrockstg`, `stg.links.example.com` |
| prod | none | Flutter Bedrock | `AppIcon-prod` | `bedrock`, `links.example.com` |

These values come from `tool/native_contract.json`, and `check_native_config.dart` fails CI when a native file drifts from them. Android reads them from the `productFlavors` block (`applicationIdSuffix`, an `app_name` string resource, manifest placeholders for scheme and host). iOS reads them from the per-configuration xcconfig files under `ios/Flutter/`. `FLAVOR` in those files is set from `APP_FLAVOR`, so the Dart flavor never depends on the last Flutter CLI run. Deep links are in [[flutter-bedrock - Deep Links and Notifications]]. [Native contract](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/native_contract.json) · [Gradle file](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/android/app/build.gradle.kts) · [iOS xcconfigs](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/ios/Flutter)

Icons: each flavor has a `flutter_launcher_icons-<flavor>.yaml`. Dev and staging carry a corner ribbon. Running `dart run flutter_launcher_icons` regenerates Android icons under `android/app/src/<flavor>/res` and the iOS sets `AppIcon-<flavor>`.

Commands:

| Purpose | Command |
| --- | --- |
| Run dev | `flutter run` (pubspec `default-flavor: dev`) or `--flavor dev` |
| Run staging or prod | `flutter run --flavor staging`, `flutter run --flavor prod --release` |
| Catalog | `flutter run --flavor dev -t lib/main_catalog.dart` (replaces the dev install) |
| Integration flows | `flutter test integration_test/bedrock_test.dart --flavor dev -d <device>` |

`tool/setup_project.dart` renames the base ids, the three display names and the schemes together; it does not set link hosts ([[flutter-bedrock - Tooling and Generators]]). A fourth flavor needs the contract entry, a Gradle block, `flavorIdentity` in the setup tool, three xcconfigs, project configurations, a scheme, an icon config, the `Flavor` enum value and an `.env.<name>` asset; the deployment guide lists the steps.

The contract also pins Flutter `3.44.6`, Dart `3.12.2`, JDK 17, Gradle 8.14, AGP 8.11.1, Kotlin 2.2.20, Android minSdk 24, Java target 17, desugar 2.1.4, iOS 15.0 and Swift 5.0. `.flutter-version` is read by the `setup-flutter` action, which passes the value to the Flutter installer itself because the installer's version-file input ignores a bare version file. I upgrade the pin and native declaration together. [Setup action](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/actions/setup-flutter/action.yml)

## Workflows and jobs

Three workflow files at `d2c2187`: `ci.yml` (8 jobs), `release.yml` (6 jobs) and `update-goldens.yml` (1 job), plus two composite actions, `setup-flutter` and `free-disk-space`. The counts come from the workflow files.

### `ci.yml`

Triggers: every pull request and every push to `main`. A second push to a PR cancels the first run; runs on `main` are not cancelled.

| Job (display name) | Pull request | Push to main | What it does |
| --- | --- | --- | --- |
| `verify` (Analyze & test) | yes | yes | Regenerate code and l10n and require a clean diff; format check on `lib test tool integration_test test_driver`; architecture check; OpenAPI drift check; fatal analyze; install host SQLite if missing; `flutter test --coverage`; coverage floor at 75 percent. Uploads `golden-failures` on failure |
| `guards` (Golden-rule guards) | yes | yes | Icons, design tokens, unused Dart files (report only), native contract, `doctor`, release readiness (report only) |
| `generators` (Generators produce clean code) | yes | yes | `verify_generators`: generate features and a component in a copy, then analyze and test |
| `changelog` (Changelog entry) | yes | skipped | The PR diff must touch `CHANGELOG.md` |
| `commits` (Conventional commits) | yes | skipped | `check_commits` over the PR's range |
| `android` (Build Android) | yes | yes | Frees disk, builds with `--flavor`. PR: dev debug APK and staging release APK. Main: prod release AAB and APK. Always: the component catalog APK on the dev flavor |
| `integration` (Integration flows (Android emulator)) | yes | yes | The eight flows in `bedrock_test.dart` on an API 35 emulator, Pixel 6 profile, with a cached AVD snapshot; logcat uploaded on failure |
| `ios` (Build iOS) | yes | skipped | See below |

The skip pattern is visible in a real push run: on the push for `d2c2187`, "Conventional commits", "Changelog entry" and "Build iOS" were skipped and the other five jobs succeeded ([run 48085444558](https://github.com/chowxingshao/flutter-bedrock/actions/runs/48085444558), 2026-12-08). The tools behind each check are in [[flutter-bedrock - Tooling and Generators]]; the test side is in [[flutter-bedrock - Testing]].

Android artifacts are named for what they are. Without keystore secrets, the PR staging APK is `android-staging-apk-debug-signed` and the main release upload is `android-release-debug-signed-UNRELEASABLE`; with them the names say `signed`. Signing material is written from secrets, masked and deleted in an `always()` step. The `free-disk-space` action deletes preinstalled toolchains an Android build does not use, because a push run on 2026-12-02 ran out of disk with three Gradle builds in one job.

### `ios` job

The job runs on `macos-15`, on pull requests only. Its steps:

1. Select Xcode 26.3 with `xcode-select`.
2. `flutter build ios --release --no-codesign --flavor prod`.
3. A config-only dev build (`--config-only --debug --simulator --flavor dev`), because Flutter migrates a scheme to Swift Package Manager only for the flavor it builds.
4. `xcodebuild test` on the `dev` scheme, `Debug-dev` configuration, on an iPhone 16 simulator. That runs the native `RunnerTests` target.
5. If the certificate, provisioning profile and team ID secrets are all present, import them into a throwaway keychain, build a signed IPA and upload it. Without them these steps are skipped.

Plugins are Swift packages only. There is no `ios/Podfile` and no CocoaPods cache or check; a leftover Podfile made `pod install` run beside Swift Package Manager and broke the build. A plugin that only supports CocoaPods would make Flutter generate a Podfile, which I would then commit.

What this proves, precisely:

- **Compiled on PR runs.** The PR run for PR 16 (head `54250b3`, the second parent of merge `d2c2187`) shows "Build iOS" succeeding ([run 48080438275](https://github.com/chowxingshao/flutter-bedrock/actions/runs/48080438275), 2026-12-08). That run compiled GitHub's test merge of PR head `54250b3` into `main` at that time (the default `pull_request` checkout of `refs/pull/16/merge`, since `ci.yml` sets no `ref:`), not `d2c2187` itself.
- **Not compiled on main pushes.** The job is gated to `pull_request` to save macOS minutes, and the push run for `d2c2187` skipped it ([run 48085444558](https://github.com/chowxingshao/flutter-bedrock/actions/runs/48085444558), 2026-12-08). So `main` itself has no iOS build result of its own.
- **Nothing on a device.** It is an unsigned compile plus a simulator unit-test target. It does not prove signing, installation, runtime behaviour or an integration flow on iOS. The signed IPA path only runs where secrets exist, and I saw no run that used it.

The Xcode pin is time-sensitive. The guide says to expect to bump it, and the runner image, as Apple raises its upload minimum.

Dependabot covers GitHub Actions only, monthly and grouped, because pinned pub packages are held back deliberately. Action versions are pinned by commit SHA. `find_unused_dart` stays report-only because the shared catalog is intentionally unused by the demo. [Dependabot](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/dependabot.yml) · [Free disk action](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/actions/free-disk-space/action.yml)

### `update-goldens.yml`

One job, "Regenerate goldens", on `workflow_dispatch` or when a PR gets the `update-goldens` label. It runs the golden tests with `--update-goldens` on Linux and uploads `updated-goldens`. It has read-only permissions and never commits. Details in [[flutter-bedrock - Testing]]. [Workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/update-goldens.yml)

### `release.yml`

Triggers: a pushed `v*` tag, or a manual run with an existing tag. Jobs, in order:

| Job | Role |
| --- | --- |
| `prepare` | Validate the tag form `v<major>.<minor>.<patch>[-suffix]`; build name is the tag without `v`; build number is the run number plus an optional `VERSION_CODE_OFFSET` repository variable (default 0); run `check_release_readiness --strict`; extract release notes from the newest dated `CHANGELOG.md` section |
| `android` | Signed prod AAB and APK with that name and number; then verify the AAB is not signed with the Android debug certificate, failing closed if `keytool` or the signature block is missing |
| `ios` | Import signing, `flutter build ipa --release --flavor prod`, upload the IPA |
| `publish` | GitHub Release with the changelog section as the body and AAB, APK and IPA attached. Runs when `android` succeeded, even if `ios` failed. A tag with a suffix such as `-rc1` is a prerelease |
| `play-upload` | Only when the repository variable `ENABLE_STORE_UPLOAD` is `true`. It checks credentials, then prints a notice: the upload step is not wired |
| `testflight-upload` | Same gate; has an `altool` upload path |

A GitHub Release is therefore not store delivery. A product that needs both stores must review the `publish` condition, which tolerates an iOS failure, and wire the Play upload itself. I read no release run, so the release path is unverified at `d2c2187`. [Release workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/release.yml) · [Changelog extractor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/extract_changelog.dart) · [CI secrets index](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/ci-secrets/README.md)

## Signing and release readiness

Android release builds fall back to a debug key when `android/key.properties` is absent, so a local AAB that builds is not proof it can be published. `check_release_readiness.dart` checks only whether files exist and never reads them. Blocking items: the Android signing config, the upload keystore, the iOS signing xcconfig and the IPA export options. Optional items: Firebase config for push on each platform. Without `--strict` it reports; with `--strict` it fails on blocking gaps; `--platform=android` or `ios` narrows it. CI runs it report-only; the release `prepare` job runs it strict. [Readiness tool](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_release_readiness.dart)

The signing files are git-ignored with committed `.example` twins: `android/key.properties`, `ios/Flutter/Signing.xcconfig` and `ios/ExportOptions.plist`. iOS signing lives in an xcconfig with an optional include, so an unsigned build works on a fresh clone and team IDs stay out of version control.

Firebase files are per flavor and git-ignored: `android/app/src/<flavor>/google-services.json` and `ios/config/<flavor>/GoogleService-Info.plist`. The Android plugin is not applied until I add it, and a Runner build phase copies the built flavor's iOS file and does nothing when it is absent. Push behaviour is in [[flutter-bedrock - Deep Links and Notifications]]. [iOS Firebase config](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/ios/config/README.md)

On Windows, iOS compilation and signing remain a macOS and Xcode task.

## Before a real release

- Point each `.env.<flavor>` at the real backend. These files are public config, not secrets.
- Rename with `setup_project`, set each flavor's link host and replace the logo and ribbon images, then regenerate icons.
- Supply Android and iOS signing material, and run strict readiness for the platforms being released.
- Add each flavor's Firebase config only if push is wanted.
- Verify Android signing and the iOS archive on the platform that can build them. An unsigned simulator build is not distribution proof.
- Set `VERSION_CODE_OFFSET` only when the store already holds higher version codes.
- Wire an actual Play upload action and track before enabling `ENABLE_STORE_UPLOAD`.

[Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) · [Deployment checklist](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deployment.md)

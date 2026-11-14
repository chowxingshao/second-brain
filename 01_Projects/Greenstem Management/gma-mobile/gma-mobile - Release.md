---
created: 2026-11-12
tags: [gma, gma-mobile, release]
---

# gma-mobile - Release

How `gma-mobile` is built, signed and released to the stores: flavors, the toolchain contract, CI, the release pipeline, versioning, iOS signing, secrets and the manual runbook. The API deployment is in [[gma-api - Deployment]]. Ordering a backend deploy against a store release is in [[GMA - Deployment and Release]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[GMA - Deployment and Release]] · [[gma-api - Deployment]] · [[gma-mobile - Architecture]] · [[Mobile Release]] (the general store process, for any app)

Last checked against source: 2026-11-12

## Flavors and entrypoints

- Flavors are Dart entrypoints, not Gradle product flavors or iOS schemes: `lib/main_dev.dart`, `lib/main_staging.dart`, `lib/main_prod.dart`. `lib/main.dart` defaults to dev.
- Each flavor reads its own `.env` file (`.env.prod` holds the production `API_BASE_URL`). Confirm it points at the live backend before shipping.
- **Every store build must pass `-t lib/main_prod.dart`.** Never pass `--flavor`; none exists.
- iOS bundle ids: the app `com.greenstem.greenstemgma` and the notification extension `com.greenstem.greenstemgma.NotificationService`.

## The toolchain contract

Two files define the toolchain and everything else reads them:

- `.flutter-version` holds the Flutter SDK version on one line (currently 3.41.6).
- `tool/native_contract.json` holds Gradle, AGP, Kotlin, JDK, minSdk, Java target, desugaring, iOS deployment target, Swift and CocoaPods platform.

`tool/check_native_config.dart` asserts each contract value against the native file that declares it and fails with file, line, expected, actual and fix. On a deliberate upgrade, edit the contract and the native file in the same commit.

## CI pipeline (`ci.yml`)

Pull requests run:

| Job | What it does |
| --- | --- |
| `verify` | Run `build_runner` and `gen-l10n`, then `git diff --exit-code` (generated files are committed, so any diff means stale codegen). Then `dart format --set-exit-if-changed lib test tool`, `flutter analyze --fatal-infos --fatal-warnings`, `flutter test --coverage --exclude-tags golden`, coverage in the job summary |
| `guards` | `check_material_icons.dart` (icons go through `AppIcon`), `find_unused_dart.dart` (report-only), `check_native_config.dart`, `doctor.dart`, `check_release_readiness.dart` (report-only here) |
| `changelog` | Fails a PR that does not touch `CHANGELOG.md` |
| `android` | Debug APK |
| `ios` | `flutter build ios --release --no-codesign` plus `xcodebuild test` on a simulator. PR only, because macOS minutes cost 10x and the PR already verified the merged commit. Xcode is pinned via `xcode-select` |
| `web` | `flutter build web --release` compile check only, to catch accidental `dart:io` imports. Drop it rather than fight it if a dependency breaks it |

Push to `main` runs the same minus `ios`, and `android` builds a release AAB + APK instead of a debug APK.

Golden screenshot tests are excluded in CI because the committed PNGs were rendered with a Windows fallback font; regenerate them on Windows with `flutter test --update-goldens test/screenshots`.

## Release pipeline (`release.yml`)

Trigger: pushing a tag matching `v*`. Steps:

1. **`prepare`**: derive `--build-name` from the tag (`v2.2.0` → `2.2.0`) and `--build-number` from `github.run_number + VERSION_CODE_OFFSET`. Extract release notes from the newest `## YYYY-MM-DD` section of `CHANGELOG.md` with `tool/extract_changelog.dart`. Run `check_release_readiness.dart --strict`, which blocks a debug-signed AAB or unsignable IPA from shipping.
2. **`android`**: signed AAB + APK, plus a check that the AAB is not debug-signed.
3. **`ios`**: signed IPA covering both bundle ids (see below).
4. **`publish`**: GitHub Release with all artifacts attached. A tag with a suffix (`v2.2.0-rc1`) becomes a pre-release.
5. **`store`** (`play-upload`, `testflight-upload`): inert unless the repository variable `ENABLE_STORE_UPLOAD` is `true`. Play upload targets the **internal** testing track only; promote to wider tracks by hand in Play Console. Do not change `track:` in the workflow, or every future tag would publish there.

## Versioning rules

- `version:` in `pubspec.yaml` is `buildName+buildNumber`. `buildName` is the user-facing version (`CFBundleShortVersionString` / `versionName`); `buildNumber` is `CFBundleVersion` / `versionCode` and **must increase for every store upload**. Both stores reject a build number they have seen.
- Release steps: bump `version:` in `pubspec.yaml`, add a dated `CHANGELOG.md` entry, then `git tag vX.Y.Z` and `git push origin vX.Y.Z`.
- In CI the build number comes from `run_number + VERSION_CODE_OFFSET`, which is monotonic per repository. `VERSION_CODE_OFFSET` must be set at or above the highest build number already published.
- Local builds can override with `--build-name` / `--build-number`.
- The backend version guard compares this integer build number (see [[gma-api - Deployment#Mobile version guard]]).

## iOS signing: two bundle ids

The app ships a NotificationService extension that decrypts E2EE chat push previews (see [[gma-mobile Feature - Chat]]). Apple requires it to be signed separately, and the two targets get their signing from different places:

| Target | Signing comes from |
| --- | --- |
| Runner (app) | `ios/Flutter/Signing.xcconfig`, included by the Debug/Release/Profile xcconfigs |
| NotificationService | `ios/Podfile` `post_install` hook, gated on `IOS_CODE_SIGN_TEAM_ID` / `IOS_NSE_PROVISIONING_PROFILE_UUID` env vars that only `release.yml` sets |

The extension's base config is generated by CocoaPods on every `pod install` and cannot include the Flutter xcconfig, which is why one shared file does not work.

`release.yml`'s `ios` job: import the distribution certificate into a throwaway keychain → import both provisioning profiles under their own UUIDs → write `Signing.xcconfig` (manual signing) → export the extension's values via `$GITHUB_ENV` for the Podfile hook → write `ExportOptions.plist` mapping both bundle ids to profiles → `flutter build ipa --release --export-options-plist=ios/ExportOptions.plist`.

**APNs entitlement:** `ios/Runner/Runner.entitlements` (Debug/Profile) uses the development APNs environment. Release uses `ios/Runner/Runner-Release.entitlements` with production, or pushes from production APNs would not arrive.

## Secrets and variables (mobile)

All set under GitHub repo → Settings → Secrets and variables → Actions. Values are never in git.

| Name | Kind | Purpose / without it |
| --- | --- | --- |
| `ANDROID_KEYSTORE_BASE64` | Secret | Base64 of the existing upload keystore. Without it release builds are debug-signed, the artifact is labelled `android-release-debug-signed-UNRELEASABLE`, and the tag fails the readiness gate |
| `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_PASSWORD`, `ANDROID_KEY_ALIAS` | Secrets | Needed together with the keystore |
| `IOS_CERTIFICATE_BASE64`, `IOS_CERTIFICATE_PASSWORD` | Secrets | Distribution certificate for the signed IPA |
| `IOS_PROVISIONING_PROFILE_BASE64` | Secret | App profile |
| `IOS_NSE_PROVISIONING_PROFILE_BASE64` | Secret | NotificationService profile; required together with the app profile |
| `IOS_TEAM_ID` | Secret | Apple team id |
| `IOS_EXPORT_METHOD` | Secret | Defaults to `app-store-connect` |
| `VERSION_CODE_OFFSET` | Variable | Added to the run number for the build number; defaults to `0` and must be set before the first tag |
| `ENABLE_STORE_UPLOAD` | Variable | `true` turns on the store upload jobs |
| `PLAY_SERVICE_ACCOUNT_JSON` | Secret | Required once Play upload is on |
| `APP_STORE_CONNECT_KEY_ID`, `APP_STORE_CONNECT_ISSUER_ID`, `APP_STORE_CONNECT_PRIVATE_KEY` | Secrets | Required once TestFlight upload is on; the key is a base64 `.p8` |

CI writes `android/key.properties` and the keystore from the secrets, masks every value, and deletes both files in an `always()` step.

**Never generate a new Android keystore.** An app already on Play can only be updated with the original upload key; mirror the existing local keystore into the secrets. Back up the keystore and its passwords.

`docs/ci-secrets/` is a local-only, git-ignored folder of per-secret "how to obtain" runbooks. It was committed once by mistake with real values (see Open questions).

## Local signing files

All git-ignored, each with a committed `.example` twin:

| File | Copy from | Holds |
| --- | --- | --- |
| `android/key.properties` | `android/key.properties.example` | Keystore path and passwords |
| `ios/Flutter/Signing.xcconfig` | `ios/Flutter/Signing.example.xcconfig` | Team and signing style, Runner target only |
| `ios/ExportOptions.plist` | `ios/ExportOptions.plist.example` | Export method, team, both bundle ids' profiles |

`android/app/build.gradle.kts` uses the upload key when `key.properties` exists and falls back to debug signing otherwise. The fallback stays on purpose so a fresh clone builds; it is loud (Gradle warning), visible (readiness check), labelled (artifact name) and blocked at the tag gate.

## Manual build runbook (`13-deployment.md`)

Use this for local builds or when debugging outside CI.

1. Bump `version:` in `pubspec.yaml`.
2. **Android** (any OS): `flutter build appbundle --release -t lib/main_prod.dart` → `build/app/outputs/bundle/release/app-release.aab`. Upload in Play Console → Production → Create new release. The first upload enrols the app in Play App Signing (Google holds the distribution key, the team keeps the upload key). Sideload APK: `flutter build apk --release -t lib/main_prod.dart`.
3. **iOS** (macOS + Xcode only): `flutter build ipa --release -t lib/main_prod.dart` → `build/ios/ipa/*.ipa`. Submit via the Transporter app, or open `build/ios/archive/Runner.xcarchive` in Xcode Organizer → Distribute App. If archiving from Xcode instead, open `ios/Runner.xcworkspace` (never the `.xcodeproj`) and pin `FLUTTER_TARGET=lib/main_prod.dart` in `ios/Flutter/Release.xcconfig`, or the archive builds the dev flavor.

## Running every CI check locally

```bash
dart run tool/doctor.dart
dart run tool/check_native_config.dart
dart run tool/check_material_icons.dart
dart run tool/find_unused_dart.dart
dart run tool/check_release_readiness.dart
dart run build_runner build --delete-conflicting-outputs
flutter gen-l10n
git diff --exit-code
dart format --output=none --set-exit-if-changed lib test tool
flutter analyze --fatal-infos --fatal-warnings
flutter test --coverage --exclude-tags golden
```

## Release dry run before trusting the pipeline

The two-profile iOS signing was built on Windows and never exercised on real macOS infrastructure. Verification steps from `15-ci-cd.md`:

1. Open a PR and confirm `verify`, `guards`, `changelog`, `android`, `ios` and `web` pass.
2. Configure the secrets.
3. Push a pre-release tag such as `v2.1.1-rc1`. Confirm strict readiness passes, the Android AAB/APK are signed, the IPA is signed for both bundle ids (`Payload/GMA.app/PlugIns/NotificationService.appex` present and signed), and the pre-release carries the changelog notes and all artifacts.
4. Only then cut a real `vX.Y.Z` tag.

## Common failures and fixes (mobile)

| Symptom | Cause | Fix |
| --- | --- | --- |
| Store build talks to the dev backend | Built without `-t lib/main_prod.dart`, or archived from Xcode without pinning `FLUTTER_TARGET` | Always pass the prod target; prefer `flutter build ipa` |
| Firebase/nanopb duplicate-symbol link errors in the iOS archive | Dynamic pod linkage | Keep `use_frameworks! :linkage => :static` in `ios/Podfile`; `pod install` after any Podfile change |
| `Multiple commands produce '… Metadata.appintents'` on archive | Flutter silently migrated the iOS project to Swift Package Manager, so shared modules build twice (SwiftPM and CocoaPods) | `flutter config --no-enable-swift-package-manager`, restore `project.pbxproj`, the Runner scheme and `Podfile.lock` from git, delete the generated `swiftpm` folders and `ios/Flutter/ephemeral`, `flutter clean`, `pub get`, `pod install`, clear Runner DerivedData, rebuild. Tell-tale: untracked `swiftpm/` folders and `FlutterGeneratedPluginSwiftPackage` in `project.pbxproj`. The project is CocoaPods-only by design |
| `pod install` crashes with `Unicode Normalization not appropriate for ASCII-8BIT` | Shell has no UTF-8 locale | Run with `LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8` |
| Codesign error about "resource fork / Finder information" | macOS extended attributes from a cloud-synced folder | Clear attributes with `xattr -c`, clean and rebuild; keep the repo out of synced folders such as the Desktop |
| `xcodebuild archive` fails in CI on signing | Both targets default to Automatic signing, which needs an interactive Apple ID | Supply both profiles and team via the secrets; `release.yml` switches to manual signing |
| Push notifications missing on a TestFlight/App Store build | Release build using the development APNs entitlement | Release must use `Runner-Release.entitlements` |
| CI cannot find the selected Xcode | Runner image changed its preinstalled Xcode versions, or Apple raised the minimum SDK | Update the `xcode-select` pin against the runner image release notes |
| Android CI job: "No space left on device" | Hosted runner disk full of unrelated toolchains | CI now frees that space first |
| `dart format` passes locally, fails in CI | CRLF line endings committed from Windows | `.gitattributes` forces LF in the index |
| Golden tests fail in CI | Goldens rendered with a Windows fallback font | They are excluded with `--exclude-tags golden`; regenerate on Windows only |
| Play rejects the upload | Build number not higher than the last upload | Bump `pubspec.yaml` build number / raise `VERSION_CODE_OFFSET` |

## Open questions

- **`VERSION_CODE_OFFSET` guidance is stale.** `15-ci-cd.md` says set it to at least 44 based on `2.1.0+44`; the app is at `2.2.6+66` as of 2026-11-11. What is it set to now, and do store builds use the pubspec build number or the CI-derived one? `13-deployment.md` says bump the pubspec build number, while CI overrides it with `run_number + VERSION_CODE_OFFSET`.
- **Store uploads.** Is `ENABLE_STORE_UPLOAD` turned on? Has the `v*-rc1` dry run that proves two-profile iOS signing been done?
- **Placeholder store URLs.** The 2026-11-10 changelog says to replace the placeholder store URLs in `AppVersionGuard`. Done?
- **Staging flavor backend.** `main_staging.dart` exists but UAT is not provisioned. Which backend does the staging flavor point at?
- **Mobile rollback.** No doc describes what to do after shipping a bad mobile build beyond shipping a new one; the version guard can only force upgrades, not downgrades.
- **Credential rotation status.** Both API docs mark rotation of the SQL password, SMTP password and JWT key (leaked in git history) as still required. The mobile changelog (around 2026-09-24) says the CI secrets runbooks with real signing and store keys were pushed to git history and should be treated as compromised. Has either rotation happened?

## Source docs

- [docs/13-deployment.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/13-deployment.md) — manual Android and iOS release builds, signing setup, iOS build fixes
- [docs/15-ci-cd.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/15-ci-cd.md) — CI jobs, release pipeline, two-bundle iOS signing, secrets, local checks, dry run
- [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md) — 2026-09-24 CI/CD and secrets entries

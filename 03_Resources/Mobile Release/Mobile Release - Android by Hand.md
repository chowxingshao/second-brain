---
created: 2026-11-13
tags: [resource, mobile-release, android, google-play, flutter]
---

# Mobile Release - Android by Hand

Releasing a Flutter app to Google Play without a pipeline: sign it, build the app bundle, upload it in Play Console, roll it out. Covers the one-time setup and the steps repeated on every release.

Related: [[Mobile Release]] · [[Mobile Release - Accounts and First-Time Setup]] · [[Mobile Release - Store Listing and Policy Requirements]] · [[Mobile Release - Versioning and Build Numbers]] · [[Mobile Release - Through CI]] · [[Mobile Release - iOS by Hand]]

Last checked against official sources: 2026-11-13. Play requirements change several times a year; re-check the dated items before relying on them.

## The path in one view

**Once per app**

1. Fix the application id. It is permanent after the first upload.
2. Create the upload keystore and back it up.
3. Wire the keystore into Gradle through `key.properties`.
4. Create the app in Play Console and finish its setup tasks. See [[Mobile Release - Accounts and First-Time Setup]] and [[Mobile Release - Store Listing and Policy Requirements]].
5. Upload the first build by hand. This is required even for an app that will later release through CI.

**Every release**

1. Raise the version. See [[Mobile Release - Versioning and Build Numbers]].
2. Build the app bundle against the production entrypoint.
3. Check the bundle is signed with the upload key, not the debug key.
4. Create a release on a track, upload the bundle, write release notes.
5. Roll out, wait for review, then promote or widen the rollout.

## One-time setup in the project

### Application id

- Set in `android/app/build.gradle.kts` under `defaultConfig`, as `applicationId`. Reverse-domain, unique on Play.
- **Cannot be changed after the first upload.** A new id is a new app with no users and no reviews.
- Changing it before the first upload means changing three things together: `applicationId`, `namespace`, and the `package` line of `MainActivity.kt` (and moving that file to the matching folder).

### Name, icon, permissions

- App name: `android:label` on `<application>` in `android/app/src/main/AndroidManifest.xml`.
- Launcher icon: `mipmap-*` folders under `android/app/src/main/res/`, or the `flutter_launcher_icons` package.
- `<uses-permission android:name="android.permission.INTERNET"/>` must be in the **main** manifest. The Flutter template only grants it in the debug manifest, so an app can work in debug and have no network in release.
- Remove every permission the app does not need. Sensitive ones trigger declarations and rejections. See [[Mobile Release - Store Listing and Policy Requirements#Permissions that need a declaration]].

### SDK levels

- `compileSdk`, `minSdk` and `targetSdk` default to `flutter.*` values that come from the installed Flutter SDK.
- Play requires new apps and updates to target **API 36** (Android 16). An old Flutter SDK can leave `targetSdk` below that, and Play then refuses the upload. Upgrade Flutter, or set `targetSdk` explicitly.
- Override `minSdk` only when a plugin demands a higher value.

### Upload keystore

Create it once per app. Windows PowerShell:

```powershell
keytool -genkey -v -keystore $env:USERPROFILE\upload-keystore.jks `
        -storetype JKS -keyalg RSA -keysize 2048 -validity 10000 `
        -alias upload
```

macOS or Linux:

```bash
keytool -genkey -v -keystore ~/upload-keystore.jks -keyalg RSA \
        -storetype JKS -keysize 2048 -validity 10000 -alias upload
```

- `keytool` ships with the JDK. If it is not on the path, `flutter doctor -v` prints the Java location.
- Play needs RSA 2048 or stronger, and a key valid past 22 October 2033. 10,000 days covers that.
- Keep the file outside the repository. Store the keystore, both passwords and the alias somewhere backed up.
- **An app already on Play must keep using its existing upload key.** Do not generate a new keystore for it; find the old one.

### `android/key.properties`

```properties
storePassword=<store password>
keyPassword=<key password>
keyAlias=upload
storeFile=<path to the keystore>
```

- On Windows the path needs doubled backslashes.
- Never commit this file or the keystore. Check both are git-ignored before the first commit.

### Signing config in `android/app/build.gradle.kts`

Before the `android` block:

```kotlin
import java.util.Properties
import java.io.FileInputStream

val keystoreProperties = Properties()
val keystorePropertiesFile = rootProject.file("key.properties")
if (keystorePropertiesFile.exists()) {
    keystoreProperties.load(FileInputStream(keystorePropertiesFile))
}
```

Inside `android`, before `buildTypes`:

```kotlin
signingConfigs {
    create("release") {
        keyAlias = keystoreProperties.getProperty("keyAlias")
        keyPassword = keystoreProperties.getProperty("keyPassword")
        storeFile = keystoreProperties.getProperty("storeFile")?.let { file(it) }
        storePassword = keystoreProperties.getProperty("storePassword")
    }
}
buildTypes {
    release {
        signingConfig = signingConfigs.getByName("release")
    }
}
```

- The template ships with `signingConfig = signingConfigs.getByName("debug")` in `release`. If that line stays, the release build is debug-signed and Play rejects it.
- Run `flutter clean` after changing the Gradle file if the old config seems cached.

## Two keys, not one

| Key | Who holds it | What it signs | If lost |
| --- | --- | --- | --- |
| Upload key | Me | The bundle I upload | Recoverable: request a reset in Play Console |
| App signing key | Google (Play App Signing) | The APKs users install | Cannot be retrieved or lost by me |

- Play App Signing is mandatory for every app created after August 2021.
- The key that signs the first uploaded release becomes the upload key.
- The app signing key can only be chosen before a release reaches open testing or production. After that it is fixed.
- **Lost or leaked upload key**: create a new keystore, export its certificate, then on the Play app signing page use "Request upload key reset" and upload the file.

  ```bash
  keytool -export -rfc -keystore upload-keystore.jks -alias upload -file upload_certificate.pem
  ```

  The official page gives no waiting time for the new key to become valid. Plan for a delay.

- **Fingerprints for Firebase, Google Sign-In and Maps must include the app signing key**, copied from the Play app signing page. Registering only the upload key's SHA makes sign-in work on a local release build and fail on the build installed from Play.

## Build the release

```bash
flutter build appbundle --release
```

- Projects that use Dart entrypoints as flavors need the production one: `flutter build appbundle --release -t lib/main_prod.dart`. Without it the store build talks to the dev backend.
- Projects with Gradle product flavors use `--flavor <name>` instead.
- Output: `build/app/outputs/bundle/release/app-release.aab`.
- Override the version at build time with `--build-name=1.2.3 --build-number=45`.
- An APK for sideloading or direct handover: `flutter build apk --release` (add `--split-per-abi` for one APK per architecture). Play does not accept APKs for apps created after August 2021.

**Optional: obfuscate the Dart code**

```bash
flutter build appbundle --release --obfuscate --split-debug-info=<symbols folder>
```

Keep the symbols folder for every released build. Without it, crash stack traces from that build cannot be read (`flutter symbolize -i <trace> -d <symbols file>`).

### Check the bundle before uploading

Signed with the right key:

```bash
keytool -printcert -jarfile build/app/outputs/bundle/release/app-release.aab
keytool -list -v -keystore upload-keystore.jks -alias upload
```

The SHA-256 of the first command must match the second, and must match the "Upload key certificate" on the Play app signing page. A certificate named `Android Debug` means the build is debug-signed.

Other checks worth a minute:

- Version name and build number are the ones intended, and the build number is higher than anything Play has seen.
- The build points at the production API.
- 16 KB page size support: `bundletool dump config --bundle=app-release.aab` should show `PAGE_ALIGNMENT_16K`. Flutter apps ship native libraries, so this applies. A recent Flutter SDK and current plugins are the fix.
- Install and open the real release build on a phone. The fastest route is the internal testing track.

## Upload in Play Console

1. **Test and release**, pick the track, **Create new release**.
2. Upload the `.aab`. Play checks the signature, version code and target API here.
3. Release name: only visible in Play Console. Defaults to the version name.
4. Release notes: up to 500 characters per language, inside language tags such as `<en-US>`.
5. **Next**. Errors block the release; warnings do not.
6. Save, then send the change for review from **Publishing overview** (or start the rollout, depending on the track and on managed publishing).

Rules that catch people:

- A track cannot take a new release while another one is still outstanding. Finish the staged rollout to 100% or discard it first.
- Submitting more changes while a review is running can restart the wait.
- After a rejection, fixes are **not** resubmitted automatically. Click **Send for review** on Publishing overview.

## Tracks

| Track | Testers | Reviewed | Use it for |
| --- | --- | --- | --- |
| Internal testing | Up to 100, by email list | First release yes, later ones usually not | Checking the real signed build within minutes |
| Closed testing | Up to 2,000 per list, or a Google Group | Yes | Invited testers; the 12-tester requirement for new personal accounts |
| Open testing | Anyone, optional cap of 1,000 or more | Yes | Public beta, listed on Play |
| Production | Everyone | Yes | The live app |

- Internal testing works before the app's setup is complete. Closed testing needs the setup finished.
- Testers must open the opt-in link and accept. The link only appears once the release is published and can take a few hours the first time.
- A device receives the **highest version code** it is eligible for across tracks. A higher build in production overrides a test track.
- Personal developer accounts created after 13 November 2023 cannot use production or open testing until the closed-test requirement is met. See [[Mobile Release - Accounts and First-Time Setup#New personal accounts]].

## Rollout and after

- **Staged rollout** is available for updates on production, open and closed tracks, not for the first release. The percentage only rises when I raise it.
- **Halting** a staged rollout stops new users receiving the build. Users who already have it keep it.
- **There is no rollback.** Halting a fully rolled-out release makes Play serve the previous release to users who have not updated yet. Users already on the bad build stay on it, because Android will not install a lower version code over a higher one. The fix is a new release with a higher build number.
- **Managed publishing** holds approved changes until I press **Publish changes**. Useful to line a release up with a backend deploy. It cannot be used for the first publish.
- **Review time**: up to seven days, sometimes longer. Plan a week between submitting and the date the app must be live.

## Easy to miss

- `INTERNET` permission missing from the main manifest.
- Release build still signed with the debug key.
- Build number not raised, or lower than a build uploaded earlier to any track.
- Built without the production entrypoint.
- App signing key SHA not registered with Firebase or Google Sign-In.
- `targetSdk` below the current Play requirement because the Flutter SDK is old.
- Symbols from an obfuscated build not kept.
- Keystore and passwords stored in one place only.
- Rejection fixed but "Send for review" not clicked.
- A new permission added by a plugin upgrade, which now needs a declaration.
- Data safety form or reviewer login details out of date after a feature change.

## Sources

- Flutter, build and release an Android app: https://docs.flutter.dev/deployment/android
- Flutter, obfuscate Dart code: https://docs.flutter.dev/deployment/obfuscate
- Android, sign your app: https://developer.android.com/studio/publish/app-signing
- Android, 16 KB page sizes: https://developer.android.com/guide/practices/page-sizes
- Android, target API level requirements: https://developer.android.com/google/play/requirements/target-sdk
- Play Console Help, Play App Signing: https://support.google.com/googleplay/android-developer/answer/9842756
- Play Console Help, prepare and roll out a release: https://support.google.com/googleplay/android-developer/answer/9859348
- Play Console Help, set up an open, closed or internal test: https://support.google.com/googleplay/android-developer/answer/9845334
- Play Console Help, staged rollouts: https://support.google.com/googleplay/android-developer/answer/6346149
- Play Console Help, halt a fully rolled-out release: https://support.google.com/googleplay/android-developer/answer/16285429
- Play Console Help, managed publishing and review: https://support.google.com/googleplay/android-developer/answer/9859654

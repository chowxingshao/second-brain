---
created: 2026-11-13
tags: [resource, mobile-release, versioning, flutter]
---

# Mobile Release - Versioning and Build Numbers

How the version in `pubspec.yaml` becomes the numbers each store checks, the rules each store enforces, and how the numbers are produced by hand and in CI. A wrong build number is the most common reason an upload is refused.

Related: [[Mobile Release]] · [[Mobile Release - Android by Hand]] · [[Mobile Release - iOS by Hand]] · [[Mobile Release - Through CI]]

Last checked against official sources: 2026-11-13.

## Two numbers

`pubspec.yaml` holds both in one line:

```yaml
version: 1.2.3+45
```

| Part | Example | Android | iOS | Who sees it |
| --- | --- | --- | --- | --- |
| Build name | `1.2.3` | `versionName` | `CFBundleShortVersionString` | Users, on the store page |
| Build number | `45` | `versionCode` | `CFBundleVersion` | The stores, to order builds |

Both can be overridden at build time without editing the file:

```bash
flutter build appbundle --build-name=1.2.3 --build-number=45
```

## What each store enforces

**Google Play**

- `versionCode` is a positive integer and must be **higher than every code ever uploaded for the app**, on any track.
- A code can never be reused, even if the build was only on internal testing or was discarded.
- The largest value allowed is 2,100,000,000.
- A device receives the highest code it is eligible for, across all tracks.
- Android refuses to install a lower code over a higher one. This is why a release cannot be rolled back.

**App Store**

- The version is three integers separated by periods, such as `1.2.3`. It must go up for each new App Store version.
- The build string is one to three integers separated by periods.
- A build string must be unique within its version. Uploading the same version and build twice is refused.
- Build strings may start again from 1 for a new version, but there is no reason to.
- App extensions must carry the same version and build as the app.

## One rule that satisfies both

**Raise the build number on every upload, on both platforms, and never reuse or lower it.** Use the same number for Android and iOS builds of the same code. Raise the build name only when the release is a new version for users.

## By hand

1. Edit `version:` in `pubspec.yaml`: raise the number after `+` every time, and the name when it is a new version.
2. Build. Flutter passes both values to Gradle and Xcode.
3. Commit the change so the next release starts from the right number.

Before building, look up the highest build number each store has: Play Console shows it in the bundle explorer and on each track, App Store Connect shows it under TestFlight.

## In CI

My pipelines do not read the build number from `pubspec.yaml`:

- **Build name** comes from the git tag: `v1.2.3` becomes `1.2.3`.
- **Build number** is the workflow run number plus a fixed offset.

The run number rises by one for each run of the workflow, so numbers never repeat. Three things break this:

1. **Moving an app from manual uploads to CI.** The run number starts near 1 while the store already holds higher numbers. Play answers "Version code N has already been used". Set the offset above the highest number the store has seen, once.
2. **A manual upload after CI is in use.** If I upload by hand with a number above what CI will produce next, CI collides later. After any manual upload, check the offset still clears it.
3. **Re-running a failed release run.** A re-run keeps the same run number. If the first attempt already uploaded to one store, the re-run sends the same build number again and that store refuses it. Push a new tag instead of re-running once anything has been uploaded.

Never lower the offset. Raising it is always safe.

The `version:` line in `pubspec.yaml` still needs bumping in a CI project, so local builds and the app's own "about" screen agree with the release.

## Edge cases

- `flutter build apk --split-per-abi` adds a per-architecture amount to the version code of each APK. Irrelevant for app bundles, but it explains odd codes on sideloaded APKs.
- A backend that enforces a minimum app version compares the build number. Raising the minimum before the new build is live in both stores locks users out.
- A build number used on TestFlight for a version is spent for that version, even if the build was never submitted.

## Easy to miss

- Build number not raised after the last upload.
- Build name raised but build number left alone.
- Offset not set when an app with store history moved to CI.
- Failed release re-run instead of re-tagged.
- Android and iOS built from the same commit with different build numbers, which makes crash reports hard to match.

## Sources

- Flutter, Android release, version number: https://docs.flutter.dev/deployment/android#update-the-apps-version-number
- Flutter, iOS release, build and version numbers: https://docs.flutter.dev/deployment/ios#update-the-apps-build-and-version-numbers
- Android, version your app: https://developer.android.com/studio/publish/versioning
- Apple, CFBundleShortVersionString: https://developer.apple.com/documentation/bundleresources/information-property-list/cfbundleshortversionstring
- Apple, CFBundleVersion: https://developer.apple.com/documentation/bundleresources/information-property-list/cfbundleversion
- Apple, create a new version: https://developer.apple.com/help/app-store-connect/update-your-app/create-a-new-version

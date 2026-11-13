---
created: 2026-11-13
tags: [resource, mobile-release, ci, github-actions, flutter]
---

# Mobile Release - Through CI

Releasing a Flutter app when the repository has a release workflow on GitHub Actions: what the pipeline needs before it can sign and upload, what a release looks like, and what stays manual no matter how good the pipeline is.

Related: [[Mobile Release]] · [[Mobile Release - Android by Hand]] · [[Mobile Release - iOS by Hand]] · [[Mobile Release - Versioning and Build Numbers]] · [[Mobile Release - Accounts and First-Time Setup]] · [[Mobile Release - Store Listing and Policy Requirements]]

Worked example of one app's pipeline: [[gma-mobile - Release]].

Last checked against official sources: 2026-11-13.

## What CI does and what it never does

| CI does | Always by hand |
| --- | --- |
| Works out the version name and build number | Creating the app on each store |
| Builds the app bundle and the IPA | The first Android upload |
| Signs both with the real keys | Store listing, screenshots, privacy and content declarations |
| Uploads to the internal testing track and to TestFlight | Promoting a build from internal testing to production |
| Publishes the artifacts and release notes | Choosing the build and submitting for App Review |
| | Answering review rejections |

CI replaces the **build, sign and upload** steps of [[Mobile Release - Android by Hand]] and [[Mobile Release - iOS by Hand]]. Everything on the store side of those notes still applies.

The pipeline shape my apps use:

```
tag v*  ─┬─ prepare    version from the tag, release notes, readiness check
         ├─ android    signed AAB and APK
         ├─ ios        signed IPA
         ├─ publish    GitHub Release with the artifacts
         └─ store      Play internal track, TestFlight (only when switched on)
```

## One-time setup: Android

1. **Upload the first build by hand.** The Play publishing API only works on an app that already exists and already has one uploaded build. It also cannot accept the legal consents or change published state.
2. **Put the upload keystore in a secret**, base64-encoded. It must be the keystore the app already uses on Play, never a new one.

   ```bash
   base64 -w0 upload-keystore.jks        # Linux, Git Bash
   base64 -i upload-keystore.jks         # macOS
   ```

3. **Add the three values that go with it**: store password, key password, key alias.
4. **The workflow rebuilds the signing files at build time**: it decodes the keystore, writes `android/key.properties`, builds, then deletes both in a step that runs even when the build fails.
5. **Create a service account for uploads**:
   1. In a Google Cloud project, enable the **Google Play Developer API**.
   2. Create a service account and a JSON key for it.
   3. In Play Console, **Users and permissions**, **Invite new users**, enter the service account's email.
   4. Grant **Release apps to testing tracks**. Production needs the separate permission "Release to production, exclude devices, and use Play App Signing".

   Linking the developer account to the Cloud project, which older guides describe, is no longer part of the flow.
6. **Store the JSON key as a secret.**
7. **Keep the upload on the internal track.** It is the only track where an unattended upload is safe: no public exposure, and a human still decides what goes to production.

## One-time setup: iOS

1. **The bundle id is registered and the app record exists** in App Store Connect. See [[Mobile Release - Accounts and First-Time Setup]].
2. **Export the Apple Distribution certificate as a `.p12`** with a password, from Keychain Access on the Mac that holds its private key. Base64 it into a secret, password in another.
3. **Download the App Store provisioning profile** and base64 it. One profile per bundle id, so an app with an extension (notification service, share, widget) needs one for the app and one for each extension.
4. **Team id** as a secret.
5. **Signing must be manual in CI.** Automatic signing needs an interactive Apple ID, which a runner does not have. The workflow writes the team and profile into the signing config and an `ExportOptions.plist`:

   | Key | Value |
   | --- | --- |
   | `method` | `app-store-connect` |
   | `teamID` | the team id |
   | `signingStyle` | `manual` |
   | `provisioningProfiles` | each bundle id mapped to its profile |

6. **The workflow imports the certificate into a temporary keychain**, copies the profiles into `~/Library/MobileDevice/Provisioning Profiles`, builds with `flutter build ipa --release --export-options-plist=ios/ExportOptions.plist`, then deletes the keychain and the profiles in a step that always runs.
7. **Create an App Store Connect API key for uploads**: **Users and Access**, **Integrations**, **App Store Connect API**, **Team Keys**, **Generate API Key**. An Admin creates it.
   - Three values come out: the key id, the issuer id, and a `.p8` file.
   - **The `.p8` can be downloaded once.** Save it somewhere backed up before closing the page.
   - Base64 the `.p8` into a secret; key id and issuer id into two more.
8. **Upload step**: the workflow writes the key to `~/private_keys/AuthKey_<key id>.p8` and runs:

   ```bash
   xcrun altool --upload-app -f <file>.ipa -t ios --apiKey <key id> --apiIssuer <issuer id>
   ```

   The current `altool` manual documents the flags as `--api-key` and `--api-issuer`. The Flutter docs still show the older spelling above. If an upload starts failing on argument errors after an Xcode change, check `xcrun altool --help` on that Xcode.

### The macOS runner

- **Apple sets a minimum Xcode for uploads.** Since 28 April 2026 a build must come from Xcode 26 or later with the iOS 26 SDK. A build from an older Xcode compiles fine and is refused at upload.
- Pin the Xcode version in the workflow (`sudo xcode-select -s /Applications/Xcode_<version>.app`) so the build does not change when the runner image does.
- **The pin goes stale.** Runner images drop old Xcode versions, and Apple raises the minimum about once a year. `macos-14` runners were retired on 2 November 2026; `macos-latest` now means macOS 26.
- macOS minutes cost about ten times Linux minutes ($0.062 against $0.006 per minute). Run the signed iOS build only on release tags, not on every push.

## Secrets: the full list

| Purpose | Values |
| --- | --- |
| Android signing | keystore (base64), store password, key password, key alias |
| Play upload | service account JSON |
| iOS signing | distribution certificate `.p12` (base64), its password, provisioning profile per bundle id (base64), team id |
| TestFlight upload | API key id, issuer id, `.p8` (base64) |
| Not secrets, repository variables | build number offset, the switch that enables store upload |

Rules:

- Set them under the repository's **Settings**, **Secrets and variables**, **Actions**. Never in the workflow file, never in a docs folder in the repo.
- Base64 is encoding, not protection. A base64 secret pasted into a file is a leaked secret.
- A secret that reaches git history is compromised even after the file is deleted. Rotate it: new keystore upload-key reset, new certificate, new API key, new service account key.
- One secret holds at most 48 KB.
- Secrets are not given to workflows triggered from a fork, and cannot be read directly in an `if:` condition. Gate jobs on a repository variable instead.
- Everything in this table expires or can be revoked. When a pipeline that used to work fails at signing or upload, check expiry first. See [[Mobile Release - iOS by Hand#Certificates, identifiers and profiles]].

## A release through CI

1. Raise `version:` in `pubspec.yaml` and add the changelog entry.
2. Tag and push:

   ```bash
   git tag v1.2.3
   git push origin v1.2.3
   ```

3. Watch the workflow. Confirm the Android artifact is not the debug-signed one and that both upload jobs ran.
4. **Play Console**: the build is on the internal track. Test it, then promote it to production (or closed or open testing), write the release notes, set the rollout percentage, send for review.
5. **App Store Connect**: the build appears under TestFlight after processing, usually within half an hour. Answer the export compliance question if the app does not declare it in `Info.plist`. Then on the app version: pick the build, fill "What's New", **Add for Review**, **Submit for Review**.
6. Follow the review and the rollout as in the by-hand notes.

A tag with a suffix such as `v1.2.3-rc1` is the way to prove signing works before a real release.

## Build numbers in CI

The pipeline takes the version name from the tag and the build number from the workflow run number plus an offset. Details and the collision that happens when an app moves from manual uploads to CI are in [[Mobile Release - Versioning and Build Numbers#In CI]].

## Failures and what they mean

| Symptom | Cause | Fix |
| --- | --- | --- |
| Play: "Version code N has already been used" | Run number is below a build number uploaded earlier by hand | Raise the build number offset above the highest code Play has seen |
| Android artifact is debug-signed | Keystore secrets missing or misnamed | Set all four; they only work together |
| Play upload: permission or "app not found" error | Service account not invited, lacks the release permission, wrong package name, or the app has never had a manual upload | Fix the invite and permission; do the first upload by hand |
| Play upload works, nothing reaches users | Uploaded to internal track only, by design | Promote in Play Console |
| iOS archive fails on signing | Project still on automatic signing, profile does not match the bundle id, certificate or profile expired, or an extension has no profile | Supply manual signing values for every target |
| Upload refused: SDK or Xcode too old | Xcode pin below Apple's current minimum | Raise the pin and, if needed, the runner image |
| Workflow cannot find the selected Xcode | Runner image no longer ships that version | Update the pin from the runner image release notes |
| Upload refused: build number already used | Same build number sent twice for a version | Every upload needs a new build number, including re-runs |
| Upload job skipped or credentials empty | Workflow ran from a fork, or the enabling variable is not set | Run from the main repository; set the variable |
| iOS dependency errors after a Flutter upgrade | Flutter 3.44 and later default to Swift Package Manager; a project built around CocoaPods gets migrated | Decide per project: adopt Swift Package Manager, or turn it off and restore the Xcode project from git |
| TestFlight build stuck on "Missing Compliance" | Export compliance not answered | Answer it in App Store Connect, or declare `ITSAppUsesNonExemptEncryption` in `ios/Runner/Info.plist` |

**CocoaPods has an end date.** Its package registry becomes read-only on 2 December 2026, and Flutter treats it as maintenance-only. A pipeline that depends on `pod install` keeps working for existing pod versions, but new plugin releases will arrive through Swift Package Manager. Plan the move rather than meeting it during a release.

## Easy to miss

- First Android build must go up by hand before CI can upload anything.
- Build number offset not set when an app with store history moves to CI.
- `.p8` key not saved at creation.
- Distribution certificate renewed on the Mac but the secret still holds the old one.
- New app extension added without adding its profile to the secrets.
- Xcode pin left on a version Apple no longer accepts.
- CI uploaded the build, and nobody promoted it or submitted it for review.
- Store listing, privacy answers and reviewer login still need updating by hand when the app changes.

## Sources

- Flutter, continuous delivery: https://docs.flutter.dev/deployment/cd
- Flutter, Swift Package Manager for app developers: https://docs.flutter.dev/packages-and-plugins/swift-package-manager/for-app-developers
- Google Play Developer API, getting started: https://developers.google.com/android-publisher/getting_started
- Google Play Developer API, edits: https://developers.google.com/android-publisher/edits
- Play Console Help, user permissions: https://support.google.com/googleplay/android-developer/answer/9844686
- GitHub, sign Xcode applications: https://docs.github.com/en/actions/how-tos/deploy/deploy-to-third-party-platforms/sign-xcode-applications
- GitHub, secrets reference: https://docs.github.com/en/actions/reference/security/secrets
- GitHub, runner pricing: https://docs.github.com/en/billing/reference/actions-runner-pricing
- GitHub, runner images: https://github.com/actions/runner-images
- Apple, creating API keys for the App Store Connect API: https://developer.apple.com/documentation/appstoreconnectapi/creating-api-keys-for-app-store-connect-api
- Apple, upcoming requirements: https://developer.apple.com/news/upcoming-requirements/
- Apple, upload builds: https://developer.apple.com/help/app-store-connect/manage-builds/upload-builds
- Apple, export compliance: https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance

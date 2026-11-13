---
created: 2026-11-13
tags: [resource, mobile-release, ios, app-store, flutter]
---

# Mobile Release - iOS by Hand

Releasing a Flutter app to the App Store without a pipeline: signing, building the IPA on a Mac, uploading, TestFlight, App Review and release. Covers the one-time setup and the steps repeated on every release.

Related: [[Mobile Release]] · [[Mobile Release - Accounts and First-Time Setup]] · [[Mobile Release - Store Listing and Policy Requirements]] · [[Mobile Release - Versioning and Build Numbers]] · [[Mobile Release - Through CI]] · [[Mobile Release - Android by Hand]]

Last checked against official sources: 2026-11-13. Apple raises the build requirements every spring; re-check the dated items before relying on them.

## The path in one view

**Once per app**

1. Register the bundle id as an explicit App ID, with the capabilities the app uses.
2. Create the app record in App Store Connect. See [[Mobile Release - Accounts and First-Time Setup]].
3. Set the team and signing in Xcode.
4. Fill the store listing, privacy answers, age rating and review information. See [[Mobile Release - Store Listing and Policy Requirements]].

**Every release**

1. Raise the version. See [[Mobile Release - Versioning and Build Numbers]].
2. Build the IPA against the production entrypoint.
3. Upload it. Wait for processing.
4. Test through TestFlight.
5. Create the app version, choose the build, submit for review.
6. Release, by hand or automatically, optionally in phases.

## What is needed

- A Mac. There is no supported way to build or sign an iOS release on Windows.
- **Xcode 26 or later with the iOS 26 SDK.** Required for every upload since 28 April 2026.
- An active Apple Developer Program membership.
- The right role. See [[Mobile Release - Accounts and First-Time Setup#Apple roles]]. A Developer can upload a build but cannot submit it for review.

## Certificates, identifiers and profiles

| Thing | What it is | Lifetime | When it expires |
| --- | --- | --- | --- |
| Apple Development certificate | Lets one person run builds on devices | About a year | That person cannot build to a device until renewed |
| Apple Distribution certificate | Lets the team sign builds for TestFlight and the App Store. One per team | About a year | New uploads fail. **Live apps are not affected** |
| App ID | Team prefix plus bundle id, with the list of allowed capabilities | Does not expire | - |
| App Store provisioning profile | Ties one explicit App ID to one distribution certificate | About a year, and dies with its certificate | New uploads fail. Live apps are not affected |
| Ad hoc profile | Same, plus a list of registered devices | About a year | Installed ad hoc builds stop launching |
| APNs auth key (`.p8`) | Lets a server send push notifications | Does not expire | - |

- Apple re-signs App Store builds itself, which is why an expired certificate never takes a live app down.
- Only the Account Holder or an Admin can create a distribution certificate.
- Changing an App ID's capabilities invalidates the profiles built on it. Regenerate them.
- A capability must be switched on in two places: on the App ID and on the Xcode target.
- **Each app extension is its own target with its own bundle id.** Under manual signing it needs its own App ID and its own profile. Extensions must carry the same version and build number as the app.
- The membership itself is the thing that does take apps down: when it lapses, the apps leave the App Store until it is renewed.

### Automatic or manual signing

- **Automatic** (the Xcode default): Xcode creates and renews certificates and profiles. Enough for one person releasing from one Mac.
- **Manual**: I create the certificate and profiles in the developer account and select them. Needed for CI and for teams that share one distribution certificate.

### Push notifications

- `aps-environment` is `development` for development builds and `production` for TestFlight and App Store builds. A release build left on the development value receives no production pushes.
- A `.p8` APNs key is downloadable once. New keys are scoped to sandbox or production; pick the right one.
- An APNs **certificate**, where still used instead of a key, expires after a year and pushes stop when it does.

## One-time setup in the project

Open `ios/Runner.xcworkspace`, never the `.xcodeproj`. Select the **Runner** target.

- **Bundle identifier**: must equal the registered App ID. It cannot be changed after the first build is uploaded.
- **Display name**: the name under the icon.
- **Signing and Capabilities**: choose the team. Add every capability the app uses (push, associated domains, sign in with Apple, background modes).
- **Deployment target**: uploads must target iOS 13 or later. From April 2027 the minimum becomes iOS 15.
- **App icon**: 1024 x 1024 px, square, no rounded corners of my own. Replace the Flutter placeholder in `Assets.xcassets`.
- **Launch screen**: replace the placeholder.

In `ios/Runner/Info.plist`:

- **A purpose string for every protected resource** the app or any plugin touches: camera, photos, location, microphone, contacts, Bluetooth, tracking. A plugin that merely references the API forces the string. A missing one is rejected at upload (ITMS-90683) or crashes on access. The text must say specifically why the app needs it.
- **`ITSAppUsesNonExemptEncryption`**: set to `false` when the app uses only the system's encryption, such as HTTPS. Without the key, App Store Connect asks the export compliance question on every build, and the build sits at "Missing Compliance" until answered.

Privacy manifest:

- Apps and SDKs that use certain system APIs must declare the reason in `PrivacyInfo.xcprivacy`. Flutter itself and many common plugins are on Apple's list of SDKs that must ship their own manifest. Old plugin versions without one cause upload warnings or rejection, so keep plugins current.

## Build the release

```bash
flutter build ipa --release
```

- Projects that use Dart entrypoints as flavors need the production one: `flutter build ipa --release -t lib/main_prod.dart`.
- Output: the IPA in `build/ios/ipa/`, the archive in `build/ios/archive/`.
- Override the version with `--build-name=1.2.3 --build-number=45`.
- Default export is for the App Store. `--export-method ad-hoc` builds for registered test devices.
- With manual signing, pass the profile mapping: `--export-options-plist=ios/ExportOptions.plist`. It cannot be combined with `--export-method`.
- Optional obfuscation: `--obfuscate --split-debug-info=<symbols folder>`. Keep the symbols for every released build.

Archiving from Xcode instead (**Product**, **Archive**) works too, but Xcode builds whatever entrypoint the project is configured for. With Dart entrypoint flavors, an archive made in Xcode ships the dev flavor unless the target file is pinned in the release config. `flutter build ipa` avoids the problem.

### Swift Package Manager and CocoaPods

- Flutter 3.44 and later use Swift Package Manager by default for iOS dependencies and migrate the Xcode project when the app is run.
- CocoaPods is in maintenance mode. Its registry becomes read-only on 2 December 2026.
- A project that is deliberately CocoaPods-only must turn the migration off (`flutter config --no-enable-swift-package-manager`) or it ends up with dependencies built twice and archive errors.
- Mixed state is the usual cause of an archive failing right after a Flutter upgrade. Check `git status` in `ios/` before archiving.

## Upload

Three ways, same result:

| Method | How |
| --- | --- |
| Transporter | Install Apple's Transporter app, drag in `build/ios/ipa/*.ipa`, deliver |
| Xcode Organizer | Open the `.xcarchive`, **Validate App**, then **Distribute App**, **TestFlight & App Store** |
| Command line | `xcrun altool --upload-app -f <file>.ipa -t ios` with an API key or Apple ID |

"TestFlight Internal Only" in Xcode produces a build that can never be submitted to the App Store. Do not pick it for a release build.

After upload:

- The app record must already exist; the upload is matched to it by bundle id.
- Processing takes a while, usually under half an hour. An email arrives when it finishes or fails.
- **Read that email.** Problems such as a missing purpose string or an invalid binary are reported there, not in Xcode.
- Build statuses worth knowing: **Missing Compliance** (answer the export question), **Invalid Binary** (rebuild), **Ready to Submit**.

## TestFlight

| | Internal | External |
| --- | --- | --- |
| Who | Up to 100 people who are users on the App Store Connect account | Up to 10,000, by email or public link |
| Review | None | First build of each version goes through Beta App Review |
| Needs | An internal group | An internal group first, then test information: description, feedback email, review contact and sign-in details |

- Builds can be tested for 90 days, then expire.
- "What to Test" is written per build.
- At most 6 builds can be sent to Beta App Review in 24 hours.

## Submit for review

1. If the live version is released, create the new version with **+** next to the platform. A new version can only be created once the current one is live.
2. Fill "What's New in This Version". Required for every version after the first.
3. Update screenshots, description and keywords if the app changed.
4. **Build**: select the processed build.
5. **App Review Information**: contact name, email, phone in international format, notes, and a demo username and password if the app has sign-in. The account must work and must not expire.
6. **Version Release**: manual, automatic after approval, or automatic no earlier than a date.
7. **Add for Review**, then **Submit for Review**.

Notes for the reviewer are worth writing every time: what changed, how to reach the new feature, any hardware or account needed.

## Review

- Apple states that half of submissions are reviewed within 24 hours and 90% within 48 hours.
- A rejection names the guideline and arrives as a message under App Review. Reply in the thread or fix and resubmit.
- A **metadata rejection** can be fixed and resubmitted with the same build.
- A bug-fix update for a live app is not blocked by guideline issues unless they are legal or safety problems. Apple offers to approve it with the issue fixed next time; the offer must be accepted by replying.
- **Expedited review** exists for critical bug fixes and time-bound events. Use it rarely.
- One appeal per rejected submission.
- A submission can be withdrawn while waiting or in review. Review starts again from the beginning afterwards.
- Screenshots cannot be edited while the app is waiting for or in review.

Common rejection causes are in [[Mobile Release - Store Listing and Policy Requirements#Common rejections]].

## Release and after

- **Manual release** leaves the approved version at "Pending Developer Release" until I press **Release This Version**. Useful to line up with a backend deploy.
- Going live can take up to 24 hours after release.
- **Phased release** (updates only, automatic updates only): 1%, 2%, 5%, 10%, 20%, 50%, 100% over seven days. It can be paused for up to 30 days in total. People who update by hand, and new installs, always get the new version.
- **There is no rollback.** A released version cannot be reverted. The fix is a new version through review, with an expedited request if it is urgent.
- **Remove from sale** takes the app off the store within 24 hours. Existing users keep it.

## Dated requirements

| Requirement | Since or from |
| --- | --- |
| Build with Xcode 26 and the iOS 26 SDK | 28 April 2026 |
| Target iOS 13 or later | 9 September 2026 |
| New age rating questions on shared location and dating | Shown from 16 November 2026, all apps by 12 January 2027 |
| Build with the iOS 27 SDK, target iOS 15 or later | April 2027 |

## Easy to miss

- Built without the production entrypoint, or archived in Xcode with the dev one.
- Build number already used for this version.
- A new plugin added a protected API with no purpose string.
- Export compliance left unanswered, so the build never becomes selectable.
- Capability enabled in Xcode but not on the App ID, or the reverse.
- Release build still on the development push environment.
- Distribution certificate or profile expired since the last release.
- Membership renewal due. Only the Account Holder can renew.
- Demo account for the reviewer disabled, expired, or pointing at a backend that is down.
- New extension target without its own App ID and profile.
- Processing email not read.
- Xcode updated itself and the project migrated to Swift Package Manager.
- A pending agreement the Account Holder has not accepted, which blocks uploads and new apps.

## Sources

- Flutter, build and release an iOS app: https://docs.flutter.dev/deployment/ios
- Flutter, Swift Package Manager for app developers: https://docs.flutter.dev/packages-and-plugins/swift-package-manager/for-app-developers
- Apple, upcoming requirements: https://developer.apple.com/news/upcoming-requirements/
- Apple, submitting: https://developer.apple.com/app-store/submitting/
- Apple, certificates: https://developer.apple.com/support/certificates/
- Apple, inside code signing, provisioning profiles (TN3125): https://developer.apple.com/documentation/technotes/tn3125-inside-code-signing-provisioning-profiles
- Apple, distributing your app for beta testing and releases: https://developer.apple.com/documentation/xcode/distributing-your-app-for-beta-testing-and-releases
- Apple, upload builds: https://developer.apple.com/help/app-store-connect/manage-builds/upload-builds
- Apple, app build statuses: https://developer.apple.com/help/app-store-connect/reference/app-build-statuses
- Apple, TestFlight overview: https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview
- Apple, submit an app: https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-app
- Apple, App Review: https://developer.apple.com/distribute/app-review/
- Apple, release a version update in phases: https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases
- Apple, encryption export regulations: https://developer.apple.com/documentation/security/complying-with-encryption-export-regulations
- Apple, requesting access to protected resources: https://developer.apple.com/documentation/uikit/requesting-access-to-protected-resources
- Apple, third-party SDK requirements: https://developer.apple.com/support/third-party-SDK-requirements/
- Apple, aps-environment entitlement: https://developer.apple.com/documentation/bundleresources/entitlements/aps-environment

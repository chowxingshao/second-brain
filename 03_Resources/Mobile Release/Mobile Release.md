---
created: 2026-11-14
tags: [resource, mobile-release, flutter, google-play, app-store]
---

# Mobile Release

A checklist for publishing a Flutter app to Google Play and the App Store, whether I build it by hand or use CI. Start here when setting up an app, making an update, or finding why a release stalled.

Last checked against official sources: 2026-11-14. Store policies and SDK deadlines change; check the linked official pages before a release.

## Choose a path

| Situation | Start with | Also check |
| --- | --- | --- |
| New developer account or first app | [[Mobile Release - Accounts and First-Time Setup]] | [[Mobile Release - Store Listing and Policy Requirements]] |
| Android build and upload by hand | [[Mobile Release - Android by Hand]] | [[Mobile Release - Versioning and Build Numbers]] |
| iOS build and upload by hand | [[Mobile Release - iOS by Hand]] | [[Mobile Release - Versioning and Build Numbers]] |
| Repository has a release workflow | [[Mobile Release - Through CI]] | The store-side steps in both by-hand notes |
| Upload or review failed | The platform note's failure and review sections | [[Mobile Release - Store Listing and Policy Requirements#Common rejections]] |

CI builds, signs and uploads. A person still owns account setup, listings, declarations, testing, review submissions and production rollout. The first Google Play build must be uploaded by hand before the publishing API can take over. See [[Mobile Release - Through CI]].

## First-time release

1. Choose the correct account type and finish identity verification. On a new Google personal account, allow time for the [[Mobile Release - Accounts and First-Time Setup#New personal accounts|closed-test gate]]. On Apple, settle the legal entity, membership and [[Mobile Release - Accounts and First-Time Setup#Apple roles|roles]].
2. Fix the Android application ID and Apple bundle ID before the first upload. Create the store app records and signing assets. Keep credentials backed up outside git.
3. Fill the listing, screenshots, privacy answers, age/content ratings, reviewer access and applicable declarations. See [[Mobile Release - Store Listing and Policy Requirements]].
4. Build and test a signed release using the production entrypoint. Follow the by-hand note for each platform, or set up CI after the first Android upload.
5. Upload to an internal test track and TestFlight, test the installed builds, then submit and release from each store console.

## Update release

1. Raise the version and build number. Check the highest number already used on either store; a CI rerun can reuse its previous number. See [[Mobile Release - Versioning and Build Numbers]].
2. Recheck store answers after adding SDKs, permissions, data collection, account features or paid features. Update screenshots and reviewer credentials when the flow changes.
3. Build and test both signed artifacts. Upload by hand or tag the CI release, then confirm the uploads actually reached Play internal testing and TestFlight.
4. Promote the Play build and submit the App Store version for review. Watch both reviews and choose the production rollout or manual release time.

## Commonly missed before pressing release

- [ ] Production backend, flavor and entrypoint selected; reviewer account works and can reach the changed feature.
- [ ] Android release uses the existing upload key, not the debug key; iOS certificate and provisioning profiles have not expired.
- [ ] Android `targetSdk` meets the current Play requirement; iOS build uses an accepted Xcode and SDK version.
- [ ] Build number is new on both stores, including after a failed upload or a CI rerun.
- [ ] Play App content, Data safety and account-deletion answers match the app and its SDKs.
- [ ] Apple App Privacy, export compliance, age rating and privacy manifests match the current build.
- [ ] New permissions have purpose text or declarations; unused permissions have been removed.
- [ ] Screenshots show the current app; store text, privacy and support URLs work.
- [ ] CI store-upload switch was enabled; the pipeline did not merely publish GitHub artifacts.
- [ ] Play internal build was promoted; the processed TestFlight build was selected and submitted for App Review.
- [ ] Rollout was started after approval; a manual release can otherwise sit waiting indefinitely.

## When something is stuck

| Symptom | First place to check |
| --- | --- |
| Play upload refused | [[Mobile Release - Android by Hand]]: signing, target API, version code and app setup |
| CI succeeds but no store build | [[Mobile Release - Through CI]]: upload switch, credentials and upload jobs |
| TestFlight build cannot be selected | [[Mobile Release - iOS by Hand]]: processing, export compliance and build status |
| Store submission blocked | [[Mobile Release - Store Listing and Policy Requirements]]: missing listing or declarations |
| Rejected after review | [[Mobile Release - Store Listing and Policy Requirements#Common rejections]]; use the store's exact rejection message |

## Sources

- Flutter, Android deployment: https://docs.flutter.dev/deployment/android
- Flutter, iOS deployment: https://docs.flutter.dev/deployment/ios
- Flutter, continuous delivery: https://docs.flutter.dev/deployment/cd
- Google Play, prepare your app for review: https://support.google.com/googleplay/android-developer/answer/9859455
- Apple, App Review: https://developer.apple.com/distribute/app-review/

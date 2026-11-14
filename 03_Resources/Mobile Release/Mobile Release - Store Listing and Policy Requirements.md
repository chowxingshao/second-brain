---
created: 2026-11-14
tags: [resource, mobile-release, google-play, app-store, policy]
---

# Mobile Release - Store Listing and Policy Requirements

The store-side work that still has to be done when a build is ready: listing assets, privacy answers, content declarations and review access. Recheck these after adding an SDK, permission, login method, purchase or audience.

Related: [[Mobile Release]] · [[Mobile Release - Accounts and First-Time Setup]] · [[Mobile Release - Android by Hand]] · [[Mobile Release - iOS by Hand]] · [[Mobile Release - Through CI]]

Last checked against official sources: 2026-11-14. Use each console's **Needs attention** and review message as the final checklist for that app.

## Google Play listing

In **Grow users > Store presence > Main store listing**, supply a name (up to 30 characters), short description (80) and full description (4,000). A listing contact email is required; website and phone are optional. Text and images must describe the installed app accurately.

| Asset | Requirement |
| --- | --- |
| Store icon | 512 × 512 px, 32-bit PNG with alpha, at most 1,024 KB; separate from the Android launcher icon |
| Feature graphic | 1,024 × 500 px, JPEG or 24-bit PNG without alpha |
| Screenshots | At least two overall; up to eight per device type; JPEG or 24-bit PNG without alpha, sides 320–3,840 px, long side at most twice the short side |
| Tablet and Chromebook screenshots | If supporting these form factors, at least four, 16:9 or 9:16, 1,080–7,680 px |

For promotional eligibility, Google recommends at least four screenshots at 1,080 px or more. Check extra asset rules if distributing to Wear OS, TV or other form factors. Avoid ranking, price or promotion claims, emoji, keyword stuffing, repeated special characters and misleading screenshots.

## Google Play App content

Open **Policy and programs > App content**. The console's **Needs attention** tab is authoritative; the required cards depend on the app and current policy. Before production, check:

- **Privacy policy:** a public, working web page linked in the listing **and inside the app**, even when no personal data is collected. It must be specific to the app, accessible without login or geofencing, and cannot be a PDF.
- **App access:** working reviewer credentials and clear steps for anything behind login, membership, location or other restrictions. Explain OTP or MFA and keep the backend running.
- **Ads:** answer for the app and its SDKs, including third-party ad placements.
- **Content rating:** complete the IARC questionnaire; update it when content changes.
- **Target audience and content:** choose actual age groups. Selecting children brings the Families policy and extra review.
- **Data safety:** declare collection and sharing by the app **and third-party SDKs**, purposes, security practices and deletion. Required for closed, open and production tracks even when nothing is collected; internal-only apps are exempt from this form.
- **Financial features and health apps:** answer the cards even when the app has none. Government and news declarations apply when in scope.
- **Advertising ID, sensitive permissions and foreground services:** inspect merged manifest and the cards that appear after adding the bundle to a release.

If the app lets a user create an account, offer an in-app path to delete the account and associated data, plus a public web deletion path for someone who has uninstalled it. Answer the Data safety deletion questions and disclose any legally retained data. Deactivation alone does not count.

## Permissions that need a declaration

Play evaluates permissions in the **merged release manifest**, including permissions introduced by Flutter plugins. Remove anything the app does not need. For high-risk permissions, the feature must be core to the app, visible in the listing and requested at the right moment. Depending on the permission, Play asks for a declaration, explanation and demonstration video.

| Permission or feature | What to check before release |
| --- | --- |
| SMS and Call Log | Restricted to permitted core uses; a Permissions Declaration Form may be required. Prefer an alternative API if the app is not an eligible handler. |
| Background location | One core feature, prominent disclosure, a declaration and a short video showing it. Foreground-only use does not justify background access. |
| Broad photo and video access | Use the system photo picker unless ongoing broad access is core; `READ_MEDIA_IMAGES` and `READ_MEDIA_VIDEO` need approval when kept. |
| All files access | `MANAGE_EXTERNAL_STORAGE` needs a permitted core use and declaration; prefer scoped storage or the Storage Access Framework. |
| Foreground services on Android 14+ | Declare each type in the manifest and Play Console; describe user impact and link a demonstration video. |
| Exact alarms and full-screen intent | Restricted to qualifying alarm, calendar or calling uses; check the relevant declaration. |
| Installed-app queries, package install, Accessibility API, Health Connect | Restricted to documented core uses; check the specific Play policy and declaration. |

The permissions form appears during release after an Android App Bundle is added. A plugin update can change the merged manifest without an intentional feature change.

## App Store listing

In App Store Connect, set App Information and the platform version page:

- App name (2–30 characters), primary language, primary category, content rights, age rating and bundle ID. Set the Digital Services Act trader status and countries or regions of availability.
- Description (up to 4,000 characters), keywords (100 bytes), working support URL, copyright and privacy policy URL. Subtitle (30 characters), promotional text (170) and marketing URL are optional. **What's New** is required for an update.
- A 1,024 × 1,024 app icon in the asset catalog or Icon Composer. Supply one to ten screenshots per required display size, `.jpeg`, `.jpg` or `.png`, without transparency. Screenshots should show the app in use.
- Apple currently lists at least one iPhone screenshot for the medium Dynamic Island display, and a 13-inch iPad screenshot if the app supports iPad. Its detailed size table has a conflicting conditional note for another iPhone size; follow App Store Connect's required slots when uploading. Higher-resolution screenshots can scale down when the UI is consistent.
- Provide a reviewer contact, demo credentials, notes and any needed hardware or service instructions. Keep the account and backend available throughout review.

Screenshots cannot be edited while a submission is waiting for or in review. Choose the build only after processing and export compliance are complete.

## App Store privacy and compliance

- **App Privacy:** answer the data-type questionnaire for the app and every SDK or partner. Identify each type's purpose, whether linked to a user, and whether used for tracking. These answers are required for new apps and updates and must stay accurate.
- **Privacy policy:** a working URL in App Store Connect and a link inside the app. State collection, use, sharing, retention and deletion. An App Privacy answer can change without a binary update; a privacy policy URL change ships with a new app version.
- **Account deletion:** if users can create an account, give them a discoverable way to initiate deletion inside the app. A mere deactivation does not meet Apple's rule.
- **Privacy manifest:** app and included SDKs must declare required-reason API use with approved reasons; listed third-party SDKs, including Flutter and several Flutter plugins, need a manifest. Check again when dependencies change.
- **Protected resources:** add accurate `Info.plist` purpose strings for camera, photos, location and other accessed resources, including APIs linked by SDKs. Missing text can crash the feature or block review.
- **Tracking:** obtain App Tracking Transparency permission before tracking or using IDFA; an SDK can trigger this requirement. Fingerprinting is prohibited.
- **Age rating:** answer the App Information questionnaire. Apple plans additional shared-location and dating questions from **16 November 2026**, with all apps required to answer by **12 January 2027**; recheck before submitting after those dates.
- **Export compliance:** answer the encryption questions for each new version, or set `ITSAppUsesNonExemptEncryption` accurately in `Info.plist`. A build marked **Missing Compliance** cannot be selected until this is resolved. Proprietary or non-OS cryptography may need documentation.
- **Paid features:** the Paid Apps Agreement and tax/banking setup must be complete; digital purchases generally use In-App Purchase subject to Apple's exceptions and regional rules.

Region and category rules can add declarations, such as for regulated medical devices, games or mainland China distribution. App Store Connect's required fields are the final check.

## Common rejections

| Symptom or reviewer message | Check and fix |
| --- | --- |
| Reviewer cannot sign in or reach a feature | Renew the demo credentials, explain MFA, activate the backend and describe the exact navigation in review notes. |
| App crashes, has placeholder content or broken URLs | Test the signed store build on a device; replace temporary content and verify URLs. |
| Listing is misleading or incomplete | Match screenshots and text to the installed app; show actual use and describe significant changes in What's New. |
| Privacy or Data safety answers conflict with behaviour | Audit analytics, ads and other SDKs as well as app code; update both the app and declaration as needed. |
| Sensitive permission or purpose-string problem | Remove unused permissions, use a narrower API, or submit the required declaration and clear in-app disclosure. |
| Account creation without deletion | Add the in-app deletion flow; on Play also add the public web path and Data safety answers. |
| Payment flow rejected | Check store payment rules, product visibility to reviewers and the agreement for paid apps. |
| Build or upload rejected before review | Check signing, version/build number, target API or Xcode/SDK minimums in the platform note. |

For a **Play** rejection, fix the cited issue and use **Send for review** on Publishing overview; editing alone does not resubmit. For an **Apple** rejection, read the guideline and reply in the App Review thread. A metadata-only rejection can often use the same build. Use the exact reviewer message before changing code.

## Easy to miss

- Privacy policy is on the listing but not linked inside the app, or the URL requires login.
- Reviewer account has expired, MFA is unexplained, or the review backend is off.
- A new plugin adds a permission, collected data type, required-reason API or protected-resource call.
- Data safety or App Privacy answers describe only first-party code and omit SDKs.
- An account can be created, but cannot be deleted from the app.
- Screenshots show an older build or only a splash screen.
- Export compliance is unanswered, leaving the iOS build at Missing Compliance.
- Age rating or target audience is stale after a new social, location or user-generated-content feature.
- A rejection was fixed locally but not sent back for review.

## Sources

- Google, create and set up an app: https://support.google.com/googleplay/android-developer/answer/9859152
- Google, preview assets: https://support.google.com/googleplay/android-developer/answer/9866151
- Google, metadata policy: https://support.google.com/googleplay/android-developer/answer/9898842
- Google, prepare for review: https://support.google.com/googleplay/android-developer/answer/9859455
- Google, Data safety: https://support.google.com/googleplay/android-developer/answer/10787469
- Google, account deletion: https://support.google.com/googleplay/android-developer/answer/13327111
- Google, permissions and sensitive information: https://support.google.com/googleplay/android-developer/answer/9888170
- Google, photo and video permissions: https://support.google.com/googleplay/android-developer/answer/14115180
- Google, foreground service declarations: https://support.google.com/googleplay/android-developer/answer/13392821
- Google, review and publishing: https://support.google.com/googleplay/android-developer/answer/9859654
- Apple, required app information: https://developer.apple.com/help/app-store-connect/reference/app-information/required-localizable-and-editable-properties
- Apple, platform version information: https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information
- Apple, screenshot specifications: https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/
- Apple, App Privacy details: https://developer.apple.com/app-store/app-privacy-details/
- Apple, privacy manifests: https://developer.apple.com/documentation/bundleresources/privacy-manifest-files
- Apple, third-party SDK requirements: https://developer.apple.com/support/third-party-SDK-requirements/
- Apple, age rating: https://developer.apple.com/help/app-store-connect/manage-app-information/set-an-app-age-rating
- Apple, export compliance: https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance
- Apple, App Review guidelines: https://developer.apple.com/app-store/review/guidelines/
- Apple, account deletion: https://developer.apple.com/support/offering-account-deletion-in-your-app/

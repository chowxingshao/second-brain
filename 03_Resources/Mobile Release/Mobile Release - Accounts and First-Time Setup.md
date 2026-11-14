---
created: 2026-11-14
tags: [resource, mobile-release, google-play, app-store, accounts]
---

# Mobile Release - Accounts and First-Time Setup

Set up the developer accounts and app records before building a first release. Account type, legal name, package name and bundle ID affect what can be published later.

Related: [[Mobile Release]] · [[Mobile Release - Android by Hand]] · [[Mobile Release - iOS by Hand]] · [[Mobile Release - Through CI]] · [[Mobile Release - Store Listing and Policy Requirements]]

Last checked against official sources: 2026-11-14.

## Google Play developer account

1. Sign up with a Google Account, accept the Developer Distribution Agreement and pay the one-time **US$25** fee. The account holder must be at least 18.
2. Choose **personal** or **organization**. Use the legal entity that should appear publicly. Google requires organization accounts for certain regulated apps, including financial and health apps.
3. Complete identity and contact verification. Keep the verified contact email and phone working; account restrictions can remove apps from Play.
4. For an organization, obtain a D-U-N-S number before signup. Google says this can take up to 30 days. The name and address in the linked payments profile must match Dun & Bradstreet. Government bodies and unsupported regions can ask support about an alternative.
5. Check the developer profile shown publicly. Organizations show legal name and address plus developer email and phone; personal accounts show legal name, country and developer email, with an address shown when monetizing.

Account verification for distribution on certified Android devices has also begun rolling out. Play Console registers most existing Play apps automatically and registers a new package name when its app record is created. Check **Android developer verification** in Play Console if registration is flagged.

## New personal accounts

This gate applies to **personal Play developer accounts created after 13 November 2023**, before an app can go to production:

1. Verify access to a physical, non-rooted Android 10+ device using the Play Console mobile app and the task on the web console home page.
2. Finish app setup, then run a **closed test** with at least **12 testers opted in continuously for 14 days**. Internal testing can start earlier, but it does not replace the closed test.
3. Keep at least 12 testers opted in when applying for production access. A tester who opts out must start the 14 days again.
4. On the dashboard, apply for production access. Describe the test, tester engagement and feedback, changes made, and why the app is ready. Google says this review usually takes seven days or less, sometimes longer.

Open testing and production remain unavailable until access is granted. Organization accounts and older personal accounts do not have this particular gate.

## Create the Play app

- **Create app** in Play Console: app name, default language, app or game, free or paid, contact email and policy acknowledgements.
- Set the Android `applicationId` before uploading. The package name is unique and locks after the first upload; changing it later means creating a different app.
- Enroll in Play App Signing and create an upload key. Keep the existing upload key for an app already on Play. See [[Mobile Release - Android by Hand#Two keys, not one]].
- Fill **App content**, store listing, privacy policy and access details before a public track. See [[Mobile Release - Store Listing and Policy Requirements]].
- Upload the first Android App Bundle by hand before using the Google Play Developer API from CI. A service account cannot accept legal consents or create the first release for you.

## Apple Developer Program

- Join the **Apple Developer Program** to distribute on the App Store. Membership is **US$99 per year** or a local-currency equivalent. The Enterprise Program is for separate private distribution and does not provide App Store Connect access.
- Use an Apple Account with two-factor authentication. An individual or sole proprietor shows their legal personal name as seller. An organization shows its legal entity name and needs authority to sign for the entity, a work-domain email, a public working website and a D-U-N-S number.
- Apple says a new D-U-N-S number may take up to five business days, then up to two more business days to reach Apple. Allow for enrollment verification too.
- Only an organization's membership can add people to its Apple developer team. People invited by an individual member can use App Store Connect but are not members of that developer team.
- Keep membership current. When it expires, apps leave the store and new submissions stop; only the Account Holder can renew.

## Apple roles

| Work | Role to arrange |
| --- | --- |
| Sign agreements, renew membership, request App Store Connect API access | Account Holder |
| Create app records | Account Holder, Admin, App Manager; Developer or Marketing only with separate permission |
| Upload builds | Account Holder, Admin, App Manager, Developer |
| Submit an app for review or answer App Review | Account Holder, Admin, App Manager |
| Create team API keys | Account Holder or Admin |
| Manage distribution certificates and profiles | Account Holder, Admin, or App Manager with Certificates, Identifiers & Profiles access |

Check the current role matrix when granting access; App Store Connect access and developer-team signing access are different. For CI, the Account Holder requests API access and an Admin or Account Holder creates the team key. Back up the `.p8` at creation; Apple allows one download. See [[Mobile Release - Through CI#One-time setup: iOS]].

## Agreements and payments

- The Account Holder must accept the latest Apple legal agreement. An outstanding agreement can block new app records, uploads or access.
- Free apps need the program agreement accepted at enrollment. Paid apps and In-App Purchases also need the **Paid Apps Agreement**, plus tax and banking setup to receive payment.
- Declare EU Digital Services Act trader status, including when declaring non-trader status. The Account Holder or Admin handles it under **Business > Agreements > Compliance**; missing status affects EU availability and submissions.

## Create the App Store app

1. Register the explicit bundle ID and configure any capabilities needed by the app. The bundle ID in App Store Connect must match Xcode and cannot be changed after uploading a build.
2. In App Store Connect, create a **New App** record: platforms, name, primary language, bundle ID, SKU and user access. The SKU is internal and cannot be changed after creation.
3. Prepare the Apple Distribution certificate and App Store provisioning profile for hand-built or CI releases. Record which team and certificate own the app; keep signing assets out of git. See [[Mobile Release - iOS by Hand]].
4. Complete App Information, listing, privacy and review details. Choose countries or regions of availability. See [[Mobile Release - Store Listing and Policy Requirements]].
5. Upload a build, let it process, test in TestFlight, select the build on an App Store version and submit it for review.

## Easy to miss

- Picking a personal Play account for an app that Google requires to be published by an organization.
- Waiting until launch week to obtain a D-U-N-S number or complete identity verification.
- New personal Play account has testers, but not 12 continuously opted in for 14 days.
- Public developer email or phone no longer receives verification messages.
- First Play upload left to CI, which cannot perform it.
- App Store team has a Developer who can upload, but no App Manager who can submit for review.
- Apple agreement, membership, tax or banking task still pending.
- `.p8` API key was not backed up when generated.
- Package name or bundle ID differs between the store record and signed build.

## Sources

- Google, get started with Play Console: https://support.google.com/googleplay/android-developer/answer/6112435
- Google, required account information: https://support.google.com/googleplay/android-developer/answer/13628312
- Google, choose an account type: https://support.google.com/googleplay/android-developer/answer/13634885
- Google, device verification: https://support.google.com/googleplay/android-developer/answer/14316361
- Google, testing for new personal accounts: https://support.google.com/googleplay/android-developer/answer/14151465
- Google, create an app: https://support.google.com/googleplay/android-developer/answer/9859152
- Google, Android developer verification: https://developer.android.com/developer-verification/guides/google-play-console
- Google Play Developer API, getting started: https://developers.google.com/android-publisher/getting_started
- Apple, program enrollment: https://developer.apple.com/help/account/membership/program-enrollment/
- Apple, D-U-N-S number: https://developer.apple.com/help/account/membership/D-U-N-S/
- Apple, role permissions: https://developer.apple.com/help/app-store-connect/reference/account-management/role-permissions/
- Apple, agreements: https://developer.apple.com/help/app-store-connect/manage-agreements/sign-and-update-agreements
- Apple, EU trader status: https://developer.apple.com/help/app-store-connect/manage-compliance-information/manage-european-union-digital-services-act-trader-requirements/
- Apple, add a new app: https://developer.apple.com/help/app-store-connect/create-an-app-record/add-a-new-app
- Apple, membership renewal: https://developer.apple.com/support/renewal/

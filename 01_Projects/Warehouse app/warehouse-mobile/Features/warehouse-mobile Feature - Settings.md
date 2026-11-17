---
created: 2026-11-17
tags: [warehouse, warehouse-mobile, feature, settings]
status: active
---

# warehouse-mobile Feature - Settings

The profile and settings page, opened from the dashboard avatar. It shows who is signed in and the warehouse codes that drive other modules. It also holds device preferences: theme, language, which scanner Quick Add uses, and whether Stock Verification shows Auto Fill. Several items are placeholders.

Related: [[warehouse-mobile]] · [[warehouse-mobile Feature - Dashboard]] · [[warehouse-mobile Feature - Authentication]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Stock Verification]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [setting_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/setting/presentation/pages/setting_page.dart) · [user_profile_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/setting/presentation/pages/user_profile_page.dart) · [app_settings_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/providers/app_settings_provider.dart) · [user_preferences_storage.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/storage/user_preferences_storage.dart)

## Items

| Item | What it does | Stored in |
| --- | --- | --- |
| Dark / Light theme | Toggles theme | Shared preferences |
| User Profile | Read-only account details | — |
| Change Password | Opens the forgot-password flow with the signed-in email filled in | — |
| FAQs | Shows "FAQs coming soon." | — |
| Language | English, Bahasa Melayu, Simplified Chinese | Shared preferences |
| Handheld Barcode Scanner | On: Quick Add listens to the device's hardware scanner. Off: Quick Add opens the camera scanner | Shared preferences (`scannerInputMode`) |
| Stock Verification Auto Fill | Shows or hides the Auto Fill button on the verification Compare tab | Shared preferences |
| Push Notification | Flips a switch on screen and shows "Push notification settings coming soon." Nothing is saved or sent | — |

## User Profile fields

User Name, Email, Company, Bin Control, User Code, Company Code, Branch Code, Zone Code, Checked By and Issued By, all from the login response. **Checked By** is the Check By code that [[warehouse-api - Authentication and Tenant Sessions#Check By|the API stamps on claims]]. An account without one cannot claim picks, packing jobs or tracker stages. **Bin Control** decides how [[warehouse-mobile Feature - Stock Information|Stock Information]] lists stock.

## Gotchas

- Change Password reuses the forgot-password OTP flow; there is no "old password" step.
- The push-notification switch looks real but does nothing, and it resets when the page reopens.

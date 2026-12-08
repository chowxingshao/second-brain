---
created: 2026-11-17
tags: [warehouse, warehouse-mobile, feature, settings]
status: active
---

# warehouse-mobile Feature - Settings

The profile and settings page, opened from the dashboard avatar. It shows who is signed in and the warehouse codes that drive other modules. It also holds device preferences: theme, language, which scanner Quick Add uses, and three switches that turn on optional behaviour in Stock Verification and Picking. Several items are placeholders.

Related: [[warehouse-mobile]] · [[warehouse-mobile Feature - Dashboard]] · [[warehouse-mobile Feature - Authentication]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Stock Verification]] · [[warehouse-mobile Feature - Picking and Returns]]

Last checked against source: 2026-12-08 (mobile `2bff1be`, backend `f0db4dd`)

Source: [setting_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/setting/presentation/pages/setting_page.dart) · [user_profile_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/setting/presentation/pages/user_profile_page.dart) · [app_settings_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/providers/app_settings_provider.dart) · [user_preferences_storage.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/storage/user_preferences_storage.dart)

## Items

Every row in the list is a switch or a tap target. All switches and row icons share one colour (the theme primary for switches, secondary text for icons), so no row looks more important than the others; `test/setting_page_colours_test.dart` checks this in both themes.

| Item | What it does | Stored key (secure storage) |
| --- | --- | --- |
| Dark / Light Theme | Toggles theme | `theme_mode` |
| User Profile | Read-only account details | none |
| Change Password | Opens the forgot-password flow with the signed-in email filled in | none |
| FAQs | Shows "FAQs coming soon." | none |
| Language | English, Bahasa Melayu, Simplified Chinese. The picker sheet keeps its last language above the system navigation bar | `language_code` |
| Handheld Barcode Scanner | On: Quick Add listens to the device's hardware scanner. Off: Quick Add opens the camera scanner. Default off (camera) | `scanner_input_mode` (`camera` or `handheld`) |
| Group Related Documents | Offers grouping related documents when creating a Stock Verification. Applies to new imports. Default off. See [[warehouse-mobile Feature - Stock Verification]] | `sv_related_grouping_enabled` |
| Stock Verification Auto Fill | Shows or hides the Auto Fill button on the verification Compare tab. Default off. `SVCompareTab` is not mounted anywhere in the app, so the switch currently has no visible effect. See [[warehouse-mobile Feature - Stock Verification]] | `sv_auto_fill_enabled` |
| Multiple Bin Picking | On: a Stock Pick line can be taken from more than one bin. Off: each line is taken from its assigned bin. Default off. See [[warehouse-mobile Feature - Picking and Returns]] | `sp_multi_bin_enabled` |
| Push Notification | Flips a switch on screen and shows "Push notification settings coming soon." Nothing is saved or sent | none |

## Keys the code reads

`UserPreferencesStorage` holds exactly these six keys, all in secure storage, so they survive restarts but not a reinstall. `AppSettingsProvider` exposes the last four (`ScannerInputMode`, `svAutoFillEnabled`, `svRelatedGroupingEnabled`, `spMultiBinEnabled`); `ThemeProvider` and `LocaleProvider` read the first two.

| Key | Provider property | Read by |
| --- | --- | --- |
| `theme_mode` | `ThemeProvider` | Whole app |
| `language_code` | `LocaleProvider` | Whole app |
| `scanner_input_mode` | `AppSettingsProvider.isHandheld` | Picking Quick Add (see [[warehouse-mobile Feature - Scanner]], [[warehouse-mobile Feature - Picking and Returns]]) |
| `sv_auto_fill_enabled` | `svAutoFillEnabled` | `SVCompareTab` (unmounted) |
| `sv_related_grouping_enabled` | `svRelatedGroupingEnabled` | Stock Verification create form and document-scan import |
| `sp_multi_bin_enabled` | `spMultiBinEnabled` | Stock Pick edit page and My Pick details page |

Defaults: light theme, English, camera, every switch off. The four switches below Language show a success snackbar when changed; `clearAll()` exists on the storage class but nothing calls it, so signing out keeps these preferences.

## User Profile fields

User Name, Email, Company, Bin Control, User Code, Company Code, Branch Code, Zone Code, Checked By and Issued By, all from the login response. **Checked By** is the Check By code that [[warehouse-api - Authentication and Tenant Sessions#Check By|the API stamps on claims]]. An account without one cannot claim picks, packing jobs or tracker stages. **Bin Control** decides how [[warehouse-mobile Feature - Stock Information|Stock Information]] lists stock.

## Gotchas

- Change Password reuses the forgot-password OTP flow; there is no "old password" step.
- The push-notification switch looks real but does nothing, and it resets when the page reopens.

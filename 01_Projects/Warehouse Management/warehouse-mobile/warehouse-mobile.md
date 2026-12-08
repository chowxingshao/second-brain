---
created: 2026-11-16
status: active
tags: [warehouse, warehouse-mobile, flutter, repo]
---

# warehouse-mobile

The Flutter handheld app warehouse operators use for picking, returns, stock checks, verification, packing checks, stock movement, stock take, stage tracking and stock and document lookups. It is a client of [[warehouse-api]], which forwards login to [[Cloud Verification]]. Picking can split a line across several bins when the operator turns Multiple Bin Picking on. Claimed work is kept in SQLite so operators can keep scanning through weak Wi-Fi, then upload explicitly. It supports camera, OCR and hardware scanners, prints to Bluetooth thermal printers, and runs in English, Bahasa Melayu and Simplified Chinese. The app code is `WMA`.

Related: [[Warehouse Management]] · [[warehouse-api]] · [[Warehouse Management - Core Workflows]] · [[Warehouse Management - Integration Gaps]] · [[Flutter]] · [[Mobile Release]]

**Repository**: https://github.com/WeiYuanGreenStem/warehouse_application (vault name `warehouse-mobile`)

Last checked against source: 2026-12-08, commit `2bff1be` on `main` (2026-12-03). Feature notes whose code did not change since `15d7a74` keep their 2026-11-17 check. Written from the code. Nothing was built or run.

## At a glance

| | |
| --- | --- |
| Stack | Flutter (Dart `^3.12`), Provider, GetIt, `http`, sqflite, Firebase Messaging, ML Kit, `mobile_scanner` |
| Version | `2.3.1+41` |
| App id | `my.com.greenstem.warehouseApp` (Android and iOS) |
| Code size | About 75,000 lines in `lib/`, 15 feature folders |
| Tests | 68 test files; no CI |
| Release | By hand; `isLocal` must be flipped to `false` first |

## Notes

| Note | Covers |
| --- | --- |
| [[warehouse-mobile - Architecture]] | Slices, startup, networking and token rotation, SQLite schema, storage, notifications, theming, build |
| [[warehouse-mobile Feature - Authentication]] | Login steps, device id, app start, biometrics, password reset |
| [[warehouse-mobile Feature - Dashboard]] | Module list and codes |
| [[warehouse-mobile Feature - Picking and Returns]] | Claim, pick, optional multi-bin splits, Quick Add, reconcile, printing |
| [[warehouse-mobile Feature - Stock Check]] | Issued and self-generated checks |
| [[warehouse-mobile Feature - Stock Verification]] | Phone-built verification, one count list, optional grouping, review before upload, history, CHECK stage |
| [[warehouse-mobile Feature - Packing Check]] | VB6-created jobs checked by scanning a checklist |
| [[warehouse-mobile Feature - Stock Movement]] | In/out queue and history |
| [[warehouse-mobile Feature - Stock Take]] | Counts and in/out during a count |
| [[warehouse-mobile Feature - Progress Tracker]] | Scan-driven stage start and end |
| [[warehouse-mobile Feature - Stock Information]] | Stock by location and bin |
| [[warehouse-mobile Feature - Document Information]] | Any document by type and number |
| [[warehouse-mobile Feature - Scanner]] | Camera, OCR and hardware scanning |
| [[warehouse-mobile Feature - Bluetooth Printer]] | Thermal printing as images |
| [[warehouse-mobile Feature - Utility]] | Shared lookups, pickers, OCR-tolerant stock codes |
| [[warehouse-mobile Feature - Settings]] | Profile and device preferences |

## How to run

```bash
flutter pub get
flutter run
flutter test
dart run build_runner build --delete-conflicting-outputs   # after editing a JSON model
```

`lib/core/constants/api_config.dart` chooses the API: `isLocal = true` uses a developer tunnel URL, `false` the production API.

## Possible issues

Found by reading the code on 2026-11-17 and 2026-12-08. None was confirmed by running the app.

1. `isLocal = true` on `main`; a release built without flipping it talks to a developer machine.
2. Auto login never works (contract mismatch with the API), so a cold start after the access token expires needs a full login.
3. The plain password is kept in secure storage for "remember me" and biometric login.
4. Stock movement entries live only in memory and are lost on restart.
5. The phone calls `PUT /StockVerification/release`, which the API does not have.
6. Returns cannot be restored on another phone; there is no return `fetch-by-user`.
7. "Upload all" fails for an empty self-generated stock check.
8. Settings' push-notification switch and FAQs are placeholders.
9. Multi-bin picking splits are sent on upload, but the API drops them and deducts the whole quantity from the default bin.
10. The Stock Verification Auto Fill setting has no visible effect: `SVCompareTab` is mounted on no screen.

See [[Warehouse Management - Integration Gaps]] for the cross-repo list.

## Open questions

- Is the `dio`/`mqtt_client` dependency left for a planned feature (an MQTT verification invite exists on a branch)?
- Will Packing Check replace Stock Verification on sites that have both?
- Should the stock movement queue move to SQLite like Stock Take?

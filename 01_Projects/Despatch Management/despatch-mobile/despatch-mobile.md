---
created: 2026-11-14
status: active
tags: [despatch, despatch-mobile, flutter, repo]
---

# despatch-mobile

The Flutter app delivery drivers (dispatchers) use. A driver signs in through [[Cloud Verification]], picks up consignments at the warehouse by scanning their QR code, gets a suggested delivery order, starts each delivery with turn-by-turn navigation in their map app, and completes it with remarks and proof photos. While a delivery is on the way, the phone streams GPS: a durable trail to [[despatch-api]] and a live position over MQTT to [[despatch-web]]. App code `DPA`, in English, Malay and Chinese.

Related: [[Despatch Management]] · [[despatch-api]] · [[despatch-web]] · [[Despatch Management - End-to-End Delivery]] · [[Flutter]] · [[Mobile Release]]

**Repository**: https://github.com/greenstem-web/Despatch_Mobile (vault name `despatch-mobile`; default branch `master`)

Last checked against source: 2026-11-17, at commit `503b7f7` on `master` (the latest pushed commit). The local checkout has one more, unpushed commit, `5bff3be`, which raises Android `targetSdk` to 36. Written from the code. Nothing was built or run.

## At a glance

| | |
| --- | --- |
| Stack | Flutter 3.41.6, Riverpod 3, go_router, Dio, Drift, geolocator, mqtt_client, Firebase Messaging |
| Version | `3.4.0+15` |
| App id | `my.com.greenstem.despatch.despatchApp` |
| Size | About 25,000 lines in `lib/` (including generated localisation) |
| Tests | None, by agreement |
| CI | `release.yml` on `v*` tags; store uploads off until `ENABLE_STORE_UPLOAD` |
| Repo docs | `CLAUDE.md` and 14 topic docs in `docs/` |

## Notes

| Note | Covers |
| --- | --- |
| [[despatch-mobile - Architecture]] | Stack, layout, start-up, routes, networking and interceptors, session, push |
| [[despatch-mobile - Tracking and Sync]] | Tracking controller, breadcrumb queue and upload, MQTT live position, security |
| [[despatch-mobile - Configuration and Release]] | Flavors, env files, native pins, release pipeline, release blockers |
| [[despatch-mobile - UI and Theme]] | Theme tokens, shared widgets, screen composition |
| [[despatch-mobile Feature - Auth]] | Login steps, device id, start-up refresh, biometrics, sign-out |
| [[despatch-mobile Feature - Onboarding]] | Permissions and first-run setup |
| [[despatch-mobile Feature - Dashboard]] | Home tab: waiting, reserved, collected, stats |
| [[despatch-mobile Feature - Collect]] | QR or manual collect at the warehouse |
| [[despatch-mobile Feature - Dispatch]] | Reserve, optimize, confirm, start, navigate, complete |
| [[despatch-mobile Feature - History]] | Completed deliveries |
| [[despatch-mobile Feature - Profile]] | Driver card, status, photo, sign-out |

## How to run

```bash
flutter pub get
dart run build_runner build -d
flutter gen-l10n
flutter run -t lib/main_dev.dart
```

Create `.env.dev` from `.env.example` first. Firebase config files are committed; without them the app does not start.

## Possible issues

Found by reading the code on 2026-11-17. None was confirmed by running the app.

1. **MQTT credentials are bundled in the app** (from `.env`), the same values the website exposes. Anyone can publish or read every driver's position.
2. **No push handling:** the FCM token is sent at login, but the app has no message handlers, so return assignments do not refresh anything and force logout is not implemented.
3. **Sign-out does not call the API's logout,** so server and Cloud Verification sessions stay open.
4. **A CI release cannot build:** `.env.prod` is git-ignored and nothing in the workflow creates it.
5. iOS signing is blocked by hard-coded team settings in the Xcode project.
6. `targetSdk` 35 on GitHub; the fix to 36 is unpushed.
7. The driver can set any dispatcher status from Profile and skip the optimize rule.
8. The plain password stays on the phone for biometric re-login.
9. History loads every completed delivery at once.

## Open questions

- Should live positions go through the API (authenticated) instead of a shared broker account?
- Are push handlers planned, given the repository guide says the app relies on FCM?

---
created: 2026-11-13
status: active
tags: [gma, gma-mobile, flutter, mobile]
---

# gma-mobile

The Flutter staff app of [[Greenstem Management]]. The GitHub repo is `gma-mobile`; the local checkout folder and the paths inside these notes are `gma_mobile`. Notes in this folder are about this repo only.

Related: [[Greenstem Management]] · [[gma-api]] · [[gma-web]] · [[Flutter]]

**Repository**: https://github.com/greenstem-web/gma-mobile
**Local folder**: `../Greenstem Management/gma_mobile`, relative to the vault (not in git)

## Notes

- [[gma-mobile - Architecture]] - layers, networking, persistence, sessions
- [[gma-mobile - UI and Theme]] - theme tokens, widget catalogue, UI rules
- [[gma-mobile - Release]] - flavors, CI, signing, store release

**Features** (24): [[gma-mobile Feature - Activity|Activity]] · [[gma-mobile Feature - Announcements|Announcements]] · [[gma-mobile Feature - Attendance|Attendance]] · [[gma-mobile Feature - Auth|Auth]] · [[gma-mobile Feature - Calendar|Calendar]] · [[gma-mobile Feature - Chat|Chat]] · [[gma-mobile Feature - Dashboard|Dashboard]] · [[gma-mobile Feature - Department|Department]] · [[gma-mobile Feature - Events|Events]] · [[gma-mobile Feature - Forms|Forms]] · [[gma-mobile Feature - Handbook|Handbook]] · [[gma-mobile Feature - Identity|Identity]] · [[gma-mobile Feature - Leave|Leave]] · [[gma-mobile Feature - Media|Media]] · [[gma-mobile Feature - Moments|Moments]] · [[gma-mobile Feature - Notes|Notes]] · [[gma-mobile Feature - Notifications|Notifications]] · [[gma-mobile Feature - Office Location|Office Location]] · [[gma-mobile Feature - Payroll|Payroll]] · [[gma-mobile Feature - Profile|Profile]] · [[gma-mobile Feature - Public Holidays|Public Holidays]] · [[gma-mobile Feature - Reminders|Reminders]] · [[gma-mobile Feature - Tickets|Tickets]] · [[gma-mobile Feature - Work Schedule|Work Schedule]]

Shared with the other repos: [[GMA - Decisions]] · [[GMA - Glossary]] · [[GMA - Deployment and Release]] · [[GMA - Chat End-to-End Encryption]]

## Overview

**Stack**: Flutter 3.41.6. App version 2.2.6+66 as of 2026-11-11.

| Concern | Choice |
| --- | --- |
| State management | Riverpod with code generation |
| Dependency injection | GetIt for services, Riverpod for state |
| Routing | go_router with auth-aware redirects |
| Networking | Dio with interceptors behind a `BaseApi` abstraction |
| Models | Freezed and json_serializable |
| Local persistence | Drift (SQLite), shared_preferences, secure storage |
| Errors | Sealed `AppException` and `Result<T>`, no thrown errors |
| Logging | Talker |
| Config | `.env` per flavor: dev, staging, prod |
| Lints | very_good_analysis |

**Structure**: `lib/app` (router, shell), `lib/core` (config, network, storage,
session, logging), `lib/shared` (design system and reusable widgets),
`lib/features` (one folder per feature with data, domain and presentation
layers), `lib/l10n`.

**Features**: 23 slices, each mirroring a backend module: activity,
announcement, attendance, auth, calendar, chat, dashboard, department, event,
form, handbook, identity, leave, moment, note, notification, office_location,
payroll, profile, public_holiday, reminder, ticket, work_schedule. New features
start from `lib/features/_template/`.

**UI conventions**:

- Screens use `AppScaffold` with its standard padding.
- Primary actions live in the app bar. No floating action buttons.
- List rows are feature-specific `*_card` widgets on `AppCard`.
- Status and type pills are `AppChip`.
- Dialogs are centred with `AppDialogLayout`.

## Release

- Pushing a `v*` tag builds a signed Android AAB and APK and an iOS IPA, and
  creates a GitHub Release.
- Production builds must pass `-t lib/main_prod.dart`. A plain build uses the
  dev flavor.
- Bump `version:` in `pubspec.yaml` first. The build number must increase for
  every store upload.

## Repo facts

- Working branch `main`, 604 commits, 3 authors.
- Docs in `gma_mobile/docs/`, numbered 01 to 15.

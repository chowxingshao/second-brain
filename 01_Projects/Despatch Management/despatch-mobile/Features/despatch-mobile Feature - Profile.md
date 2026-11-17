---
created: 2026-11-17
tags: [despatch, despatch-mobile, feature, profile]
status: active
---

# despatch-mobile Feature - Profile

The Profile tab: the driver card, their own dispatcher status, profile photo, theme and language, and sign-out.

Related: [[despatch-mobile]] · [[despatch-mobile Feature - Auth]] · [[despatch-api Module - Dispatcher]] · [[despatch-api Module - Customer and User]] · [[despatch-mobile - UI and Theme]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [profile feature](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/profile) · [profile_controller.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/profile/presentation/controllers/profile_controller.dart)

## Items

| Item | Call | Notes |
| --- | --- | --- |
| Driver card | `GET /Dispatcher/token` | Name, email, contact, status |
| Status card | `PATCH /Dispatcher/update-status?status=` | Any status: Offline, Available, ReadyForDelivery, OutForDelivery, Busy |
| Profile photo | `POST /user/uploadProfileImage` (multipart `Image`) | Stored by Cloud Verification; the new URL arrives with the next login |
| Theme, language | — | Light/dark and English, Malay, Chinese |
| Sign out | — | Clears the local session only (see [[despatch-mobile Feature - Auth#Sign-out]]) |

## Gotchas

- The status card lets the driver set any status, including `ReadyForDelivery`, which skips the API’s “optimize before starting” rule (see [[despatch-api Module - Dispatcher#Status]]).

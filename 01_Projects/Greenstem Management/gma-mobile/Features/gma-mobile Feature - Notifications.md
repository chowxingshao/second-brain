---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Notifications

The `gma-mobile` side of the Notifications module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Notifications]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Notifications]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Notifications]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/notification/` plus the push machinery in `lib/core/notifications/`.

- **Transport**: FCM push only. The app does **not** use the SSE stream; new notifications arrive by push, and the feed (`GET /notifications`) is re-fetched or invalidated after a push or on pull-to-refresh. (Chat, by contrast, does use its own SSE stream while foregrounded.)
- **Screen**: `NotificationsScreen` with `NotificationCard` rows and `NotificationCardSkeleton` for loading. Entities: `AppNotification`, `NotificationAction`, `NotificationPriority`.
- **Actions**: `NotificationActionCatalog` maps `(type, action.key)` to the domain endpoint, method and body. `NotificationsRepository.runAction` executes it and always sends a JSON body (empty object if none), because domain endpoints fail on a missing body. On the card, destructive actions are always placed left of the affirmative one, and a "Done" chip replaces the buttons once resolved.
- **Resolution**: a `notification.resolved` push (`PushResolved`) clears the matching card's buttons in the loaded feed and invalidates the unread count, without a full re-fetch.
- **Token lifecycle**: `PushRegistrar` (keep-alive, watched from the app root) initialises push after sign-in, registers the token (`POST /notifications/devices`), re-registers on token rotation, and unregisters on logout. `currentPushPlatform()` is a free function so chat's E2EE device registration can read the platform without the push machinery.
- **Background isolate**: the FCM background handler runs with no DI, so it calls chat's background decryptor directly to decrypt incoming chat pushes. A documented exception to the inward-dependency rule.
- **Deep links**: tapped pushes route through `app/router/notification_deep_link.dart`. Leave links land on list screens, not per-request detail.
- Per the 2026-10-21 backend changelog, the mobile app posts device receipts.

## Open questions

- [docs/features/notification.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/notification.md) says there is "no `/notifications/stream` endpoint at all". The backend has one; the mobile app just does not call it. The doc wording is misleading.
- The mobile doc refers to "meeting RSVP" actions. Meetings merged into Events on 2026-11-03, so the catalog entries may be stale.
- Whether the mobile app uses `payload.collapseKey` as its local notification id, as the backend recommends, is not stated in the mobile docs.

## Source docs

- [docs/features/notification.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/notification.md) — mobile notification slice

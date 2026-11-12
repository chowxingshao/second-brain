---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Notifications

Notifications is the platform module that tells people something happened: an in-app feed with unread counts, a live SSE stream for the web portal, FCM push to phones and browsers, and transactional email over SMTP. Feature modules never talk to FCM or SMTP themselves; they call the shared `INotificationService` and `IEmailSender` ports, and this module fans each notification out to the right channels. Every signed-in user reads their own feed; Super-Admins also get ad-hoc send and push-delivery audit tools. The code module is `GMA.Modules.Notification` (singular since 2026-08-29); routes stay plural.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA - Auth and Security]] · [[GMA Module - Auth]] · [[GMA Module - Identity]] · [[GMA Module - Leave]] · [[GMA Module - Attendance]] · [[GMA Module - Announcements]] · [[GMA Module - Events]] · [[GMA Module - Reminders]] · [[GMA Module - Moments]] · [[GMA Module - Handbook]] · [[GMA Module - Chat]] · [[GMA Module - Dashboard]] · [[GMA Module - Media]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Slice (`Features/` unless noted) |
| --- | --- | --- |
| List my feed (cursor, `unreadOnly`, `scope`) | Signed-in user | `ListMyNotifications` |
| Unread count for the badge (optional `scope`) | Signed-in user | `GetUnreadCount` |
| Mark one read / mark all read | Signed-in user | `MarkNotificationRead`, `MarkAllNotificationsRead` |
| Register or unregister an FCM device token | Signed-in user | `RegisterDevice`, `UnregisterDevice` |
| Live feed over SSE | Signed-in user (web) | `StreamNotifications` |
| Report what happened to a push on the device | Signed-in user (device) | `RecordPushReceipt` |
| Send an ad-hoc notification to one user or broadcast to all devices | Super-Admin | `PushNotification` |
| Push-delivery audit trail, per-notification fan-out, receipts, batch timeline | Super-Admin | `ListPushDeliveries`, `GetNotificationDeliveries`, `ListPushReceipts`, `GetBatchTimeline` |
| Notify, broadcast, resolve on behalf of other modules | System | `NotificationService` (implements `INotificationService`) |
| Manage device tokens for Auth (register, scoped remove, remove all) | System | `UserDeviceService` (implements `IUserDeviceService`) |
| Send transactional email (invites, OTPs, password-changed) | System | `Email/SmtpEmailSender` (implements `IEmailSender`) |
| Daily clock-in and clock-out nudges | System | `Reminders/AttendanceReminderService` |
| Purge old outbox rows, dedup keys, deliveries and receipts | System | `Reminders/PushDeliveryRetentionService` |
| Unread-count tile on the Home dashboard | System | `NotificationsUnreadWidgetSource` (`notifications.unread`) |

## Domain rules

### One payload, three channels

- The **database feed row is the source of truth**. SSE and push are delivery on top of it.
- `INotificationService` has three verbs:
  - `NotifyAsync`: one recipient. Writes the feed row, emits SSE, queues push.
  - `BroadcastAsync`: org-wide push to every registered device, **no feed row**. Used by Announcements, Moments, Handbook and public events.
  - `ResolveAsync(subjectType, subjectId, outcome)`: marks every actionable notification for that subject as handled, across all recipients.
- Channels are chosen per request (`NotificationChannels`, `InApp | Push`). Chat messages use push only since 2026-07-28, so the chat itself is the record and the bell is not flooded.
- A request may scope push to one platform bucket (`PushPlatform`: `Web` or mobile). Auth uses this so the "signed out" push reaches only the platform that was re-signed-in (2026-08-22). The feed row is never scoped.

### What a notification carries

- `type`, `title`, `body`, `data` (flat key-value map; entity ids such as `leaveRequestId`).
- `priority`: `Normal` or `High`. High drives the client's prominent popup and FCM high priority.
- `deepLink`: a canonical relative app path such as `/leave/requests/{id}`, `/admin/leave/{id}`, `/events/{id}`, `/reminders/{id}`. Replaced the old `data.url` convention.
- `imageUrl` + `mediaKind` (`Image` or `Video`): a preview, the first image or a video's poster.
- `actions`: quick buttons `[{ key, label, kind }]`, where `kind` is `Default`, `Primary` or `Destructive`. The server never sends URLs; the client maps `(type, key)` to an existing endpoint.
- `subjectType` + `subjectId`: the entity an action acts on, used for resolution.
- `outcome` + `resolvedOn`: set once the action is handled (for example `approved`). Clients hide the buttons when `outcome` is set.
- `senderId`: the user who caused it, or `null` for system notifications. `senderName` and `senderProfilePictureUrl` are resolved on read through `IUserDirectory` and never stored on the row (since 2026-09-09).

### Actionable notifications

- Example: a leave submission notifies Super-Admins with Approve and Reject buttons, subject `leave-request`.
- When the request is approved, rejected or cancelled, Leave's domain-event handler calls `ResolveAsync`. That stamps `outcome`, emits the SSE `notification-resolved` event and sends a silent `notification.resolved` push, so the buttons clear on every device.
- Producers call the port from post-commit domain-event handlers and swallow failures. A notification problem never turns a committed business action into a 500.

### Durable push outbox (since 2026-10-29)

- Push is **queued, not sent inline**. In one `SaveChanges` the service writes the feed row, the dedup row and one `PushOutboxItem` per device. The device token is **snapshotted at enqueue**, so a sign-out push still reaches a token that Auth deletes right after.
- `PushDispatcher` (background service) claims due rows with a lease, sends through `IPushSender`, and writes one `PushDelivery` per attempt (`attempt` is 1-based).
- Transient and configuration failures retry with backoff 10 s, 1 min, 5 min, 15 min, 1 h, up to `Notifications:Outbox:MaxAttempts` (5). A permanent failure fails the row and prunes the dead token. A row past `ExpiresAt` becomes `Expired` unsent.
- Delivery is **at-least-once**. A missing device receipt never triggers a resend; the feed row already guarantees the content is not lost.
- Outbox settings: `Notifications:Outbox` with `PollSeconds` (5), `BatchSize` (500), `MaxAttempts` (5), `CompletedRetentionHours` (24).

### Dedup, collapse and TTL

- `DedupKey`: at most one notification per recipient and key. A repeat is dropped and recorded as `SuppressedDuplicate` (unique index on `dedup_keys`).
- `CollapseKey`: a duplicate that does reach a device replaces the tray item (Android `collapse_key`, iOS `apns-collapse-id`, Web `Topic`). It is echoed as `payload.collapseKey`; clients should use it as the local notification id or tag.
- `PushTimeToLive`: FCM TTL, `apns-expiration`, Web `TTL` and the outbox expiry.
- The attendance reminders use all three: keys `attendance.clockin` / `attendance.clockout`, TTL 10 and 30 minutes.

### Push transport

- FCM via FirebaseAdmin. Multicasts are chunked at 500 tokens. Without Firebase credentials, push is a logged no-op.
- Android and Web pushes are **data-only**, so the app or service worker builds the visible notification in every state.
- Since 2026-07-28, iOS visible pushes are sent as APNs **alerts** (`mutable-content: 1`, the `type` as category, image passed for a Notification Service Extension). Silent control messages such as `notification.resolved` stay `content-available`.
- Chat message pushes go out at High priority (2026-10-19) so backgrounded iPhones receive them on time.
- An expired or invalid APNs credential is classified `ConfigurationError` and no longer prunes valid iOS tokens.

### Device tokens

- `DevicePlatform`: `Android`, `Ios`, `Web`.
- One token per user per platform bucket, enforced at login by Auth through `IUserDeviceService` (clear that platform's token, then register).
- Disable user, password change and role change remove all of a user's tokens.

### Delivery observability

- `push_deliveries`: one append-only row per push attempt per device. Only a 12-character token prefix is stored, never the full token. Captures FCM message id, error code, APNs reason and status, latency.
- `PushDeliveryStatus`: `Accepted`, `TransientFailure`, `PermanentFailure`, `ConfigurationError`, `NoDevice`, `PushDisabled`, `TopicPublished` (reserved), `SuppressedConnected`, `SuppressedMuted`, `SuppressedDuplicate`, `Expired`.
- `push_receipts`: device-side confirmation. `PushReceiptStage`: `Received`, `Decrypted`, `DecryptFailed`, `Displayed`, `Tapped`. Every push carries a `batchId` that ties sends to receipts. A device can only file receipts for itself.
- Retention: deliveries and receipts purged after `Notifications:PushDeliveryRetentionDays` (default 30). Retention runs hourly and also clears finished outbox rows and old dedup keys.

### Workspace scope

- `scope=admin` returns only approval-queue items (those whose `deepLink` starts with `/admin/`); `scope=employee` returns everything else; no scope returns all. Derived from `deepLink`, no extra column.
- The dashboard tile uses the unscoped count.

### Attendance reminders

- `AttendanceReminderService` ticks once a minute and nudges each user from **their own** effective work schedule: clock-in 5 minutes before the expected start, clock-out right at the expected end.
- Clock-in skips anyone already clocked in, on full-day approved leave, on a public holiday, on a rest or off day, or on a flexi (required-hours) day.
- Clock-out targets only users with an open session.
- Half-day leave moves the expected boundary. Leave is checked live at fire time, so a same-morning approval takes effect.
- Since 2026-10-29 a wake-up a few milliseconds early can no longer fire the same minute twice. Two API instances on one database would still each send; run one host per database.

### SSE

- `GET /notifications/stream` emits named events `notification` (create, full payload with real JSON `actions` and `data`) and `notification-resolved` (`{ subjectType, subjectId, outcome, notificationIds }`).
- The browser `EventSource` cannot set headers, so the token may come as `?access_token=`.
- Fan-out is in-memory (`InMemoryNotificationStream`), so it works for a single API instance only. Scaling out needs a Redis backplane.
- Chosen over SignalR because notifications only flow server to client.

## API

Base route: `/api/v1/notifications`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/notifications?cursor=&limit=&unreadOnly=&scope=` | Signed-in | My feed |
| GET | `/notifications/unread-count?scope=` | Signed-in | `{ count }` |
| POST | `/notifications/{id}/read` | Signed-in | Mark one read, `204` |
| POST | `/notifications/read-all` | Signed-in | Mark all read, `204` |
| POST | `/notifications/devices` | Signed-in | `{ token, platform }` with `Android`, `Ios` or `Web`, `204` |
| DELETE | `/notifications/devices?token=` | Signed-in | Unregister, `204`, idempotent |
| GET | `/notifications/stream` | Signed-in | SSE live feed |
| POST | `/notifications/deliveries/receipt` | Signed-in | Device receipt for a push (`batchId`, stage, platform) |
| POST | `/notifications/push` | Super-Admin (`Notification.Manage`) | `{ recipientId?, type?, title, body, data? }`. With a recipient: feed + push; without: broadcast push |
| GET | `/notifications/deliveries` | Super-Admin | Cursor list of push attempts, filterable by recipient, notification, batch, status, platform, type, error code, APNs reason, date |
| GET | `/notifications/{id}/deliveries` | Super-Admin | Fan-out for one notification; `[]` means no push was attempted |
| GET | `/notifications/receipts` | Super-Admin | Cursor list of device receipts |
| GET | `/notifications/deliveries/{batchId}/timeline` | Super-Admin | Full lifecycle of one fan-out: fired, accepted or suppressed, received, decrypted, displayed, tapped |

Feed items: `{ id, type, title, body, data, priority, deepLink, imageUrl, mediaKind, actions, subjectType, subjectId, outcome, isRead, createdOn, senderId, senderName, senderProfilePictureUrl }`. In the REST feed and FCM data, `data` and `actions` are JSON **strings**; in SSE they are real JSON.

Notification types seen in the docs include `leave.submitted`, `leave.approved`, `leave.rejected`, `event.invited`, `event.cancelled`, `event.rescheduled`, `event.alert`, `reminder.due`, `reminder.assigned`, `handbook.content`, `chat.message`, `session.revoked` and `notification.resolved`.

## Data

Schema `notification` (renamed from `notifications` on 2026-08-29; tables kept their names), `NotificationDbContext`:

- `notifications`: the feed (`Notification` entity) with all fields above, `IsRead`, `SenderId`.
- `device_tokens`: FCM tokens per user and platform.
- `push_outbox`: queued pushes (`PushOutboxStatus`: `Pending`, `Sent`, `Failed`, `Expired`), token snapshot, lease, next attempt, expiry.
- `dedup_keys`: one row per recipient and dedup key (unique).
- `push_deliveries`: append-only send log, with `Attempt`. `DeviceTokenId` is deliberately not a foreign key, so pruning a token keeps the history.
- `push_receipts`: append-only device receipts.

Migrations mentioned in the changelog: `AddRichNotificationFields`, `AddPushDeliveryLog`, `AddPushReceiptLog`, `AddPushOutboxAndDedup`.

## Mobile

Slice `lib/features/notification/` plus the push machinery in `lib/core/notifications/`.

- **Transport**: FCM push only. The app does **not** use the SSE stream; new notifications arrive by push, and the feed (`GET /notifications`) is re-fetched or invalidated after a push or on pull-to-refresh. (Chat, by contrast, does use its own SSE stream while foregrounded.)
- **Screen**: `NotificationsScreen` with `NotificationCard` rows and `NotificationCardSkeleton` for loading. Entities: `AppNotification`, `NotificationAction`, `NotificationPriority`.
- **Actions**: `NotificationActionCatalog` maps `(type, action.key)` to the domain endpoint, method and body. `NotificationsRepository.runAction` executes it and always sends a JSON body (empty object if none), because domain endpoints fail on a missing body. On the card, destructive actions are always placed left of the affirmative one, and a "Done" chip replaces the buttons once resolved.
- **Resolution**: a `notification.resolved` push (`PushResolved`) clears the matching card's buttons in the loaded feed and invalidates the unread count, without a full re-fetch.
- **Token lifecycle**: `PushRegistrar` (keep-alive, watched from the app root) initialises push after sign-in, registers the token (`POST /notifications/devices`), re-registers on token rotation, and unregisters on logout. `currentPushPlatform()` is a free function so chat's E2EE device registration can read the platform without the push machinery.
- **Background isolate**: the FCM background handler runs with no DI, so it calls chat's background decryptor directly to decrypt incoming chat pushes. A documented exception to the inward-dependency rule.
- **Deep links**: tapped pushes route through `app/router/notification_deep_link.dart`. Leave links land on list screens, not per-request detail.
- Per the 2026-10-21 backend changelog, the mobile app posts device receipts.

## Status and gaps

- **Implemented.**
- SSE fan-out and the reminder loop are single-instance. Two API hosts on one database would double-send reminders and miss SSE events across hosts.
- Chat push suppression: connection is tracked per user, so a web chat tab could suppress a backgrounded phone. The `SuppressedConnected` rows exist to measure this; the 2026-10-22 changelog moved suppression to per-platform foreground presence.
- Leave submission alerts go to Super-Admins only (since 2026-07). Admins can still approve leave but are not notified.
- Recent changes:
  - 2026-10-29: durable push outbox with retry, dedup, collapse keys and TTL; reminder double-fire fixed.
  - 2026-10-21: device receipts, visible suppression, receipt and timeline admin views.
  - 2026-10-19: chat pushes at High priority.
  - 2026-09-09: `senderId` and server-side sender enrichment.
  - 2026-08-29: module, schema and policy renamed to singular.
  - 2026-08-22: platform-scoped push for `session.revoked`.
  - 2026-08-05: push delivery audit trail and APNs reason capture.
  - 2026-07-28: chat notifications push-only; iOS visible pushes as APNs alerts; schedule-driven attendance reminders.

## Open questions

- `04-modules.md` says FCM is "data-only on every platform". The 2026-07-28 changelog says iOS visible pushes are APNs alerts. Which matches `FirebasePushSender` today was not confirmed in source; the module doc is probably stale.
- `05-api-reference.md` names the admin policy `Notifications.Manage`; source uses `Notification.Manage` (renamed 2026-08-29).
- `05-api-reference.md` does not document `scope` on the feed and unread count, or the deliveries, receipts and timeline endpoints.
- `gma_mobile/docs/features/notification.md` says there is "no `/notifications/stream` endpoint at all". The backend has one; the mobile app just does not call it. The doc wording is misleading.
- The mobile doc refers to "meeting RSVP" actions. Meetings merged into Events on 2026-11-03, so the catalog entries may be stale.
- Whether the mobile app uses `payload.collapseKey` as its local notification id, as the backend recommends, is not stated in the mobile docs.

## Source docs

- `gma-api/docs/04-modules.md` — Notifications section
- `gma-api/docs/05-api-reference.md` — "Notifications" section
- `gma-api/docs/03-shared-kernel.md` — `INotificationService`, `IEmailSender` ports
- `gma-api/docs/01-overview.md` — platform module table
- `gma-api/docs/CHANGELOG.md` — entries dated 2026-10-29, 2026-10-21, 2026-10-19, 2026-09-09, 2026-08-29, 2026-08-22, 2026-08-05, 2026-07-28, 2026-07 (rich notifications)
- `gma-api/src/Modules/GMA.Modules.Notification/` — `NotificationService.cs`, `Features/`, `Domain/`, `Push/`, `Realtime/`, `Reminders/`, `NotificationPolicies.cs`, `Persistence/NotificationDbContext.cs`
- `gma_mobile/docs/features/notification.md` — mobile notification slice

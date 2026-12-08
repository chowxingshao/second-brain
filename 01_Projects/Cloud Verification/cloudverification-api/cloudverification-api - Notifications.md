---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/notifications.md
---

> [!info] Mirrored from [Docs/notifications.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/notifications.md) at `031578a`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Notifications, inbox and web push

Three related pieces:

- **Push to phones:** Firebase Cloud Messaging to the FCM tokens of mobile sessions (`UserSession.FcmToken`), sent by `POST /api/Notification/send`, by force-logout, and for new devices.
- **The web portal's inbox (the bell):** `InboxItem` rows per staff member and per company, read through `/api/inbox`.
- **Web push:** Firebase to browsers, through the `WebPushToken`s registered at `/api/web/push-tokens`, sent after the request by a background queue.

Every push is recorded in `Notification` (one row per send) and `PushDelivery` (one row per token, or per recipient without a device), readable through `GET /api/Notification/paged` and the `deliveries` endpoints.

```
 POST /api/Notification/send ───┐
 ForceLogoutService ────────────┼──► FirebaseNotificationService.SendAsync ──► Firebase ──► phones
 DeviceService (old admin app) ─┘          │
                                           └──► NotificationHistoryWriter ──► Notification, PushDelivery
                                                  (own DbContext scope, never throws)

 DeviceService.NotifyNewDevicesAsync
      └──► InboxPublisher.PublishAsync ──► InboxItem rows (the company + each active staff member)
                 └──► IPushQueue ──► PushQueueWorker ──► InboxPushSender ──► Firebase ──► browsers
                      (in process, 1000 items)            (WebPushToken through its live WebSession)

 NotificationRetentionService (daily) ──► RetentionPurge: old Notification, PushDelivery and InboxItem
                                          rows, and push tokens of ended sign-ins
```

## Firebase push

- `FirebaseInitializer.Initialize(configuration)` (static): no-op when `FirebaseApp.DefaultInstance` exists; otherwise `FirebaseApp.Create` with `GoogleCredential.FromFile(Firebase:ServiceAccountPath)`. Called from `Program.cs` after `Build()`; a failure is logged as an error and start-up continues (later sends fail per chunk and are recorded as `NotSent`).
- `INotificationService` → `FirebaseNotificationService` (Scoped). `SendAsync(tokens, title, body, data?, NotificationContext?)`:
  - recipients without a device → `PushDelivery` rows `NoDevice`;
  - blank tokens skipped; tokens not matching `^[a-zA-Z0-9_\-:]+$` → `InvalidToken`;
  - Android tag (`NotificationTag.Resolve`): `data["notification_tag"]`, else `"{action}:{document_no|documentNo}"`, written back into the data;
  - `SendEachForMulticastAsync` in chunks of 500; a chunk exception → all its tokens `NotSent`; per-token results `Accepted` / `PermanentFailure` (Unregistered, SenderIdMismatch, InvalidArgument) / `ConfigurationError` (ThirdPartyAuthError, logged as error) / `TransientFailure`;
  - `Webpush.FcmOptions.Link` only when `context.WebLink` is an absolute https URL;
  - `Unregistered`/`SenderIdMismatch` tokens become "dead tokens";
  - one summary log line; returns `NotificationResponseDto` with counts and `NotificationId`.
- `NotificationSources`: `api`, `force-logout`, `new-device-alert`, `device-pending`, `unspecified`.
- `NotificationHistoryWriter` (Scoped): saves the `Notification` + `PushDelivery` rows through a **new DI scope's** `ApplicationDbContext`; never throws (warning on failure, returns null id). Dead tokens: `UserSession.FcmToken` set to null with `ExecuteUpdate`, `WebPushToken` rows deleted with `ExecuteDelete`, `Staff.FcmToken` cleared through tracked entities (Staff is audited).
- `NotificationRetentionService` (hosted `BackgroundService`): waits 1 minute after start, then runs `IRetentionPurge.RunAsync(retentionDays, DateTime.Now)` every 24 hours (`PeriodicTimer`). `Notifications:RetentionDays` (appsettings 90, code default 90; ≤ 0 keeps history). Failures are warnings and retried next run.
- `RetentionPurge` (Scoped): deletes `Notification` (cascades to `PushDelivery`) and `InboxItem` older than the cutoff, and always `WebPushToken` rows whose sign-in has no live row. (Its class comment also mentions "expiry notices", which it does not purge.)

## Inbox and web push

- `IInboxPublisher` → `InboxPublisher` (Scoped). `PublishAsync(InboxMessage)`: in its own DI scope, loads active staff ids, writes one `InboxItem` per active staff (`RecipientKind.Staff`, link `StaffLink`) and one for the company (`RecipientKind.Company`, link `CompanyLink`), truncating title 200 / body 1000 / link 500; then enqueues push work capturing only the message and the id strings. Never throws (warning, returns 0).
- `InboxTypes.DevicePendingApproval = "device_pending_approval"` is the only type; published by `DeviceService.NotifyNewDevicesAsync` (staff link `/admin/devices?company=…&user=…`, company link `/company/devices?user=…`, source `device-pending`).
- `IInboxPushSender` → `InboxPushSender` (Scoped, runs on the queue): `IWebPushTokenRepository.GetTargetsAsync` finds tokens via the token's live `WebSession` row — staff targets are staff sign-ins with `CompanyCode == null`; company targets are any live sign-in whose `CompanyCode` is the company (a company account or staff viewing it). Two sends: staff (history without company) and company (history with company; a viewing staff member is recorded without email). `WebLink = WebPortalSettings.AbsoluteUrl(link)`; `data` adds `type` and `link`.
- `WebPortal:BaseUrl` (`Models/WebPortalSettings.cs`): not in `appsettings.json`; production's value is in `appsettings.Production.json`; unset → no absolute link (also no link in staff-invitation emails).
- `IPushQueue` → `PushQueue` (Singleton, registered as itself and as the interface): bounded `Channel<PushWork>` capacity 1000, single reader; `Enqueue` uses `TryWrite` and drops + warns when full. In-process: queued work is lost on shutdown.
- `PushQueueWorker` (hosted): runs each item sequentially in a new async DI scope; exceptions are warnings.
- `DeviceService.QueueOldAdminAppPush` also queues the old admin app push to active staff `FcmToken`s (source `new-device-alert`).

## Adding a push or inbox event

- Add a source name to `NotificationSources` and pass a `NotificationContext` (source, company, token → recipient) to `SendAsync`, so the history says who got what.
- For the web portal, publish an `InboxMessage` through `IInboxPublisher.PublishAsync` with a new `InboxTypes` value and portal paths (`/admin/…`, `/company/…`); `WebPortal:BaseUrl` makes them absolute for the browser.
- Work queued on `IPushQueue` runs later in its own DI scope: capture plain values only, never a `DbContext`, an entity or a scoped service.
- Never log full FCM tokens (`TruncateToken`); per-token results belong in `PushDelivery`.

## Background jobs

`NotificationRetentionService` and `PushQueueWorker` are hosted services. They run in every instance and count from process start, so their work must be idempotent. Tests call `IRetentionPurge.RunAsync` with a chosen "now".

## Known quirks

1. **Force-logout pushes pass no `NotificationContext`**, so their history rows have the source `unspecified` and no recipients.
2. **The push queue is in memory:** queued pushes are lost when the app pool recycles, and a full queue (1000 items) drops new work with a warning.
3. **`POST /api/Notification/send` is anonymous and has no company check** (kept on purpose for Despatch): anyone who knows a company code, an application code and user emails can push to those users' phones.
4. The comments of `RetentionPurge` and `NotificationRetentionService` mention "expiry notices", which no longer exist (`SubscriptionExpiryNotice` was dropped).

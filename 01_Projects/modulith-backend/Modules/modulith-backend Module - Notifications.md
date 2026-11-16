---
created: 2026-11-16
tags: [modulith-backend, backend, dotnet, module, notifications]
status: active
---

# modulith-backend Module - Notifications

The Notifications module sends every message the template produces. It consumes integration events (today only Auth's ten), turns each into a stored `Notification` with one `Delivery` per channel, and a background worker renders and sends them: **email** over SMTP (MailKit) and **in-app** (an inbox row plus a live SignalR push). It owns the code-defined catalog of notification types (12, all Auth security notices), the Scriban templates in `en`, `ms` and `zh-Hans`, per-type channel preferences, quiet hours, the inbox API, hub tickets, the `/hubs/notifications` hub and an admin view of deliveries with a retry. Auth sends no mail itself. Nothing in the module acts on its own initiative: no event, no notification.

Related: [[modulith-backend]] · [[modulith-backend - Architecture]] · [[modulith-backend - Events, Outbox and Jobs]] · [[modulith-backend - Data and Persistence]] · [[modulith-backend - Auth and Security]] · [[modulith-backend - Errors, Localization and Logging]] · [[modulith-backend Module - Auth]] · [[modulith-backend Module - Audit]] · [[modulith-backend Module - Sample]] · [[modulith-backend - Decisions]] · [[modulith-backend - Docker and Deployment]] · [[modulith-backend - Testing]] · [[Backend]]

Last checked against source: 2026-11-16 (commit `6f94b66`)

## What it does

| Use case | Who | Where |
| --- | --- | --- |
| Turn an Auth integration event into a notification and deliveries | System (Auth's outbox dispatch, in process) | `Application/AuthEvents/*Handler` → `NotificationScheduler` |
| Send due deliveries, retry, dead-letter, expire | System (`DeliveryBackgroundService`) | `Infrastructure/Deliveries/DeliveryDispatcher` |
| Read my inbox, unread count, mark read | Any signed-in user, own rows only | `Application/Inbox/*` |
| Get a ticket and open the live hub | Any signed-in user | `Application/HubTickets/Issue`, `Infrastructure/Hubs/` |
| Switch optional channels on or off per type | Any signed-in user | `Application/Preferences/Update` |
| Set quiet hours | Any signed-in user | `Application/Preferences/UpdateQuietHours` |
| List deliveries (destination masked) | `notifications.delivery.view` | `Application/Admin/Deliveries/List` |
| Put a dead-lettered delivery back in the queue | `notifications.delivery.retry` | `Application/Admin/Deliveries/Retry` |
| Delete old tickets, notifications and inbox rows | System (recurring jobs) | `Infrastructure/Retention/` |

One project only: `src/Modules/Notifications/TemplateName.Modules.Notifications`. There is **no `Notifications.Contracts` project**; no module references Notifications. It references `TemplateName.Modules.Auth.Contracts` (events, `IUserContactDirectory`), never `TemplateName.Modules.Auth`.

Host wiring (`Program.cs`): `AddNotificationsModule(configuration)` after `AddAuthModule`; `api.MapNotificationsEndpoints()` on `/api/v1`; `app.MapNotificationsHub()` at the root.

## How a notification flows

```
Auth domain event ─► Auth outbox dispatcher (polls 5 s)
   └─ Auth outbox handler publishes XxxIntegrationEvent (Id = outbox message id)
        └─ InProcessIntegrationEventPublisher runs each consumer in its own scope
             └─ Notifications consumer → NotificationScheduler.ScheduleAsync
                  inbox check → link check → contact lookup → snapshot → channels → due times
                  └─ one save: InboxMessages row + Notification + Deliveries (all Pending)
DeliveryBackgroundService (polls 5 s)
   └─ claim batch under lease → render (Scriban) → channel
        ├─ Email: SmtpEmailTransport (MailKit, new connection per message)
        └─ InApp: stage InAppNotifications row; after save, push "notificationReceived" over SignalR
```

Latency with defaults is about 10 seconds: two 5-second polls in a row (Auth outbox, then delivery worker).

Consumers only write rows (ADR 0018). Sending happens later, in the worker, so an SMTP outage never fails Auth's outbox.

## Endpoints

All user routes sit under `/api/v1/notifications`, tag `Notifications`. Each says `.RequireAuthorization()` explicitly, and a group filter returns a body-less 401 when the token has no user id. The user is always the token's `ICurrentUser.UserId`; a `userId` in the query or body is ignored.

| Method | Route | Who | What it does |
| --- | --- | --- | --- |
| GET | `/api/v1/notifications/inbox` | Signed-in | Caller's in-app notifications, cursor-paged on `(CreatedAt, Id)`. Query: `pageSize` (default 20, 1-100), `cursor`, `sort` (`createdAt` or `-createdAt` only, default `-createdAt`), `includeTotalCount`, `unreadOnly` (default false). Items `{ id, typeCode, category, title, body, createdAt, readAt }`. Dapper read. |
| GET | `/api/v1/notifications/inbox/unread-count` | Signed-in | `{ count, isCapped }`. Counts at most 1000 unread; exactly 1000 also reports `isCapped: true` (show "1000+"). |
| POST | `/api/v1/notifications/inbox/{id:guid}/read` | Signed-in, owner | 204, also when already read (first `ReadAt` kept). Another user's id and an unknown id both give 404 `notifications.notification_not_found`. |
| POST | `/api/v1/notifications/inbox/read-all` | Signed-in | 204. One `ExecuteUpdate` marks unread rows created at or before server `now`; later arrivals stay unread. |
| POST | `/api/v1/notifications/hub-tickets` | Signed-in; rate-limited | 200 `{ ticket, expiresAt }`. 43-char base64url single-use ticket, valid 30 s. `Cache-Control: no-store`. 429 `rate_limit.exceeded` beyond `TicketsPerMinute` per user. |
| GET | `/api/v1/notifications/preferences` | Signed-in | `{ types: [{ typeCode, category, channels: [{ channel, enabled, mandatory }] }] }` for every catalog type, ordered by code. Not paged. |
| PUT | `/api/v1/notifications/preferences` | Signed-in | Body `{ items: [{ typeCode, channel, enabled }] }`, 1-100 items, all three members required. All or nothing; returns the updated preferences. |
| GET | `/api/v1/notifications/preferences/quiet-hours` | Signed-in | `{ start, end, timeZone }`; times `"HH:mm"` or null; `timeZone` is the caller's Auth IANA zone or `UTC`. |
| PUT | `/api/v1/notifications/preferences/quiet-hours` | Signed-in | Body `{ start, end }` as `"HH:mm"`. Both null (or `{}`) clears. Returns the new state. |
| GET | `/api/v1/admin/notifications/deliveries` | `notifications.delivery.view` | Cursor-paged list, newest first. Filters `status` (`Pending`, `Sent`, `DeadLettered`, `Expired`), `channel` (`Email`, `InApp`), `typeCode`, `recipientUserId`. Destination masked (`a****@example.com`), never the real address. |
| POST | `/api/v1/admin/notifications/deliveries/{id:guid}/retry` | `notifications.delivery.retry` | 202, no body. Dead letter goes back to `Pending`, due now, `AttemptCount` 0. The worker sends it on its next poll. |
| WS | `/hubs/notifications` | JWT bearer header **or** hub ticket | SignalR hub, WebSockets only. Server event `notificationReceived`; clients can call nothing. Not in OpenAPI. |

Admin routes: 401 without a token, 403 without the permission.

### Permissions

Declared by `NotificationsPermissionSource` (module `notifications`), synced by the Auth seeder like every `IPermissionSource`. Both are `AdminDefault: true`: the `Admin` role gets them in the seeding run that first inserts them; `SuperAdmin` holds everything.

| Code | Allows |
| --- | --- |
| `notifications.delivery.view` | List deliveries with masked destination |
| `notifications.delivery.retry` | Retry a dead-lettered delivery |

Side effect: because `Admin` now holds these two, an actor must also hold them to assign the `Admin` role (`auth.permission_grant_not_allowed` otherwise). See [[modulith-backend Module - Auth]].

## Domain

### Entities and fields

| Entity | Table | Fields | Rules |
| --- | --- | --- | --- |
| `Notification` (aggregate root) | `notify.Notifications` | `Id` (sequential GUID), `TypeCode` (≤100), `RecipientUserId`, `Priority`, `Culture` (≤16, snapshotted), `Data` (JSON of non-secret variables, keys sorted), `ProtectedData` (JSON of secret name → `ISecretProtector` ciphertext, or null), `CorrelationId` (trace id, cut to 32), `SourceMessageId` (integration event id), `CreatedAt`, `ExpiresAt` | Unique `(SourceMessageId, TypeCode, RecipientUserId)`. At most one delivery per channel. An email delivery needs one plain valid address. |
| `Delivery` | `notify.Deliveries` | `NotificationId` (FK, cascade), `Channel`, `Destination` (≤320, null for in-app), `Status`, `AttemptCount`, `NextAttemptAt`, `LockedUntil` (lease), `LastError` (reason code, ≤200), `RenderedSubject` (≤300), `CreatedAt`, `SentAt`, `DeadLetteredAt`, `ExpiresAt` (copied from the notification) | `LockedUntil` **and** `Status` are EF concurrency tokens. |
| `InAppNotification` | `notify.InAppNotifications` | `Id` = **the delivery id**, `UserId`, `NotificationId`, `TypeCode`, `Category`, `Title` (≤200), `Body` (≤2000), `CreatedAt`, `ReadAt` | Key = delivery id, so a retried delivery cannot insert a second row. No FKs. |
| `UserPreference` | `notify.UserPreferences` | key `(UserId, TypeCode, Channel)`, `IsEnabled`, `UpdatedAt` | Row exists only when it differs from the default (always an "off" row in practice). |
| `UserNotificationProfile` | `notify.UserSettings` | key `UserId`, `QuietHoursStart`, `QuietHoursEnd` (nullable `time`), `UpdatedAt`, `RowVersion` | Created on the first window; clearing keeps the row with nulls. |
| `HubTicket` | `notify.HubTickets` | key `TokenHash` (SHA-256, `varbinary(32)`), `UserId`, `CreatedAt`, `ExpiresAt`, `ConsumedAt` | The ticket itself is never stored. |
| `InboxMessage` (building block) | `notify.InboxMessages` | key `(MessageId, Consumer ≤400)`, `ProcessedAt` | Makes consumers idempotent. |

Text from outside is cut to its column by `BoundedText.Cut`, never half a surrogate pair. Timestamps are UTC `datetime2(3)`. Enums are `tinyint` and must never be renumbered.

### Enums

| Enum | Values |
| --- | --- |
| `NotificationChannel` | `Email = 1`, `InApp = 2` |
| `NotificationCategory` | `Security = 1`, `Account = 2`, `System = 3` (only `Security` is used today) |
| `NotificationPriority` | `Low = 1`, `Normal = 2`, `High = 3`, `Critical = 4` (only `Critical` is used today) |
| `DeliveryStatus` | `Pending = 0`, `Sent = 1`, `DeadLettered = 2`, `Expired = 3` |

### Delivery statuses

| From | Transition | To | When |
| --- | --- | --- | --- |
| (new) | `AddDelivery` | `Pending` | Scheduler creates it, due now or at quiet-hours end |
| `Pending` | `MarkSent` | `Sent` (final) | Channel accepted; `SentAt`, `RenderedSubject` set |
| `Pending` | `ScheduleRetry` | `Pending` | Transient failure with attempts left; `NextAttemptAt` from the backoff, `LastError` = code |
| `Pending` | `DeadLetter` | `DeadLettered` | Permanent failure, or last attempt failed |
| `Pending` | `Expire` | `Expired` (final) | `now >= ExpiresAt` at claim time; never rendered |
| `DeadLettered` | `Retry` (admin) | `Pending` | Only before `ExpiresAt`; resets attempts, error, lease |

Every transition except `Retry` throws `InvalidOperationException` unless the delivery is `Pending`. The worker counts attempts at claim time, so transitions never count attempts.

## Notification types (the catalog)

Types are declared in code by `INotificationTypeSource` implementations (D7, no table). `NotificationCatalog` (singleton) reads all registered sources; `NotificationCatalogStartupCheck` validates them at host start, so a bad declaration stops the host.

Catalog rules:

- Code matches `^[a-z]+\.[a-z_]+\z`, at most 100 chars, unique across all sources.
- At least one default channel; every mandatory channel must be a default channel.
- Variable names match `^[a-z][a-z0-9_]*\z`; no name is both a variable and a secret variable.
- `IsConfigurable` = some default channel is not mandatory.

`AuthNotificationTypeSource` declares 12 types. **All are `Security`, `Critical` (ignore quiet hours), with mandatory email.** `display_name` is in every type.

| Code | Source event | Channels | Variables | Secret |
| --- | --- | --- | --- | --- |
| `auth.email_verification` | `EmailVerificationRequested` | Email | `display_name`, `expires_in_minutes` | `action_url` |
| `auth.password_reset` | `PasswordResetRequested` (`SelfService`) | Email | same | `action_url` |
| `auth.password_reset_required` | `PasswordResetRequested` (`ForcedByAdmin`) | Email | same | `action_url` |
| `auth.account_created` | `PasswordResetRequested` (`CreatedByAdmin`) | Email | same | `action_url` |
| `auth.registration_attempted` | `RegistrationAttempted` | Email | `display_name` | none |
| `auth.password_changed` | `PasswordChanged` | Email + optional InApp | `display_name`, `occurred_at`, `time_zone` | none |
| `auth.account_locked` | `UserLockedOut` | Email | `display_name`, `locked_until`, `time_zone` | none |
| `auth.token_reuse_detected` | `RefreshTokenReuseDetected` | Email + optional InApp | `display_name`, `occurred_at`, `time_zone` | none |
| `auth.mfa_changed` | `MfaChanged` | Email | `display_name`, `change`, `occurred_at`, `time_zone` | none |
| `auth.new_device_login` | `NewDeviceSignedIn` | Email | `display_name`, `occurred_at`, `time_zone`, `ip_address` | none |
| `auth.external_login_linked` | `ExternalLoginLinked` | Email + optional InApp | `display_name`, `provider`, `occurred_at`, `time_zone` | none |
| `auth.external_login_unlinked` | `ExternalLoginUnlinked` | Email + optional InApp | `display_name`, `provider`, `occurred_at`, `time_zone` | none |

Only the in-app copies of those four types can be switched off. Everything else in the preferences API is read-only.

## Integration events consumed

One `internal sealed IIntegrationEventHandler<T>` per event in `Application/AuthEvents/`. Inbox consumer name = handler's full type name. Values are formatted by the consumer because templates have no functions: `expires_in_minutes` = minutes to `ExpiresAt`, rounded up, min 1; `occurred_at` / `locked_until` = `yyyy-MM-dd HH:mm` in the recipient's zone; `time_zone` = recipient's IANA id or `UTC`.

| Event (`Auth.Contracts`) | Handler | Type | Notes |
| --- | --- | --- | --- |
| `EmailVerificationRequestedIntegrationEvent` | `EmailVerificationRequestedIntegrationEventHandler` | `auth.email_verification` | Email to the event's `Email` (address the link was issued for); expires with the link |
| `PasswordResetRequestedIntegrationEvent` | `PasswordResetRequestedIntegrationEventHandler` | by `Reason` (three types) | Unknown reason throws |
| `RegistrationAttemptedIntegrationEvent` | `RegistrationAttemptedIntegrationEventHandler` | `auth.registration_attempted` | Email to account owner's current address |
| `PasswordChangedIntegrationEvent` | `PasswordChangedIntegrationEventHandler` | `auth.password_changed` | |
| `UserLockedOutIntegrationEvent` | `UserLockedOutIntegrationEventHandler` | `auth.account_locked` | `locked_until` from `LockoutEnd` |
| `RefreshTokenReuseDetectedIntegrationEvent` | `RefreshTokenReuseDetectedIntegrationEventHandler` | `auth.token_reuse_detected` | |
| `MfaChangedIntegrationEvent` | `MfaChangedIntegrationEventHandler` | `auth.mfa_changed` | `change` ∈ `enabled`, `disabled`, `recovery_codes_regenerated`, `reset_by_admin`, `recovery_code_used`; unknown kind throws |
| `NewDeviceSignedInIntegrationEvent` | `NewDeviceSignedInIntegrationEventHandler` | `auth.new_device_login` | `ip_address` empty when unknown; no device name or user agent |
| `ExternalLoginLinkedIntegrationEvent` | `ExternalLoginLinkedIntegrationEventHandler` | `auth.external_login_linked` | `provider` = `ProviderDisplayName` |
| `ExternalLoginUnlinkedIntegrationEvent` | `ExternalLoginUnlinkedIntegrationEventHandler` | `auth.external_login_unlinked` | same |

The module publishes no events and has **no outbox**.

### The inbox (ADR 0018)

- Auth's outbox handler builds the integration event with `Id` = the outbox message id, so a retry republishes the same id.
- `InProcessIntegrationEventPublisher` runs every consumer, each in its own DI scope. One failing consumer fails the publishing handler; Auth's outbox retries it, and consumers that already succeeded find their inbox row and return.
- The scheduler checks `IInbox.HasProcessedAsync`, stages rows, calls `Record`, and saves once with `SaveChangesUnlessInboxDuplicateAsync`. A concurrent duplicate loses on `PK_InboxMessages` and returns `AlreadyProcessed`, never an exception. A violation of any other unique key still throws.
- Events that create nothing (unknown recipient, refused link, no channel left) are still recorded, so they are never retried.
- Inbox rows are deleted by `NotificationsInboxCleanup` after `Retention:Inbox` (7 days, building-block setting). That window must outlast Auth's outbox retries (`Outbox:MaxAttempts`) or the host refuses to start (ADR 0028).

## Scheduling rules (`NotificationScheduler`)

In order:

1. Unknown type code, or protected variables not exactly the type's secrets → `InvalidOperationException` (programming error).
2. Already processed → `AlreadyProcessed`, nothing written.
3. Each protected value is decrypted **in memory only** and must be an absolute `http`/`https` URL with a host, no user info, ≤2048 chars. Otherwise the event is recorded and returns `Refused`; a Warning logs event id, type and a fixed reason (`undecryptable` or `unsafe_url`).
4. `IUserContactDirectory.FindAsync` once. Unknown or deleted user → recorded, `RecipientNotFound`. Suspended users are still returned (security notices reach them).
5. Snapshot culture (`RecipientCulture`: walks the locale's parents to `en`, `ms` or `zh-Hans`, else `en`; never `CurrentUICulture`) and variables (request + `display_name` + contact callback). They must exactly equal the declared variables, or throw.
6. Channels = default channels minus the user's "off" rows (read only for configurable types); mandatory always kept. Email destination = `EmailOverride` (link types) or the contact's current email; an invalid address skips the email with a Warning. Nothing left → recorded, `NothingToDeliver`.
7. Due time: now, except **email of a non-`Critical` type** inside quiet hours → end of the window in the recipient's zone (DST gaps and overlaps handled). In-app never deferred. Evaluated once at creation.
8. Save inbox row + notification + deliveries in one transaction; `notifications.created` counter +1.

## Delivery worker

`DeliveryBackgroundService` runs the singleton `DeliveryDispatcher` while `Notifications:Delivery:Enabled`. It drains (a full batch is followed at once by another), then waits `PollingInterval` (5 s). A failed poll logs Error and the next poll retries. Several instances can run at once.

**Claim.** One SQL statement: `UPDATE` over `SELECT TOP (@BatchSize) ... WITH (UPDLOCK, READPAST, ROWLOCK) WHERE Status = 0 AND NextAttemptAt <= @Now AND (LockedUntil IS NULL OR LockedUntil < @Now) ORDER BY NextAttemptAt`, setting `LockedUntil = now + LeaseDuration` and `AttemptCount + 1`. No transaction is held while sending. Served by the filtered index `IX_Deliveries_Status_NextAttemptAt` (`[Status] = 0`).

**Per delivery, own DI scope:**

- No longer pending under this lease → skip (lost lease).
- `ExpiresAt` passed → `Expired`, not rendered.
- `AttemptCount > MaxAttempts` (earlier attempts died mid-send) → dead-lettered `attempts_exhausted`, no send.
- Otherwise read `Data`; for **email only** decrypt `ProtectedData` in memory; render in the snapshotted culture; call the channel.
- Save the outcome (plus any in-app row) in one save guarded by the lease. On `DbUpdateConcurrencyException` the lease was lost and the other owner's outcome stands.
- After a successful save, run `DeliverySaveCallbacks` (the live push).

**Lease safety margin** = `LeaseDuration / 5`, at least 30 s, at most half the lease (1 min with the default 5 min). With less lease left, the worker starts nothing more and **releases** the unstarted rest of the batch in one `UPDATE` (clears the lease, gives the attempt back), so the next poll takes them at once. The same release happens on shutdown. An outcome the channel already gave is saved even during shutdown, with a 30 s ceiling; the release has a 10 s ceiling.

**Retry backoff** (`DeliveryRetryPolicy`), with default `MaxAttempts` 5:

| Failed attempt | Next attempt |
| --- | --- |
| 1 | +1 min |
| 2 | +5 min |
| 3 | +15 min |
| 4 | +1 h |
| 5 | dead-lettered |

So a failing delivery is tried at +0, +1, +6, +21 and +81 minutes. The policy's 6-hour step only applies if `MaxAttempts` is raised above 5.

**Reason codes in `LastError`** (lowercase, digits, underscores, ≤50; anything else is stored as `unknown`):

| Failure | Code | Outcome |
| --- | --- | --- |
| SMTP 5xx refusing the **recipient** | `smtp_550`, `smtp_553`, ... | dead-lettered at once |
| Address does not parse | `invalid_address` | dead-lettered at once |
| Any other SMTP reply (4xx, refused **sender**, refused message) | `smtp_{code}` | retried |
| Timeout / socket error / broken SMTP conversation | `timeout` / `connection_failed` / `smtp_error` | retried |
| Anything else (TLS, auth) | exception type in snake case, e.g. `ssl_handshake_exception` | retried |
| Channel threw | `channel_error` | retried |
| Missing/broken template, unknown type, unreadable data | `render_failed` | dead-lettered at once |
| No channel registered | `channel_unavailable` | dead-lettered at once |
| Claimed past `MaxAttempts` | `attempts_exhausted` | dead-lettered, not sent |

Guarantees: **email is at least once** (a crash after the server accepted, or a lost lease, can send twice); **in-app is exactly once** (the row's key is the delivery id; a duplicate-key save is resolved as `Sent` without a second row).

## Channels

| Channel | Status | Implementation |
| --- | --- | --- |
| Email | Built | `EmailChannel` → `SmtpEmailTransport` (MailKit `SmtpClient`, fresh connection per message, STARTTLS when `UseTls`, authenticates only when `Username` set). Locally Mailpit from `docker-compose.yml` (SMTP `127.0.0.1:1025`, UI `localhost:8025`). |
| In-app | Built | `InAppChannel` stages the `InAppNotifications` row; after the save, `SignalRInAppNotificationPusher` sends `notificationReceived` to `Clients.User(userId)`. Push is best effort, bounded to 5 s, failures logged at Warning and ignored. The inbox is the source of truth. |
| Push (FCM/APNs), SMS, webhooks | Not built | Listed as not built (D17): planned as their own plan, each behind an `Enabled` setting. |

Adding a channel: implement `INotificationChannel` (internal, scoped), add an enum value to `NotificationChannel` (never renumber), register it, add templates for its parts in `EmbeddedTemplateStore.PartsOf`. A channel reports expected failures as `ChannelSendResult.Transient/Permanent(code)`, never as exceptions, and never logs an address, link or body.

## Templates (ADR 0019)

Scriban files embedded as resources in the assembly of the type's source (`<EmbeddedResource Include="Templates\**\*.scriban" />` in the csproj).

| Channel | Files | Rendered as |
| --- | --- | --- |
| Email | `Templates/Email/{type}.{culture}.subject.scriban`, `.text.scriban`, `.html.scriban` | subject, plain text, HTML inside `_layout.{culture}.html.scriban` |
| In-app | `Templates/InApp/{type}.{culture}.title.scriban`, `.body.scriban` | title, body (plain text) |

Today: 108 email parts (12 types × 3 cultures × 3 parts) + 24 in-app parts (4 types × 3 × 2) + 3 layouts.

Rendering rules:

- Templates see only strings: the supplied variables plus `product_name` (from config; reserved). No built-in functions, no `include`, no template loader, no .NET members, `StrictVariables`, loop limit 1,000, recursion 20, output 200,000 chars, invariant culture.
- In `html` parts every value is HTML-encoded before it enters the model. Put values only in element text or **quoted** attributes.
- Subjects and in-app titles become one line, max 300 chars.
- A template's own variables must be `$` locals; `this` is always refused (it would expose secrets).
- Lookup falls back to `en` when the culture's part is missing; a part that exists but does not parse is an error.
- Any failure is a `TemplateRenderException` (never quotes a value) → delivery dead-lettered `render_failed`.
- Secret variables may appear only in email `text` and `html` parts.
- `ms` and `zh-Hans` texts (templates, layouts, error messages) are **drafts** awaiting native review.

### Adding a template

1. Declare the type and its variables in an `INotificationTypeSource`.
2. Add every part for every default channel in `en`, `ms` and `zh-Hans` under `Templates/` of the same project (a project other than this module needs the `EmbeddedResource` line).
3. Use the same placeholders in every culture; keep secrets out of subjects and in-app parts.
4. Run the unit tests. `TemplateCompletenessTests` fails on a missing part, a placeholder mismatch across cultures, an undeclared variable, a secret in the wrong part, or an orphan template file.

## Secrets in events (ADR 0020)

- Auth builds the single-use link (from `Auth:Links`) and publishes it re-encrypted with the shared `ISecretProtector` (Data Protection purpose `TemplateName.Secrets.v1`) as `ProtectedActionUrl`.
- Notifications stores that ciphertext unchanged in `Notifications.ProtectedData`.
- Plaintext exists only in memory at two points: the scheduler's URL check, and the worker's email render.
- Never in a subject, an in-app text, a log, a metric tag or `LastError`. Records that may hold a secret or address override `PrintMembers` so `ToString` shows ids only.
- Consequence: the Data Protection key ring in `auth.DataProtectionKeys` also protects pending links in `notify.*`. It must be encrypted at rest before production (production checklist item; see [[modulith-backend - Auth and Security]]).

## Hub and tickets (ADR 0021)

Why tickets: a browser WebSocket cannot send headers, so SignalR's JS client puts the credential in `?access_token=`. A JWT there would leak into proxy logs and be valid for the whole API for 10 minutes.

- `POST /api/v1/notifications/hub-tickets` returns a 32-byte random ticket (base64url, 43 chars). Only its SHA-256 is stored. Lifetime `TicketLifetime` (30 s).
- The `HubTicket` scheme reads tickets **only** on `/hubs/notifications` and below: from `access_token`, else `Authorization: Bearer`. Consumption is one `UPDATE ... OUTPUT inserted.UserId WHERE ConsumedAt IS NULL AND ExpiresAt > @now`, so two racing requests cannot both win.
- Success gives a principal with only `sub`, expiring after `ConnectionLifetime` (10 min). The hub closes the connection then (`CloseOnAuthenticationExpiration`); the client reconnects with fresh tickets.
- The hub also accepts the normal JWT, but **only in the `Authorization` header**. A JWT in the query string is refused.
- A connection is two requests (negotiate + WebSocket), so it needs **two tickets**. The client's token factory must fetch a new ticket on every call; a cached value fails with 401. With `skipNegotiation: true` + WebSockets transport it is one request, one ticket.
- WebSockets only. Stateful reconnect off. No `Origin` check (the hub accepts no cookie, so there is nothing for a hostile page to ride on).
- Rate limit: `TicketsPerMinute` (30) per user per minute, fixed window, partition `user:{sub}`. In memory per instance by default; shared through Redis with `Caching:Provider = redis`.
- Multi-instance: without Redis a push reaches only connections on the instance that delivered it. With Redis the SignalR backplane carries it everywhere. Tickets live in SQL, so negotiate and WebSocket may hit different instances.
- `access_token` values are masked in Serilog events and the `url.query` trace tag.

## Preferences and quiet hours

Preferences:

- Default is **on** for every channel a type uses. A row is stored only for "off".
- `PUT` validates every item first, in order; the first invalid item answers the request and nothing is stored. The last duplicate for the same type and channel wins.
- Switching on deletes the row; switching on a mandatory channel is a no-op (200).
- Concurrent updates by the same user are retried by `ConflictRetry` (3 attempts; the last saves plainly, so a remaining conflict is 409 `concurrency.conflict`).
- Changes affect deliveries created afterwards only.

Quiet hours:

- A daily window `[start, end)` in the user's **Auth** time zone (changed through `PUT /api/v1/auth/me`, read-only here). `end < start` crosses midnight.
- Defers **email** of **non-`Critical`** types only. In-app is never deferred.
- `"HH:mm"` only (`HourMinuteJsonConverter`); `"24:00"`, `"7"`, `"07:00:00"` → 400 `request.malformed`.
- One null, or equal times → 400 `notifications.invalid_quiet_hours`.
- `RowVersion` on the profile; conflicts retried like preferences.

## Configuration

From the options classes and `appsettings.json` (they agree). All sections are validated on start.

| Key | Default | Range / notes |
| --- | --- | --- |
| `Notifications:Templates:ProductName` | `TemplateName` | Required, ≤100. `{{ product_name }}` and the email footer |
| `Notifications:Email:Host` | `localhost` | Required. Default = Mailpit |
| `Notifications:Email:Port` | `1025` | 1-65535 |
| `Notifications:Email:UseTls` | `false` | STARTTLS. Must be `true` when `Username` is set, unless `Host` is loopback |
| `Notifications:Email:Username` | empty | User secrets or env only. Empty = no SMTP auth |
| `Notifications:Email:Password` | empty | User secrets or env only |
| `Notifications:Email:From` | `no-reply@localhost.test` | Must be a valid address |
| `Notifications:Email:FromName` | `TemplateName` | ≤100 |
| `Notifications:Email:Timeout` | `00:00:30` | 1 s - 5 min, per connect and per send |
| `Notifications:Delivery:Enabled` | `true` | Integration tests set `false` and dispatch by hand |
| `Notifications:Delivery:PollingInterval` | `00:00:05` | 1 s - 1 h |
| `Notifications:Delivery:BatchSize` | `10` | 1-100 |
| `Notifications:Delivery:MaxAttempts` | `5` | 1-10 |
| `Notifications:Delivery:LeaseDuration` | `00:05:00` | 30 s - 1 h. Keep above the slowest batch |
| `Notifications:Hub:TicketLifetime` | `00:00:30` | 5 s - 5 min |
| `Notifications:Hub:ConnectionLifetime` | `00:10:00` | 1 min - 1 h |
| `Notifications:Hub:TicketsPerMinute` | `30` | 1-1000 |
| `Notifications:Retention:HubTickets` | `01:00:00` | After `ExpiresAt`. Zero/empty = off; negative refused at start. **Not in `appsettings.json`** |
| `Notifications:Retention:Notifications` | `180.00:00:00` | After `CreatedAt`. Not in `appsettings.json` |
| `Notifications:Retention:InAppNotifications` | `180.00:00:00` | After `CreatedAt`. Not in `appsettings.json` |

Building-block settings that matter here: `Retention:Inbox` (7 days), `Retention:BatchSize` (1000), `Jobs:MaxBatchesPerRun` (100), `Jobs:{JobName}:Enabled` and `Jobs:{JobName}:Interval`, `Outbox:PollingInterval` (5 s, part of the latency), `Caching:Provider`.

**Old `Auth:Email` refused (D15).** SMTP settings moved from `Auth:Email` to `Notifications:Email` with the same keys and defaults. `LegacyEmailSettingsCheck` fails start-up if **any** key exists under `Auth:Email` from any source (settings file, user secrets, env var `Auth__Email__Host`), with the message `Auth:Email has moved to Notifications:Email ...`. It exists so production mail is never silently sent to the default `localhost`. Rename the keys (`Notifications__Email__Host` etc.). `Auth:Links` and `Auth:Verification` stay in Auth.

## Retention and cleanup jobs (ADR 0028)

Each derives from `BatchedCleanupJob`: `DELETE TOP (@Batch)` loops, strictly older than `now - retention`.

| Job | Interval | Deletes |
| --- | --- | --- |
| `NotificationsHubTicketsCleanup` | hourly | `HubTickets` with `ExpiresAt` older than 1 h, consumed or not |
| `NotificationsRowsCleanup` | daily | `Notifications` older than 180 days with **no `Pending` delivery**; deliveries go by cascade, dead letters included |
| `NotificationsInAppCleanup` | daily | `InAppNotifications` older than 180 days, **read or unread**, independently of the notification |
| `NotificationsInboxCleanup` (building block, from `AddInbox`) | daily | `InboxMessages` processed more than `Retention:Inbox` (7 days) ago |

Migrations, in order: `InitialNotifications` (2026-10-09), `AddDeliveryAdminIndexes` (2026-10-16), `AddCleanupIndexes` (2026-10-20).

## Error codes

Messages in `Resources/NotificationsErrorMessages.resx` with `.ms` and `.zh-Hans` (drafts).

| Code | HTTP | When |
| --- | --- | --- |
| `notifications.notification_not_found` | 404 | Mark-read on an unknown id or another user's notification |
| `notifications.unknown_type` | 400 | Preferences `PUT` names a type not in the catalog |
| `notifications.channel_not_supported` | 400 | Preferences `PUT` names a channel the type does not use |
| `notifications.channel_mandatory` | 400 | Preferences `PUT` tries to switch off a mandatory channel |
| `notifications.invalid_quiet_hours` | 400 | One time null, or start equals end |
| `notifications.delivery_not_found` | 404 | Retry of an unknown delivery |
| `notifications.delivery_not_retryable` | 409 | Retry of a delivery that is not dead-lettered (including one another request just retried) |
| `notifications.delivery_expired` | 409 | Retry of a dead letter past its `ExpiresAt` |

Common codes also returned: `http.401`, `http.403`, `validation.failed`, `request.malformed`, `concurrency.conflict`, `pagination.invalid_sort`, `pagination.invalid_cursor`, `pagination.cursor_mismatch`, `rate_limit.exceeded`. See [[modulith-backend - Errors, Localization and Logging]].

## Observability

Meter `TemplateName.Notifications`, exported whenever the host exports metrics. Tags carry fixed values only.

| Instrument | Tags | Counts |
| --- | --- | --- |
| `notifications.created` | `type` | Notifications created (not repeats or refusals) |
| `notifications.deliveries` | `channel` (`email`, `in_app`), `result` (`sent`, `retry`, `dead_lettered`, `expired`) | Settled attempts |
| `notifications.delivery.duration` | `channel` | ms per settled attempt |

Logs never carry an address, link, rendered text, ticket or variable value: only user ids, event ids, delivery ids, type codes and reason codes. Dead letters log at Error.

## How another module sends a notification

There is no "send" API. A module raises an event; Notifications reacts.

1. In the publishing module, add a `public sealed record XxxIntegrationEvent : IIntegrationEvent` to its `.Contracts` project. Publish it from an outbox domain-event handler with `Id = IOutboxMessageContext.MessageId` (see [[modulith-backend - Events, Outbox and Jobs]]).
2. Any secret (a link) goes in the event as `ISecretProtector` ciphertext, built by the publisher.
3. Reference that `.Contracts` project from the Notifications csproj.
4. Declare the type(s) in an `INotificationTypeSource` and register it in `AddNotificationsModule` (`services.AddSingleton<INotificationTypeSource, ...>()`). Today the interface is internal to Notifications, so the source lives in this module; the docs say it moves to a new `Notifications.Contracts` project when a module wants to declare its own types.
5. Add the templates for every default channel and culture.
6. Add an `IIntegrationEventHandler<XxxIntegrationEvent>` in Notifications that builds a `NotificationRequest` and calls `NotificationScheduler.ScheduleAsync`. `AddApplicationHandlers` picks it up.
7. Run unit tests (catalog, completeness, architecture boundary tests).

The recipient must be a user Auth knows (`IUserContactDirectory`); the only way to email another address is `EmailOverride`.

## Gotchas

- **Quiet hours do nothing today.** Every shipped type is `Critical`, so no email is ever deferred. The feature only bites once a non-critical type is added.
- **Security emails cannot be switched off.** Only the in-app copy of four types is optional.
- **Two tickets per connection.** A client token factory that caches its value fails the WebSocket step with 401.
- **Redis changes behaviour.** Without `Caching:Provider = redis`, live pushes and the ticket rate limit are per instance. With Redis down, pushes fail and new hub connections close; the inbox is still complete.
- **The sender-refused case retries for 81 minutes.** A wrong `Notifications:Email:From` (5xx to `MAIL FROM`) is classified transient on purpose, so every email retries and only then dead-letters. Watch the Warning log line, not only the dead-letter metric. After fixing it, retry the dead letters; expired reset links (30 min) answer 409.
- **Dead letters vanish with their notification after 180 days.** Retry or investigate before then.
- **Unread inbox rows are deleted after 180 days too.** Raise `Notifications:Retention:InAppNotifications` or set it to zero to keep them.
- **A pending delivery keeps its notification forever** until it settles.
- **The `Auth:Email` section must be gone entirely** from every config source, or the host will not start.
- **Upgrading makes `Admin` hold two new permissions**, which changes who may assign `Admin`.
- **Admin retries are not audited** beyond one log line with the delivery id and administrator id; the row does not record who retried.
- **Match a push to its inbox row by `id`**, not `createdAt`: the pushed time has sub-millisecond precision, the stored one is rounded to milliseconds.
- **SignalR closes expired connections by the system clock**, not `TimeProvider` (matters in tests).
- **Unread count stops at 1000.**

## Doc vs code

Code wins. `docs/modules/notifications.md` is accurate on almost everything checked (routes, permissions, defaults, ranges, retry schedule, error codes, type table). Found:

- The doc's "Inbox" section says "Nothing in this module deletes one" (an inbox row). The code has `InAppNotificationsCleanupJob`, which deletes rows after 180 days, read or unread. The doc's own Cleanup and Operations sections say so; the Inbox line is stale.
- The doc's Background processing intro and the `DeliveryBackgroundService` XML summary say that on shutdown the worker "leaves what it claimed to its lease". The dispatcher actually **releases** the claimed but unstarted deliveries at once (attempt given back). Only the delivery being sent waits for its lease. The doc's own "Shutdown" paragraph is correct.
- `DeliveryRetryPolicy` and the domain table list a 6-hour step "after failed attempt 5"; with default `MaxAttempts` 5 the fifth failure dead-letters, so the 6-hour step is unreachable unless `MaxAttempts` is raised. The doc notes this in Background processing but not in the domain table.
- `Notifications:Retention:*` keys are documented with defaults but are absent from `appsettings.json`; the defaults come from `NotificationsRetentionOptions` only.

## Open questions

- When will `Notifications.Contracts` be created so other modules can declare their own types and templates, and will `INotificationTypeSource` move there?
- Quiet hours and the `Normal`/`Low` priorities and the `Account`/`System` categories have no production user. Which future types are expected to use them?
- The `ms` and `zh-Hans` templates, layouts and error messages are still drafts (Plan 3 Part C1). Who reviews them, and before which release?
- Push (FCM/APNs) and SMS are planned "as their own plan". No issue or date is in the repo.
- Should admin retries be written to the Audit trail, given the row does not record who retried?

## Source

- Module: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/NotificationsModule.cs
- Endpoints: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Endpoints/NotificationEndpoints.cs and https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Endpoints/AdminDeliveryEndpoints.cs
- Scheduler: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Application/Scheduling/NotificationScheduler.cs
- Type catalog: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Application/Catalog/AuthNotificationTypeSource.cs
- Auth event consumers: https://github.com/jackyjiale-oss/modulith-backend/tree/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Application/AuthEvents
- Domain: https://github.com/jackyjiale-oss/modulith-backend/tree/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Domain
- Delivery worker: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Deliveries/DeliveryDispatcher.cs and https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Deliveries/DeliveryOptions.cs
- Email: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Channels/Email/SmtpEmailTransport.cs and https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Channels/Email/LegacyEmailSettingsCheck.cs
- Templates: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Templates/ScribanNotificationRenderer.cs and https://github.com/jackyjiale-oss/modulith-backend/tree/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Templates
- Hub: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Hubs/HubTicketAuthenticationHandler.cs
- Retention: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Retention/NotificationsRetentionOptions.cs
- Host: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Host/TemplateName.Api/Program.cs and https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Host/TemplateName.Api/appsettings.json
- Module doc: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/modules/notifications.md
- ADRs: https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/adr/0018-in-process-integration-events-with-inbox.md · https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/adr/0019-embedded-scriban-notification-templates.md · https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/adr/0020-secrets-in-cross-module-events.md · https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/adr/0021-signalr-hub-tickets.md · https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/adr/0028-retention-policy-and-the-inbox-window.md

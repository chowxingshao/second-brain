---
created: 2026-11-16
tags: [modulith-backend, backend, dotnet, module, audit]
status: active
---

# modulith-backend Module - Audit

The Audit module keeps the **audit trail**: which field of which record changed, from what to what, by whom, in which session and request, and when. It exists for administrator forensics ("what did this role look like before the change", "what did this person change yesterday"). Capture happens in the building blocks: an entity opts in with `[Audited]`, an EF Core interceptor writes the change set into the **owning module's outbox** in the same save, and this module consumes it through its inbox and stores one row per changed entity. It exposes one read endpoint for holders of `audit.trails.view` (only `SuperAdmin` by default). It is not a compliance log and does not replace the Auth security log.

Related: [[modulith-backend]] · [[modulith-backend - Architecture]] · [[modulith-backend - Events, Outbox and Jobs]] · [[modulith-backend - Data and Persistence]] · [[modulith-backend - Auth and Security]] · [[modulith-backend Module - Auth]] · [[modulith-backend Module - Sample]] · [[modulith-backend Module - Notifications]] · [[modulith-backend - Decisions]] · [[modulith-backend - Docker and Deployment]] · [[Backend]]

Last checked against source: 2026-11-16 (commit `6f94b66`)

## What it does

| Use case | Who | Where |
| --- | --- | --- |
| Opt an entity into the trail | Developer | `[Audited]` on the entity class (SharedKernel) |
| Leave a property out / mask its values | Developer | `[AuditIgnore]` / `[AuditMask]` on the property |
| Capture the audited changes of a save into the owner's outbox | System, in every module context | `AuditTrailInterceptor` + `EntityChangeExtractor` (Infrastructure.Common) |
| Publish the change set as an integration event | System, every module's outbox dispatcher | `EntityChangesRecordedDomainEventHandler` (Infrastructure.Common) |
| Write one trail row per changed entity, exactly once | System | `EntityChangesRecordedIntegrationEventHandler` (`Application/Trails/Record/`) |
| List and filter the trail | `audit.trails.view` | `GET /api/v1/admin/audit/trails` |
| Delete trails older than a window | System, daily job (off by default) | `AuditTrailsCleanupJob` |
| Delete old inbox rows | System, daily job | `AuditInboxCleanup` (from `AddInbox<AuditDbContext>`) |

Project shape: one project, `TemplateName.Modules.Audit`, **no `.Contracts` project** (its input event lives in `Application.Common`; it offers nothing to other modules yet), no `Resources/` folder, no error codes. It references no other module and none references it.

## How a change reaches the trail

1. A handler loads an `[Audited]` entity in its own module's `DbContext`, changes it and calls `SaveChanges`.
2. Interceptors run in this order (registered in `ModuleDbContextExtensions`): `AuditableEntityInterceptor` (stamps), `SoftDeleteInterceptor` (turns a delete of an `ISoftDeletable` into an update of `IsDeleted`), **`AuditTrailInterceptor`**, `DomainEventsToOutboxInterceptor`.
3. `AuditTrailInterceptor` asks `EntityChangeExtractor` for the audited changes. If there are any, it adds **one** `OutboxMessage` to the same save, holding an `EntityChangesRecordedDomainEvent` (user, session, trace id, module, changes) serialized as JSON, with a sequential GUID id. No audited change, no row.
4. The save commits the business change and the outbox row together (ADR 0007).
5. The owning module's outbox dispatcher (polls every 5 s by default) runs `EntityChangesRecordedDomainEventHandler`, which publishes `EntityChangesRecordedIntegrationEvent` with `Id` and `OccurredAt` taken from the outbox message. A retry republishes the same id.
6. This module's consumer checks its inbox, adds one `AuditTrail` per change plus the inbox record, and saves once.

Consequences:

- **Atomic capture.** An audited change is never saved without its record: the interceptor's own failure fails the business save.
- **Eventually consistent read.** A trail row appears after the owner's outbox dispatches, not in the request that made the change.
- **Late, not lost.** A failing consumer throws; the owner's outbox retries (5 s, 30 s, 2 min, 10 min, then hourly) and after `Outbox:MaxAttempts` (5) abandons the message, counted by `platform.outbox.abandoned`. Abandoned messages are never deleted, so an operator can re-queue them.
- **Removing the module removes the trail.** Without a consumer, the publisher completes, the owner's outbox marks the row processed, and nothing is recorded.

Why the outbox and not a direct write (ADR 0030): a context may not write another module's schema, and one `SaveChanges` is one transaction in one context. Temporal tables were rejected too (old values only, no actor or session, history in the owner's schema).

## Opting in: attributes

All three live in `TemplateName.SharedKernel.Auditing`, because a module's `Domain` may depend on nothing else.

| Attribute | Target | Effect |
| --- | --- | --- |
| `[Audited]` | Entity class | The class's changes are recorded. `Inherited = false`: a derived entity opts in on its own |
| `[AuditIgnore]` | Property | Never written to the trail. A save that changes only ignored properties writes no change set |
| `[AuditMask]` | Property | The change is recorded, both values are written as `"****"` (or the one side that exists). No entity uses it yet |

Opt-in, not opt-out, on purpose: a forgotten opt-out would write a secret or high-frequency noise into a table that outlives the data.

### Rules enforced by architecture tests (`AuditingTests`)

- The audited entity's key is **application-generated** (`ValueGeneratedNever`, `SequentialGuid.Create`, ADR 0004), composite keys included. At runtime an `Added` entry with a temporary store key throws `InvalidOperationException` naming the type.
- No owned or complex properties on an audited entity: only scalar EF properties are read.
- A store-generated non-key property (`HasDefaultValue`, `HasDefaultValueSql`) must be a concurrency token, an `IAuditable` / `ISoftDeletable` column, or carry `[AuditIgnore]`. EF marks such a column `ValueGenerated.OnAdd` and the extractor skips it, so the test makes the gap deliberate.
- **Secret-name rule:** an audited property whose name ends in `Hash`, `Secret`, `Token`, `Salt`, `Key` or `Stamp`, or is exactly `Password`, must carry `[AuditIgnore]` or `[AuditMask]`. `PasswordChangedAt` passes; `PasswordHash` fails; `Passphrase` is outside the list and needs review.
- The set of audited entities and their ignored properties is pinned by the test.
- Every context with an audited entity maps the outbox (`ApplyOutbox()`); an integration test asserts it for Auth and Sample. At runtime a missing mapping or a missing default schema throws `InvalidOperationException` naming the context.

### Audited entities today

| Entity | Module | `[AuditIgnore]` | Notes |
| --- | --- | --- | --- |
| `LeaveRequest` | Sample | none | `IAuditable`, `ISoftDeletable`, `RowVersion` (skipped) |
| `User` | Auth | `NormalizedEmail`, `PasswordHash`, `SecurityStamp`, `LastLoginAt`, `AccessFailedCount` | Soft-deletable. A plain sign-in changes only `LastLoginAt`, so it writes no trail |
| `Role` | Auth | `NormalizedName` | Soft-deletable |
| `RolePermission` | Auth | none | Composite key `RoleId=…;PermissionId=…` |
| `UserRole` | Auth | none | Composite key |
| `UserExternalLogin` | Auth | `LastUsedAt` | Added after ADR 0030 was written |

No property anywhere uses `[AuditMask]`.

## What a trail row records

| Case | `Action` | `Changes` holds |
| --- | --- | --- |
| Entity added | `Created` | Every audited property that is not null, as `{"new": v}` |
| Modified, `IsDeleted` false to true | `SoftDeleted` | The other audited properties that changed (usually `{}`) |
| Modified, `IsDeleted` true to false | `Restored` | Likewise |
| Modified, no flip | `Updated` | Only changed properties, `{"old": a, "new": b}`; to or from null is written as `null` |
| Hard delete | `Deleted` | Every audited property that is not null, as `{"old": v}` |

`EntityChangeAction` values are fixed numbers (`Created=0` … `Restored=4`) because the outbox stores them; the trail stores the **name**.

Value rules (`EntityChangeExtractor`):

- **Skipped always:** `CreatedAt`, `CreatedBy`, `UpdatedAt`, `UpdatedBy` (`IAuditable`), `IsDeleted`, `DeletedAt`, `DeletedBy` (`ISoftDeletable`; `IsDeleted` is the action itself), and every store-generated value (`RowVersion`, default-value columns).
- **Provider value**, so value converters apply: an enum stored as string shows its name; an enum with no converter is written by name, not number; `DateOnly`, `TimeOnly`, `TimeSpan` as ISO/invariant strings; `DateTime` normalised to UTC; `byte[]` as Base64.
- **Text over 4,000 characters** is cut and ends in `…` (3,999 when the cut would split a surrogate pair). **`byte[]` is not truncated**, so binary columns need `[AuditIgnore]`.
- Non-ASCII stays readable (relaxed JSON escaping), since the JSON is never put into HTML.
- **Key properties appear in `Changes`** of `Created` and `Deleted` rows (a `RolePermission` row shows `RoleId` and `PermissionId`).
- **`EntityId`** is the CLR key value in invariant culture; a composite key is `Name=value;Name=value` in key order.
- **One change set per save.** Every row of a save shares `ChangeSetId` and `OccurredAt`; order within the set means nothing.
- **Actor.** `UserId` and `SessionId` come from `ICurrentUser` and are null for background work (outbox, scheduler, seeder). The first seeder run writes the seeded roles and grants with a null user.
- **`TraceId`** is `Activity.Current`'s W3C trace id (32 hex characters), also the `X-Trace-Id` response header; null without an activity.
- **`Module`** is the saving context's default schema (`auth`, `sample`).

### A retried save does not double-record

A failed save leaves the outbox row tracked next to the still-changed entities. The interceptor remembers the row per context (a `ConditionalWeakTable`): a retry on the same context **replaces** its content, or **drops** it when nothing audited is left, and forgets it once the save succeeds. So a concurrency conflict that loses leaves no trail for the losing change (two stale approvals of one leave request give exactly one `Updated` row).

## Data

Schema `audit`, `AuditDbContext` (also the module's `IUnitOfWork` and the host of its inbox). **No outbox table**: nothing here raises an event, and no entity here is audited. No foreign keys: rows describe other modules' entities and outlive them.

### `audit.AuditTrails` (`AuditTrail`, append-only)

| Column | Type | Notes |
| --- | --- | --- |
| `Id` | `bigint` identity | Unique tie-breaker of the sort; grows with every row |
| `ChangeSetId` | `uniqueidentifier` | The integration event id = the owner's outbox message id; shared by every row of one save |
| `OccurredAt` | `datetime2(3)` | UTC, millisecond precision. Read back with offset zero |
| `UserId` | `uniqueidentifier` null | Null for background work |
| `SessionId` | `uniqueidentifier` null | |
| `Module` | `nvarchar(64)` | Owning schema; **cut at 64** |
| `EntityType` | `nvarchar(128)` | CLR type name without namespace; **cut at 128** |
| `EntityId` | `nvarchar(200)` | Key as text; **cut at 200** |
| `Action` | `varchar(16)` | `EntityChangeAction` name |
| `Changes` | `nvarchar(max)` | JSON object; check constraint `CK_AuditTrails_Changes_IsJson` (`ISJSON([Changes]) = 1`), so `JSON_VALUE([Changes], '$.Status.new')` works |
| `TraceId` | `nvarchar(64)` null | **Cut at 64**; null stays null |

Indexes (ascending, read backwards for the other direction, `Id` last, ADR 0010):

| Index | Serves |
| --- | --- |
| `IX_AuditTrails_OccurredAt_Id` | The unfiltered list and the retention delete |
| `IX_AuditTrails_EntityType_EntityId_OccurredAt_Id` | History of one record |
| `IX_AuditTrails_UserId_OccurredAt_Id` | What one person changed |
| `IX_AuditTrails_ChangeSetId` | Everything in one save |

`module`, `action` and the dates are checked on the rows an index returns.

### Truncation of over-long keys (2026-10-29)

`AuditTrail.Create` cuts `Module`, `EntityType`, `EntityId` (commit `67e0475`, PR #14) and `TraceId` (commit `5d12796`, PR #15) to their column limits. The cut value ends in `…` and is exactly the limit, or one less when the cut would split a surrogate pair.

Why: an over-long value used to fail the consumer's save, so the owner's outbox retried the **whole change set** and then abandoned it, losing the trail of every other change in that save. The interceptor's own trace id is always 32 hex characters, so the `TraceId` cut guards against other publishers of the public integration event.

Cost: two keys sharing their first 199 characters get the same `EntityId`, so "history of this record" can mix them. Keep audited keys at 200 characters or fewer.

### `audit.InboxMessages`

Building-block inbox: `MessageId`, `Consumer nvarchar(400)`, `ProcessedAt datetime2(3)`. Primary key `(MessageId, Consumer)`, index on `ProcessedAt`. The consumer name is the handler's full type name.

Migration: `20261028065409_CreateAuditSchema` (schema plus both tables).

## API

Base: `/api/v1`. One route, tag `Audit administration`, operation `ListAuditTrails`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/admin/audit/trails` | `audit.trails.view` (401 without a valid token, 403 without the permission) | Cursor-paged, filtered list of trail rows |

### Query parameters

| Parameter | Type | Rule |
| --- | --- | --- |
| `entityType` | string | Equality, database collation (case-insensitive on a default SQL Server). Blank = no filter |
| `entityId` | string | Same |
| `module` | string | Same |
| `userId` | GUID | Equality. Unparseable gives `request.malformed` |
| `changeSetId` | GUID | Equality |
| `action` | string | Exactly `Created`, `Updated`, `Deleted`, `SoftDeleted` or `Restored` (ordinal; `created` is a 400). The only case-sensitive filter |
| `from`, `to` | string | Inclusive. ISO 8601 date (`2026-10-09`, midnight) or date-time with minutes, seconds or fractions; an offset converts to UTC, no offset means UTC (never server time). `to` must not be earlier than `from` |
| `pageSize` | int | 1 to 100, default 20 |
| `cursor` | string | Opaque; bound to the filters through a filter hash |
| `sort` | string | Only `occurredAt`; default `-occurredAt` (newest first). `Id` is the hidden tie-breaker |
| `includeTotalCount` | bool | Adds `totalCount` (a second `COUNT_BIG` query) |

All filters combine with AND. A combination that matches nothing returns an empty page.

Response 200: `{ items, pageSize, nextCursor, previousCursor, totalCount? }`, each item `{ id, changeSetId, occurredAt, userId, sessionId, module, entityType, entityId, action, changes, traceId }`. `changes` is a JSON **object**, not a string.

The query is a Dapper read over `[audit].[AuditTrails]`; every filter value is a parameter and the sort column comes from a constant. `action` is sent as an ANSI parameter to match the `varchar` column, dates as `datetime2`.

### Errors

The module defines **no error codes** and no resource files.

| Code | HTTP | When |
| --- | --- | --- |
| `validation.failed` | 400 | `pageSize` out of range; `action` not an exact action name; `from` / `to` not ISO 8601; `to` before `from`. Field errors under `pageSize`, `action`, `from`, `to`. Messages are literal English |
| `request.malformed` | 400 | `userId`, `changeSetId` or `includeTotalCount` does not parse |
| `pagination.invalid_sort` | 400 | `sort` names anything but `occurredAt` |
| `pagination.invalid_cursor` | 400 | Cursor cannot be decoded |
| `pagination.cursor_mismatch` | 400 | Cursor replayed with different filters |
| `http.401` | 401 | No valid token |
| `http.403` | 403 | Signed in without `audit.trails.view` |

## Permissions

| Code | Declared by | Default holders | Meaning |
| --- | --- | --- | --- |
| `audit.trails.view` | `AuditPermissionSource` (`AdminDefault: false`) | `SuperAdmin` only (holds every permission) | Read every audited property of every module |

- The Auth seeder collects every `IPermissionSource`, so Audit never references Auth.
- **The permission reads across modules.** Its holder sees every audited property of every module regardless of that module's own read permissions. `Admin` holds no Sample permission, yet would read every leave request's `Reason` through the trail. Marking an entity `[Audited]` widens what holders see.
- The first design flagged it `AdminDefault: true`; the final review changed it. A database seeded while it was still flagged keeps the `Admin` grant (the seeder never removes grants) until an administrator removes it.
- Granting it to `Admin` is a deliberate act through `PUT /api/v1/admin/auth/roles/{id}/permissions`. Because it is not `AdminDefault`, it does not affect the no-escalation rule for assigning `Admin`.

## Configuration

| Key | Type | Default | Validation | Meaning |
| --- | --- | --- | --- | --- |
| `Audit:Retention:Trails` | `TimeSpan?` | not set (off); absent from `appsettings.json` | On start: not negative | Keep trails this long after `OccurredAt`. Null or `00:00:00` turns the cleanup off |
| `Retention:BatchSize` | int | `1000` | 1 to 10000 | Rows per delete statement (shared) |
| `Jobs:MaxBatchesPerRun` | int | `100` | 1 to 10000 | Batches per run (shared), so at most 100,000 trail rows per daily run by default |
| `Retention:Inbox` | `TimeSpan` | `7.00:00:00` | Must outlast the outbox retry span | Inbox row retention (shared) |
| `Jobs:AuditTrailsCleanup:Enabled` / `:Interval` | bool / `TimeSpan` | `true` / `1.00:00:00` | Interval `00:00:01` to `365.00:00:00` | Turn off or reschedule the trail job on an instance |
| `Jobs:AuditInboxCleanup:Enabled` / `:Interval` | bool / `TimeSpan` | `true` / daily | as above | The inbox cleanup |

Env var form: `Audit__Retention__Trails=365.00:00:00`.

## Background processing

| Job | Interval | Does |
| --- | --- | --- |
| `AuditTrailsCleanup` (`AuditTrailsCleanupJob`, a `BatchedCleanupJob`) | Daily | `DELETE TOP (@Batch) FROM [audit].[AuditTrails] WHERE OccurredAt < @Cutoff;` in bounded batches, cutoff = now − `Audit:Retention:Trails`. Strictly older only. Does nothing while the retention is null or zero (the default). A backlog drains over later runs |
| `AuditInboxCleanup` | Daily | Deletes inbox rows processed more than `Retention:Inbox` ago |

No hosted service of its own: the consumer runs inside the owning module's outbox dispatcher.

Retention decision (ADR 0030 D3): a delete window only, off by default, **no archive**. An operator who must keep trails longer copies them out of `audit.AuditTrails` before the window (scheduled copy, partition switch or backup), or adds an archive job behind `IRecurringJob`.

## Observability

- Readiness check `audit` (tag `ready`, part of `/health/ready`): `AuditDbContext` can reach the database.
- No meter and no log messages of its own. A failing consumer shows up in the **owning** module's outbox logs and `platform.outbox.abandoned{context}`; a missing trail is an owner `OutboxMessages` row with `ProcessedAt` null and `Error` set.

## Audit trail vs the Auth security log

| | Audit trail | Auth security log |
| --- | --- | --- |
| Table | `audit.AuditTrails` | `auth.AuthAuditLogs` |
| Records | Field changes of `[Audited]` entities in any module, old and new values | Security events: sign-ins, lockouts, refresh-token reuse, administrator actions, with IP address and user agent, no field values |
| Written by | Any module's save, via its outbox | The Auth module directly |
| Route | `GET /api/v1/admin/audit/trails` | `GET /api/v1/admin/auth/audit-logs` |
| Permission | `audit.trails.view`, **not** `AdminDefault` (SuperAdmin only) | `auth.audit.view`, `AdminDefault` (Admin holds it) |
| Retention key | `Audit:Retention:Trails` (off) | `Auth:Retention:AuditLogs` (empty: kept) |

ADR 0030 D2 keeps both: they answer different questions, and moving Auth's log would break its events, endpoint and retention. Details of the security log: [[modulith-backend Module - Auth]].

## Gotchas

- **Raw statements are invisible.** `ExecuteUpdate`, `ExecuteDelete` and raw SQL bypass the change tracker. In Auth that covers the atomic failed-sign-in counter, the token-consuming statements and every cleanup delete. The security log covers the first two.
- **Disconnected updates record nothing.** `context.Update(detached)` or `Attach` + mark modified gives original = current, so no difference is seen. Load the entity, then change it.
- **Untracked database cascades are not recorded.** Today every audited principal is soft-deleted or loaded with its dependents, so grants and role links are recorded.
- **Bulk saves make one large change set with no cap**: one big outbox row, one big consumer save.
- **Personal data in clear text.** Emails and display names are kept, by design (D6); only secrets are ignored or masked. With retention off they are kept forever. The permission and the retention window are the only controls.
- **No tamper evidence.** No hash chain or signed export; anyone with database rights can change rows. Not a compliance record. No tenant or impersonation column.
- **Integration tests that count outbox rows** must filter audit rows with `AuditOutboxFilter`; tests that scan the outbox for secrets deliberately do not, so they also prove no secret reaches an audit row.
- **The domain event's type name is stored in outbox rows.** Renaming `EntityChangesRecordedDomainEvent` orphans pending rows.
- **OpenAPI shows `changes` as `{}`** (any JSON), not `type: object`, because the response carries a `JsonElement`. Generated clients should treat it as a free-form object.
- **Filters follow the database collation.** `entityType`, `entityId`, `module` are case-insensitive on a default install; a case-sensitive collation changes that.

## Doc vs code

Code wins. Checked `docs/modules/audit.md`, ADR 0030 and the 2026-10-28 design spec against `src/`.

- **ADR 0030 and the design spec list five audited entities** (`LeaveRequest`, `User`, `Role`, `RolePermission`, `UserRole`). Code has six: `UserExternalLogin` (with `LastUsedAt` ignored) was added later. `docs/modules/audit.md` is current.
- **The design spec's D-table and section 6 differ on `AdminDefault`**: the spec text originally flagged it; code has `AdminDefault: false`, as the spec's own later note and ADR 0030 say.
- **`docs/services/api.md`** names only `NotificationsInboxCleanup` as an inbox cleanup job; Audit registers `AuditInboxCleanup` too.
- **Why `Audit` is absent from `appsettings.json`**: `docs/modules/audit.md` says no retention key is listed there by convention; `docs/services/api.md` says it is because JSON cannot express an empty `TimeSpan?` with a comment. Either way, the key is absent and the default is off.
- Everything else checked (route, permission code, filters, page size 1 to 100 default 20, column lengths, indexes, check constraint, job SQL and interval, the 4,000-character cut) matches.

## Open questions

- Will a real project need an archive before turning retention on? The template ships none; under a data-protection policy, "keep forever" (the default) may itself be a problem for personal data.
- Should the trail gain a tenant or impersonation column? ADR 0030 defers it until the template has those concepts.
- Who will be the first consumer of a reader API (a `.Contracts` project), for example a per-record history view in a front end?
- `[AuditMask]` has no real user yet. Which future entity (a stored API key?) will be the first?
- Should Audit trails for entities in the [[gma-api]] style of project follow the same opt-in rule, or should some modules audit everything?

## Source

- Module: [src/Modules/Audit/TemplateName.Modules.Audit/](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/AuditModule.cs) · [AuditTrail.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Domain/Trails/AuditTrail.cs) · [AuditTrailConfiguration.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Infrastructure/Persistence/AuditTrailConfiguration.cs) · [AdminAuditTrailEndpoints.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Endpoints/AdminAuditTrailEndpoints.cs) · [ListAuditTrailsQueryHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Application/Trails/List/ListAuditTrailsQueryHandler.cs) · [ListAuditTrailsQueryValidator.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Application/Trails/List/ListAuditTrailsQueryValidator.cs) · [EntityChangesRecordedIntegrationEventHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Application/Trails/Record/EntityChangesRecordedIntegrationEventHandler.cs) · [AuditPermissionSource.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Application/AuditPermissionSource.cs) · [AuditTrailsCleanupJob.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Infrastructure/Retention/AuditTrailsCleanupJob.cs) · [AuditRetentionOptions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Infrastructure/Retention/AuditRetentionOptions.cs) · [CreateAuditSchema migration](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/Modules/Audit/TemplateName.Modules.Audit/Infrastructure/Persistence/Migrations/20261028065409_CreateAuditSchema.cs)
- Building blocks: [SharedKernel/Auditing/](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/BuildingBlocks/TemplateName.SharedKernel/Auditing/AuditedAttribute.cs) · [EntityChangesRecordedIntegrationEvent.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/BuildingBlocks/TemplateName.Application.Common/Auditing/EntityChangesRecordedIntegrationEvent.cs) · [AuditTrailInterceptor.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/BuildingBlocks/TemplateName.Infrastructure.Common/Auditing/AuditTrailInterceptor.cs) · [EntityChangeExtractor.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/BuildingBlocks/TemplateName.Infrastructure.Common/Auditing/EntityChangeExtractor.cs) · [EntityChangesRecordedDomainEventHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/BuildingBlocks/TemplateName.Infrastructure.Common/Auditing/EntityChangesRecordedDomainEventHandler.cs) · [ModuleDbContextExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/ModuleDbContextExtensions.cs) (interceptor order)
- Docs: [docs/modules/audit.md](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/modules/audit.md) · [ADR 0030](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/adr/0030-audit-trail-through-the-owning-modules-outbox.md) · [design spec 2026-10-28](https://github.com/jackyjiale-oss/modulith-backend/blob/6f94b66/docs/superpowers/specs/2026-10-28-audit-module-design.md)
- Commits: [67e0475](https://github.com/jackyjiale-oss/modulith-backend/commit/67e0475) (cut over-long keys) · [5d12796](https://github.com/jackyjiale-oss/modulith-backend/commit/5d12796) (cut over-long trace id)

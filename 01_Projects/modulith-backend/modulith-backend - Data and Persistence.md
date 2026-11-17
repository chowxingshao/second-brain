---
created: 2026-11-17
tags: [modulith-backend, backend, dotnet, sql-server, ef-core, dapper, migrations]
status: active
---

# modulith-backend - Data and Persistence

How `modulith-backend` stores data: one SQL Server database, **one schema and one EF Core `DbContext` per module** plus a `platform` schema for the building blocks, EF Core for writes and hand-written Dapper SQL for reads, application-generated sequential GUID keys, four save-time interceptors, optimistic concurrency, and migrations kept in code beside each module. The one-line why: a module must be able to own, change and delete its data without touching another module's, and every write must carry its stamps, soft delete, audit record and events in one atomic save.

Related: [[modulith-backend]] · [[modulith-backend - Architecture]] · [[modulith-backend - Events, Outbox and Jobs]] · [[modulith-backend - API Conventions]] · [[modulith-backend - Versioning and Releasing]] · [[modulith-backend - Docker and Deployment]] · [[modulith-backend - Caching and Redis]] · [[modulith-backend - Testing]] · [[modulith-backend Module - Audit]] · [[modulith-backend Module - Sample]] · [[modulith-backend Module - Auth]] · [[modulith-backend - Decisions]] · [[Backend]]

Last checked against source: 2026-11-17 (commit `bd686ef`)

## The things to remember

1. **SQL Server only** (ADR 0003, 2026-10-07). One migration set, one SQL dialect, one test container. PostgreSQL is a later, separate decision.
2. **A module never reads or writes another module's schema.** Cross-module data moves through integration events or a `*.Contracts` interface.
3. **Writes go through EF Core, reads through Dapper** (ADR 0006). A command handler uses a repository and the module's `IUnitOfWork`; a query handler opens a connection with `IDbConnectionFactory` and runs SQL.
4. **Dapper bypasses EF query filters.** Every Dapper query on a soft-deletable table writes `IsDeleted = 0` itself. Only tests protect this.
5. **Keys are created in application code** with `SequentialGuid.Create(timeProvider.GetUtcNow())` and mapped `ValueGeneratedNever()` (ADR 0004). `Guid.CreateVersion7()` looks random to SQL Server.
6. **Every `DateTime` and `DateTimeOffset` is `datetime2(3)` in UTC.** Dapper reads it back as `DateTimeKind.Unspecified`, so the handler marks it UTC.
7. **Migrations are additive.** A drop or rename needs `[ContractMigration("reason")]` or an architecture test fails. Never edit an applied migration.
8. **The running API does not migrate** unless `Database:ApplyMigrationsOnStartup` is set (a local development convenience). A deployed database is migrated by the `migrate` mode.

## Stack at this commit

| Piece | Version / place |
| --- | --- |
| Database | SQL Server (one database, key `ConnectionStrings:Database`) |
| Write side | `Microsoft.EntityFrameworkCore.SqlServer` 10.0.15 |
| Read side | `Dapper` 2.1.89 over `Microsoft.Data.SqlClient` |
| Tooling | `dotnet-ef` as a local tool (`.config/dotnet-tools.json`); `Microsoft.EntityFrameworkCore.Design` referenced by the API host project |
| Shared code | `src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/`, `TemplateName.SharedKernel/`, `TemplateName.Application.Common/Data/` |

## Schemas and what lives in them

One database. Each schema has its own context, its own `__EFMigrationsHistory` table and its own `ready` health check named after the schema. Tables below were read from each context's model snapshot.

| Schema | Owner | Context | Tables today | Outbox / inbox |
| --- | --- | --- | --- | --- |
| `platform` | Infrastructure.Common (building block) | `PlatformDbContext` | `IdempotencyKeys`, `JobStates` | neither |
| `auth` | Auth module | `AuthDbContext` | `Users`, `PasswordHistory`, `UserRoles`, `Roles`, `Permissions`, `RolePermissions`, `UserExternalLogins`, `UserSessions`, `RefreshTokens`, `VerificationCodes`, `UserMfaMethods`, `RecoveryCodes`, `MfaChallenges`, `TrustedDevices`, `AuthAuditLogs`, `DataProtectionKeys` | outbox (`OutboxMessages`, `OutboxMessageConsumers`) |
| `notify` | Notifications module | `NotificationsDbContext` | `Notifications`, `Deliveries`, `InAppNotifications`, `UserPreferences`, `UserSettings`, `HubTickets` | inbox (`InboxMessages`) |
| `sample` | Sample module | `SampleDbContext` | `LeaveRequests` | outbox |
| `audit` | Audit module | `AuditDbContext` | `AuditTrails` | inbox |

- The schema name is the lower-case module name, held in a constant on the context (`SampleDbContext.Schema = "sample"`). Notifications is the exception in spelling: `notify`.
- `platform.IdempotencyKeys` backs the `Idempotency-Key` header ([[modulith-backend - API Conventions]]); `platform.JobStates` is the recurring-job scheduler's state ([[modulith-backend - Events, Outbox and Jobs]]).
- The Notifications and Sample modules are template switches, so a generated project may have fewer schemas.
- Column-level detail for each module is in its module note.

## Registering a module context

Three pieces, all visible in the Sample module.

**1. The module's registration** (`SampleModule.AddSampleModule`):

```csharp
services.AddModuleDbContext<SampleDbContext>(SampleDbContext.Schema);
services.AddOutbox<SampleDbContext>(assembly);                 // only if the module raises domain events
services.AddScoped<ILeaveRequestRepository, LeaveRequestRepository>();
services.AddScoped<IUnitOfWork>(sp => sp.GetRequiredService<SampleDbContext>());
```

**2. The context** (`Infrastructure/Persistence/{Module}DbContext.cs`, `internal sealed`, implements the module's `IUnitOfWork`):

```csharp
protected override void ConfigureConventions(ModelConfigurationBuilder b) => b.ApplyDefaultConventions();

protected override void OnModelCreating(ModelBuilder modelBuilder)
{
    modelBuilder.HasDefaultSchema(Schema);
    modelBuilder.ApplyConfigurationsFromAssembly(typeof(SampleDbContext).Assembly);
    modelBuilder.ApplyOutbox();                  // or ApplyInbox(); both need HasDefaultSchema first
    modelBuilder.ApplySoftDeleteQueryFilters();  // last, after the entities are configured
}
```

**3. One `IEntityTypeConfiguration<T>` per entity** in the same folder.

What `AddModuleDbContext<TContext>(schema, connectionStringName = "Database", includeInMigrations = true)` does (`ModuleDbContextExtensions`):

| Effect | Detail |
| --- | --- |
| Provider | `UseSqlServer` with `EnableRetryOnFailure()` (the retrying execution strategy) |
| History table | `__EFMigrationsHistory` in the module's schema |
| Connection string | Read from `IConfiguration` **when a context is created**, not at registration, so test overrides apply |
| Interceptors | The four save-time interceptors, in the order below |
| Health check | `AddDbContextCheck<TContext>(name: schema, tags: ["ready"])`, part of `/health/ready` |
| Migration list | Adds a `ModuleDbContextRegistration(typeof(TContext))` singleton unless `includeInMigrations` is false. `MigrateModuleDatabasesAsync` walks these in registration order |

`AddInfrastructureCommon(configuration)` must run first. It validates `ConnectionStrings:Database` on start (`[Required]`, the host does not start without it), registers the interceptors, the Dapper factory, the concurrency exception handler, Dapper's `DateOnly` type handler, and the `platform` context (which is why `platform` is always first in the migration order).

## Save-time interceptors, in order

All four are EF Core `SaveChangesInterceptor`s hooked on both `SavingChanges` and `SavingChangesAsync`. Time comes from `TimeProvider`, the user from `ICurrentUser`.

| # | Interceptor | Lifetime | Acts on | Does |
| --- | --- | --- | --- | --- |
| 1 | `AuditableEntityInterceptor` | scoped | `IAuditable` entries | `Added`: sets `CreatedAt`, `CreatedBy`. `Modified`: sets `UpdatedAt`, `UpdatedBy` |
| 2 | `SoftDeleteInterceptor` | scoped | `ISoftDeletable` entries in state `Deleted` | Resets the entry to `Unchanged`, then sets `IsDeleted = true`, `DeletedAt`, `DeletedBy`. The SQL is an `UPDATE` of only those three columns |
| 3 | `AuditTrailInterceptor` | scoped | Entities marked `[Audited]` | Adds one outbox row holding the change set of the save. Detail: [[modulith-backend Module - Audit]] |
| 4 | `DomainEventsToOutboxInterceptor` | singleton | Tracked `IHasDomainEvents` entities | Serialises each raised domain event into an `OutboxMessage` (id from `SequentialGuid`), then clears the events. Detail: [[modulith-backend - Events, Outbox and Jobs]] |

Why this order:

- **Stamps before soft delete.** At step 1 a deleted entity is still `Deleted`, so it gets no `UpdatedAt/By`. A soft delete therefore writes `DeletedAt/By` and leaves `UpdatedAt/By` alone.
- **Audit trail after both.** A soft delete is already an update of `IsDeleted` when the trail reads it, and the stamps are already set (and skipped by rule).
- **Audit trail before domain events.** Both kinds of outbox row are plain tracked entities in the same save, so the business change, its audit record and its events commit together or not at all (ADR 0007).

Limits worth knowing:

- Stamps are written through EF property entries, so private setters are fine. `CreatedBy` / `UpdatedBy` / `DeletedBy` are null for background work (no current user).
- **Soft delete covers the entity itself only.** Owned or cascade-deleted dependents that EF marks `Deleted` with it are hard-deleted unless they are `ISoftDeletable` too. `AuthDbContext` sets `ChangeTracker.CascadeDeleteTiming = CascadeTiming.OnSaveChanges` so a soft-deleted user keeps its password history and role assignments.
- `ExecuteUpdate`, `ExecuteDelete` and raw SQL bypass the change tracker, so no interceptor runs for them.
- If a save fails, the outbox rows stay tracked, so retrying on the **same** context is safe. Discard the context and the raised events are lost.

## Entity base types and marker interfaces

All in `TemplateName.SharedKernel`, which has no package or project dependency (an architecture test enforces it), so a module's `Domain` folder depends on nothing else.

| Type | What it gives |
| --- | --- |
| `Entity<TId>` | `Id` with a protected setter |
| `AggregateRoot<TId>` | `Entity<TId>` plus `protected Raise(IDomainEvent)`, `DomainEvents`, `ClearDomainEvents()`. Implements `IHasDomainEvents` |
| `IAuditable` | `CreatedAt` (`DateTime`), `CreatedBy` (`Guid?`), `UpdatedAt` (`DateTime?`), `UpdatedBy` (`Guid?`). Getters only |
| `ISoftDeletable` | `IsDeleted`, `DeletedAt` (`DateTime?`), `DeletedBy` (`Guid?`). Getters only |
| `SequentialGuid` | `Create(DateTimeOffset)`, the key generator |
| `[Audited]`, `[AuditIgnore]`, `[AuditMask]` | Opt an entity into the audit trail. See [[modulith-backend Module - Audit]] |

- There is **no row-version interface**. An entity that wants optimistic concurrency declares `public byte[] RowVersion { get; private set; } = [];` and its configuration calls `.IsRowVersion()`.
- Entities implementing both `IAuditable` and `ISoftDeletable` today: `LeaveRequest` (Sample), `User` and `Role` (Auth). Nothing else is soft-deletable.
- An entity has a private parameterless constructor for EF and a static factory or domain verb for callers (`LeaveRequest.Submit(...)`).
- The configuration must `Ignore` the `DomainEvents` property of an aggregate.

## Sequential GUID keys (ADR 0004)

`SequentialGuid.Create(timestamp)` fills bytes 0 to 9 with cryptographically random data and writes the Unix millisecond count as a 48-bit big-endian integer into **bytes 10 to 15**.

Why not the obvious choices:

| Option | Problem |
| --- | --- |
| `Guid.CreateVersion7()` | Puts the timestamp in the first bytes. SQL Server compares `uniqueidentifier` by bytes 10 to 15 first, so v7 ids look random and still split pages in the clustered index |
| `NEWSEQUENTIALID()` column default | The id is unknown until the insert, so an aggregate cannot raise an event carrying its own id, and id creation is tied to the database |
| `SequentialGuid` (chosen) | Sequential for SQL Server, known before the save, unit-tested against `SqlGuid` ordering |

Accepted costs: ordering is at millisecond resolution only (ids from the same millisecond sort randomly among themselves); the ids are not UUID v7, so another system sees no time order; the creation time can be read out of the id. Revisit if PostgreSQL is added, where v7 is the right choice.

Rule in practice: `Id = SequentialGuid.Create(now)` inside the factory, with `now` passed in from `TimeProvider`, and `builder.Property(x => x.Id).ValueGeneratedNever()` in the configuration. An `[Audited]` entity must follow this or the audit architecture test fails.

## Writes: EF Core, repositories and `IUnitOfWork`

- A command handler takes a repository interface and `IUnitOfWork`, both defined in the module's `Application/Abstractions/`. The repository (in `Infrastructure/Persistence/`) wraps `context.Set<T>()`; the context itself is registered as the unit of work.
- **`IUnitOfWork` is per module, not a building block.** Each module declares its own `internal interface IUnitOfWork` and adds the save variants it needs:

| Module | Members beyond `SaveChangesAsync` | Answers `false` (and clears the change tracker) when |
| --- | --- | --- |
| Sample | none | |
| Auth | `TrySaveChangesAsync` | An optimistic-concurrency check fails. For handlers whose answer must not depend on the race (login, where a 409 would reveal that the account exists) |
| Auth | `SaveChangesUnlessDuplicateAsync(indexName)` and an overload taking several names | SQL Server error 2601 or 2627 names one of the given unique indexes (`UniqueIndexNames`). Any other unique violation still throws |
| Notifications | `SaveChangesUnlessInboxDuplicateAsync` | The only failure is the inbox primary key (another delivery of the same event saved first) |
| Notifications | `SaveChangesUnlessConflictAsync` | A concurrency failure or any 2601 / 2627 violation |
| Audit | `SaveChangesUnlessInboxDuplicateAsync` | As for Notifications |

- One `SaveChanges` is one transaction in one context. There is no cross-module transaction.
- **Own transactions need the execution strategy.** Because contexts use the retrying strategy, a handler that opens its own transaction must run it through `Database.CreateExecutionStrategy()`. `AuthSeeder` is the one place that does so today.
- Seeing soft-deleted rows through EF: `IgnoreQueryFilters([ModelConventions.SoftDeleteFilterName])`. Named filters (EF Core 10) mean this lifts only the soft-delete filter, leaving room for a tenant filter later. `UserRepository` is the one caller today.

## Reads: Dapper

**The rule.** Query handlers do not use the `DbContext`. They inject `IDbConnectionFactory` (`TemplateName.Application.Common.Data`), which has one method:

```csharp
Task<DbConnection> OpenConnectionAsync(CancellationToken cancellationToken);
```

`SqlConnectionFactory` (singleton) returns an already-open `SqlConnection` on `ConnectionStrings:Database` and disposes it if opening fails.

**How a read is written** (`GetLeaveRequestByIdQueryHandler` is the model):

```csharp
private const string Sql = """
    SELECT Id, EmployeeId, StartDate, EndDate, Reason, Status, ApproverId, CreatedAt
    FROM sample.LeaveRequests
    WHERE Id = @Id AND IsDeleted = 0
    """;

await using var connection = await connectionFactory.OpenConnectionAsync(cancellationToken);
var row = await connection.QuerySingleOrDefaultAsync<LeaveRequestResponse>(
    new CommandDefinition(Sql, new { Id = query.LeaveRequestId }, cancellationToken: cancellationToken));
return row with { CreatedAt = DateTime.SpecifyKind(row.CreatedAt, DateTimeKind.Utc) };
```

Checklist for every Dapper query:

- SQL in a `const string`, schema-qualified table name, every value a parameter, `CommandDefinition` so the cancellation token is passed.
- **`IsDeleted = 0` on every soft-deletable table**, including joined ones. The EF filter does not apply.
- Select columns in the order of the response record's constructor: Dapper binds a positional record by position.
- Mark `datetime2` values `DateTimeKind.Utc` before returning them, or they serialise without the `Z`.
- `DateOnly` works both ways through the registered `DateOnlyTypeHandler` (SqlClient returns `date` as `DateTime`).
- An integration test must prove soft-deleted rows stay hidden (for example `Soft_deleted_users_are_not_listed`, `Soft_deleted_user_is_not_found`).

At this commit the factory is injected in 17 module files: Auth 11, Notifications 3, Sample 2, Audit 1. List queries add keyset (cursor) paging on top of this shape: see [[modulith-backend - API Conventions]].

## Optimistic concurrency

| Mechanism | Where |
| --- | --- |
| `rowversion` column (`IsRowVersion()`) | `sample.LeaveRequests`, `auth.Users`, `auth.Roles`, `notify.UserSettings`, `platform.JobStates` |
| `IsConcurrencyToken()` on ordinary columns | `auth.UserMfaMethods` (`SecretEncrypted`, `ConfirmedAt`), `notify.Deliveries` (`LockedUntil`, `Status`) |

- **Default outcome.** A `DbUpdateConcurrencyException` that reaches the HTTP boundary is turned into **409 `concurrency.conflict`** by `ConcurrencyExceptionHandler` (logged at Warning; message localised). `AddInfrastructureCommon` must be called before `AddWebCommon` so this handler runs before the global one.
- **What it protects.** In Sample the row version is not sent to or from the client (no `ETag` / `If-Match`). It guards the read-modify-write inside one request: two simultaneous approvals of one leave request give one success and one 409.
- **Conflict-retry helper.** `ConflictRetry.SaveAsync(unitOfWork, stageChangesAsync, cancellationToken)` lives in the **Notifications module** (`Application/Preferences/`), not in a building block. It calls `stageChangesAsync` (read the current rows, stage the changes), then `SaveChangesUnlessConflictAsync`; on a conflict the context has been cleared, so it stages again from fresh reads. `MaxAttempts = 3`, and the last attempt is a plain save, so a conflict that still remains throws (and becomes the 409). Used for a user's own preferences and quiet hours and for the administrator's delivery retry, where "last one wins" is the right answer.
- Auth takes the other route for races it must hide: `TrySaveChangesAsync` and `SaveChangesUnlessDuplicateAsync` return `false` and the handler gives its normal answer.

## Column and naming conventions

| Thing | Convention | Enforced by |
| --- | --- | --- |
| Schema | Lower-case module name (`sample`, `auth`) | review |
| Table | PascalCase plural (`LeaveRequests`); set with `ToTable` | review |
| Column | PascalCase. PK `Id`; FK `{Entity}Id`; booleans `Is…` / `Has…`; timestamps `{Event}At`; dates `{Name}Date`; hashes `{Name}Hash`; encrypted values `{Name}Encrypted` | review |
| Index | EF default `IX_{Table}_{Columns}`. A unique index a handler reacts to gets an explicit `HasDatabaseName` from a constant (`UniqueIndexNames`) | review |
| `DateTime`, `DateTime?` | `datetime2(3)`, stored UTC (a local value is converted, an unspecified one is taken as UTC), read back as `DateTimeKind.Utc` | `ApplyDefaultConventions()` |
| `DateTimeOffset`, `DateTimeOffset?` | The same `datetime2(3)` column holding the UTC instant, read back with offset zero. **The original offset is not kept** | `ApplyDefaultConventions()` |
| `DateOnly` | `date` (EF default) | |
| Enum | Explicit numeric values that never change or get reused (rule T5); no `Enum` suffix. A `: byte` enum maps to `tinyint` (Sample, Notifications); an enum with no declared type maps to `int` by EF default (Auth declares none). Stored as a string only where the name is the contract: `audit.AuditTrails.Action` is `varchar(16)` | review |
| String | Always an explicit `HasMaxLength`, with the limit as a constant next to the configuration or on the entity (`LeaveRequestConfiguration.ReasonMaxLength = 500`) so validators reuse it. `nvarchar(max)` only where stated (`notify.Notifications.Data`). `IsUnicode(false)` is rare | review |
| Key | `uniqueidentifier`, `ValueGeneratedNever()`, value from `SequentialGuid` | architecture test for audited entities |
| Soft-deletable unique index | Filtered `[IsDeleted] = 0`, so a deleted user frees its email and a deleted role its name | integration test |
| List indexes | One per sort, ending in `(sort column, Id)` to match the keyset `ORDER BY` | review |

`sample.LeaveRequests` as generated: `Id uniqueidentifier`, `EmployeeId uniqueidentifier`, `StartDate date`, `EndDate date`, `Reason nvarchar(500)`, `Status tinyint`, `ApproverId uniqueidentifier null`, `RowVersion rowversion`, the four `IAuditable` columns and the three `ISoftDeletable` columns (`datetime2(3)` / `uniqueidentifier null` / `bit`).

## Migrations in code

- Each context keeps its migrations beside it: `src/Modules/{Module}/TemplateName.Modules.{Module}/Infrastructure/Persistence/Migrations/`; the `platform` ones are in `src/BuildingBlocks/TemplateName.Infrastructure.Common/Idempotency/Migrations/`.
- **One history table per schema** (`[auth].[__EFMigrationsHistory]`, and so on), so deleting a module removes its migrations with it and no module's history blocks another's.
- Migration classes and model snapshots are `public` (the only public types in a module besides `{Module}Module`).
- Names are PascalCase `{Verb}{What}`; the first one in a module is `Initial{Module}`.
- **There are no EF migration bundles** and **no design-time factory** (`IDesignTimeDbContextFactory`). `dotnet ef` builds the API host as the startup project, which is why every command names it.

Migrations at this commit:

| Context | Migrations |
| --- | --- |
| `platform` | `InitialPlatform`, `AddIdempotencyLockId`, `AddJobStatesAndExpiryIndex` |
| `auth` | `InitialAuth`, `AddSessionListIndexes`, `AddUserListIndexes`, `AddRoleAndAuditLogListIndexes`, `AddMultiFactorAuthentication`, `AddCleanupIndexes`, `AddExternalLogins` |
| `notify` | `InitialNotifications`, `AddDeliveryAdminIndexes`, `AddCleanupIndexes` |
| `sample` | `InitialSample`, `AddLeaveRequestListIndexes`, `AddCleanupIndexes` |
| `audit` | `CreateAuditSchema` |

### Add a migration for one module

```bash
dotnet tool restore
dotnet ef migrations add {Verb}{What} \
  --project src/Modules/{Module}/TemplateName.Modules.{Module} \
  --startup-project src/Host/TemplateName.Api \
  --context {Module}DbContext \
  --output-dir Infrastructure/Persistence/Migrations
```

`--context` is required because the host registers several contexts. For the `platform` schema the project is `src/BuildingBlocks/TemplateName.Infrastructure.Common`, the context `PlatformDbContext` and the output folder `Idempotency/Migrations` (inferred from where the existing files sit; the docs give only the module form).

### How migrations are applied

`MigrateModuleDatabasesAsync` is the single code path. It validates `ConnectionStrings:Database`, then calls `Database.MigrateAsync` on every registered context in registration order: `platform`, then `auth`, `notify`, `sample`, `audit` (the order of the `Add…Module` calls in `Program.cs`).

| Where | How |
| --- | --- |
| Local development | Set `Database:ApplyMigrationsOnStartup` to `true` (user secrets, an environment variable or a git-ignored `appsettings.Development.json`); the host migrates before it serves. `appsettings.json` ships `false`. Without it a fresh database stops the host at Auth seeding with `Invalid object name` |
| Integration tests | The test harness calls the method once |
| Deployed environments | `dotnet TemplateName.Api.dll migrate` builds the host, runs the same method and exits without starting Kestrel or any background service, returning 0 or 1 |

The `migrate` step in the pipeline, the DDL login versus the runtime login, and what to do when a migration fails are in [[modulith-backend - Docker and Deployment]].

### Expand, then contract

The pipeline migrates before it replaces the application, so for a while the old code runs on the new schema. A change old code can observe therefore ships in phases: a release that only adds (column, table, index) with code that works with both shapes, a release that moves to the new structure, and a later release that drops or renames. That last migration carries `[ContractMigration("reason")]` (`TemplateName.Infrastructure.Common.Persistence`; the reason is required and names the release that stopped using the column or table). The architecture test `Every_migration_in_the_repository_is_additive_or_marked` reads every migration's `Up` operations and fails for an unmarked drop or rename and for a marker on a migration that contracts nothing. No migration carries the marker today. The compatibility policy, the guard's limits and the maintenance-mode release are in [[modulith-backend - Versioning and Releasing]].

## The Data Protection key table

`auth.DataProtectionKeys` holds the ASP.NET Core Data Protection key ring: `Id int identity`, `FriendlyName nvarchar(max) null`, `Xml nvarchar(max) null`.

- `AuthDbContext` implements `IDataProtectionKeyContext` and maps the table; `AuthModule` calls `AddDataProtection().SetApplicationName(...).PersistKeysToDbContext<AuthDbContext>()`. The application name is `Auth:DataProtection:ApplicationName`, default `TemplateName`.
- `AddInfrastructureCommon` registers Data Protection **without** a key store. The key ring lives in the database only because Auth adds it; a host without Auth falls back to keys on the local file system, which does not work across instances.
- One shared ring means a value protected by one instance (an MFA secret, a protected event payload) can be read by another. **Losing the table, or changing the application name, makes every protected value unreadable.** Back it up with the rest of the database.
- The table is created by `InitialAuth`. What is protected with it and why: [[modulith-backend - Auth and Security]].

## How to add an entity and its table

1. **Domain.** Add `Domain/{Things}/{Thing}.cs`: `internal sealed class Thing : AggregateRoot<Guid>` (or `Entity<Guid>`), private parameterless constructor, a static factory that sets `Id = SequentialGuid.Create(now)` and takes `now` as a parameter. Add `IAuditable` and/or `ISoftDeletable` with private-set properties if wanted, a `byte[] RowVersion` if concurrent edits matter, and `[Audited]` if an administrator must be able to explain changes.
2. **Configuration.** Add `Infrastructure/Persistence/{Thing}Configuration.cs`: `ToTable("Things")`, `HasKey`, `Property(x => x.Id).ValueGeneratedNever()`, `HasMaxLength` on every string, `IsRowVersion()`, indexes (one per list sort ending in `Id`; filtered `[IsDeleted] = 0` for a unique index on a soft-deletable table), `Ignore(x => x.DomainEvents)`. `ApplyConfigurationsFromAssembly` picks it up; the context needs no `DbSet`.
3. **Repository.** Add `I{Thing}Repository` in `Application/Abstractions/` and its implementation in `Infrastructure/Persistence/`; register it scoped in `{Module}Module`.
4. **Events.** If the entity raises domain events, the context must call `ApplyOutbox()` and the module `AddOutbox<TContext>(assembly)`. The same is required for any `[Audited]` entity.
5. **Migration.** Run the `dotnet ef migrations add` command above with a `{Verb}{What}` name. Read the generated `Up`: it must only add. Commit the migration, its `.Designer.cs` and the updated snapshot.
6. **Apply.** Start the host with `Database:ApplyMigrationsOnStartup=true`, or run the `migrate` mode.
7. **Write side.** Command handler: repository + `IUnitOfWork.SaveChangesAsync`.
8. **Read side.** Query handler with Dapper, `IsDeleted = 0` if soft-deletable, UTC kind on timestamps.
9. **Tests.** An integration test for the round trip, one proving a soft-deleted row is hidden from each Dapper query, and (if audited) an update to the pinned list in `AuditingTests`. See [[modulith-backend - Testing]].

For a whole new module, the `modulith-module` item template creates the context, schema constant and first registration: [[modulith-backend - Starting a New Project]].

## Configuration

| Key | Default | Validation | Meaning |
| --- | --- | --- | --- |
| `ConnectionStrings:Database` | empty in `appsettings.json` | Required, checked on start | The one SQL Server connection string for every context and for Dapper. Supply by user secrets or `ConnectionStrings__Database` |
| `Database:ApplyMigrationsOnStartup` | `false` | none | Migrate every registered context before the pipeline starts. Local development only |
| `Auth:DataProtection:ApplicationName` | `TemplateName` | none | Data Protection application name for the shared key ring |

`Retention:*` (outbox, inbox, batch size) is bound in the same folder but belongs to [[modulith-backend - Events, Outbox and Jobs]]. Redis is not a data store here: [[modulith-backend - Caching and Redis]].

## Gotchas

- **"Development only" is a convention, not a guard.** `Program.cs` checks only the `Database:ApplyMigrationsOnStartup` flag, not the environment. Setting it in production would migrate on start with the runtime login.
- **Dapper has no retry.** EF contexts use `EnableRetryOnFailure`; `SqlConnectionFactory` opens a plain `SqlConnection`, so a transient fault on a read surfaces as an exception.
- **The Dapper factory knows one connection string.** `AddModuleDbContext` accepts another `connectionStringName`, but `IDbConnectionFactory` always opens `ConnectionStrings:Database`. A module moved to its own database would need its own factory.
- **Schema names are typed twice.** EF takes the schema from the context constant; Dapper SQL spells it in the string (`sample.LeaveRequests`). Renaming a schema means editing every query.
- **A soft delete does not touch `UpdatedAt`.** Sort or sync on `DeletedAt` for deletions.
- **No restore helper.** Nothing in the building blocks sets `IsDeleted` back to false; the audit trail has a `Restored` action for when a module does it.
- **`DateTimeOffset` loses its offset** on the way in. Store the zone separately if it matters.
- **A `HasDefaultValue` column is store-generated** to EF, which also takes it out of the audit trail.
- **A failed save followed by `false` clears the change tracker** in the `…Unless…` and `Try…` variants. Anything else staged on that context in the request is gone too; re-read before saving again.
- **Never edit an applied migration.** Each migration runs in its own transaction; a failed run resumes after the last applied one.
- **`OPENJSON` is used by the scheduler**, so the database needs compatibility level 130 or later (SQL Server 2016 and later by default).

## Doc vs code

Code wins. Checked `docs/building-blocks/infrastructure-common.md`, `shared-kernel.md`, `docs/architecture/overview.md` (schema table), `docs/services/api.md` (Database, Migrations), `docs/deployment/migrations.md`, `docs/coding-conventions.md` and ADRs 0003, 0004, 0006 against `src/`.

- **ADR 0006 names two interceptors**; code registers four (`AuditTrailInterceptor` and `DomainEventsToOutboxInterceptor` came later). `infrastructure-common.md` is current.
- **ADR 0006 says the convention covers `DateTime`**; `ApplyDefaultConventions` also maps `DateTimeOffset` to `datetime2(3)`. `infrastructure-common.md` is current.
- **ADR 0006 and the `DatabaseOptions` comment say migrate-on-start is "Development only"**; nothing in code checks the environment, only the flag. The ADR's own amendment already notes that the Development settings file is no longer committed.
- **`docs/coding-conventions.md` says a module's first migration is `Initial{Module}`**; Audit's is `CreateAuditSchema`.
- **No design-time factory and no shared `IUnitOfWork` exist**, though both are easy to assume: `dotnet ef` relies on the startup project, and each module declares its own `IUnitOfWork`. `Application.Common/Data/` holds only `IDbConnectionFactory`. The docs do not claim otherwise.
- **The conflict-retry helper is module code** (`Notifications`), not a building block.
- Everything else checked matches: the schema and table list in `overview.md` against all five model snapshots, the interceptor order, the `AddModuleDbContext` signature and effects, `SequentialGuid`'s byte layout, the `dotnet ef` command shape, the `appsettings.json` default, the registration order in `Program.cs`, the `DataProtectionKeys` columns.

Not verified:

- I did not run `dotnet ef` (the checkout is read-only), so the command and the claim that it works without a design-time factory rest on the docs and the host's `EntityFrameworkCore.Design` reference.
- I did not check that every one of the 17 Dapper files has its own soft-delete test, only that such tests exist for the main paths.
- Which Auth enums are persisted, and as what, was not traced column by column.

## Open questions

- Is the per-module `IUnitOfWork` worth lifting into `Application.Common` once a third module needs `TrySaveChangesAsync`, or is the duplication the point?
- Should `ConflictRetry` move to a building block before a second module copies it?
- Would an environment check on `ApplyMigrationsOnStartup` (refuse outside Development) be safer than the convention?
- A Roslyn analyzer or architecture test for "Dapper SQL on a soft-deletable table without `IsDeleted = 0`" would replace per-query tests. Worth building before tenancy adds a second filter to repeat?
- The upgrade-path test (migrate from the previous release over data) is required by ADR 0031 but not shipped. Who writes it in a generated project such as a future [[gma-api]] style service?

## Source

- Persistence building block: [Persistence/](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence) · [ModuleDbContextExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/ModuleDbContextExtensions.cs) · [ModelConventions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/ModelConventions.cs) · [AuditableEntityInterceptor.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/AuditableEntityInterceptor.cs) · [SoftDeleteInterceptor.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/SoftDeleteInterceptor.cs) · [DomainEventsToOutboxInterceptor.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Outbox/DomainEventsToOutboxInterceptor.cs) · [MigrationExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/MigrationExtensions.cs) · [ContractMigrationAttribute.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/ContractMigrationAttribute.cs) · [ConcurrencyExceptionHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/ConcurrencyExceptionHandler.cs) · [SqlConnectionFactory.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/SqlConnectionFactory.cs) · [UtcDateTimeConverter.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/UtcDateTimeConverter.cs) · [UtcDateTimeOffsetConverter.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/UtcDateTimeOffsetConverter.cs) · [DateOnlyTypeHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Persistence/DateOnlyTypeHandler.cs) · [InfrastructureServiceCollectionExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/InfrastructureServiceCollectionExtensions.cs) · [PlatformDbContext.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Idempotency/PlatformDbContext.cs) · [platform migrations](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Idempotency/Migrations)
- SharedKernel and Application.Common: [Entity.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/Entity.cs) · [AggregateRoot.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/AggregateRoot.cs) · [IAuditable.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/IAuditable.cs) · [ISoftDeletable.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/ISoftDeletable.cs) · [SequentialGuid.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/SequentialGuid.cs) · [IDbConnectionFactory.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Application.Common/Data/IDbConnectionFactory.cs)
- Sample module: [SampleModule.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/SampleModule.cs) · [SampleDbContext.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Infrastructure/Persistence/SampleDbContext.cs) · [LeaveRequestConfiguration.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Infrastructure/Persistence/LeaveRequestConfiguration.cs) · [LeaveRequestRepository.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Infrastructure/Persistence/LeaveRequestRepository.cs) · [LeaveRequest.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Domain/LeaveRequests/LeaveRequest.cs) · [IUnitOfWork.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Application/Abstractions/IUnitOfWork.cs) · [GetLeaveRequestByIdQueryHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Application/LeaveRequests/GetById/GetLeaveRequestByIdQueryHandler.cs) · [ApproveLeaveRequestCommandHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Application/LeaveRequests/Approve/ApproveLeaveRequestCommandHandler.cs) · [InitialSample migration](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Infrastructure/Persistence/Migrations/20261007083612_InitialSample.cs)
- Auth module: [AuthDbContext.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth/Infrastructure/Persistence/AuthDbContext.cs) · [IUnitOfWork.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth/Application/Abstractions/IUnitOfWork.cs) · [UniqueIndexNames.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth/Application/Abstractions/UniqueIndexNames.cs) · [UserConfiguration.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth/Infrastructure/Persistence/UserConfiguration.cs) · [AuthModule.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth/AuthModule.cs) · [Auth migrations](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth/Infrastructure/Persistence/Migrations)
- Notifications and Audit: [NotificationsDbContext.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Notifications/TemplateName.Modules.Notifications/Infrastructure/Persistence/NotificationsDbContext.cs) · [ConflictRetry.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Notifications/TemplateName.Modules.Notifications/Application/Preferences/ConflictRetry.cs) · [AuditDbContext.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Audit/TemplateName.Modules.Audit/Infrastructure/Persistence/AuditDbContext.cs)
- Host and tests: [Program.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Host/TemplateName.Api/Program.cs) · [HostCommand.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Host/TemplateName.Api/HostCommand.cs) · [appsettings.json](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Host/TemplateName.Api/appsettings.json) · [PersistenceTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.IntegrationTests/Persistence/PersistenceTests.cs) · [MigrationTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/MigrationTests.cs) · [Directory.Packages.props](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/Directory.Packages.props)
- Docs: [infrastructure-common.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/building-blocks/infrastructure-common.md) · [shared-kernel.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/building-blocks/shared-kernel.md) · [architecture/overview.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/architecture/overview.md) · [deployment/migrations.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/deployment/migrations.md) · [services/api.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/services/api.md) · [coding-conventions.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/coding-conventions.md) · [ADR 0003](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/adr/0003-sql-server-only-v1.md) · [ADR 0004](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/adr/0004-sql-server-ordered-sequential-guids.md) · [ADR 0006](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/adr/0006-ef-core-writes-dapper-reads.md)

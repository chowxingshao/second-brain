---
created: 2026-11-12
tags: [gma, gma-api, api, database, efcore]
---

# gma-api - Database and Migrations

How `gma-api` stores data: one SQL Server database with a schema per module, a `DbContext` per schema, the save interceptors, the EF Core migration commands, how migrations run in development and production, seeding, and mapping conventions.

Related: [[Greenstem Management]] · [[gma-api]] · [[gma-api - Architecture]] · [[gma-api - Auth and Security]] · [[gma-api - Deployment]] · [[GMA - Decisions]] · [[GMA - Glossary]]

Last checked against source: 2026-11-12

## Strategy: one database, schema per module

GMA runs on **one SQL Server database** with **one schema per module**. This is the modular-monolith middle ground between a shared schema and a database per service.

- **Ownership per module**: a module's tables live in its own schema. No other module reads or writes them; cross-module data goes through ports. See [[gma-api - Architecture]].
- **Operationally simple**: one database to provision, back up and connect to.
- **Independent migrations**: each schema has its own history table, `[<schema>].[__EFMigrationsHistory]`, so modules evolve without colliding.
- **Extraction path**: if a module ever becomes its own service, "its schema" becomes "its database". The boundary is already drawn.

Trade-off: the strongest isolation (a physical database per module) is not enforced. Acceptable at GMA's scale.

## Schemas and tables

From `06-database-and-migrations.md`. The doc lists the main schemas explicitly and says the rest follow the same rule.

| Schema | Owner | Tables |
| --- | --- | --- |
| `identity` | [[gma-api Module - Identity]] | `users` (with active session id, profile picture media id, activation profile: NRIC, birthday, contact, TIN, EPF), `departments`, `refresh_tokens` (with session id and platform), `one_time_tokens`, `otp_codes` |
| `auth` | [[gma-api Module - Auth]] (inside the Identity project) | Not listed in the doc |
| `department` | [[gma-api Module - Department]] | Not listed in the doc |
| `handbook` | [[gma-api Module - Handbook]] | `categories`, `contents`, `content_media`, `content_reads` |
| `media` | [[gma-api Module - Media]] | `media_objects` (metadata; the bytes live in file storage) |
| `notifications` | [[gma-api Module - Notifications]] | `notifications`, `device_tokens` |
| `leave` | [[gma-api Module - Leave]] | `leave_requests`, `leave_request_days`, `leave_request_media`, `leave_entitlements` |
| `publicholidays` | [[gma-api Module - Public Holidays]] | `public_holidays` |
| `moments` | [[gma-api Module - Moments]] | `moments`, `moment_media`, `moment_likes`, `moment_comments` |
| `announcements` | [[gma-api Module - Announcements]] | `announcements` |
| `attendance` | [[gma-api Module - Attendance]] | `attendance_days`, `attendance_sessions` |
| `workschedule` | [[gma-api Module - Work Schedule]] | `work_schedules`, `work_schedule_days`, `work_schedule_assignments` |
| `officelocation` | [[gma-api Module - Office Location]] | `office_locations` |
| `payroll` | [[gma-api Module - Payroll]] | `employee_pay_profiles`, `pay_rules` |
| `forms` | [[gma-api Module - Forms]] | Not listed in the doc |
| `events` | [[gma-api Module - Events]] | Not listed in the doc |
| `dashboard` | [[gma-api Module - Dashboard]] | Home screen settings only (the admin-set header image) |
| (none) | [[gma-api Module - Calendar]] | Pure aggregator: no schema, no `DbContext`, no migrations |

Other feature modules ([[gma-api Module - Chat]], [[gma-api Module - Notes]], [[gma-api Module - Reminders]], [[gma-api Module - Tickets]], [[gma-api Module - Activity]]) follow the same pattern; their schemas are not listed in the doc. The CI/CD doc counts **23 `DbContext`s** in total.

Two things stand out:

- `departments` appears in the `identity` schema in the diagram, while a separate `department` schema is also listed. See [[#Open questions]].
- Identity owns both the `identity` and `auth` schemas with two separate `DbContext`s, because the Auth project was merged into Identity (ADR-001 step 3) but the data was kept apart.

## DbContext per module

Each module owns a `DbContext` that:

- declares its schema as a constant, e.g. `public const string Schema = "leave";`
- calls `HasDefaultSchema(Schema)` in `OnModelCreating`
- applies only its own entity configurations with `ApplyConfigurationsFromAssembly(...)`

Registration happens in the module's `IModule.RegisterServices`:

```csharp
services.AddDbContext<LeaveDbContext>((sp, options) =>
{
    options.UseSqlServer(configuration.GetConnectionString("Default"),
        sql => sql.MigrationsHistoryTable("__EFMigrationsHistory", LeaveDbContext.Schema));
    options.AddInterceptors(
        sp.GetRequiredService<AuditableEntityInterceptor>(),
        sp.GetRequiredService<DomainEventsInterceptor>()); // rich modules only
});
```

The point of this snippet: every module reads the **same** `Default` connection string, puts its history table in **its own** schema, and attaches the shared interceptors.

There is no generic repository. Slices use the `DbContext` and its `DbSet`s directly, which already act as unit of work and repository.

## Interceptors

Both live in `GMA.SharedKernel/Persistence/`, are registered as **scoped** in `AddSharedKernel()`, and are resolved per request.

| Interceptor | What it does | Attached to |
| --- | --- | --- |
| `AuditableEntityInterceptor` | On save, stamps `CreatedBy` and `CreatedOn` on new `IAuditable` entities, and `ModifiedBy` and `ModifiedOn` on new or changed ones. The user is `ICurrentUser.Email`, else `UserId`, else `"system"`. | Every module `DbContext` |
| `DomainEventsInterceptor` | **After** the save commits, collects domain events from tracked aggregates, clears them, and publishes each through MediatR `IPublisher`. | Rich-domain modules such as Leave |

Why post-commit dispatch: event handlers never see uncommitted state. The cost is that events are in-process and not durable; guaranteed delivery would need an outbox.

To get audit columns, an entity implements `IAuditable`. To raise events, it derives from `AggregateRoot` and calls `Raise(...)`.

## Mapping conventions

| Concern | Convention |
| --- | --- |
| Keys | `Guid Id`, assigned by the entity or aggregate, not by the database |
| Enums | Stored as strings with `HasConversion<string>()` for readability |
| Strings | Explicit `HasMaxLength(...)` on every string column |
| Indexes | On common filter columns such as `EmployeeId`, `Status`, `Category` |
| Domain events | `builder.Ignore(x => x.DomainEvents)`; never persisted |
| Reads | `AsNoTracking()` and projection to a DTO |
| Paging | Entities implement `ICursorKey` (`Id` and `CreatedOn`) for keyset pagination over `(CreatedOn, Id)` |
| Timestamps | Stored without an offset, as server-local wall-clock time |
| Configuration files | `Persistence/*Configuration.cs` per entity |

## Design-time factory

Every module with a `DbContext` has an `IDesignTimeDbContextFactory<T>` in `Persistence/`, e.g. `LeaveDbContextFactory`.

- `dotnet ef` uses it to build the context directly, so migration commands **never boot the API host** and never trigger startup side effects such as dev seeding.
- If a migration command starts the app, the module is missing its factory.
- The factory's connection string is for tooling only. It comes from `DesignTimeConnectionString.Get()`, which walks up to `src/GMA.Api/appsettings.json` so tooling and runtime read the same file.

## Connection string

- There is **one** connection string, `ConnectionStrings:Default`. Modules never define their own.
- Committed `appsettings.json` holds a placeholder. The real local value goes in the git-ignored `src/GMA.Api/appsettings.Development.local.json`.
- Production overrides it through configuration (`appsettings.Production.json`, written from the `APPSETTINGS_PRODUCTION` GitHub secret) or the environment variable form `ConnectionStrings__Default`.
- Never commit a real connection string. `appsettings.*.local.json` and `secrets.json` are git-ignored.

## Migration workflow

All commands run from the **repository root** of `gma-api`. The pattern:

- `--startup-project` is always `src/GMA.Api`.
- `--project` is the module project.
- `--context` is that module's `DbContext`.
- Each module is migrated separately. Repeat per module and context.

The examples below use Leave; swap in the module and context you changed.

### Add a migration

After changing an entity or its EF configuration:

```bash
dotnet ef migrations add <Name> \
  --project src/Modules/GMA.Modules.Leave \
  --startup-project src/GMA.Api \
  --context LeaveDbContext \
  --output-dir Persistence/Migrations
```

### Apply migrations manually

Development applies them on startup, so this is only needed for a manual run:

```bash
dotnet ef database update \
  --project src/Modules/GMA.Modules.Leave \
  --startup-project src/GMA.Api --context LeaveDbContext
```

### Remove the last unapplied migration

```bash
dotnet ef migrations remove \
  --project src/Modules/GMA.Modules.Leave \
  --startup-project src/GMA.Api --context LeaveDbContext
```

### Generate an idempotent SQL script

For a controlled production apply instead of applying live:

```bash
dotnet ef migrations script --idempotent \
  --project src/Modules/GMA.Modules.Leave \
  --startup-project src/GMA.Api --context LeaveDbContext \
  --output ./artifacts/leave.sql
```

### Reset the local database

```bash
dotnet ef database drop --force \
  --project src/Modules/GMA.Modules.Leave \
  --startup-project src/GMA.Api --context LeaveDbContext
```

The next Development startup recreates everything through migrations.

**Warning**: `database drop` drops the **whole database**, not just the module's schema, regardless of `--context` (CI/CD doc). Only run it against a local database. Never put it in a pipeline.

### Checklist when changing data shape

1. Edit the entity in `Domain/` or the configuration in `Persistence/*Configuration.cs`.
2. Add a migration for that module's context.
3. Prefer an additive change (see expand and contract below).
4. Build. CI runs a **migration-drift check** that compares each `DbContext` model to its snapshot without a database, and fails if an entity changed without a migration.

## Development vs production

| | Development | UAT | Production |
| --- | --- | --- | --- |
| How migrations run | Automatically on startup: each module's `InitializeDatabaseAsync` calls `Database.MigrateAsync()` | `--migrate` step in the pipeline | `--migrate` step in the pipeline |
| Database | Local or shared dev SQL Server (docs disagree, see below) | Separate UAT database | Production SQL Server, on-prem |
| Seeding | Super-Admin seeded on startup | None from `--migrate` | None from `--migrate` |
| Reverting | Allowed locally (`migrations remove`, `database drop`) | Forward-only | Forward-only |

### `--migrate` mode

- `dotnet GMA.Api.dll --migrate` is a one-shot mode added in `Program.cs` and `DatabaseMigrator.cs`.
- It applies every registered module's migrations, does **no seeding**, and does not start the web server.
- It discovers every registered `DbContext` automatically, so adding a module needs no pipeline change.
- The production pipeline runs it before swapping in the new build for additive changes, and inside the downtime window for breaking ones.
- A manual pipeline run can tick `skip_migrations` for a code-only redeploy.
- The health check after deploy polls `/health/ready`, which proves SQL connectivity. If migrations failed or were skipped and the new code needs them, the health gate should fail and the deploy rolls back.
- The pipeline's migrations connect as the SQL user from configuration; the runner's Windows account needs no database rights.

Full pipeline steps: [[gma-api - Deployment]].

### Migrations are forward-only in the pipeline

- The pipeline never reverts a migration. Rollback restores **app files only**.
- A bad migration is fixed with a new fix-forward migration, or by a DBA-led point-in-time restore. Never an automated down-migration.
- Because a rolled-back older build may run against the newer schema, migrations should be **additive and backward compatible**.

### Expand, migrate, contract

| Change | Safe approach |
| --- | --- |
| Add column | Add as nullable or with a default; deploy; backfill; make NOT NULL later |
| Rename column | Add new, dual-write, backfill, switch reads, drop old in a later release |
| Change type | Add new column, convert, switch, drop old |
| Drop column | Stop writing, deploy, confirm unused, drop in a later release |
| Add index | Online where possible; large tables off-peak |
| Data migration | Idempotent and batched; prefer a background or one-off job to a blocking migration |

### Non-EF database objects

SQL Server features EF does not model, such as full-text catalogs and schema transfers, are written inside guarded `migrationBuilder.Sql(...)` blocks. They travel with the normal migrate step and do nothing where the feature is absent.

## Seeding

- **Development**: on startup the Identity module seeds a Super-Admin so a developer can sign in. The account details are in `07-security-and-auth.md` and `08-developer-guide.md`. See [[gma-api - Auth and Security]].
- **Production and UAT**: `--migrate` is seeding-free by design. The first production admin must be created and given a strong, unique password outside the pipeline.
- `06-database-and-migrations.md` itself says Development has no seeding; see [[#Open questions]].

## Why `Migrate()` and never `EnsureCreated()`

`EnsureCreated()` works per database, all or nothing. With many `DbContext`s sharing one database, only the first context's tables get created and the rest are silently skipped. Migrations create each module's tables incrementally and track them per schema, which is also the correct production workflow.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `Invalid object name '<schema>.<table>'` | Migrations not applied for that module. Start the app in Development or run `dotnet ef database update` for that context. |
| Cannot open database / LocalDB errors | Start LocalDB (`sqllocaldb start MSSQLLocalDB`) and check `ConnectionStrings:Default` |
| `dotnet ef` boots the app | Add the module's `IDesignTimeDbContextFactory<T>` |
| CI fails the drift check | An entity or configuration changed without a migration; add one for that context |

## Open questions

- **Dev seeding contradiction**: the Development vs production table in `06-database-and-migrations.md` says seeding is "none (add as needed)", while `02`, `07`, `08` and `deployment.md` all say Development seeds a Super-Admin on startup. The 06 table looks stale.
- **Drop scope**: `06` presents `dotnet ef database drop --context LeaveDbContext` as a per-module reset; `ci-cd-architecture.md` says it drops the whole database regardless of `--context`. The CI/CD doc is almost certainly right; 06 should say so.
- **Which dev database?** `06` and `08` say LocalDB with a database named `GMA`; `local-setup.md` points the local connection string at a SQL Server with a different database name; `ci-cd-architecture.md` says DEV uses a shared dev SQL Express. Which one do developers use now?
- **Production database**: `06` says "managed SQL Server", while the deployment docs describe an on-prem SQL Server next to IIS. The 06 wording looks stale.
- **Production apply method**: `06` suggests idempotent scripts or `database update` as a release step; the pipeline actually uses `dotnet GMA.Api.dll --migrate`. Are scripts still used for anything?
- **Design-time connection string**: `DesignTimeConnectionString.Get()` reads `src/GMA.Api/appsettings.json`, which is placeholder-only. Does it also read `appsettings.Development.local.json`, or must developers set the environment variable before running `dotnet ef`?
- **`departments` location**: the schema diagram puts `departments` in the `identity` schema, but the text says Department was split into its own `department` schema. Has the table moved?
- **Tables for newer modules**: schemas for `auth`, `department`, `forms`, `events`, Chat, Notes, Reminders, Tickets, Activity are not listed in the doc. Check the module `DbContext`s if a full table list is needed.

## Source docs

- `gma-api/docs/06-database-and-migrations.md` - schema per module, `DbContext` registration, interceptors, mapping conventions, migration commands, dev vs prod
- `gma-api/docs/ci-cd-architecture.md` - environments, `--migrate` in the pipeline, forward-only rule, expand and contract, drift check (supporting)
- `gma-api/docs/deployment.md` - `--migrate` mode, `skip_migrations`, seeding-free production, rollback scope (supporting)
- `gma-api/docs/03-shared-kernel.md` - interceptor details and cursor pagination keys (supporting)
- `gma-api/docs/02-architecture.md` - Identity owning `identity` and `auth` schemas, Dashboard and Calendar data ownership (supporting)

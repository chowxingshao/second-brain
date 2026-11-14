---
created: 2026-11-12
tags: [gma, gma-api, api, architecture, dotnet]
---

# gma-api - Architecture

How `gma-api` is put together: the modular monolith decision, the patterns inside each module, the request pipeline, the shared kernel, how to add slices and modules, testing, and how the Flutter client talks to it.

Related: [[Greenstem Management]] · [[gma-api]] · [[gma-api - Auth and Security]] · [[gma-api - Database and Migrations]] · [[gma-api - Deployment]] · [[GMA - Decisions]] · [[GMA - Glossary]]

Last checked against source: 2026-11-12

## The macro decision: modular monolith

GMA ships as **one deployable ASP.NET Core app** (`GMA.Api`), split internally into strongly isolated modules. Each module maps to a feature (a bounded context), owns its own data, and exposes a small public contract.

Why not microservices:

- Microservices pay for independent scaling and deployment with distributed transactions, network failures, eventual consistency and a platform-team DevOps load.
- GMA has no feature whose scaling profile differs enough to justify that. The user base is bounded (internal staff) and one team maintains everything.
- The modular monolith keeps the organisational wins (clear ownership, low coupling, parallel work) and leaves an **extraction path**: a module's schema can become its own database later. The most likely candidate is [[gma-api Module - Moments]], which is media-heavy.

### Trade-offs accepted

| Limitation | Why it is acceptable now | What changes at scale |
| --- | --- | --- |
| One database, schema per module | Simple to run and back up | Separate physical DB per module if one is extracted |
| In-process domain events, published after commit | Fine for reactions inside the monolith | Durable outbox for guaranteed or cross-service delivery |
| In-memory SSE fan-out and per-user session cache | Single instance today | Redis or similar backplane for multiple instances |
| HS256 symmetric JWT key | One app issues and validates its own tokens | RS256 if an outside service must validate tokens |
| Dev-seeded Super-Admin | Convenience in Development | Must not exist with a known password anywhere real |

### Choices deliberately avoided

- **Microservices**: cost without benefit at this scale.
- **Generic `IRepository<T>`**: EF Core's `DbContext`/`DbSet` already are unit of work and repository. A wrapper adds friction and hides features.
- **Rich DDD on CRUD features**: aggregates and state machines where there are no invariants is over-engineering.
- **Heavyweight CQRS** (separate read and write databases): a code-level split is enough.
- **GraphQL**: REST is the simplest thing that works on both ends.
- **Exceptions for expected failures**: the Result pattern keeps the happy path clean.

## Module isolation

The one rule: **a module never touches another module's internal types, `DbContext` or tables.** Cross-module needs go through a published contract: an endpoint, a port interface in `GMA.Contracts`, or a domain event.

How it is enforced:

- Each module is its own project, `GMA.Modules.<Name>`, with no project reference to any other module.
- The host references modules only to create their `IModule` entry point, listed in `src/GMA.Api/ApplicationModules.cs`.
- Each module owns one or more schemas, each with its own `DbContext` and migration history table. Identity owns both the `identity` and `auth` schemas (see [[#Open questions]]).

### Module tiers

A tier says what kind of dependency a module may hold and what removing it means.

| Tier           | Modules                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Rule                                                                                                                                                                                                                                                   |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 0 - Platform   | [[gma-api Module - Identity]] (identity + auth schemas), [[gma-api Module - Department]], [[gma-api Module - Media]], [[gma-api Module - Notifications]], Reporting                                                                                                                                                                                                                                                                                                                       | Not deletable. Ports are registered with hard `AddScoped` and no fallback. Failing at build time beats a silent no-op that swallows every notification.                                                                                                |
| 1 - Feature    | [[gma-api Module - Leave]], [[gma-api Module - Attendance]], [[gma-api Module - Work Schedule]], [[gma-api Module - Office Location]], [[gma-api Module - Public Holidays]], [[gma-api Module - Payroll]], [[gma-api Module - Events]], [[gma-api Module - Reminders]], [[gma-api Module - Forms]], [[gma-api Module - Handbook]], [[gma-api Module - Announcements]], [[gma-api Module - Moments]], [[gma-api Module - Notes]], [[gma-api Module - Activity]], [[gma-api Module - Chat]], [[gma-api Module - Tickets]], Gif, Walkthrough | Owns a schema. Dependencies between feature modules stay hard when they are real: Attendance clock-in needs `ILeaveDayResolver`, Payroll needs `IAttendanceLedger`. A no-op there would allow wrong writes.                                            |
| 2 - Aggregator | [[gma-api Module - Calendar]], [[gma-api Module - Dashboard]]                                                                                                                                                                                                                                                                                                                                                                                                                     | Owns no aggregated data. Reads only `IEnumerable<T>` plugin ports plus Tier-0 ports, so a missing contributor degrades to empty. Calendar has no schema at all. Dashboard has a small `dashboard` schema for its own settings (the Home header image). |

**When a no-op fallback is allowed**: only when "capability absent" has a truthful answer in the domain, such as "no date is a holiday" or "no handbook content". Never for ports with side effects (`INotificationService`, `IEmailSender`, `ILeaveDayCanceller`) and never for identity or labelling ports (`IUserDirectory`). Allowed fallbacks (`Null*` classes) are registered with `TryAddScoped` in `AddSharedKernel`, before `AddModules` runs, so a real module registration always wins.

### Inverted aggregator (default for cross-module reads)

When a feature must collect data from many modules (calendar feed, dashboard tile, timeline):

1. The consumer owns one interface, e.g. `ICalendarEventSource`.
2. Each contributing module implements it and registers it with `services.AddScoped<ISource, ModuleXImpl>()`.
3. The consumer injects `IEnumerable<ISource>`. MS.DI collects all registrations, and the list is empty (not null) when nobody contributes.

Adding a contributor then changes only the new module. Existing examples: `ICalendarEventSource`, `IDashboardWidgetSource`, `IDashboardFeedSource`.

A single owner answering a single consumer still uses a direct 1:1 port: `IAttendanceLedger` (Attendance to Payroll), `IHandbookSectionReader` (Handbook to Dashboard).

## Patterns and where they live

| Pattern | Purpose | Where |
| --- | --- | --- |
| Vertical slices | One use case per file | `Modules/<M>/Features/<UseCase>.cs` |
| CQRS-lite | Commands write, queries read, same DB | `GMA.SharedKernel/Messaging/Commands.cs`, `Queries.cs` |
| MediatR pipeline behaviors | Logging and validation written once | `GMA.SharedKernel/Behaviors/` |
| Result pattern | Expected failures without exceptions | `GMA.SharedKernel/Results/` |
| Selective DDD + State pattern | Rich domain only where it earns it | `Modules/GMA.Modules.Leave/Domain/` |
| Save interceptors | Auditing and post-commit events | `GMA.SharedKernel/Persistence/` |
| Ports | Cross-module capabilities without coupling | `GMA.Contracts/` |
| Cursor pagination | Stable paging for lists | `GMA.SharedKernel/Pagination/` |

### Vertical slices

Layered code (controllers, services, repositories) spreads one change across many folders. GMA groups by feature: the endpoint, request and response shapes, validator and handler for one use case sit in one file under `Features/`.

Typical module layout:

```
GMA.Modules.Leave/
├─ Domain/          entities, aggregates, domain events, state machine
├─ Persistence/     DbContext, EF configurations, design-time factory, migrations
├─ Features/        one file per use case
├─ LeavePolicies.cs authorization policies and role names
└─ LeaveModule.cs   composition root (IModule)
```

A slice can be a thin CRUD query or a full approval workflow.

### CQRS-lite

- **Commands** (`ICommand`, `ICommand<T>`) change state and hold domain logic.
- **Queries** (`IQuery<T>`) only read, use `AsNoTracking()`, and project straight to a DTO.
- No separate read and write databases. The split exists because read shapes (handbook, calendar) are simple and write shapes (leave requests) carry validation and workflow.

### Result pattern

- Handlers return `Result` or `Result<T>` carrying an `Error` instead of throwing.
- The endpoint maps it to HTTP with `ApiResults.Match()`: Validation 400, Unauthorized 401, Forbidden 403, NotFound 404, Conflict 409, anything else 500. Success gives 200, 201 or 204.
- The single exception path: `ValidationException`, thrown by the validation behavior and turned into an RFC 7807 `ValidationProblemDetails` (400) by `GlobalExceptionHandler`.

### DDD only where the domain is rich

- [[gma-api Module - Leave]] has an approval workflow, so it is an aggregate with invariants and a **State pattern** for its status.
- [[gma-api Module - Public Holidays]], [[gma-api Module - Announcements]] and [[gma-api Module - Calendar]] are CRUD: plain entities, queried directly.

Leave lifecycle: `Draft → Submitted → Approved / Rejected`, with `Cancelled` reachable from Draft, Submitted and Approved. Each state is a class that allows only its own legal transitions; anything else returns a `Conflict` (409). Code: `LeaveRequestState.cs` (abstract base plus one class per state) and `LeaveRequest.cs` (delegates `Submit/Approve/Reject/Cancel` to the current state).

## Request lifecycle

1. **HTTP request** arrives at `GMA.Api`.
2. **Localization** sets the request culture from `Accept-Language` or `?culture=`.
3. **Authentication**: JWT bearer validation, including the per-platform session check. See [[gma-api - Auth and Security]].
4. **Authorization**: the endpoint's policy or `.RequireAuthorization()` check.
5. **Endpoint** in `Features/*.cs` builds a command or query and sends it through MediatR `ISender`.
6. **`LoggingBehavior`** (outermost) logs start, end and duration; logs and rethrows on exceptions.
7. **`ValidationBehavior`** runs every `IValidator<TRequest>`. Failures throw `ValidationException`, which becomes a 400 problem response.
8. **Handler** loads, mutates or queries through the module's `DbContext`.
9. **`SaveChanges`** triggers `AuditableEntityInterceptor` (stamps audit columns) and, after commit, `DomainEventsInterceptor` (publishes domain events).
10. **Result to HTTP**: `ApiResults.Match()` maps the result to a status code, with the problem `detail` localized by `Error.Code`.

The developer writes only the endpoint and the handler. Logging, validation, auditing, event dispatch and error mapping apply automatically.

### Composition root order (`Program.cs`)

1. `AddSharedKernel()`: current user, localization, interceptors, MediatR behaviors.
2. JSON enums as strings.
3. `AddModules(...)`: each module registers its `DbContext`, handlers, validators, policies and port implementations.
4. `AddGmaJwtAuthentication(...)`, authorization, and CORS for the web portal.
5. Problem details and the global exception handler.
6. Swagger.
7. `UseAppLocalization()`, then `UseCors`, `UseAuthentication`, `UseAuthorization`. Localization runs before the exception handler so error titles are translated.
8. `MapModules()`: each module maps its endpoints under its route group.
9. Development only: apply every module's migrations on startup and seed a Super-Admin.

## Shared kernel building blocks

`GMA.SharedKernel` holds code that is genuinely cross-cutting. It depends only on ASP.NET Core, MediatR, FluentValidation and EF Core, never on a module. Cross-module port interfaces were split out into `GMA.Contracts` (ADR-001 step 1b).

| Folder | Contents | Notes |
| --- | --- | --- |
| `Domain/` | `Entity`, `AggregateRoot`, `IDomainEvent`, `IAuditable` | Equality by `Id` and type. Only aggregate roots raise events (`Raise(...)`). `IDomainEvent` is a MediatR `INotification`. |
| `Results/` | `Result`, `Result<T>`, `Error`, `ErrorType` | `Error` is a record `(Code, Message, Type)` with `Validation/NotFound/Conflict/Forbidden/Failure` helpers. `Result<T>` converts implicitly from `T`. |
| `Messaging/` | `ICommand`, `ICommand<T>`, `IQuery<T>`, handler interfaces | Thin wrappers over MediatR `IRequest<>`. |
| `Behaviors/` | `LoggingBehavior`, `ValidationBehavior`, `ValidationException` | Registered as open generics, logging first. |
| `Persistence/` | `AuditableEntityInterceptor`, `DomainEventsInterceptor` | See [[gma-api - Database and Migrations]]. |
| `Identity/` | `ICurrentUser`, `CurrentUser`, `AppClaims`, `AppRoles` | Modules read the caller through `ICurrentUser`, never `HttpContext`. |
| `Pagination/` | `Cursor`, `CursorRequest`, `CursorPage<T>`, `ICursorKey`, `ToCursorPageAsync` | Keyset paging over `(CreatedOn, Id)` descending; fetches `limit + 1` to compute `HasMore`. |
| `Localization/` | `IAppLocalizer`, `JsonAppLocalizer`, `AppCultures`, `Resources/*.json` | `en-US` (default), `zh-CN`, `ms-MY`. Fallback: current culture, then default, then key. |
| `Modularity/` | `IModule`, `ModuleRegistration` | `AddModules` and `MapModules`. |
| `Api/` | `IEndpoint`, `ApiResults` | `MapModuleEndpoints(assembly, prefix)` maps every `IEndpoint` in a module's assembly. |

### `IModule` surface

The only thing the host knows about a module:

- `Name`: short name, also used for schema and route prefix.
- `RegisterServices(services, configuration)`: `DbContext`, MediatR, validators, policies.
- `MapEndpoints(endpoints)`: the module's slices.
- `InitializeDatabaseAsync(services, ct)`: default no-op; modules with data override it to migrate their schema.

### Cross-module ports (`GMA.Contracts`)

| Port | Implemented by | Used for |
| --- | --- | --- |
| `IEmailSender` | [[gma-api Module - Notifications]] (`SmtpEmailSender`) | Invites, resets, security emails |
| `IMediaService` / `MediaInfo` | [[gma-api Module - Media]] | Upload in one call (`UploadAsync`), resolve by id. Used for profile pictures and handbook attachments. |
| `INotificationService` | [[gma-api Module - Notifications]] | `NotifyAsync` (feed + SSE + FCM, one recipient), `BroadcastAsync` (org-wide push, no feed row), `ResolveAsync` (mark actionable items handled for all recipients) |
| `IDashboardWidgetSource` | Feature modules | Home tiles; payload is one of five shapes: stat, status, agenda, people, queue |
| `IDashboardFeedSource` | Feature modules | Ranked "what needs me now" feed, re-derived on every request, nothing stored |
| `ICalendarEventSource` | Feature modules | Calendar entries |
| `IHandbookSectionReader` | [[gma-api Module - Handbook]] | Handbook section on the dashboard |

Dashboard actions are semantic, not URLs: `DashboardAction(Id, Type, Target, Params?)` where `Type` is `Navigate` or `Command`, and `Target` must be in the backend allowlist `DashboardActionCatalog`. Invalid actions are dropped and counted.

### Localization rule

Every `Error.Code` the API can return has an entry in all three `Localization/Resources/*.json` catalogs. When adding a new code or localizer key, add it to all three. Per-field FluentValidation messages inside a 400 `errors` map stay English; clients branch on the stable code, never on message text.

## Adding a vertical slice

The most common task. Example from the docs: cancelling a leave request, where the aggregate already has `Cancel()`.

1. Create `src/Modules/GMA.Modules.Leave/Features/CancelLeaveRequest.cs`.
2. Inside one static class, add:
   - `Command` record implementing `ICommand` (or `Query` implementing `IQuery<T>`).
   - Optional `Request` record for the HTTP body.
   - Optional nested `Validator : AbstractValidator<Command>`; it runs automatically.
   - `internal sealed class Handler` with constructor-injected `DbContext` and `ICurrentUser`, returning `Result`.
   - `public sealed class Endpoint : IEndpoint` that maps the route, sends the command and calls `.Match()`.
3. Rebuild. No other file changes: the module auto-discovers endpoints and handlers in its assembly, and the route appears in Swagger.

Endpoint shape in short:

```csharp
app.MapPost("/{id:guid}/cancel", async (Guid id, ISender sender, CancellationToken ct) =>
        (await sender.Send(new Command(id), ct)).Match())
   .WithName(nameof(CancelLeaveRequest)).WithTags("Leave").RequireAuthorization();
```

## Adding a module

### Fleshing out a module

Copy the closest template: [[gma-api Module - Leave]] for a rich domain, [[gma-api Module - Public Holidays]] for CRUD.

1. `Domain/`: entity or aggregate, plus a state machine if there is a workflow.
2. `Persistence/<Name>DbContext.cs` with `public const string Schema = "<name>";` and entity configurations.
3. `Persistence/<Name>DbContextFactory.cs`: design-time factory so `dotnet ef` does not boot the app.
4. `Features/*.cs`: the slices.
5. `<Name>Module.cs`: register the `DbContext`, `AddMediatR(...)`, `AddValidatorsFromAssembly(...)`, map endpoints with `MapModuleEndpoints(typeof(<Name>Module).Assembly, "/api/v1/<name>")`, and call `MigrateAsync` in `InitializeDatabaseAsync`.
6. `.csproj`: package references for EF Core SQL Server, MediatR, FluentValidation and `Microsoft.EntityFrameworkCore.Design`.
7. Register it in `ApplicationModules.cs`.
8. Add the initial migration. See [[gma-api - Database and Migrations]].

### Brand-new module project

```bash
dotnet new classlib -n GMA.Modules.<Name> -o src/Modules/GMA.Modules.<Name> -f net9.0
dotnet sln add src/Modules/GMA.Modules.<Name>
```

Then follow the steps above, add a project reference from `GMA.Api`, and add `new Modules.<Name>.<Name>Module()` to `ApplicationModules.All`.

## Conventions

| Area | Rule |
| --- | --- |
| Naming | Slice file named after the use case (`ApproveLeaveRequest.cs`); nested `Command/Query/Handler/Endpoint/Validator` |
| Visibility | Handlers and validators `internal sealed`; contracts `public` |
| Async | Pass `CancellationToken` through to every EF call |
| Reads | Never return entities; project to a DTO record with `AsNoTracking()` |
| Routes | Module group `/api/v1/<module>`; slice adds the rest (`/{id}/approve`) |
| Errors | Use `Error.Validation/NotFound/Conflict/Forbidden/Failure` so the status code is right |
| Scope | One use case per slice |
| JSON | camelCase; enums sent and returned as string names (`"Annual"`) |
| Business rules | Inside the aggregate, returning `Result` |
| Domain event reactions | `INotificationHandler<TEvent>` in the interested module; runs after the source commit |

### Pre-commit checklist

1. Write or read? Command or Query.
2. A business rule? In the aggregate, returning `Result`.
3. A read? `AsNoTracking()` and DTO projection.
4. Touching another module's data? Stop and use its contract.
5. Changed an entity or EF config? Add a migration.
6. `dotnet build GMA.sln` builds with 0 warnings and 0 errors. CI builds with `-warnaserror`.

## Running locally

- Needs the .NET 9 SDK and a SQL Server instance (the developer guide says LocalDB; see [[#Open questions]]).
- Run with `dotnet run --project src/GMA.Api`. The `http` profile serves `http://localhost:5203` with Swagger at `/swagger`; `--launch-profile https` uses port 7198.
- Fallback when `dotnet run` is flaky (MSBuild out of memory): `dotnet build GMA.sln -m:1`, then run `GMA.Api.dll` from `src/GMA.Api/bin/Debug/net9.0` with `ASPNETCORE_ENVIRONMENT=Development`. Visual Studio F5 also works.
- No auto-login. Get a token from `POST /api/v1/auth/login` with the seeded dev Super-Admin, then use Swagger's **Authorize** button. The dev account details are in `07-security-and-auth.md` and `08-developer-guide.md`.

### Local configuration

- `appsettings.json` and `appsettings.Development.json` are committed and hold **placeholders only**.
- Real local values go in `src/GMA.Api/appsettings.Development.local.json`, which is git-ignored and loaded after the Development file. Get the values from a teammate or the password manager.
- Precedence, later wins: `appsettings.json`, `appsettings.Development.json`, `appsettings.Development.local.json`, environment variables.
- Sections in the local file: `ConnectionStrings:Default`, `Jwt:SigningKey`, `Smtp`, `Giphy:ApiKey`.
- Leave `Smtp.Host` empty to log emails to the console instead of sending them.
- `Giphy.ApiKey` is only needed for GIF features in [[gma-api Module - Chat]] and [[gma-api Module - Moments]].
- Push locally needs `firebase-service-account.json` in `src/GMA.Api/` (git-ignored). Without it, push is a logged no-op.
- Production secrets live only in the `APPSETTINGS_PRODUCTION` GitHub secret. See [[gma-api - Deployment]].

### Troubleshooting

| Symptom | Fix |
| --- | --- |
| `Invalid object name '<schema>.<table>'` | Migrations not applied. Start in Development or run `dotnet ef database update` for that context. Never use `EnsureCreated()`. |
| Cannot open database / LocalDB errors | `sqllocaldb start MSSQLLocalDB`; check `ConnectionStrings:Default` |
| 401 everywhere | Missing or expired token; log in again |
| 403 on approve or reject | Caller is not `Admin` or `Super-Admin`; change role via `PUT /api/v1/users/{id}/role` |
| 401 on SSE `/stream` from a browser | Pass `?access_token=` on the stream URL |
| Enum body rejected | Send the string name, not the number |
| MSBuild OOM or node crash | Build with `-m:1` and run the DLL directly |
| A migration command boots the app | The module is missing its `IDesignTimeDbContextFactory<T>` |

## Testing approach

The developer guide recommends three layers:

- **Domain unit tests** (highest value): exercise aggregates and state machines with no infrastructure, e.g. `Approve()` on a `Rejected` request returns `Conflict`.
- **Handler tests**: build the handler with an EF Core in-memory or SQLite in-memory `DbContext` and a fake `ICurrentUser`; assert the `Result` and persisted state.
- **Endpoint and integration tests**: `WebApplicationFactory<Program>` with a test auth scheme or a real login token, through the full pipeline.

Where tests run, per the CI/CD architecture doc:

| Stage | Tests |
| --- | --- |
| PR / CI | Unit tests and in-memory integration (host boots, contract shapes), plus an EF migration-drift check per `DbContext` |
| DEV after deploy | DB-backed integration and API smoke |
| UAT | Full integration, critical user flows, manual UAT |
| PROD after deploy | Readiness smoke only (`/health/ready`, `/version`) |

The repo currently has `tests/GMA.Api.Tests` and `tests/GMA.ArchitectureTests`. DB-backed and user-flow layers are the next ones to add.

## Client integration (Flutter)

The Flutter app (`gma-mobile`) talks to the API over REST with Dio. React and the web portal (`gma-web`) are out of scope for this note for now.

### Base and headers

- Base path `/api/v1`. Dev base is `http://localhost:5203/api/v1`; per-flavor URLs live in the mobile app's `.env` files.
- Every request sends `Authorization: Bearer <accessToken>` (except anonymous auth endpoints) and `Accept-Language` (`en-US`, `zh-CN` or `ms-MY`).
- Language only changes system messages (errors, validation titles), never user-written content.

### Token handling in Dio

- Keep the access token in memory and the refresh token in `flutter_secure_storage` (Keychain or Keystore).
- An `onRequest` interceptor attaches the bearer token and language header.
- An `onError` interceptor catches 401, calls `POST /auth/refresh` with the refresh token in the body, **overwrites** the stored refresh token (it rotates), and retries the original request once.
- If refresh fails, clear storage and send the user to login.
- Guard refresh with a single in-flight future (`Completer` or mutex). Two refreshes with the same token trip reuse detection and end the session.
- Full token rules are in [[gma-api - Auth and Security]].

### Pagination

- List endpoints take `?cursor=&limit=` and return `{ items, nextCursor, hasMore }` (the API reference also lists a `prevCursor`).
- Pass `nextCursor` back for the next page; stop when it is `null`.
- `limit` defaults to 20, max 100.
- Offset mode exists for "jump to page" with `?page=`; it returns totals.

### Notifications

Three channels carry the same payload; the REST feed is the source of truth.

| Channel | Use on mobile |
| --- | --- |
| REST feed `GET /notifications` | Durable list, badge from `GET /notifications/unread-count`, mark read via `POST /notifications/{id}/read` or `read-all` |
| SSE `GET /notifications/stream` | Web live updates; not the mobile path |
| FCM push | Mobile push, **data-only** |

Push handling:

1. Get the FCM token from `firebase_messaging` and register it with `POST /notifications/devices` (`{ token, platform }`, platform `Android` or `Ios`). Login also accepts `deviceToken` and `platform`.
2. On logout or token refresh, remove it with `DELETE /notifications/devices?token=...`.
3. The backend sends no OS notification block. The app builds the notification itself (title, body, image, action buttons) in foreground, background and on tap.
4. On FCM, `data` is a flat string map: `actions` arrives as a JSON string and entity ids are top-level keys. Parse per channel.
5. Action buttons map `(type, key)` to an existing REST call, e.g. `leave.submitted` + `approve` calls `POST /leave/{leaveRequestId}/approve`. The backend never sends a URL to call.
6. A `notification.resolved` push means someone handled the item; clear its buttons for that `subjectId`.
7. A `session.revoked` push means the user signed in on another device of the same platform.

Platform limits: Android renders in all states. iOS renders in foreground and background, but a terminated iOS app does not wake for a silent push; showing buttons there needs a Notification Service Extension and pre-registered categories. A force-stopped app receives nothing. The server needs `Firebase:CredentialsPath`, otherwise push is a logged no-op.

### Media

- Upload with multipart `POST /media`, form field `file`. Keep the returned `id`.
- The returned `url` is public (no auth). It is relative (`/uploads/...`) unless `Media:Storage:PublicBaseUrl` is set; prefix relative URLs with the API host. iOS needs absolute URLs for avatars in push.
- Authenticated streaming alternative: `GET /api/v1/media/{id}/content`.
- Profile pictures upload and set in one call with `PUT /auth/me/profile-picture`.

### Errors

- Validation 400: `errors` map of field to messages; bind to form fields.
- Domain failures: `title` is a stable error code to branch on (e.g. `Leave.IllegalTransition`), `detail` is the localized message to show.

### Dashboard

- `GET /dashboard/summary?sources=`: KPI tiles.
- `GET /dashboard/feed?limit=`: ranked "needs me now" items. Render in the given order; do not re-sort or cache.
- `GET /dashboard/team-board` and `GET /dashboard/handbook`: same envelope (`contractVersion: 2`, `generatedAt`, `refreshAfterSeconds`).
- Tile payloads are a closed union with a `kind` discriminator. The Dart model uses a sealed class with an `UnknownPayload` fallback so an older app build skips unknown cards instead of crashing. Unknown action targets are hidden too.
- A source that fails or exceeds its 3-second budget appears in `degradedSources` (feed sets `partial: true`). Keep the last shown card and offer retry rather than an error toast.
- After a `Command` action (e.g. `event.rsvp`, `reminder.complete`), re-fetch the feed. Re-fetch on app resume, no more often than `refreshAfterSeconds`.

## Open questions

- **Auth module or Identity?** `02-architecture.md` says Identity absorbed the Auth module in ADR-001 step 3, and there is no `GMA.Modules.Auth` project under `src/Modules/`. `07-security-and-auth.md` still names `GMA.Modules.Auth` as the owner. The 07 wording looks stale.
- **Tests "not yet in the repo"?** `08-developer-guide.md` says tests do not exist, but `tests/GMA.Api.Tests` and `tests/GMA.ArchitectureTests` exist and `ci-cd-architecture.md` describes them. The developer guide's testing section looks stale.
- **Module name `PublicHolidays` vs `PublicHoliday`**: the developer guide refers to `PublicHolidaysModule.cs`, the tier table says PublicHoliday, and the project is `GMA.Modules.PublicHoliday`. Same for Notifications vs `GMA.Modules.Notification`.
- **Where is the Dashboard module?** It is described as a Tier-2 aggregator with its own schema, but there is no `GMA.Modules.Dashboard` project under `src/Modules/`. Where does it live?
- **Blob storage and CDN**: the architecture diagram shows media in blob storage behind a CDN, but the deployment doc stores uploads on-prem in `wwwroot/uploads`. Is blob/CDN a future plan?
- **LocalDB or a shared SQL Server for dev?** The developer guide says LocalDB with a database named `GMA`; `local-setup.md` points the local connection string at a SQL Server with a different database name.
- **Mobile access token storage**: `09` says memory, `07` says secure storage for mobile. Which does `gma-mobile` actually do?

## Source docs

- `gma-api/docs/02-architecture.md` - macro decision, module isolation and tiers, patterns, request lifecycle, trade-offs
- `gma-api/docs/03-shared-kernel.md` - shared kernel folders, building blocks, cross-module ports, dashboard contracts
- `gma-api/docs/08-developer-guide.md` - running locally, adding slices and modules, conventions, testing, troubleshooting
- `gma-api/docs/09 — Client Integration (React & Flutter).md` - tokens, Dio client, pagination, notifications, media, errors, dashboard
- `gma-api/docs/local-setup.md` - config files and precedence for local development
- `gma-api/docs/ci-cd-architecture.md` - test placement per stage (supporting)
- `gma-api/docs/05-api-reference.md` - paging and error conventions (supporting)

---
created: 2026-11-17
tags: [modulith-backend, backend, dotnet, architecture, modular-monolith, conventions]
status: active
---

# modulith-backend - Architecture

`modulith-backend` is a **modular monolith**: one ASP.NET Core 10 process (`TemplateName.Api`) that hosts business modules, each owning its code, its SQL Server schema and its migrations. This note covers the solution layout, what each building-block project holds and who may reference whom, the shape of a module, how the boundaries are enforced, the command and query handlers with their decorators, the `Result` pattern, the path of a request, how `Program.cs` composes the host, the main coding conventions and the outbound HTTP resilience pipelines. The one-line why: module boundaries of a service design without the cost of many deployables, with the boundary that matters most (between modules) protected by the compiler through `internal`.

Related: [[modulith-backend]] · [[modulith-backend - API Conventions]] · [[modulith-backend - Data and Persistence]] · [[modulith-backend - Events, Outbox and Jobs]] · [[modulith-backend - Errors, Localization and Logging]] · [[modulith-backend - Testing]] · [[modulith-backend - Decisions]] · [[modulith-backend - Starting a New Project]] · [[modulith-backend Module - Sample]] · [[Backend]]

Last checked against source: 2026-11-17 (commit `bd686ef`)

## The things to remember

1. **A module is one assembly that is `internal` by default.** The only public type is `{Module}Module` (plus EF Core migrations and model snapshots). Another module can reference only the module's optional `.Contracts` project.
2. **Only Auth has a `.Contracts` project today.** "Two projects per module" is the rule (ADR 0001), but Notifications, Audit and Sample offer nothing to other modules, so each ships one project.
3. **Layers are folders, not projects.** `Domain/`, `Application/`, `Infrastructure/`, `Endpoints/` live in one project. The compiler does not stop a layer violation inside a module; architecture tests do, at test time.
4. **No MediatR.** An endpoint injects `ICommandHandler<…>` or `IQueryHandler<…>` directly. Scrutor wraps every handler in two decorators: validation inside, logging outside (ADR 0005).
5. **Expected failures are return values.** Handlers return `Result` or `Result<T>` with an `Error(Code, Message, Type)`; exceptions are for bugs and infrastructure faults and become a 500 (ADR 0002).
6. **`AddApplicationDecorators()` is called once and last** in `Program.cs`. A handler registered after it is not wrapped.
7. **The architecture tests only see what is listed in `Assemblies.cs`.** A new module needs a line there; `ModuleRegistrationTests` fails if a project on disk is missing from it.
8. **Outbound HTTP goes through `AddExternalHttpClient`**, never a bare `AddHttpClient`: total timeout, retry, circuit breaker, attempt timeout, with values under `Resilience:Pipelines:{name}` (ADR 0029).

## Solution layout

The solution file is `TemplateName.slnx` (the XML solution format). `TemplateName` is the placeholder that `dotnet new` replaces with the project name.

| Path | Holds |
| --- | --- |
| `TemplateName.slnx` | The projects, grouped in solution folders. Contains the `<!-- modulith:modules -->` anchor where a new module is inserted |
| `src/BuildingBlocks/` | Five shared projects: `SharedKernel`, `Application.Common`, `Infrastructure.Common`, `Web.Common`, `Platform.Redis` (optional) |
| `src/Host/TemplateName.Api/` | The only executable: `Program.cs`, `HostCommand.cs` (the `migrate` and `healthcheck` modes), `appsettings.json` |
| `src/Modules/{Module}/` | One folder per module with `TemplateName.Modules.{Module}` and, when needed, `TemplateName.Modules.{Module}.Contracts`. Modules today: Auth, Notifications, Audit, Sample |
| `tests/` | `TemplateName.ArchitectureTests`, `TemplateName.UnitTests`, `TemplateName.IntegrationTests`. See [[modulith-backend - Testing]] |
| `build/` | `deploy/` (roll-out and maintenance hooks), `docker/Dockerfile`, `licenses/` (allow-list), `pack/` (the NuGet template package project), `scripts/` (smoke test, module scaffolding, index generator, checks), `template-content/` (files that replace their root counterparts in a generated project). See [[modulith-backend - Tooling and CI]] |
| `templates/modulith-module/` | The item template behind `dotnet new modulith-module`: a module skeleton named `ProjectPrefix.Modules.ModuleName` with an optional `.Contracts` project. See [[modulith-backend - Starting a New Project]] |
| `docs/` | `README.md` (index), `architecture/overview.md`, `adr/`, `building-blocks/`, `modules/`, `services/api.md`, `superpowers/index/` (generated code map; start at `MAP.md`) |
| Root files | `Directory.Build.props`, `Directory.Build.targets`, `Directory.Packages.props` (central package versions), `Version.props`, `global.json`, `docker-compose.yml`, `CLAUDE.md` |

Project folder = project name = assembly name = root namespace. Every project keeps a `packages.lock.json`.

## Building blocks and who may reference whom

| Project | Holds | Project references | Notable packages |
| --- | --- | --- | --- |
| `TemplateName.SharedKernel` | `Result`, `Result<T>`, `Error`, `ErrorType`, `ValidationError`, `Entity<TId>`, `AggregateRoot<TId>`, `IDomainEvent`, `IHasDomainEvents`, `IIntegrationEvent`, `IAuditable`, `ISoftDeletable`, `SequentialGuid`, the `Auditing/` attributes (`[Audited]`, `[AuditIgnore]`, `[AuditMask]`) | none | none |
| `TemplateName.Application.Common` | `Messaging/` (command, query and event handler contracts, the two decorators, `AddApplicationHandlers`, `AddApplicationDecorators`, `IIntegrationEventPublisher`), `Pagination/` (cursor paging), `Identity/` (`ICurrentUser`, `IPermissionChecker`, `IPermissionSource`), `Data/` (`IDbConnectionFactory`), `Localization/` (error message localizer), `Security/` (`ISecretProtector`), `Auditing/` (the audit integration event) | SharedKernel | Scrutor, FluentValidation, Dapper |
| `TemplateName.Infrastructure.Common` | `Persistence/` (module `DbContext` registration, interceptors, migrations runner), `Outbox/`, `Inbox/`, `Jobs/` (recurring-job scheduler), `Idempotency/` (and the `platform` schema), `Caching/`, `Http/` (resilience pipelines), `Messaging/`, `Security/` (Data Protection secret protector), `Auditing/` (audit trail interceptor) | SharedKernel, Application.Common | EF Core SQL Server, Dapper, `Microsoft.Extensions.Caching.Hybrid`, `Microsoft.Extensions.Http.Resilience` |
| `TemplateName.Web.Common` | `Results/` (`Result` to ProblemDetails), `Errors/` (exception handlers), `Middleware/`, `Security/` (CORS, rate limiting, permission authorization), `Identity/` (`ICurrentUser` over `HttpContext`), `Localization/`, `Observability/` (Serilog, OpenTelemetry) | SharedKernel, Application.Common | Serilog, OpenTelemetry, `Microsoft.AspNetCore.OpenApi` |
| `TemplateName.Platform.Redis` (optional) | Redis as the cache second level, the Redis rate limiter, the SignalR backplane, a health check. See [[modulith-backend - Caching and Redis]] | all four above | StackExchange.Redis |

The dependency rules, checked against the `.csproj` files at `bd686ef`:

| Project | May reference | Must not reference |
| --- | --- | --- |
| SharedKernel | nothing | everything else |
| Application.Common | SharedKernel | Infrastructure.Common, Web.Common |
| Infrastructure.Common | SharedKernel, Application.Common | Web.Common, any module |
| Web.Common | SharedKernel, Application.Common | Infrastructure.Common, any module |
| Platform.Redis | the four other building blocks | any module. **Only the host references it** |
| `Modules.{Module}` | the four building blocks, its own `.Contracts`, another module's `.Contracts` | another module's main project, Platform.Redis |
| `Modules.{Module}.Contracts` | SharedKernel only, no package and no framework reference | everything else |
| `TemplateName.Api` (host) | every building block and every module's main project | nothing is forbidden; it is the composition root |

Real references today: Auth references `Auth.Contracts`; Notifications references `Auth.Contracts` (never Auth); Audit and Sample reference no module at all.

Infrastructure.Common and Web.Common are siblings: neither references the other. That is why a module's endpoint file imports from both (`WithIdempotency()` from Infrastructure.Common, `ToProblem()` and `RequirePermission()` from Web.Common).

Test projects see `internal` types through `InternalsVisibleTo` entries in `src/Directory.Build.props` (the three test assemblies plus `DynamicProxyGenAssembly2`).

## The shape of a module

### Projects

| Project | Visibility | Content |
| --- | --- | --- |
| `TemplateName.Modules.{Module}` | `internal`, except `{Module}Module`, migrations and model snapshots | Everything the module does |
| `TemplateName.Modules.{Module}.Contracts` (optional) | `public` | Only public sealed records, enums and interfaces: integration events (`{Noun}{PastTenseVerb}IntegrationEvent`) and interfaces other modules may call (Auth: `IUserContactDirectory`) |

Why two and not five (ADR 0001, 2026-10-07): one project per layer forces every type to be `public` so the layers can see each other, which removes the protection between modules, and gives about 35 projects. Why not one: without a separate contracts project another module would have to reference the whole module.

### Folder layout (fixed)

```
TemplateName.Modules.Sample/
├── Domain/LeaveRequests/            # aggregate, errors catalogue, status enum, Events/
├── Application/
│   ├── Abstractions/                # ILeaveRequestRepository, IUnitOfWork (one per module)
│   ├── LeaveRequests/Submit/        # command + handler + validator (one folder per use case)
│   ├── LeaveRequests/Approve/
│   ├── LeaveRequests/GetById/       # query + handler + response
│   ├── LeaveRequests/List/
│   ├── SamplePermissions.cs
│   └── SamplePermissionSource.cs
├── Infrastructure/Persistence/      # SampleDbContext, entity configuration, repository, Migrations/
├── Endpoints/                       # LeaveRequestEndpoints + HTTP request/response records
├── Resources/                       # SampleErrorMessages(.ms|.zh-Hans).resx
└── SampleModule.cs
```

| Folder | Holds | May depend on |
| --- | --- | --- |
| `Domain/` | Aggregates, value objects, domain events, the `{Aggregate}Errors` catalogue. One aggregate per folder, named in the plural | SharedKernel only (see Doc vs code for what the test really checks) |
| `Application/` | Commands, queries, handlers, validators, response records, repository and unit-of-work interfaces, permissions | `Domain/`, Application.Common, Dapper (queries read through `IDbConnectionFactory`) |
| `Infrastructure/` | `{Module}DbContext`, entity configurations, repositories, migrations, background jobs, external clients | everything in the module except `Endpoints/` |
| `Endpoints/` | Minimal API route groups and the HTTP request and response records | `Application/`, Web.Common, Infrastructure.Common extensions |
| `Resources/` | The module's error messages in `en`, `ms`, `zh-Hans`. Absent when the module defines no error code (Audit) | |
| `Templates/` | Only in a module that declares notification types (Notifications): embedded Scriban files | |

### The entry point

`{Module}Module` is a public static class with two extension methods. `SampleModule` is the smallest complete example:

| Method | Called from | Does |
| --- | --- | --- |
| `Add{Module}Module(services[, configuration])` | `Program.cs`, after `AddInfrastructureCommon`, before `AddApplicationDecorators` | `AddModuleDbContext<SampleDbContext>("sample")`, `AddOutbox<SampleDbContext>(assembly)`, `AddApplicationHandlers(assembly)`, `AddErrorMessages<SampleErrorMessages>()`, registers the `IPermissionSource`, the repository, and `IUnitOfWork` resolved to the module's own `DbContext` |
| `Map{Module}Endpoints(app)` | `Program.cs`, on the `/api/v1` route group | Calls each `Map{Aggregate}Endpoints()` of the `Endpoints/` folder |

Variations seen in the code:

- A module that consumes integration events calls `AddInbox<TContext>()` instead of (or beside) `AddOutbox` (Audit, Notifications).
- A module with options takes `IConfiguration` and binds them with `ValidateOnStart()` (Audit, Auth, Notifications).
- Auth has two more public methods: `SeedAuthModuleAsync` (roles, permissions, first administrator) and `MapAuthWellKnownEndpoints` (the JWKS document at the root, outside `/api/v1`). Notifications adds `MapNotificationsHub`.
- Permissions reach Auth without a reference: each module registers an `IPermissionSource` and the Auth seeder collects all of them.

`IUnitOfWork` is **defined per module** (in `Application/Abstractions/`), not in a building block. A generic one could not know which module's context to commit, which is also why there is no transaction decorator.

## How the boundaries are enforced

Three mechanisms, strongest first.

1. **The compiler.** Module types are `internal`, and a project can only use what it references. Another module that references `Auth.Contracts` cannot name an Auth entity.
2. **Architecture tests** (`tests/TemplateName.ArchitectureTests`, NetArchTest plus reflection). They run in `dotnet test` and in CI.
3. **Review**, for what a test cannot see (meaning, domain language, the set of folders).

| Test class | Rule |
| --- | --- |
| `LayeringTests` | SharedKernel has no dependency on EF Core, ASP.NET Core or any `TemplateName.Application*`, `Infrastructure*`, `Web*` namespace |
| `LayeringTests` | Application.Common does not depend on `TemplateName.Infrastructure*` or `TemplateName.Web*` |
| `LayeringTests` | Per module: `Domain` does not depend on the module's `Application`, `Infrastructure` or `Endpoints`, nor on EF Core or ASP.NET Core |
| `LayeringTests` | Per module: `Application` does not depend on the module's `Infrastructure` or `Endpoints` (Dapper is allowed on purpose) |
| `LayeringTests` | Only the host references Platform.Redis, checked in the compiled references and in the `.csproj` files |
| `ModuleBoundaryTests` | A module assembly references no `TemplateName.Modules.*` assembly except itself and `*.Contracts` |
| `ContractsTests` | A contracts project references only SharedKernel (compiled and in the `.csproj`, no package), holds only public sealed records, enums and interfaces, names its events `…IntegrationEvent` implementing `IIntegrationEvent`, and references no module assembly |
| `ConventionTests` | Handlers are sealed and not public; domain events are sealed and end in `DomainEvent`; a module has exactly one public `…Module` type and nothing else public except migrations and model snapshots |
| `NamingConventionTests` | Role suffixes (`Command`, `Query`, `Validator`, `Handler`, `Repository`, `DbContext`, `Configuration`), forbidden suffixes, `Async` on task-returning methods, `CancellationToken cancellationToken` last |
| `ModuleRegistrationTests` | Every `.csproj` under `src/Modules` is listed in `Assemblies.Modules` or `Assemblies.Contracts`, so no module escapes the rules above |

The same project also holds tests about auditing, translations, migrations, documentation and OpenAPI compatibility. Those belong to [[modulith-backend - Testing]] and [[modulith-backend - Versioning and Releasing]].

Not enforced by any test: `Endpoints` depending on `Infrastructure` inside a module, and `Infrastructure` depending on `Endpoints`. At `bd686ef` the first happens in exactly one file (Auth's `JwksEndpoints.cs` imports the module's `Infrastructure` namespace); the second does not happen. `{Module}Module.cs` sits in the module's root namespace, outside all four layers, so it may wire everything.

## Command and query handlers

Contracts live in `TemplateName.Application.Common.Messaging`:

| Type | Signature | Notes |
| --- | --- | --- |
| `ICommand`, `ICommand<TResponse>` | marker interfaces (both extend `IBaseCommand`) | A command is a `sealed record` |
| `IQuery<TResponse>` | marker interface | A query is a `sealed record` |
| `ICommandHandler<TCommand>` | `Task<Result> HandleAsync(TCommand, CancellationToken)` | |
| `ICommandHandler<TCommand, TResponse>` | `Task<Result<TResponse>> HandleAsync(…)` | |
| `IQueryHandler<TQuery, TResponse>` | `Task<Result<TResponse>> HandleAsync(…)` | |
| `IDomainEventHandler<TEvent>` | `Task HandleAsync(TEvent, CancellationToken)` | Run by the outbox dispatcher, not decorated |
| `IIntegrationEventHandler<TEvent>` | `Task HandleAsync(TEvent, CancellationToken)` | Run by the in-process publisher, not decorated |

The handler interfaces put no generic constraint on the message type. The marker interfaces exist so the naming tests can find every command and query.

### Registration

- **`AddApplicationHandlers(assembly)`**, called by each module: a Scrutor scan registers every command, query and domain event handler (internal ones included) as its handler interfaces, scoped. Integration event handlers are registered as their own type with one registration record per event type, so the publisher can create one consumer without the others. FluentValidation validators of the assembly are registered too, internal ones included.
- **`AddApplicationDecorators()`**, called once by the host, last: `TryDecorate` for the three command and query handler shapes, validation first and logging second. The last decorator registered is the outermost, so a call runs **logging, then validation, then the handler**.

### The two decorators

| Decorator | Does |
| --- | --- |
| `LoggingDecorator` (outermost) | Logs `Processing {RequestName}` and `Completed {RequestName} in {ElapsedMs} ms` at Information, or `Failed {RequestName} with {ErrorCode} in {ElapsedMs} ms` at Warning for a failed `Result`. Does not catch exceptions: the global exception handler logs them once |
| `ValidationDecorator` | Runs every `IValidator<T>` for the message, collects all failures, groups them by property path with every dotted segment camel-cased (`Items[0].Name` becomes `items[0].name`) and returns a `ValidationError` without calling the handler. No validator registered means straight through |

Because logging is outside validation, a validation failure is logged as a failed request with code `validation.failed`.

Each decorator is a static class with three nested generic classes (one per handler shape). The naming test for `Handler` skips nested types for that reason.

What is deliberately **not** a decorator (ADR 0005, 2026-10-07):

| Concern | Where it lives instead |
| --- | --- |
| Authorization | At the endpoint: `.RequirePermission(code)` and the fallback policy |
| Transaction | Explicit: the handler calls its module's `IUnitOfWork.SaveChangesAsync`, one atomic save that also writes the outbox rows |
| Caching | Explicit `HybridCache.GetOrCreateAsync` inside the query handler |

MediatR was rejected because it moved to a commercial licence from version 13 and hides who calls whom behind a mediator. The cost of the chosen design: decorator order is a registration convention. `HandlerRegistrationTests` (unit tests) proves logging is outermost for all three shapes and that domain event handlers are not decorated.

## The Result pattern

All types are in `TemplateName.SharedKernel`.

| Type | Shape |
| --- | --- |
| `Result` | `IsSuccess`, `IsFailure`, `Error`. Factories `Success()`, `Failure(error)`, `Success<T>(value)`, `Failure<T>(error)`. The constructor throws for a success with an error or a failure without one |
| `Result<T>` | Adds `Value`, which **throws `InvalidOperationException` on a failed result**. Implicit conversions from `T` and from `Error`, so a handler can `return value;` or `return SomeErrors.NotFound(id);` |
| `Error` | An unsealed record `(Code, Message, Type)` with optional `Parameters` (values for the localized message). Factories: `Validation`, `NotFound`, `Conflict`, `Unauthorized`, `Forbidden`, `Failure`, `Unavailable`. `Error.None` marks success |
| `ErrorType` | `Validation`, `NotFound`, `Conflict`, `Unauthorized`, `Forbidden`, `Failure`, `Unavailable` |
| `ValidationError` | A sealed record extending `Error` with `Errors` (field name to messages); its code is always `validation.failed` |

Where each layer uses it:

- **Domain**: a domain method returns `Result` (for example `leaveRequest.Approve(approverId)`), with errors from the aggregate's static `{Aggregate}Errors` catalogue.
- **Handler**: returns the domain result, or its own failure such as "not found" after a repository returned `null`. Repositories return `T?` and never throw for a missing row.
- **Endpoint**: the only place that turns a `Result` into HTTP: `result.IsSuccess ? TypedResults.Ok(result.Value) : result.ToProblem()`.

`ToProblem()` (Web.Common) maps `ErrorType` to a status: `Validation` 400, `Unauthorized` 401, `Forbidden` 403, `NotFound` 404, `Conflict` 409, `Unavailable` 503, anything else 500. The ProblemDetails body, error code naming and message localization are in [[modulith-backend - Errors, Localization and Logging]].

## Request lifecycle

One request, using `POST /api/v1/sample/leave-requests/{id}/approve` as the example.

1. **Middleware.** The request passes the pipeline in the order `Program.cs` registers it: forwarded headers, authentication, localization, exception handler, status code pages, trace id, security headers, HTTPS, request logging, routing, CORS, rate limiter, authorization, idempotency. The order and the reason for each slot are in [[modulith-backend - API Conventions]].
2. **Authorization.** Every endpoint needs a signed-in caller unless it says `.AllowAnonymous()` (the fallback policy). `.RequirePermission(code)` asks `IPermissionChecker`, which Auth implements. See [[modulith-backend - Auth and Security]].
3. **Binding.** The endpoint method binds route, query and body. `RouteHandlerOptions.ThrowOnBadRequest` is on, so malformed input throws and the exception handler answers 400 `request.malformed`.
4. **Endpoint.** It builds a command or query record and calls the injected handler interface. Identity comes from `ICurrentUser`, never from the body (the approver is the caller).
5. **Decorators.** Logging starts a timer, validation runs the validators. A validation failure returns here.
6. **Command handler.** Loads the aggregate through the repository (EF Core), calls a domain method that returns a `Result` and raises domain events, then calls `IUnitOfWork.SaveChangesAsync`.
7. **One save.** In that single `SaveChanges`, interceptors stamp audit columns, turn deletes into soft deletes, write the audit change set and write the domain events to the module's outbox table. Business rows and outbox rows commit together. Detail: [[modulith-backend - Data and Persistence]].
8. **Query handler** (for a read): Dapper over `IDbConnectionFactory`, with `IsDeleted = 0` written in the SQL because Dapper bypasses the EF Core soft-delete filter.
9. **Response.** The endpoint maps the `Result`: `200`, `201` with a `Location` path, `204`, or ProblemDetails.
10. **After the response.** The module's outbox dispatcher (a hosted service) delivers the saved domain events to their `IDomainEventHandler<>`s, at least once. A handler that must tell another module publishes an integration event. Detail: [[modulith-backend - Events, Outbox and Jobs]].

Consequence: anything that crosses a module boundary is eventually consistent. Nothing spans two modules in one transaction.

## Host composition (`Program.cs`)

`Program.cs` is top-level statements, about 180 lines, and the only place where the building blocks and modules meet.

### Command modes

| First argument | Behaviour |
| --- | --- |
| `healthcheck` | Handled **before** `CreateBuilder`: one GET to `/health/live` on this machine, one line of output, exit 0 or 1. No host is built |
| `migrate` | The host is built (so every module context is known) but never started: applies all migrations and exits 0 or 1. No Kestrel, no background service |
| anything else | Runs the web host |

Both modes are described in [[modulith-backend - Docker and Deployment]].

### Service registration order

| # | Call | Why it sits there |
| --- | --- | --- |
| 1 | `builder.AddObservability()` | Logging first |
| 2 | `AddInfrastructureCommon(configuration)` | Before `AddWebCommon`, so the concurrency exception handler runs ahead of the global one. Registers `TimeProvider`, the options, the Dapper connection factory, the EF interceptors, the integration event publisher, Data Protection, the `platform` context, the job scheduler and caching |
| 3 | `AddWebCommon()` | ProblemDetails, the global exception handler, `ICurrentUser`, `ThrowOnBadRequest` |
| 4 | `AddApiLocalization(configuration)` | Request localization |
| 5 | `ConfigureHttpJsonOptions` | Enums as strings in JSON |
| 6 | `AddOpenApi("v1", …)` | The OpenAPI document with the Bearer scheme |
| 7 | `AddHealthChecks()` | Each module context adds its own `ready` check |
| 8 | `AddHttpSecurity(configuration)` | CORS, rate limiting, forwarded headers |
| 9 | `AddPermissionAuthorization()` | The permission handler and the fallback policy |
| 10 | `AddAuthModule`, `AddNotificationsModule`, `AddSampleModule`, `AddAuditModule` | One line per module. Audit may sit anywhere among them |
| 10a | `AddPlatformRedis(configuration)` | A no-op unless `Caching:Provider` is `redis`. After 2 and 7 |
| 11 | Kestrel options bound lazily | So `Kestrel:Limits:*` apply and tests can override |
| 12 | **`AddApplicationDecorators()`** | Last: it wraps every handler registered above it |

### Start-up, then endpoints

- Migrations run on start **only** when `Database:ApplyMigrationsOnStartup` is set (local development). A deployed database is migrated by the `migrate` mode, which ignores the flag.
- The Auth seeder runs unless `Auth:Seed:RunOnStartup` is `false` (default `true`).
- Health endpoints (`/health/live`, `/health/ready`) are anonymous and exempt from rate limiting. OpenAPI and Scalar are mapped outside Production only.
- `var api = app.MapGroup("/api/v1")`, then one `api.Map{Module}Endpoints()` per module. Two things map at the root instead: Auth's well-known documents and the Notifications SignalR hub.
- `public partial class Program;` at the end exists so the integration tests can use `WebApplicationFactory<Program>`.

### Anchors and template switches

- `// modulith:module-usings`, `// modulith:module-registrations` and `// modulith:module-endpoints` are anchor comments. `build/scripts/add-module.sh` (run by `dotnet new modulith-module`) inserts a new module's lines there. The same idea exists in `TemplateName.slnx`, the host and test `.csproj` files, the `Dockerfile`, `Assemblies.cs` and `CONTRIBUTING.md` (list in `build/scripts/module-anchors.txt`). Do not delete an anchor.
- `//#if (notifications)`, `//#if (includeSample)` and `//#if (caching == "redis")` are `dotnet new` conditionals. In the repository they are plain comments and everything is on.

## Coding conventions

The full rules are in `docs/coding-conventions.md`. Most are enforced: `.editorconfig` with `EnforceCodeStyleInBuild` (violations fail a Release build, where warnings are errors), the architecture tests, or the commit hook.

### Names by role

| Role | Pattern | Example |
| --- | --- | --- |
| Command | `{Verb}{Noun}Command` | `ApproveLeaveRequestCommand` |
| Query | `Get{Noun}Query`, `List{Nouns}Query`, `Search{Nouns}Query` | `GetLeaveRequestByIdQuery` |
| Handler | `{MessageName}Handler` | `ApproveLeaveRequestCommandHandler` |
| Validator | `{MessageName}Validator` | `SubmitLeaveRequestCommandValidator` |
| Domain event | `{Noun}{PastTenseVerb}DomainEvent` | `LeaveRequestApprovedDomainEvent` |
| Integration event | `{Noun}{PastTenseVerb}IntegrationEvent`, in `.Contracts` | `PasswordChangedIntegrationEvent` |
| HTTP body / read model | `{Verb}{Noun}Request` / `{Noun}Response` | `SubmitLeaveRequestRequest`, `LeaveRequestResponse` |
| Errors / permissions catalogue | `{Aggregate}Errors` / `{Module}Permissions` (static) | `LeaveRequestErrors`, `SamplePermissions` |
| Repository | `I{Aggregate}Repository` / `{Aggregate}Repository` | `ILeaveRequestRepository` |
| Persistence | `{Module}DbContext`, `{Entity}Configuration` | `SampleDbContext`, `LeaveRequestConfiguration` |
| Options | `{Section}Options` (never `Settings`) | `OutboxOptions` |
| Endpoint group / entry point | `{Aggregate}Endpoints` / `{Module}Module` | `LeaveRequestEndpoints`, `SampleModule` |
| Cross-cutting | `{Concern}Decorator`, `{Purpose}Interceptor`, `{Purpose}Middleware`, `{Purpose}BackgroundService` | `ValidationDecorator` |

### Rules worth memorising

| Area | Rule |
| --- | --- |
| Language | English identifiers, US spelling, domain words. No abbreviations beyond a short allow-list (`Id`, `Db`, `Api`, `Http`, `Url`, `Json`, `Sql`, `Utc`, `Jwt`, `Otp`, `Mfa` and a few more): write `cancellationToken`, never `ct` |
| Forbidden suffixes | `Manager`, `Helper(s)`, `Util(s)`, `Utility`, `Impl`, `Dto`, `Settings`, `Info` (architecture test) |
| Types | `sealed` unless designed for inheritance. Commands, queries, events, requests, responses and value objects are `record`s. No `Base` suffix on abstract types |
| Async | Every method returning `Task`, `ValueTask` or `IAsyncEnumerable` ends in `Async`. `CancellationToken cancellationToken` is the last parameter |
| Aggregates | Expose domain verbs (`Approve`), not setters. Factories are `Create` or a domain verb (`LeaveRequest.Submit`) |
| Time | Inject `TimeProvider`; `DateTime.Now` and `DateTime.UtcNow` are banned. UTC timestamps are `{Event}At`, dates `{Name}Date`, `TimeSpan`s have no unit in the name |
| Persisted enums | Explicit numeric values that never change or get reused |
| Files | One top-level type per file, named after the type. `Result.cs` + `ResultOfT.cs` for a generic twin. Partial classes are `{Type}.{Aspect}.cs`. File-scoped namespaces. Namespace = folder path |
| Use cases | One folder per use case under `Application/{Aggregates}/{UseCase}/` holding the message, handler and validator |
| Tests | `{Subject}Tests`, methods as sentences with underscores (`Approve_twice_fails_with_not_pending`), mirrored under `tests/{TestProject}/{Module or Area}/` |
| Logging | Message templates with PascalCase placeholders, never string interpolation |

### Names that leave the process

| Item | Convention | Example |
| --- | --- | --- |
| Routes | kebab-case, plural nouns, actions as verb sub-resources | `/api/v1/sample/leave-requests/{id}/approve` |
| JSON | camelCase properties, enum values as PascalCase strings | `"startDate"`, `"Pending"` |
| Error codes | `{module}.{snake_case}`; generic ones `http.{status}` | `leave.not_pending` |
| Permission codes | `{module}.{resource}.{action}` | `audit.trails.view` |
| Configuration | PascalCase sections and keys; environment variables `Section__Key` | `Outbox:PollingInterval` |
| Database | lower-case schema per module; PascalCase plural tables; PascalCase columns | `sample.LeaveRequests` |

Changing one of these is a breaking change. The policy is in [[modulith-backend - Versioning and Releasing]].

### Hard rules from the repo's `CLAUDE.md`

No secrets in files. No access to another module's tables. No new package without Central Package Management and an allowed licence. Never edit an applied migration. Never drop or rename a column in the same change that stops using it. Never `--no-verify`. Definition of done: tests first and green, the matching `docs/` page updated in the same change, every new error code in all three languages, an ADR for a hard-to-reverse decision, a Conventional Commit message.

## Outbound HTTP resilience

Every outbound HTTP client is registered with `AddExternalHttpClient(name, pipeline)` from `Infrastructure.Common/Http` (ADR 0029, 2026-10-20). It is `AddHttpClient` plus a resilience handler from `Microsoft.Extensions.Http.Resilience` (Polly). Reason: an outbound call fails in ways local code does not (a hang, a one-second 503, minutes of outage), and one tested answer beats a retry loop per caller.

Strategies, outermost first:

1. **Total timeout**: bounds all attempts, the delays between them and the breaker wait.
2. **Retry**: exponential backoff with jitter. Omitted when `Retries` is 0.
3. **Circuit breaker**: opens on a failure ratio within a sampling window, rejects calls at once while open, then lets one probe through.
4. **Attempt timeout**: one attempt that runs longer is cancelled and counts as a failure.

### Built-in pipelines (`ResiliencePipelines`)

Keys are `Resilience:Pipelines:{pipeline}:{key}`. Defaults live in code; **`appsettings.json` has no `Resilience` section**.

| Key | `external-default` | `external-critical` | `hibp` | Validation on start |
| --- | --- | --- | --- | --- |
| `TotalTimeout` | 30 s | 90 s | 2 s | above zero |
| `AttemptTimeout` | 10 s | 10 s | 1 s | above zero, not above `TotalTimeout` |
| `Retries` | 3 | 5 | 1 | 0 to 10 |
| `BaseDelay` | 2 s | 2 s | 200 ms | above zero |
| `RetryUnsafeMethods` | `false` | `false` | `false` | |
| `Breaker:FailureRatio` | 0.5 | 0.5 | 0.5 | above 0, at most 1 |
| `Breaker:MinimumThroughput` | 10 | 10 | 10 | at least 2 |
| `Breaker:SamplingDuration` | 30 s | 30 s | 30 s | at least 500 ms |
| `Breaker:BreakDuration` | 30 s | 30 s | 30 s | at least 500 ms |

A pipeline name that is not built in starts from the `external-default` values and reads only the keys set for it.

Clients registered today, all in `AuthModule.cs`:

| Client | Pipeline | Used for |
| --- | --- | --- |
| HIBP breached-password checker | `hibp` | The password breach lookup, which fails open |
| `oidc-discovery` | `oidc-discovery` (custom name, default values) | A social login provider's discovery document and signing keys |
| `facebook-graph` | `facebook-graph` (custom name, default values) | Facebook's Graph API |

### Behaviour to know

- **What counts as a failure**: 5xx, 408, 429, a network error, the attempt timeout. Any other 4xx is a final answer: not retried, not counted by the breaker.
- **POST, PUT, PATCH, DELETE and CONNECT are sent once** unless the pipeline sets `RetryUnsafeMethods`. A blind repeat could send an SMS or a charge twice. The breaker still counts their failures.
- **The caller sees Polly types.** A timeout throws `TimeoutRejectedException`, an open breaker `BrokenCircuitException`; both derive from `Polly.ExecutionRejectedException`. A caller that must degrade catches that base type.
- **The client has no `HttpClient.Timeout`** (it is set to infinite). The total timeout is the limit.
- **The breaker is per client and per instance.** No shared state, no Redis. Two clients on one pipeline name share settings but each has its own breaker.
- **Raising `Retries` needs a larger `TotalTimeout`.** Five jittered retries wait roughly 23 s to 46 s, which is why `external-critical` has 90 s.
- **Time comes from `TimeProvider`**, so tests drive timeouts and the breaker with a `FakeTimeProvider` and no real waiting.
- Not covered: SMTP (MailKit is not HTTP; the Notifications delivery worker has its own retry schedule). No SMS or email provider pipeline exists because nothing calls one yet.

## How to add a use case to a module

1. Create `Application/{Aggregates}/{UseCase}/` in the module.
2. Add the message: `internal sealed record {Verb}{Noun}Command(...) : ICommand` (or `ICommand<TResponse>`, `IQuery<TResponse>`).
3. Add `internal sealed class {Message}Handler(...) : ICommandHandler<{Message}>` returning `Result`. Load through the repository, call a domain method, call `unitOfWork.SaveChangesAsync`.
4. Optional: `{Message}Validator : AbstractValidator<{Message}>`. It is picked up by the assembly scan.
5. Add an endpoint method in `Endpoints/{Aggregate}Endpoints.cs` that injects the handler interface and maps the `Result` with `ToProblem()`. Give it `.RequirePermission(...)`.
6. New error code: add it to `{Aggregate}Errors` and to all three `.resx` files.
7. No DI registration is needed: `AddApplicationHandlers(assembly)` finds the handler and the validator.

A new cross-cutting concern is a class shaped like `ValidationDecorator` plus three `TryDecorate` lines in `AddApplicationDecorators`. A new module is `dotnet new modulith-module`, never wired by hand: see [[modulith-backend - Starting a New Project]].

## Gotchas

- **Reading `Result<T>.Value` on a failure throws.** Check `IsFailure` first; the compiler does not force it.
- **A handler registered after `AddApplicationDecorators()` runs without validation and logging**, silently. Keep module registrations above that line.
- **Layer violations compile.** `Application` using `Infrastructure` inside a module builds fine and fails only in `dotnet test`.
- **A module project missing from `Assemblies.cs` is invisible to every rule.** `ModuleRegistrationTests` catches a project on disk that is not listed; it cannot catch a rule that was weakened.
- **Dapper reads skip the soft-delete filter.** Every query handler must write `IsDeleted = 0` itself.
- **Domain and integration event handlers are not decorated.** No validation, no request logging; their failures surface in the outbox logs.
- **A project added to the API's references also needs a `COPY` line in `build/docker/Dockerfile`**, or the image restore fails.
- **Web.Common cannot use Infrastructure.Common types** and the reverse. Shared abstractions go into Application.Common.
- **`TryDecorate` does nothing when no handler of a shape exists.** A host with no `ICommandHandler<T>` at all starts without error.

## Doc vs code

Code wins. Checked `docs/architecture/overview.md`, `docs/coding-conventions.md`, `docs/services/api.md` (service registration), `docs/building-blocks/infrastructure-common.md` (HTTP resilience), ADRs 0001, 0002, 0005, 0029 and the template `CLAUDE.md` against the `.csproj` files, `Program.cs`, `SampleModule.cs`, `AuditModule.cs`, the `Messaging/` and `Http/` folders, the SharedKernel types and the architecture tests.

- **ADR 0002 lists six `ErrorType` values.** Code has seven: `Unavailable` (mapped to 503) was added later. `docs/building-blocks/shared-kernel.md` is current.
- **"A module's `Domain` depends on nothing but SharedKernel"** (`overview.md`). The test `Module_domain_does_not_depend_on_other_layers_or_frameworks` forbids only the module's own `Application`, `Infrastructure` and `Endpoints` namespaces, EF Core and ASP.NET Core. A domain type that used Application.Common, FluentValidation or Dapper would pass. Today's domain code does use only SharedKernel and the base class library (checked by its `using` lines), so the statement is true but only partly enforced.
- **"SharedKernel has no dependencies"** is true in the `.csproj` (no reference at all). The test checks a named list of namespaces, not "nothing".
- **Code comments in `Program.cs` and `HostCommand.cs` cite "ADR 0006"** for the `healthcheck` and `migrate` modes. ADR 0006 is "EF Core for writes, Dapper for reads" and mentions neither; the modes are decided in ADR 0033 (delivery pipeline).
- **The XML comment on `ApproveLeaveRequestCommand`** says the approver comes from the request body until Auth replaces it. The endpoint already takes it from `ICurrentUser` and has no body.
- **"Each business module is two projects"** (template `CLAUDE.md`, ADR 0001 title). In the code only Auth has a `.Contracts` project; the docs do say a module with nothing to offer ships one project.
- Everything else checked matches: the project references against the overview diagram, the registration order table in `api.md` against `Program.cs`, the decorator order, the pipeline defaults and validation ranges, the three pipeline names and the three registered clients, the role suffixes and forbidden suffixes against `NamingConventionTests`.

## Open questions

- Should the domain layering test be tightened to an allow-list (SharedKernel and `System.*` only), so the documented rule is the enforced one?
- Is there a case for a compile-time check of layering (an analyzer) instead of test-time, or is the current trade-off from ADR 0001 good enough in practice?
- When the first real project adds an SMS or payment provider, which calls are safe for `RetryUnsafeMethods`, and does the provider honour an idempotency key?
- When does a second `.Contracts` project appear? Notifications and Audit have no consumers yet; a per-record history view would be the first for Audit.
- How does this compare with the layering in [[gma-api]], and which rules are worth carrying over to a project not generated from this template?

## Source

- Layout: [TemplateName.slnx](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/TemplateName.slnx) · [src/](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/src) · [src/Directory.Build.props](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Directory.Build.props) · [build/](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/build) · [templates/modulith-module/](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/templates/modulith-module) · [module-anchors.txt](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/build/scripts/module-anchors.txt)
- Project files: [SharedKernel.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/TemplateName.SharedKernel.csproj) · [Application.Common.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Application.Common/TemplateName.Application.Common.csproj) · [Infrastructure.Common.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/TemplateName.Infrastructure.Common.csproj) · [Web.Common.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Web.Common/TemplateName.Web.Common.csproj) · [Platform.Redis.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Platform.Redis/TemplateName.Platform.Redis.csproj) · [TemplateName.Api.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Host/TemplateName.Api/TemplateName.Api.csproj) · [Auth.Contracts.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth.Contracts/TemplateName.Modules.Auth.Contracts.csproj) · [Notifications.csproj](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Notifications/TemplateName.Modules.Notifications/TemplateName.Modules.Notifications.csproj)
- Host: [Program.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Host/TemplateName.Api/Program.cs) · [HostCommand.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Host/TemplateName.Api/HostCommand.cs) · [InfrastructureServiceCollectionExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/InfrastructureServiceCollectionExtensions.cs) · [WebCommonServiceCollectionExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Web.Common/WebCommonServiceCollectionExtensions.cs)
- Module shape: [SampleModule.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/SampleModule.cs) · [AuditModule.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Audit/TemplateName.Modules.Audit/AuditModule.cs) · [AuthModule.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Auth/TemplateName.Modules.Auth/AuthModule.cs) · [LeaveRequestEndpoints.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Endpoints/LeaveRequestEndpoints.cs) · [ApproveLeaveRequestCommandHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Application/LeaveRequests/Approve/ApproveLeaveRequestCommandHandler.cs) · [GetLeaveRequestByIdQueryHandler.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/Modules/Sample/TemplateName.Modules.Sample/Application/LeaveRequests/GetById/GetLeaveRequestByIdQueryHandler.cs)
- Handlers and decorators: [Messaging/](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/src/BuildingBlocks/TemplateName.Application.Common/Messaging) · [MessagingServiceCollectionExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Application.Common/Messaging/MessagingServiceCollectionExtensions.cs) · [ValidationDecorator.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Application.Common/Messaging/ValidationDecorator.cs) · [LoggingDecorator.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Application.Common/Messaging/LoggingDecorator.cs) · [HandlerRegistrationTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.UnitTests/Application/HandlerRegistrationTests.cs)
- Result: [Result.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/Result.cs) · [ResultOfT.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/ResultOfT.cs) · [Error.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/Error.cs) · [ErrorType.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/ErrorType.cs) · [ValidationError.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.SharedKernel/ValidationError.cs) · [Web.Common/Results/](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/src/BuildingBlocks/TemplateName.Web.Common/Results)
- Architecture tests: [Assemblies.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/Assemblies.cs) · [LayeringTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/LayeringTests.cs) · [ModuleBoundaryTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/ModuleBoundaryTests.cs) · [ContractsTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/ContractsTests.cs) · [ConventionTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/ConventionTests.cs) · [NamingConventionTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/NamingConventionTests.cs) · [ModuleRegistrationTests.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/tests/TemplateName.ArchitectureTests/ModuleRegistrationTests.cs)
- HTTP resilience: [Http/](https://github.com/jackyjiale-oss/modulith-backend/tree/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Http) · [HttpClientBuilderExtensions.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Http/HttpClientBuilderExtensions.cs) · [ResiliencePipelines.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Http/ResiliencePipelines.cs) · [ResilienceOptionsSetup.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Http/ResilienceOptionsSetup.cs) · [ResilienceOptionsValidator.cs](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/src/BuildingBlocks/TemplateName.Infrastructure.Common/Http/ResilienceOptionsValidator.cs)
- Docs: [docs/architecture/overview.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/architecture/overview.md) · [docs/coding-conventions.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/coding-conventions.md) · [docs/services/api.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/services/api.md) · [shared-kernel.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/building-blocks/shared-kernel.md) · [application-common.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/building-blocks/application-common.md) · [infrastructure-common.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/building-blocks/infrastructure-common.md) · [MAP.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/superpowers/index/MAP.md) · [template CLAUDE.md](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/build/template-content/CLAUDE.md)
- ADRs: [0001](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/adr/0001-modular-monolith-two-projects-per-module.md) · [0002](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/adr/0002-result-pattern.md) · [0005](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/adr/0005-injected-handlers-with-scrutor-decorators.md) · [0029](https://github.com/jackyjiale-oss/modulith-backend/blob/bd686ef/docs/adr/0029-standard-http-resilience-pipelines.md). Full list: [[modulith-backend - Decisions]]

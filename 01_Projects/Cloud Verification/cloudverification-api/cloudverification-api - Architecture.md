---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, api, architecture]
---

# cloudverification-api - Architecture

How `cloudverification-api` is laid out: the layers, the request pipeline, the response envelope, error mapping, DTOs and mapping, paging and filtering, and the conventions to follow when adding to it.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-api - Data Model]] · [[cloudverification-api - Auth and Access Control]] · [[cloudverification-api - API Reference]]

Last checked against source: 2026-11-13

## Shape

One project, `Mobile_Cloud_Verification/`, referenced by `Mobile_Cloud_Verification.sln` at the repo root. No class libraries, no modules.

```
Mobile_Cloud_Verification/
├── Program.cs            # all DI registration and the middleware pipeline
├── Controllers/          # 23 controllers, all extend BaseController
│   ├── AuthenticationController/    # 5 auth controllers
│   └── BluetoothPrinterController/  # 6 printer-template controllers
├── Services/             # business logic, one folder per service
│   └── Middleware/       # AuthenticationMiddleware
├── Repositories/         # one folder per entity: interface + implementation
├── Context/              # 3 DbContexts
├── Models/               # EF entities and settings classes
├── Dtos/                 # one folder per entity, plus Shared/
├── MapperProfile/        # AutoMapper profiles
├── Extensions/           # QueryableExtensions (search, filter, sort, page)
├── Enums/                # Role, Status, DatabaseConnectionStatus
├── Scripts/Sql/          # 001_CreateCodeSequences.sql
├── Config/               # Firebase service-account key
└── wwwroot/uploads/images/   # uploaded images, served statically
```

## Layers

**Controller, then Service or Repository, then `DbContext`, then SQL Server.**

- Simple CRUD controllers call a **repository** directly and map with AutoMapper in the controller.
- Anything with rules goes through a **service**: login, access validation, force logout, onboarding, device status, password reset.
- Repositories are the only place that touches a `DbContext`. Two exceptions: `PasswordResetService` and `CodeGeneratorService` take `ApplicationDbContext` directly.
- Everything is constructor-injected and registered by hand in `Program.cs`. Repositories and services are `Scoped`. `IOtpService` is the one `Singleton`.

There are no interfaces between layers beyond the `I<Name>` per class, no MediatR, no domain events. A status change calls `IForceLogoutService` explicitly from the controller that made it.

## Request pipeline

Order in `Program.cs`:

1. `UseRouting`
2. `UseSwagger`, `UseSwaggerUI` - in every environment, not only Development
3. `UseStaticFiles` - serves `wwwroot`, so uploaded images are public
4. `UseCors` - `DevelopmentCORS` in Development, `AllowReactApp` otherwise
5. Inline request logger - writes method, path and status code to the console
6. `UseHttpsRedirection`
7. `UseAuthentication` - the standard JWT bearer handler
8. `AuthenticationMiddleware` - the custom live-status check, see [[cloudverification-api - Auth and Access Control#Per-request access check]]
9. `UseAuthorization`
10. `MapControllers`

Firebase is initialised once at startup, between `Build()` and the pipeline. A failure is caught and written to the console; the app still starts.

JSON options: enums are serialised as strings, and null properties are omitted from responses.

## BaseController and the response envelope

Every controller extends `BaseController` (`Controllers/BaseController.cs`). Actions do not build `IActionResult` or write `try`/`catch`. They wrap their body in one of:

| Helper | Use |
| --- | --- |
| `ExecuteAsync(async () => ...)` | Any action. Runs model validation, runs the body, wraps the result, maps exceptions |
| `Execute(...)` | Same, synchronous |
| `ExecutePagedAsync(query, async q => ...)` | Listing endpoints that take a `PagedQueryDto`. Adds a "Page X of Y" message |

Both `ExecuteAsync` and `Execute` take an optional success message and `skipValidation` (used by the multipart upload actions).

**Every response is an `ApiResponseDto<T>`**:

```json
{ "success": true, "message": "Request successful", "data": { }, "statusCode": 200 }
```

### Error mapping

Errors are signalled by **throwing typed exceptions**. `BaseController.HandleError` maps them:

| Exception | HTTP status | Message returned |
| --- | --- | --- |
| `UnauthorizedAccessException` | 401 | the exception message |
| `KeyNotFoundException` | 404 | the exception message |
| `ArgumentException` | 400 | the exception message |
| `InvalidOperationException` | 400 | the exception message |
| `DbUpdateException` | 400 | "Database update failed" |
| anything else | 500 | "An unexpected error occurred" |

Notes:

- The full exception is written to the console before the response is built.
- There is no 403 and no 409 mapping. Mobile login documents 409 in its attributes but nothing produces it.
- Errors raised by `AuthenticationMiddleware` do not use this envelope. They return `{ "success": false, "message": "..." }` with no `data` or `statusCode`. Clients must handle both shapes.

### Model validation

`ValidateModel` turns `ModelState` errors into one 400 message:

- One error: that error's message.
- All errors are "required" errors: `Please fill in all required fields: A, B`.
- Otherwise: `Validation failed: ...` with the messages joined by `;`.

## DTOs and mapping

- Each entity has a DTO folder under `Dtos/<Entity>Dtos/`, usually `CreateDto`, `ReadDto`, `UpdateDto` and a `FullDetailDto` for joined views.
- AutoMapper profiles live in `MapperProfile/` and are registered by assembly scan.
- Update maps skip null and empty-string members, so an update only overwrites the fields that were sent.
- Create and update maps ignore the code and the password hash columns. The controller sets hashes itself.
- Controllers do the mapping. Repositories take and return entities, except for the `FullDetail` queries, which return DTOs built from joins.

Two `multiple` update endpoints (`PUT /api/Company/multiple`, `PUT /api/UserActivity/multiple`) take raw entities rather than DTOs, so they accept every column including password hashes.

## Paging, search, filter and sort

Listing endpoints take `PagedQueryDto` from the query string and return `PagedResponseDto<T>`.

**`PagedQueryDto`**

| Field | Default | Rule |
| --- | --- | --- |
| `Page` | 1 | values below 1 become 1 |
| `PageSize` | 100 | clamped to 1..1000 |
| `Search` | none | free text |
| `SortBy` | none | a property name, case-insensitive |
| `SortAscending` | true | |
| `Filters` | none | list of `{ field, op, value }` |
| `FromDate`, `ToDate` | none | present on the DTO; the date-range helper is commented out |

**`PagedResponseDto<T>`**: `items`, `page`, `pageSize`, `totalCount`, plus computed `totalPages`, `hasPreviousPage`, `hasNextPage`.

The work is done by `Extensions/QueryableExtensions.cs`, chained **inside repositories only**:

```csharp
return await _context.Company
    .AsNoTracking()
    .ApplySearch(query.Search, x => x.CompanyCode, x => x.CompanyName, x => x.CompanyEmail)
    .ApplyDynamicFilters(query.Filters, map => map.Allow(x => x.Status))
    .ToPagedResultAsync(query, defaultSort: x => x.CreatedDateTime, cancellationToken: ct);
```

- `ApplySearch` - case-insensitive `Contains` across the listed string columns, joined with OR.
- `ApplyDynamicFilters` - AND between entries. Only columns whitelisted with `map.Allow(...)` can be filtered; an optional alias renames the public field. Operators: `eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `contains`.
- `ToPagedResultAsync` - sorts by `SortBy` when it matches a public property, otherwise by `defaultSort`, then counts and pages. The projection overload sorts and pages on the entity first and projects after, so EF Core can translate the query.

Sorting accepts any public property name on the entity, not a whitelist.

## Codes as primary keys

Entity keys are string codes such as `COMP-12` and `SESSION-340`, not integers or GUIDs. SQL Server generates them from a sequence and a default constraint. Detail in [[cloudverification-api - Data Model#Codes and sequences]].

`CodeGeneratorService` is the older approach (read every code, take the highest number, add one). It is still registered and still used for one case: an `Application` created without a code gets `APP-<n>`.

## Background work

There is no hosted service or queue. Three places fire-and-forget an email with `Task.Run`: new device registered, password reset or change confirmed, user onboarded. Failures are logged as warnings and do not affect the request.

Anything that needs the request's `DbContext` is awaited instead, because the scoped context cannot be used from another thread. The staff push for a new device is awaited for that reason.

## Time

`DateTime.Now` is used throughout: server local time, not UTC. This covers session creation and expiry, device and user timestamps, OTP expiry and subscription expiry checks. The server's time zone is therefore part of the behaviour.

## Logging

- `ILogger<T>` in services, with structured messages.
- `Console.WriteLine` in 17 places, including the request logger, the error handler and the password service.
- No log sink is configured in the repo beyond the default console provider. EF Core command logging level is set in `appsettings.json`.

## Conventions when adding to it

To add a CRUD entity:

1. Entity in `Models/`, `DbSet` in `ApplicationDbContext`.
2. If the key is a generated code: a sequence and default constraint in SQL, and a matching `HasDefaultValueSql` in `OnModelCreating`.
3. DTOs under `Dtos/<Entity>Dtos/` and a profile in `MapperProfile/`.
4. `I<Entity>Repository` and `<Entity>Repository` under `Repositories/<Entity>Repository/`, with `GetPagedAsync` built from the query extensions.
5. Controller extending `BaseController`, every action wrapped in `ExecuteAsync` or `ExecutePagedAsync`.
6. Register the repository in `Program.cs`.
7. Add `[Authorize]` to the controller. It is not inherited from `BaseController`.
8. If changing or deleting the entity should end sessions, call `IForceLogoutService` from the action.

Rules the code follows:

- Throw typed exceptions; never return error results by hand.
- Keep `IQueryable` composition in repositories.
- Read claims through `IPrincipalClaimsService`, not `User.FindFirst`.
- Tenant database credentials are encrypted before saving and decrypted only when a connection is opened or a login response is built.

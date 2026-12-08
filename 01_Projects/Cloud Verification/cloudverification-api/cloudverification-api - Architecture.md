---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/architecture.md
---

> [!info] Mirrored from [Docs/architecture.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/architecture.md) at `031578a`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Architecture

A layered Web API. Each request flows **Controller → Service / Repository → EF Core `DbContext` → SQL Server**, and everything is wired by constructor injection in `Program.cs`.

```
 HTTP request
      │
      ▼
 middleware pipeline ─── correlation id, request log, HTTPS, CORS, rate limit,
      │                  JWT bearer, AuthenticationMiddleware (live access check)
      ▼
 Controller (extends BaseController)
      │   validates the model, checks company scope (ICompanyScope),
      │   wraps the work in ExecuteAsync / ExecutePagedAsync
      ▼
 Service  ──────────────►  Repository  ──────────►  ApplicationDbContext ──► Cloud_Verification DB
 (sign-in, devices,        (queries, paging,          + AuditSaveChangesInterceptor
  invitations, push…)       .InCompany filters)
      │
      ├──► DatabaseValidationDbContext (built per login) ──► the company's own DB
      ├──► Firebase (push), SMTP (email)
      └──► IPushQueue ──► PushQueueWorker (background)
```

Simple CRUD endpoints call a repository straight from the controller; anything with rules (sign-ins, device approval, staff invitations, the application hierarchy) goes through a service.

## Layers

| Layer | Folder | Responsibility | Rules |
|---|---|---|---|
| Controllers | `Controllers/` | Routing, `[Authorize]`, company scope checks, entity ↔ DTO mapping (AutoMapper) | Extend `BaseController`; wrap every body in `ExecuteAsync`/`ExecutePagedAsync`; never build `IActionResult`s or try/catch by hand; never chain query helpers |
| Services | `Services/` | Business rules and side effects | Throw typed exceptions; don't log-and-rethrow |
| Repositories | `Repositories/` | EF queries, paging, search, filters, `.InCompany(...)` | One per entity; share the request's `ApplicationDbContext` |
| Data | `Context/`, `Models/` | DbContexts, entities, audit interceptor | Column types as data annotations; keys and relationships in `OnModelCreating` |

## Dependency injection (`Program.cs`)

| Lifetime | What |
|---|---|
| Scoped | `ApplicationDbContext`, every repository, and almost every service: `IEncryptionService`, `IDatabaseValidationService`, `IPasswordResetService`, `IStaffInvitationService`, `IMobileAuthenticationService`, `IMobileAuthHelperService`, `IUserService`, `IDeviceService`, `IWebAuthenticationService`, `IEmailService`, `IPasswordService`, `ITokenService`, `INotificationService` (`FirebaseNotificationService`), `INotificationHistoryWriter`, `IRetentionPurge`, `IInboxPublisher`, `IInboxPushSender`, `IAccessValidationService`, `IImageUploadService`, `IForceLogoutService`, `IPrincipalClaimsService`, `ICompanyScope`, `IApplicationHierarchyService`, `ICurrentActor`, `AuditSaveChangesInterceptor` |
| Singleton | `IOtpService`, `PushQueue` (also as `IPushQueue`), and from `AddLoginProtection`: `IPasswordHashGate`, `ILoginAttemptLimiter` |
| Hosted | `NotificationRetentionService` (daily purge), `PushQueueWorker` (sends queued pushes) |
| Options | `SmtpOptions` ← `SmtpSettings`, `ReviewerAccountSettings` ← `ReviewerAccount`, `ImageUploadSettings`, `RefreshTokenSettings`, `WebSessionSettings` ← `WebSession`, `WebPortalSettings` ← `WebPortal` |
| Framework | Controllers with `JsonStringEnumConverter` and `WhenWritingNull`, Swagger, `IMemoryCache`, SignalR (registered, no hub mapped), AutoMapper (this assembly), JWT bearer, authorization, health checks (`DatabaseHealthCheck`), HSTS (one year), CORS, rate limiter |

`DatabaseValidationDbContext` is **not** registered: `DatabaseValidationService` builds one per login against the company's own database.

## Start-up

In order, before the app serves anything:

1. A Serilog bootstrap logger writes to the console and `logs/startup-YYYYMMDD.log`, so a failure before configuration loads still leaves a trace (otherwise IIS shows only a 500.30).
2. `AddServerSettingsFile` adds `appsettings.Server.json` (written by the deploy) as the last configuration source, so it wins over environment variables.
3. `EnsureRequiredSecrets` stops start-up when `ConnectionStrings:DefaultConnection`, `Jwt:Key` or `SecureKey` is missing.
4. `AddStructuredLogging` switches to the Serilog configuration from `appsettings.json`.
5. Services are registered; the app is built.
6. A warning is logged for every setting set both in `appsettings.Server.json` and as an environment variable.
7. `SeedPlatformAdminAsync` invites the first admin when no staff account is `Active` ([[cloudverification-api - Services#Platform admin seeder]]).
8. Firebase is initialised from `Firebase:ServiceAccountPath`; a failure is logged and push is off.

## Middleware pipeline

Order matters; this is the order in `Program.cs`:

| # | Middleware | Why here |
|---|---|---|
| 1 | `CorrelationIdMiddleware` | Every later log line of the request carries `CorrelationId`; the response gets `X-Correlation-Id` |
| 2 | `UseSerilogRequestLogging` | One summary line per request, including those rejected further down |
| 3 | `UseExceptionHandler` | Turns an unhandled exception into a 500 envelope with the correlation id |
| 4 | `UseHsts` (outside Development and Testing), `UseHttpsRedirection` | Plain http is redirected before anything answers, uploaded images included |
| 5 | `UseRouting` | |
| 6 | Swagger + Swagger UI (not in Production) | |
| 7 | `UseStaticFiles` | Serves `wwwroot/uploads/images` publicly |
| 8 | `UseCors` | `DevelopmentCORS` in Development, `AllowReactApp` elsewhere |
| 9 | `UseRateLimiter` | Per-IP limit on login/password endpoints; after CORS so a browser can read the 429, before authentication so a rejected request is cheap |
| 10 | `UseAuthentication` | JWT bearer: signature and lifetime (`ClockSkew` zero, issuer and audience not validated) |
| 11 | `AuthenticationMiddleware` | Re-validates the token and runs `IAccessValidationService` on every request with a bearer token, except the login paths ([[cloudverification-api - Authentication#AuthenticationMiddleware]]) |
| 12 | `UseAuthorization` | `[Authorize]` and `[Authorize(Roles = "Admin")]` |
| 13 | `MapControllers`, `MapHealthChecks("/health")` | |

## Controllers and the response envelope

Every controller extends `BaseController` (`Controllers/BaseController.cs`), which has `[ApiController]` and `[Produces("application/json")]`. A typical action:

```csharp
// CompanyController
[HttpGet("{code}")]
public async Task<IActionResult> GetByCode(string code)
{
    return await ExecuteAsync(async () =>
    {
        _scope.EnsureCompany(code, $"Company with code '{code}' not found.");

        var entity = await _companyRepository.GetByIdAsync(code);
        if (entity == null)
            throw new KeyNotFoundException($"Company with code '{code}' not found.");

        return _mapper.Map<CompanyReadDto>(entity);
    });
}
```

| Helper | Use |
|---|---|
| `ExecuteAsync(async () => …)` / `Execute(…)` | Checks `ModelState` (see below), runs the body, wraps the result in `ApiResponseDto<T>` (200, message "Request successful" unless one is passed), maps any exception |
| `ExecutePagedAsync(query, async q => …)` | Same for a `PagedQueryDto` endpoint; the message is "Page X of Y — N total record(s)" |
| `ApiCreated(data)` | 201 with the envelope (no action uses it today: creates answer 200) |
| `skipValidation: true` | Skips that `ModelState` check |

Every controller response, success or error, is an envelope:

```json
{ "success": true, "message": "Request successful", "data": { }, "statusCode": 200 }
```

```json
{ "success": false, "message": "Company not found", "statusCode": 404,
  "correlationId": "3f9c1a7e2b04", "code": "SOME_CODE" }
```

- `data` is the endpoint's DTO, or a `PagedResponseDto<T>` (`items`, `page`, `pageSize`, `totalCount`, `totalPages`, `hasPreviousPage`, `hasNextPage`).
- Null properties are left out of the JSON (`WhenWritingNull`), so `correlationId` and `code` appear on errors only, and `code` only when there is one.
- Enums are written as strings (`"Active"`).
- **Model validation is the exception to the envelope.** `[ApiController]` validates the request **before** the action runs, and `Program.cs` sets no `InvalidModelStateResponseFactory`, so an invalid or unbindable body gets ASP.NET's default 400 `ValidationProblemDetails` (`{ type, title, status, errors }`), before any scope check. The helpers' own `ValidateModel` (which would build "Please fill in all required fields: …" or "Validation failed: …" in the envelope) therefore never sees an invalid model. `/health` (plain text) and `POST /api/mobile/auth/logout` with an empty token (a bare `{ success, message }`) are the other responses outside the envelope.
- **Company accounts never see database settings:** properties marked `[HiddenFromCompanyAccounts]` are removed from the JSON when the caller has a Company token (a JSON type-info modifier registered in `Program.cs`).

## Errors: exceptions and status codes

Signal an error by **throwing**; `BaseController.HandleError` maps it, logs it once and writes the error envelope. Checked in this order:

| Thrown | Status | `code` | Logged as |
|---|---|---|---|
| `ServiceUnavailableException` (a `RetryLaterException`) | 503 + `Retry-After` | its code, e.g. `SERVICE_BUSY`, `COMPANY_DATABASE_UNAVAILABLE` | Warning |
| `TooManyRequestsException` (a `RetryLaterException`) | 429 + `Retry-After` | its code, e.g. `TOO_MANY_ATTEMPTS` | Warning |
| The database can't be reached (`Context/DatabaseUnavailable.cs`: SqlClient pool timeout, connection/command timeout, network errors, "cannot open database") | 503 + `Retry-After: 5` | `DATABASE_UNAVAILABLE` | Error |
| `DbUpdateException` from a unique index (SQL errors 2601/2627) | 409, message from `UniqueConstraintMessages` | — | Warning |
| `UnauthorizedAccessException` | 401 | — | Warning |
| `ForbiddenAccessException` | 403 | — | Warning |
| `KeyNotFoundException` | 404 | — | Warning |
| `ArgumentException` | 400 | — | Warning with stack |
| `CodedBadRequestException` | 400 | its code | Warning with stack |
| `InvalidOperationException` | 400 | — | Warning with stack |
| Any other `DbUpdateException` | 400 "Database update failed" | — | Error |
| Anything else | 500 "An unexpected error occurred" | — | Error |

Outside a controller, three other places answer errors in the same envelope:

- `AuthenticationMiddleware`: 401 for a bad token or a denied access check, 403 for some denials, 503 `DATABASE_UNAVAILABLE` or 500 when the access check itself fails ([[cloudverification-api - Authentication#AuthenticationMiddleware]]).
- The rate limiter: 429 `RATE_LIMITED` ([[cloudverification-api - Services#Login protection]]).
- The exception handler in the pipeline, for anything thrown outside a controller: 503 `DATABASE_UNAVAILABLE` when the database can't be reached, otherwise 500.

Every error code the API sends is listed in [[cloudverification-api - Error Handling and Logging#Error codes]].

## DTOs and mapping

- Each entity has a DTO family under `Dtos/<Entity>Dtos/`: `<Entity>CreateDto`, `<Entity>ReadDto`, `<Entity>UpdateDto`, and often `<Entity>FullDetailDto` (the record with its related rows), plus request DTOs for special actions.
- Controllers map with AutoMapper; profiles live in `MapperProfile/` and are found by scanning this assembly only (scanning every loaded assembly breaks when SqlClient is loaded).
- Swagger operation ids are `{Controller}_{Action}`, and the web portal generates its client from them: renaming an action is a breaking change for the web.

## Paging, search and filters

List endpoints take `[FromQuery] PagedQueryDto` and return `PagedResponseDto<T>`:

| Query parameter | Meaning |
|---|---|
| `page` | 1-based, at least 1 (default 1) |
| `pageSize` | 1–1000 (default 100) |
| `search` | Case-insensitive "contains" across the fields the repository names, OR-ed |
| `sortBy`, `sortAscending` | Any property of the entity; unknown names fall back to the repository's default sort |
| `Filters[0].field`, `Filters[0].op`, `Filters[0].value` | AND-ed filters on whitelisted fields. `op` is `eq` (default), `neq`, `gt`, `gte`, `lt`, `lte` or `contains` |
| `fromDate`, `toDate` | Inclusive date range, where the repository applies one |

Repositories compose these with the helpers in `Extensions/QueryableExtensions.cs`, inside the repository only:

```csharp
// CompanySubscriptionRepository.GetPagedAsync
return await _context.CompanySubscription
    .AsNoTracking()
    .InCompany(companyCode)                  // null for admins; a company token sees only its own
    .ApplySearch(query.Search,
        x => x.CompanySubscriptionCode, x => x.CompanyCode, x => x.ApplicationCode)
    .ApplyDynamicFilters(query.Filters, map => map.Allow(x => x.Status))
    .ToPagedResultAsync(query, defaultSort: x => x.SubscriptionDate, cancellationToken: ct);
```

- `ApplyDynamicFilters` ignores fields that aren't whitelisted with `Allow`. A filter that needs a join (say, a company reached through a subscription) is read with `filters.EqValue("CompanyCode")` and applied by the repository itself.
- Sorting and paging run on the entity before projection, so EF translates everything to SQL.
- The comments in `PagedQueryDto` also describe `?status=active` and `?price.gt=100` forms; there is no model binder for them, so only the `Filters[i].…` form works. (The web portal spells lists out that way: `src/core/api/query-params.ts`.)

## Company scope

Anything that belongs to a company goes through `ICompanyScope` (`Services/CompanyScopeService/`):

| Member | Admin token | Company token | Any other token |
|---|---|---|---|
| `CompanyCode()` | `null` (sees everything) | the token's company | throws `ForbiddenAccessException` (403) |
| `EnsureCompany(recordCompanyCode, msg)` | passes | `KeyNotFoundException` (404) unless it is the token's company | 403 |
| `EnsureSubscriptionAsync(subscriptionCode, msg)` | passes | 404 unless the subscription belongs to the token's company | 403 |
| `EnsureUserAsync(userCode, msg)` | passes | 404 unless the user is a member of the token's company | 403 |

Lists filter with the `.InCompany(...)` extensions (`Extensions/CompanyScopeQueryExtensions.cs`). Another company's record is answered with 404, not 403, so its existence isn't revealed. Details: [[cloudverification-api - Authentication#Company scope]].

## Uniqueness and conflicts

- Uniqueness lives in the database as unique indexes (`UX_*`, in `OnModelCreating`), because an "already exists?" check can't stop two simultaneous requests.
- A violation reaches `HandleError` as a `DbUpdateException` and is answered **409** with the index's message from `Context/UniqueConstraintMessages.cs`. Add a message there for every new `UX_` index.
- Where a duplicate is a normal race, catch it with `UniqueConstraintMessages.IsDuplicateKey` and reuse the existing row (`DeviceRepository.CreateIfMissingAsync`).

## Transactions

An operation that saves through several repositories must be atomic:

```csharp
await _context.InTransactionAsync(async () =>
{
    await _staffRepository.CreateAsync(staff);
    await _invitationRepository.CreateAsync(invitation);
});
// send emails and other side effects after it returns
```

`InTransactionAsync` (`Extensions/DbContextTransactionExtensions.cs`) joins an open transaction if there is one. Every repository shares the request's `DbContext`, so all of them join it. The staff invitation is the exception that sends its email inside the transaction on purpose, so a failed email rolls the invitation back ([[cloudverification-api - Services#Staff invitations]]).

## Background work

Two hosted services run in every instance, counting from process start, so their work must be idempotent:

- `PushQueueWorker` sends queued web pushes after the request has finished.
- `NotificationRetentionService` purges old notification history and inbox items once a day.

See [[cloudverification-api - Notifications]].

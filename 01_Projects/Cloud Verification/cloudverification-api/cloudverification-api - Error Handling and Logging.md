---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/error-handling-and-logging.md
---

> [!info] Mirrored from [Docs/error-handling-and-logging.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/error-handling-and-logging.md) at `031578a`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Error handling and logging

How the API turns failures into responses, which error codes clients can rely on, and where logs go.

## Error flow

| Where it fails | Who answers | Status | Logged by |
|---|---|---|---|
| Inside a controller action (wrapped in `ExecuteAsync`) | `BaseController.HandleError` | by exception type ([[cloudverification-api - Architecture#Errors exceptions and status codes]]) | `HandleError`, once |
| Invalid request body or query | `[ApiController]` model validation, before the action | 400 as ASP.NET `ValidationProblemDetails`, **not** the envelope | the request log line only |
| Bad or expired token, or access no longer allowed | `AuthenticationMiddleware` | 401 / 403 | the request log line, with `AccessDeniedReason` |
| The access check itself throws | `AuthenticationMiddleware` | 503 `DATABASE_UNAVAILABLE` or 500 | `AuthenticationMiddleware` |
| Too many login requests from one IP | rate limiter | 429 `RATE_LIMITED` | the request log line |
| Anything else thrown outside a controller | `UseExceptionHandler` (`LoggingExtensions.WriteUnhandledExceptionAsync`) | 503 `DATABASE_UNAVAILABLE` or 500 | "Unhandled exception on {RequestMethod} {RequestPath}" |

Every other error body is the same envelope, with the request's correlation id:

```json
{ "success": false, "message": "…", "statusCode": 503,
  "correlationId": "3f9c1a7e2b04", "code": "DATABASE_UNAVAILABLE" }
```

The message of a 500 is always "An unexpected error occurred"; the details are only in the log.

**Rules for code:**

- Throw a typed exception; never build an error `IActionResult` or catch and log in a controller or service. `HandleError` logs every exception it maps.
- Use `CodedBadRequestException(code, message)` for a 400 a client must recognise by kind, not by message. Codes are UPPER_SNAKE_CASE; the web portal translates them (`errors:codes.<CODE>`).
- Use `ServiceUnavailableException` / `TooManyRequestsException` for "try again later": they send `Retry-After` and a code, and apps must not sign the user out on them.
- Reserve 401 for "not signed in or session ended". Clients treat a 401 as a reason to refresh or sign out, so a wrong password on an ordinary endpoint should not be 401 unless that is intended (the password endpoints do answer 401 for a wrong current password).

## Error codes

| Code | Status | Raised by | Meaning |
|---|---|---|---|
| `DATABASE_UNAVAILABLE` | 503, `Retry-After: 5` | `Context/DatabaseUnavailable.cs`, via `HandleError`, `AuthenticationMiddleware` and the exception handler | The main database didn't answer (pool exhausted, timeout, network). Retry shortly; don't end the session |
| `COMPANY_DATABASE_UNAVAILABLE` | 503 | `DatabaseValidationService` | A mobile login couldn't reach the company's own database (unless the application is in `DatabaseValidation:SkipWhenUnreachableApplications`) |
| `SERVICE_BUSY` | 503 | `PasswordHashGate` | Every password-hash slot stayed busy for `PasswordHashing:QueueTimeoutSeconds` |
| `TOO_MANY_ATTEMPTS` | 429 | `LoginAttemptLimiter` | Too many wrong passwords for this email and account kind |
| `RATE_LIMITED` | 429 | the per-IP rate limiter (`LoginProtectionExtensions`) | Too many login/password requests from this IP |
| `APPLICATION_HAS_MODULES` | 400 | `ApplicationHierarchyService` | Companies subscribe to an application's modules, not to the application |
| `INVALID_PARENT` | 400 | `ApplicationHierarchyService` | The parent is the application itself or is itself a module, or the application has modules of its own and so can't become one |
| `PARENT_HAS_SUBSCRIPTIONS` | 400 | `ApplicationHierarchyService` | The parent has company subscriptions and the request didn't send `moveParentSubscriptions: true` |
| `MODULE_HAS_SUBSCRIPTIONS` | 400 | `ApplicationHierarchyService` | Moving the parent's subscriptions to an application that already has subscriptions of its own |
| `INVITATION_INVALID` | 400 | `StaffInvitationService` | Any refusal of a staff invitation code (one answer for all, so nothing leaks) |

Details of each are in [[cloudverification-api - Services]] and [[cloudverification-api - Authentication]].

## Logging

Serilog, configured from the `Serilog` section of `appsettings.json` and wired in `Extensions/LoggingExtensions.cs`. Change levels or sinks in configuration, not code.

### Where logs go

| Sink | What |
|---|---|
| Console | `[HH:mm:ss LVL] SourceContext: Message CorrelationId` |
| `logs/cloudverification-YYYYMMDD.json` | Compact JSON (one event per line), one file per day, 30 days kept, 100 MB per file (then rolls) |
| `logs/startup-YYYYMMDD.log` | The bootstrap logger: failures before configuration loads (a missing secret, a bad settings file). 7 days kept |

`logs/` is relative to the content root (the site folder on IIS) and git-ignored. Default levels: `Information`, with `Microsoft`, `Microsoft.EntityFrameworkCore` and `System.Net.Http.HttpClient` at `Warning` (`Microsoft.Hosting.Lifetime` at `Information`). Every event carries `Application = CloudVerification.Api`.

### One line per request

`UseSerilogRequestLogging` writes one summary line when each request finishes: method, path, status, elapsed time, plus

- `Endpoint`, `ClientIp`, `UserAgent`;
- from the token, when there is one: `UserEmail`, `Role`, `CompanyCode`, `ApplicationCode`, `StaffId`, `ActingStaffEmail`;
- `AccessDeniedReason` when `AuthenticationMiddleware` refused the request;
- `CorrelationId`.

The line is `Error` for a 5xx or an exception, `Debug` for `/swagger` and `/uploads` (so static traffic doesn't drown real traffic), `Information` otherwise. Don't add per-request "entered/exited" logs. Never add bodies, headers or query strings to it: they can carry passwords and tokens.

### Correlation id

`CorrelationIdMiddleware` runs first. It takes the caller's `X-Correlation-Id` when it is a short plain value (`^[A-Za-z0-9._-]{1,64}$`, so a backend such as Despatch can pass its own through), otherwise generates a 12-character id. It:

- attaches `CorrelationId` to every log event of the request;
- returns it in the `X-Correlation-Id` response header;
- puts it in every error body.

Read it in code with `CorrelationIdMiddleware.Get(HttpContext)`. The audit trail and notification history store it too, so one id finds a request's log lines, its audit rows and its pushes.

### Writing log calls

- Inject `ILogger<T>`. Static helpers that can't take one use `Serilog.Log.ForContext<T>()`.
- Use message templates with named placeholders, never string interpolation: `_logger.LogInformation("Session {SessionCode} created", code)`.
- Pass the exception as the first argument (`LogWarning(ex, "…")`), never `ex.Message` as a placeholder.
- One event per call; no banner lines.

| Level | For |
|---|---|
| `Debug` | Step-by-step detail |
| `Information` | Business events worth keeping: session created, user onboarded |
| `Warning` | Handled problems: an email that failed to send, a stale push token, expected refusals (wrong password, not found, too many attempts) |
| `Error` | Failures someone needs to look at |

### Never log

Passwords, password hashes or salts, JWTs, refresh tokens, full FCM tokens (use `TruncateToken`), decrypted tenant database credentials, invitation or OTP codes, or request bodies. Per-token push results belong in the `PushDelivery` table, not the log.

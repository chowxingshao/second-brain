---
created: 2026-11-14
status: active
tags: [despatch, despatch-api, architecture, dotnet]
updated: 2026-12-08
---

# despatch-api - Architecture

An ASP.NET Core 8 Web API using DevExpress **XPO** against each customer's own SQL Server database. Each request picks that database through an in-memory session created at login. Controllers run their work through helpers in `BaseController`, each of which opens one XPO `UnitOfWork` and commits it once. A large shared Greenstem library, `BLOCore`, is in the solution, but the API uses only a few of its pieces.

Related: [[despatch-api]] · [[despatch-api - Auth and Sessions]] · [[despatch-api - Data Model]] · [[despatch-mobile - Architecture]] · [[despatch-web - Architecture]]

Last checked against source: 2026-11-17, commit `ef73391` (2026-06-20). Auth, settings, hosts and MQTT rechecked on 2026-12-08 at `aee87f9`.

Source: [Program.cs](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs) · [BaseController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) · [XpoUnitOfWorkFactory](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Xpo/XpoUnitOfWorkFactory.cs) · [DataLayerConfig](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Data/DataLayerConfig.cs) · [ApiClient](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ApiClient/ApiClient.cs) · [appsettings.Production.json](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/appsettings.Production.json)

## Stack

| Piece | Choice |
| --- | --- |
| Runtime | .NET 8; the project is named `DispatchAPI` (with an "i") |
| Data | DevExpress XPO 22.2 (`XPLiteObject` classes), `ThreadSafeDataLayer`, `AutoCreateOption.None` |
| Auth | JWT bearer (`System.IdentityModel.Tokens.Jwt` 8.15) plus custom middleware |
| Mapping | AutoMapper 13 |
| HTTP | Typed `HttpClient` to Cloud Verification, 30 s timeout, no retry |
| External | Google Routes `computeRoutes`, Google Distance Matrix |
| Messaging | None. The unused MQTTnet code was removed in `8cc1eaf` |
| Other | `BCrypt.Net-Next` (unused), request decompression for gzip uploads, Swagger |
| Tests / CI | None (`.github/workflows` is empty) |

## Solution layout

| Project / folder | Holds |
| --- | --- |
| `DespatchAPI/Controllers` | 11 controllers (Auth, Consignment, ConsignmentDetail, Customer, Dispatcher, Mqtt, Report, Route, Tracking, User, plus `BaseController`) |
| `DespatchAPI/Services` | Consignment and Route domain logic, sessions, tokens, claims, Cloud Verification client, MQTT, XPO factory, middleware |
| `DespatchAPI/Repositories` | One repo per area; each method takes the `UnitOfWork` |
| `DespatchAPI/Models` | XPO classes, see [[despatch-api - Data Model]] |
| `DespatchAPI/Dtos`, `MapperProfile` | Request/response shapes and AutoMapper profiles |
| `DespatchAPI/wwwroot/delivery` | Uploaded proof photos (128 real ones are committed) |
| `BLOCore` | Shared Greenstem library: about 800 generated XPO classes for the full Greenplus company database, managers (files, e-mail, encryption, document numbers), `AppSettings`. The API uses `FileManager`, `AppSettings` and a few extensions |

## Request path

```text
Client (mobile: Authorization: Bearer, X-Session-Id, X-Refresh-Token; website: X-Session-Id only)
  → CORS (Development: any origin; Production: two named origins)
  → AuthenticationMiddleware (website sessions: adds the stored token, refreshing it first) → UserMiddleware (role User) | CompanyMiddleware (role Company)
  → JWT bearer authentication → [Authorize]
  → Controller → BaseController.Execute* → CreateUnitOfWork()
      → session id → tenant credential → XpoUnitOfWorkFactory (one cached data layer per connection string)
  → repository / service → customer SQL Server
  → ApiResponseDto { success, message, data, statusCode, canRetry }
```

`XpoUnitOfWorkFactory` caches one `ThreadSafeDataLayer` per connection string for the life of the process. The first connection to each database logs the server, database and user name, but not the password, to the console.

## Execute helpers

| Helper | Use |
| --- | --- |
| `Execute(action)` / `Execute<T>(func)` | Reads; no commit; returns the value wrapped in `ApiResponseDto` |
| `ExecuteCommit(func)` / `ExecuteCommitAsync(func)` | Writes; one `CommitChanges()` at the end, so a request's changes are **atomic** |

Unlike [[warehouse-api]], writes here are transactional per request: a consignment's status, its dispatcher's status and route rows commit together.

## Errors

`HandleError` logs the full exception and stack trace to the console and replies with **HTTP 500 for every failure**. The message is shown only for `ConfirmableOperationException`, `UnauthorizedAccessException`, `ArgumentException`, `InvalidOperationException` and `KeyNotFoundException`; anything else becomes "An error occurred". `ConfirmableOperationException` sets `canRetry: true`, which the phone uses to ask "continue anyway?" and resend with `force=true`. Clients cannot tell "not found" from "server crashed" by status code.

The auth middleware writes its own `401`, `403` and `409` responses before any controller runs.

## Configuration

| Key | Meaning |
| --- | --- |
| `CloudVerification:BaseUrl` | Cloud Verification API. `appsettings.json` holds the preprod host |
| `CloudVerification:ClientKey` | Key sent as `X-Client-Key` for the website sign-in (preprod value **committed**) |
| `Jwt:Key` | Shared signing key (preprod value **committed**, see [[despatch-api - Auth and Sessions#Settings]]). `Issuer` and `Audience` were removed |
| `Settings:UploadPath`, `AppPath`, `UploadUrl`, `ImageUrl`, `AppUrl`, `FrontendUrl` | Where photos are saved and how their URLs are built |
| `Settings:IsTestingServer`, `IsLocalHost` | Both `true` in `appsettings.Production.json` |

`appsettings.Development.json` hard-codes the original developer's local folder for uploads. Production saves photos under the IIS site folder.

## Deployment

The production settings point at an IIS site named `DespatchAppAPI` and the hosts `despatch-api.greenstem.com.my` and `despatch-web.greenstem.com.my`, the same hosts the Production CORS policy names (`1092e4a`). Production must set `CloudVerification__BaseUrl`, `CloudVerification__ClientKey` and `Jwt__Key` on the app pool; `app-pool-env.example.txt` lists them. There is no pipeline; deployment is by hand.

## Known issues

1. Every error is `500`.
2. `Program.cs` has no `UseStaticFiles`. Proof photo URLs (`<UploadUrl>/<company>/Consignment/<file>`) are served only if IIS serves those files itself.
3. Swagger is on in Production. `IsTestingServer` is `true` in Production settings.
4. `BLOCore` carries about 800 generated classes the API does not use, which slows builds and reviews.
5. Sessions in memory: a restart signs everyone out of the database side; no scale-out.

## Open questions

- How are proof photos actually served, given there is no static-file middleware?

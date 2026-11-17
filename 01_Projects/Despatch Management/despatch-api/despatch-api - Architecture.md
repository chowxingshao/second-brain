---
created: 2026-11-14
status: active
tags: [despatch, backend, architecture]
---

# despatch-api - Architecture

Source: [repository at `ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391), reviewed 2026-11-14. Related: [[despatch-api]] · [[Despatch Management - Cloud Verification Integration]].

## Shape and dependencies

The [ASP.NET Core startup](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs) registers controllers, scoped repositories and business services, AutoMapper profiles, an XPO unit-of-work factory, a singleton connection-session service and an HTTP client pointed at Cloud Verification. The main API project is `DespatchAPI`; `BLOCore` supplies shared database and utility code.

The request path is **controller → service or repository → XPO UnitOfWork → selected customer database**. [BaseController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) gets the session ID from request context, retrieves its database credential and creates a unit of work. Its execution helpers dispose the unit of work and commit mutating operations. Controllers use DTOs and AutoMapper to avoid returning persistent XPO objects directly.

| Layer          | Main code                                                                                                                                                                                            | Job                                                         |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| HTTP           | [Controllers](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Controllers)                                                                                                | Routes, request binding and response handling               |
| Business logic | [Services](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Services)                                                                                                      | Consignment state changes, routes, Cloud Verification calls |
| Persistence    | [Repositories](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Repositories), [Models](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Models) | XPO queries and tenant entities                             |
| Wire contracts | [DTOs](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Dtos)                                                                                                              | Requests and responses for Mobile and Web                   |

## Request pipeline and tenant selection

[Program.cs](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs) decompresses gzipped request bodies, applies CORS, then applies custom authentication middleware outside `/api/auth` and `/swagger`. [AuthenticationMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) requires a bearer token and a valid `X-Session-Id`, extracts the token role, then branches to user or company middleware. The user branch can refresh an expired access token through Cloud Verification and asks the client to retry with the new token. The tenant database is chosen from the session, not from a client-supplied connection string.

The [connection-session service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) uses a process-memory dictionary with an eight-hour idle timeout. This is an operational constraint for restarts and multiple API instances.

## External systems

- [[Cloud Verification]] handles mobile and website identity, subscriptions, device approval, token refresh and assignment notifications. See [[despatch-api - Auth and Sessions]].
- [Google Distance Matrix and Routes](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/RouteService/RouteService.cs) drive delivery ordering and route geometry; Haversine estimates are used if Google cannot supply them. See [[Despatch Management - Maps and Route Planning]].
- Mobile uploads GPS breadcrumbs through the [tracking controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs). Live location also travels through MQTT from Mobile to Web.

## Configuration and verification

Startup reads standard and environment-specific appsettings plus environment variables. `CloudVerification:BaseUrl` configures the central API HTTP client. Swagger is enabled in both development and production branches of the current [startup](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs). This note is based on reading source; no build or running API was used to verify behavior.

## Startup ordering and scopes

[Program.cs](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs) loads base and environment appsettings, then environment variables. It registers controllers with null JSON fields omitted, request decompression for mobile's gzipped breadcrumbs, dev and production CORS policies exposing `X-Session-Id` and `X-New-Access-Token`, JWT validation, Swagger, AutoMapper and XPO. Repositories and business services are scoped per request; the connection-session service is a singleton. The Cloud Verification API client is configured from `CloudVerification:BaseUrl` with a 30-second timeout.

The request pipeline routes, decompresses, applies CORS, and uses custom middleware outside `/api/auth` and `/swagger`. [AuthenticationMiddleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) requires bearer and session headers, validates the stored session and token signature, and extracts a role. The later role-specific middleware handles user/company access. This path is independent of a controller's `[Authorize]` attribute, which is why the tokenized customer endpoint needs special scrutiny.

## Unit of work boundary

[BaseController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) reads the session ID from request context, resolves the database credential, creates an XPO `UnitOfWork`, and disposes it after each action. `Execute` is for read-only work; `ExecuteCommit` and `ExecuteCommitAsync` commit mutations after the delegate returns. Read responses use `ApiResponseDto<T>`. A new endpoint must choose the correct helper; calling a read helper for a mutation would skip the commit.

No tenant database credential is accepted from an operations request. The credential originates in Cloud Verification login and lives in the Despatch connection-session store. See [[despatch-api - Tracking and Persistence]] and [[despatch-api - Auth and Sessions]].

## Operational edges

- Session state is per-process; an API restart invalidates all Despatch sessions even if a Cloud Verification token remains valid.
- `CloudVerification:BaseUrl`, JWT signing settings, CORS origins and tenant connection details are separate configuration concerns. The notes record names and flow, not values.
- Google route requests are made server-side with a key obtained from authenticated claims. Web also needs its own browser map configuration from company data.
- MQTT controller routes exist, but the MQTT service and hosted background service registrations are commented out in startup. The live Mobile → Web MQTT flow is a separate client-to-broker path.

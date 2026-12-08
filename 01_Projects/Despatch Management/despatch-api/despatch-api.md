---
created: 2026-11-14
status: active
tags: [despatch, despatch-api, dotnet, repo]
updated: 2026-12-08
---

# despatch-api

The ASP.NET Core 8 API behind [[despatch-mobile]] (dispatchers' phone app) and [[despatch-web]] (operations website and customer tracking page). It runs the delivery lifecycle: reserve, collect, start, complete. It also orders a dispatcher's run with Google Maps, stores GPS breadcrumbs, and reports dispatcher performance. Data lives in each customer's own SQL Server database, reached through DevExpress XPO. Login and the choice of database come from [[Cloud Verification]].

Related: [[Despatch Management]] · [[despatch-mobile]] · [[despatch-web]] · [[Cloud Verification]] · [[Cloud Verification Ecosystem]] · [[Backend]]

**Repository**: https://github.com/greenstem-web/Despatch_Backend (vault name `despatch-api`)

Last checked against source: 2026-11-17, at commit `ef73391` on `main` (2026-06-20, the latest; the checkout matched `origin/main`). Written from the code. Nothing was built or run.

## At a glance

| | |
| --- | --- |
| Stack | .NET 8, DevExpress XPO 22.2, AutoMapper, JWT bearer, Google Routes and Distance Matrix |
| Database | The customer's SQL Server, chosen per session; Despatch tables must already exist |
| Auth | Cloud Verification login. Mobile: `Authorization: Bearer` + `X-Session-Id`, refresh by `409`. Website: key-caller sign-in, `X-Session-Id` only, the backend refreshes the tokens |
| Endpoints | 10 controllers, 49 routes |
| Application code | `DPA` |
| Tests / CI | None / none |

## Notes

| Note | Covers |
| --- | --- |
| [[despatch-api - Architecture]] | Stack, layout, request path, unit of work, errors, configuration, deployment |
| [[despatch-api - Auth and Sessions]] | Login bridge, sessions, middleware chain, claims, security findings |
| [[despatch-api - Data Model]] | Tables, consignment fields, routes, breadcrumbs |
| [[despatch-api Module - Consignment]] | `api/Consignment`, `api/ConsignmentDetail`: lifecycle, proof photos, customer link, returns |
| [[despatch-api Module - Route]] | Optimize, confirm and read multi-stop routes |
| [[despatch-api Module - Tracking]] | GPS breadcrumb upload and read |
| [[despatch-api Module - Dispatcher]] | Dispatcher CRUD and status |
| [[despatch-api Module - Report]] | Dispatcher performance summary |
| [[despatch-api Module - Customer and User]] | Customer location fix, profile photo |
| [[despatch-api Module - MQTT]] | MQTT controller, removed 2026-11-27 |

Shared notes: [[Despatch Management - End-to-End Delivery]] · [[Despatch Management - Maps and Route Planning]] · [[Despatch Management - Cloud Verification Integration]].

## How to run

```bash
dotnet build Despatch_Backend.sln
dotnet run --project DespatchAPI
```

A real Cloud Verification login is needed for anything beyond `api/auth`, and the target customer database must already have the Despatch tables. `appsettings.Development.json` points uploads at a developer's local folder; change it first.

## Possible issues

Found by reading the code on 2026-11-17. None was confirmed by running it.

**Security**

1. **Cloud Verification's preprod signing key and client key are committed here**, and the key committed before 2026-11-27 is in git history. See [[despatch-api - Auth and Sessions#Security findings]].
2. The MQTT broker password is in git history (the settings were removed in `d7b87be`), and the website ships the same password in its browser code.
3. **128 real delivery proof photos** are committed under `wwwroot/delivery/1/Consignment/`.
4. No endpoint checks roles: a dispatcher token can create, edit or delete consignments and dispatchers.
5. A phone token and a session id are never checked against each other.
6. The company's Google Maps API key travels in every phone user's JWT.

**Correctness**

7. The customer tracking link needs an operator's token and session, so customers cannot open it.
8. Every error is HTTP 500.
9. "Optimize route" sorts stops by distance from the start, not by a real route.
10. The `LastMonth`/`LastYear` report periods drop the last day.
11. ~~The MQTT controller fails on every call.~~ Removed with the MQTT code in `8cc1eaf`.
12. `Returned`, `Cancelled` and the route `Completed` status are never set.

**Operations**

13. Sessions in memory with an 8-hour idle timeout; a restart signs everyone out.
14. No static-file middleware for proof photos. (The production photo URLs moved to `despatch-api.greenstem.com.my` in `1092e4a`.)

## Open questions

- Where is the DDL for the Despatch tables in customer databases?
- Should returns be created and finished through the API (the `Returned` status and reasons exist but are never used)?

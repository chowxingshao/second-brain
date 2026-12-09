---
created: 2026-11-16
status: active
tags: [warehouse, warehouse-backend, dotnet, repo]
---

# warehouse-api

The ASP.NET Core 8 API behind the [[warehouse-mobile]] handheld app. It lets warehouse operators pick, receive returns, check, verify, move and count stock against a customer's existing VB6-era SQL Server database, and tracks each outbound document through pick → check → pack → despatch for the warehouse TV display. Login is delegated to [[Cloud Verification]], which also tells the API which tenant database to open.

Related: [[Warehouse Management]] · [[warehouse-mobile]] · [[Cloud Verification]] · [[Cloud Verification Ecosystem]] · [[Backend]]

**Repository**: https://github.com/LaiGreenstem/Warehouse-Application-Backend

Last checked against source: 2026-11-17, at commit `f0db4dd` on `main` (2026-11-14). Written from the code. Nothing was built or run. Re-checked 2026-12-09 at `572bd7c` (2026-11-30, current `main`): only Stock Verification code changed, and [[warehouse-api Module - Stock Verification]] is refreshed to it.

## At a glance

| | |
| --- | --- |
| Stack | .NET 8, EF Core 9 (SQL Server), Dapper, AutoMapper, Serilog, Swagger |
| Database | The customer's own SQL Server, one per tenant, chosen at login |
| Auth | Forwarded to Cloud Verification; tokens in `AccessToken`/`RefreshToken` headers |
| Endpoints | 11 controllers, 76 routes |
| Tests / CI | One xUnit project, Stock Verification history only (since `572bd7c`) / none |
| Mobile app code | `WMA` (Cloud Verification application code) |

## Notes

| Note | Covers |
| --- | --- |
| [[warehouse-api - Architecture]] | Stack, layout, request path, envelope and errors, paging, tables, document numbers, transactions, logging |
| [[warehouse-api - Authentication and Tenant Sessions]] | Login through Cloud Verification, tenant sessions, refresh by `409`, Check By, security findings |
| [[warehouse-api Module - Picking]] | `api/StockPick`: claim, pick, upload, stock update, PICK stage |
| [[warehouse-api Module - Picking Return]] | `api/StockPickReturn`: claim and receive returns |
| [[warehouse-api Module - Stock Check]] | `api/StockCheck`: issued and phone-created bin checks |
| [[warehouse-api Module - Stock Verification]] | `api/StockVerification`: phone-built verification against invoices, CHECK stage |
| [[warehouse-api Module - Packing Check]] | `api/PackingCheck`: VB6-created packing jobs checked on the phone |
| [[warehouse-api Module - Stock Movement]] | `api/StockMovement`: stock in/out with bin balance |
| [[warehouse-api Module - Stock Take]] | `api/StockTake`: counts and in/out during a count |
| [[warehouse-api Module - Progress Tracker]] | `api/ProgressTracker`: four-stage pipeline, claims, roles |
| [[warehouse-api Module - Utility Lookups]] | `api/Utility`: stock, bins, locations, users, document search |

## How to run

```bash
dotnet build
dotnet run    # http://localhost:5005, Swagger at /swagger
```

The default launch profile sets `ASPNETCORE_ENVIRONMENT=Development`. Calls beyond `api/Auth` need a real login through Cloud Verification, because the tenant database comes from there. New features may also need the tenant upgrade SQL in `docs/` run on the customer database first (see [[warehouse-api - Architecture#Tenant schema upgrades]]).

## Possible issues

Found by reading the code on 2026-11-17. None was confirmed by running it. Details are in the linked notes.

**Security**

1. Access and refresh tokens, plus full request and response bodies, are written to log files that are never deleted.
2. The middleware does not validate the JWT signature (data access still needs a real session).
3. Progress Tracker `force-release` has no permission check.
4. Picking Return, Stock Check and Stock Take take the user name from the request body; Picking, Packing Check and the tracker use the session's Check By.
5. `getAllMobileUsers` returns every user's profile to any user.

**Correctness**

6. Picking `batch-upload` skips the stock update and the tracker; Picking Return `batch-upload` fails with `500` after saving the first item. Neither is called by the app today.
7. Stock Check history shows only status `P`, which nothing writes, and `take` can re-claim completed checks.
8. Stock Take `records` never returns stock in/out rows, and stock in/out from Stock Take does not move the bin balance, unlike Stock Movement.
9. Stock Verification upload returns no document number. (`detail-compare-by-docNo` partial matching was fixed at `572bd7c`; see [[warehouse-api Module - Stock Verification#Reading back]].)
10. Most uploads are not transactional, so partial failures leave half-written documents; running numbers leave gaps.

**Operations**

11. Sessions are in memory: restart = everyone re-logs in; no scale-out.
12. Almost no tests (one project, Stock Verification history only), no CI, Swagger on in Production, undefined CORS policies.

## Open questions

- Is `SC_PICK_DESPATCH_TV` a table or a view on each tenant, and which tenants have the TV display switched on?
- Who should be allowed to force-release a tracker stage?
- Will [[warehouse-api Module - Packing Check|Packing Check]] replace phone-built Stock Verification?
- Does the desktop system move completed stock checks from `C` to `P`?
- Is there a deployment target and process (IIS, Windows service, container)? The repo does not say.

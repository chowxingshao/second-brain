---
created: 2026-11-16
status: active
tags: [warehouse, backend, architecture]
---

# Warehouse-Application-Backend - Architecture

This API layers HTTP controllers over warehouse services/repositories and creates a tenant SQL Server context for each request. Related: [[Warehouse-Application-Backend]], [[Warehouse-Application-Backend - Authentication and Tenant Sessions]], [[warehouse_application - Architecture]].

## Request path

```text
Flutter request + AccessToken/RefreshToken headers
  → token middleware (refresh on expiry)
  → controller / BaseController
  → access-token session lookup → tenant database credential
  → DbContextFactory → ApplicationDbContext
  → repository/service → legacy SQL Server tables
  → ApiResponseDto or PagedResponseDto
```

`Program.cs` registers controllers, AutoMapper, Swagger, Serilog action logging, repositories, domain services, singleton session and context-factory services, and a typed Cloud Verification HTTP client with retries. `BaseController.CreateDbContext()` uses the `AccessToken` request header to find the credential and creates/disposes a context in each execute helper. There is no one global tenant context. [Program](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Program.cs) · [Base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs)

## Database model

`ApplicationDbContext` maps existing warehouse tables such as `ARPickingMainTbl`/`ARPickingDetailTbl`, `SCTaggingMain`/`SCTaggingDetail`, `SCCheckPreMain`/`SCCheckPreDetail`, packing main/detail/compare, movement and stock take. Keep legacy table and composite-key relationships in view when changing repository queries. The factory configures SQL Server retries and compatibility level 120 because the warehouse databases use an older SQL compatibility level that cannot run EF's `OPENJSON` collection translation. [EF context](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Context/ApplicationDbContext.cs) · [Context factory](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/DbContextFactory/DbContextFactory.cs)

| Record family | Primary role | Key shape in EF |
| --- | --- | --- |
| `ARPickingMainTbl` / `ARPickingDetailTbl` | Outbound claim and picked lines | Document plus transaction type; detail adds line. |
| `SCTaggingMain` / `SCTaggingDetail` | Return receiving | Document plus transaction type; detail adds line. |
| `SCCheckPreMain` / `SCCheckPreDetail` | Assigned or self-created physical checks | Legacy main/detail mapping. |
| `SCPackingMain` / `SCPackingDetail` / `SCPackingCompare` | Verification document and expected-vs-checked data | Main document; details and comparisons include line/type. |
| `SCStockMovement` | Individually numbered stock movement | Document number. |
| `SCStockTake` | Individual physical-count row | Row ID. |

The API targets .NET 8 and uses EF Core's SQL Server provider for most data access. Dapper also appears where the picking service invokes a legacy stock-quantity stored procedure. That mixed access style reflects the existing warehouse schema, not two separate systems of record. [Project file](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Warehouse%20Application%20Backend.csproj) · [Picking service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickService/StockPickService.cs)

## Controller conventions

- Controllers generally use `ExecuteAsync` or `ExecutePagedAsync`, which open a context, call a repository/service and return the shared API envelope. Auth is exceptional: login calls Cloud Verification and creates a tenant session.
- Query DTOs carry pagination, search, sorting, filters and date ranges. Data history routes are server reads, whereas mobile drafts are device records. [Paged query](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/Shared/PagedQueryDto.cs)
- `take` actions for picking, returns and checks use repository atomic check-and-set methods to avoid two users claiming one document. `remove` releases the assignment. Upload writes the worked document and completion state. [Picking](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs) · [Stock check](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockCheckController.cs)
- Movement and verification create new server-numbered documents; Stock Take handles a list with per-row validation results. The different upload shapes are part of the contract. [Movement](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockMovementController.cs) · [Verification](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockVerificationController.cs) · [Stock Take](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockTakeController.cs)

## Operational implications

Tenant credentials reside in process memory keyed by access token. API restart or routing a later request to a process without that dictionary can invalidate database access until login recreates the session. The declared eight-hour cleanup methods are not wired into the active request path at this commit. See [[Warehouse app - Integration Gaps]]. [Session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs)

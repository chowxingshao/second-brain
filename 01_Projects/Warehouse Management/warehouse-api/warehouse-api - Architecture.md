---
created: 2026-11-16
status: active
tags: [warehouse, warehouse-backend, architecture]
---

# warehouse-api - Architecture

An ASP.NET Core 8 Web API over the customer's own legacy SQL Server databases, which the VB6 desktop system also uses. There is no database of its own and no connection string in config. Each request reaches its tenant database through an in-memory session created at login. Controllers run their work through a few helpers in `BaseController` that open a fresh EF Core context, catch exceptions and wrap the result in one response envelope. Repositories are stateless and receive the context as a parameter.

Related: [[warehouse-api]] · [[warehouse-api - Authentication and Tenant Sessions]] · [[warehouse-mobile - Architecture]] · [[Warehouse Management - Core Workflows]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [Program.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Program.cs) · [BaseController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/BaseController.cs) · [ApplicationDbContext](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Context/ApplicationDbContext.cs) · [DbContextFactory](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/DbContextFactory/DbContextFactory.cs) · [RunningNumberService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/VB6RunningNumberService/RunningNumberService.cs) · [QueryableExtension](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Extensions/QueryableExtension.cs) · [repo CLAUDE.md](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/CLAUDE.md)

## Stack

| Piece | Version / choice |
| --- | --- |
| Runtime | .NET 8 (`net8.0`) |
| Data access | EF Core 9.0.10 (SQL Server) for most work; Dapper 2.1 for stored procedures and running numbers |
| Mapping | AutoMapper 12, profiles in `MapperProfile/`, registered from all loaded assemblies |
| HTTP to Cloud Verification | Typed `HttpClient` with Polly retry (3 tries, exponential backoff) |
| Logging | Serilog: console for everything, a JSON file for user actions |
| API docs | Swashbuckle, Swagger UI on in every environment |
| Tests | One xUnit project, `tests/StockVerification.History.Tests` (in-memory SQLite), added at `572bd7c`. It covers only Stock Verification history reads |
| CI/CD | None. `.github/` holds no workflow |

Local URLs: `http://localhost:5005` and `https://localhost:7097` (IIS Express `11617`). Without `ASPNETCORE_ENVIRONMENT` the app runs as Production.

## Folder layout

| Folder | Holds |
| --- | --- |
| `Controllers/` | 11 controllers, all extending `BaseController` |
| `Services/` | Domain logic per module, session store, context factory, Cloud Verification client, running numbers, tracker, middleware, log compression |
| `Repositories/` | One interface + class per table; every method takes `ApplicationDbContext` first |
| `Models/` | EF entities mapped to legacy table and column names (`[Table]`, `[Column("Pick By")]`) |
| `Dtos/` | Request and response shapes per entity (`*ReadDto`, `*CreateDto`, `*UpdateDto`), shared paging DTOs |
| `Context/` | `ApplicationDbContext` and model-builder extensions for picking and stock check |
| `Enums/` | Status codes and helpers (`PickingOption`, `ProgressStage`, `StockMovementActionType`, `DocType`) |
| `Filters/` | `UserActionLogFilter` |
| `docs/` | Design specs, tenant upgrade SQL, test-data SQL, `.http` samples |

## Request path

```text
Phone request (AccessToken + RefreshToken headers)
  → Middleware: refresh when the JWT has expired (409 + new tokens)
  → Controller action → BaseController.ExecuteAsync / ExecutePagedAsync
      → CreateDbContext(): session lookup by AccessToken → tenant credential
      → DbContextFactory → new ApplicationDbContext (retry ×3, compat level 120)
      → repository / service → legacy tables, views, stored procedures
  → ApiResponseDto { success, message, data, statusCode }
```

The context factory sets SQL Server **compatibility level 120**. The tenant databases run below SQL Server 2016, which has no `OPENJSON`. Without this, EF Core 9 turns `list.Contains(x)` into `OPENJSON` and fails with "Incorrect syntax near '$'".

## Response envelope and errors

Every helper returns `ApiResponseDto<T>`. Paged calls return `PagedResponseDto<T>` (`items`, `page`, `pageSize`, `totalCount`, `totalPages`) with the message `Page n of m — k total record(s)`. Null fields are left out of the JSON, and enums serialise as strings.

`HandleError` maps exceptions:

| Exception | Status |
| --- | --- |
| `UnauthorizedAccessException` | 401 |
| `KeyNotFoundException` | 404 |
| `ArgumentException`, `InvalidOperationException` | 400 |
| `ConflictException` | 409 |
| `SqlException` 241 (date conversion) | 400 with a hint about date columns |
| `SqlException` 207/208 (bad column or table) | 500 "Database schema mismatch ... Run the pending DDL script for this tenant" |
| `SqlException` 4405/4406/4436 (view not updatable) | 500 explaining the write must target the base table or an `INSTEAD OF` trigger |
| `DbUpdateException` | 400 with the innermost message |
| anything else | 500 "An unexpected error occurred" |

The full exception is printed to the console. `AuthController` does not use these helpers, so its failures are bare `500`s.

Model validation: one error returns its message; all-"required" errors return `Please fill in all required fields: a, b`; otherwise `Validation failed: ...`. Most endpoints pass `skipValidation: true`.

## Paging and filtering

`PagedQueryDto`: `page` (min 1), `pageSize` (default 100, 1–1,000), `search`, `sortBy`, `sortAscending` (default true), `filter1`–`filter4`, `fromDate`, `toDate`. What each filter means differs per endpoint (zone, picker, document no...); each module note lists them. `ApplySearch`, `ApplySort`, `ApplyFilters`, `ApplyDateRange` and `ToPagedResultAsync` are used only inside repositories.

## Data model

Main/detail table pairs keyed by `Document No` + `Transaction Type` (+ `Line` on detail). Status codes are one or two letters; use the enum helpers.

| Area | Tables |
| --- | --- |
| Picking | `AR_PICKING_Main_tbl`, `AR_PICKING_Detail_tbl` |
| Picking return | `SC_Tagging_Main`, `SC_Tagging_Detail` |
| Stock check | `SC_Check_Pre_Main` (trigger `TG_SCCheck_MobileInsert`), `SC_Check_Pre_Detail` |
| Verification / packing check | `SC_Packing_Main`, `SC_Packing_Detail`, `SC_Packing_Compare` |
| Movement / stock take | `sc_stock_movement`, `SC_Stock_Take_Adhoc` |
| Progress | `SC_PICK_DESPATCH_TV` |
| Invoices (read) | `AR_Invoice_Main/_Detail` and posted `AR_Invoice_Main_Hist/_Detail_Hist` |
| Masters (read, some writes) | `Stock`, `Stock_Location`, `Stock_Loc_Bin`, `Stock_BinNo`, `Shelf_Tbl`, `Location`, `Mobile_User_tbl`, `Company` |
| Views (read) | `View_StockMaster_LocBinShelf`, `View_StockMaster_Loc` |
| Numbers | `DocNo_setting_tbl` + stored procedure `Sp_GetDocumentNo` |

### Tenant schema upgrades

New features need schema changes on each customer database. `docs/superpowers/specs/upgrade-tenant-db.sql` is the stock-take merge upgrade: back up, run the check part and read its output, **stop the API**, run the change, deploy the new build, start and verify. The old build cannot read the new decimal quantity column, so the stop, upgrade and deploy must happen in one window. A tenant that missed an upgrade surfaces as SQL errors 207/208 ("schema mismatch").

## Document numbers

`RunningNumberService.GetRunningNumberAsync(dept, tranType)` copies the VB6 numbering:

1. Opens its **own** connection and a Serializable transaction.
2. Reads `DocNo_setting_tbl` for `DEPT` + `Transaction Type` with `UPDLOCK, ROWLOCK, HOLDLOCK`.
3. Builds prefix + next number, padded to the stored length, and passes it to `Sp_GetDocumentNo`, which returns the final number.
4. Writes the incremented running number and commits.

| Use | `DEPT` / type |
| --- | --- |
| Stock check (new) | `SCCHECK1` / `SCCHECK` |
| Stock movement and stock in/out | `StkMove1` / `StkMove` |
| Stock verification | `PACKCHK` / `PACKCHK` |

Because the number commits in its own transaction, a document write that fails afterwards leaves a **gap**. Missing settings give `400 "Document number settings not found"`.

## Transactions

Most writes are **not** transactional. Repositories call `SaveChanges` per row, and stored procedures run on the context's connection outside any transaction. The exceptions are Stock Verification upload (one `SaveChanges` for header, lines and comparison) and Packing Check completion (an explicit transaction inside EF's retry strategy). Claims (`take`) are safe against races through single guarded `UPDATE ... WHERE` statements.

## Logging

- Console: everything at Information and above, including full exception dumps from `HandleError`.
- File: `UserActionLogFilter` logs every `POST`/`PUT`/`DELETE` (configurable via `Serilog:LoggedMethods`) with endpoint, status, elapsed time, **tokens**, request body and response body to `Logs/user-actions-WarehouseBackend-<yyyyMMdd>.json`. `LogCompressionService` zips past days after midnight. See [[warehouse-api - Authentication and Tenant Sessions#Security findings]].

## Operational notes

- Sessions are in memory: a restart signs everyone out of the database side, and the API cannot scale out without sticky sessions.
- Almost no tests (only the Stock Verification history project) and no CI. Changes are verified by hand against a tenant database (`docs/` has PowerShell check scripts and SQL test data).
- `PTStageColumns.Validate()` and `PTDocumentQuery.Validate()` run at startup and stop the app if the tracker column map is inconsistent.

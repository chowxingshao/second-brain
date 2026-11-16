---
created: 2026-11-16
status: active
tags: [warehouse, mobile, flutter, architecture]
---

# warehouse_application - Architecture

The app is organized by feature, with a shared networking, storage and presentation core. Most business paths are **page → provider → repository → service/API or SQLite**. Related: [[warehouse_application]], [[Warehouse-Application-Backend - Architecture]], [[Warehouse app - Core Workflows]].

## Startup and dependencies

`main.dart` initializes Firebase, background messaging, dependency registration and notifications, then builds a `MultiProvider` tree. `RouteConfig` and a startup gate choose the initial screen. GetIt in `injection_container.dart` registers storage, `DatabaseHelper`, API services and repositories; UI state is exposed through providers. These are important integration points when adding a feature, but the exact widget tree is changeable. [Startup](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/main.dart) · [DI](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/injection_container.dart) · [Routes](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/constants/route_config.dart)

## Network boundary

Feature services extend `BaseApiService` and use the warehouse API's `ApiResponse`/paged response format. Authenticated requests attach `AccessToken` and `RefreshToken`. A `409` with new-token headers means the backend rotated the pair; the client saves it and retries once. A `409` without those headers remains a business conflict. A relevant `401` clears authentication and prompts re-login. The current `ApiConfig` selects its non-local base URL; use the code when diagnosing environments. [Base API service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/services/base_api_service.dart) · [API config](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/constants/api_config.dart)

## Local storage

`DatabaseHelper` opens `warehouse.db` (schema version 9). It creates check, picking, return, packing/verification, stock take and Progress Tracker tables. Natural-key unique indexes protect picking/return documents and PT stage activity from duplicate local rows; stock take deliberately has no such index. `GenericRepository<T>` supplies common SQLite CRUD, while feature repositories add document-specific queries and remote calls. [Database helper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/database_helper.dart) · [Generic repository](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/generic_repository.dart)

SQLite is a working set, not a background replica of the whole tenant database. Taking a task downloads a specific header and its lines; saving a verification/count creates local pending work; successful upload deletes accepted local records. Stock Movement is an exception: its current pending queue is provider memory and does not survive process restart. [Pick local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart) · [Movement provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_movement/providers/sm_provider.dart)

| Feature | Local table or queue | Remote operation that establishes final state |
| --- | --- | --- |
| Picking / return | Main and detail SQLite tables, with natural-key indexes | `take` claims; `upload` updates the document. |
| Stock check | Main and detail SQLite tables | `take` claims existing work; `upload` completes or creates a check. |
| Stock verification | Packing main, detail and compare SQLite tables | `upload` creates a numbered verification. |
| Stock take | `ScStockTake` SQLite rows | `upload` validates each row separately. |
| Stock movement | Provider-memory list | `upload` creates numbered movement rows. |
| Progress Tracker | `PTTaskSession` activity mirror | Planned stage endpoints are missing from the checked backend. |

The local database uses replacement and natural-key indexes for picking/return rows so a repeated download does not duplicate the same document and line. Stock Take deliberately allows repeated local rows at the schema level; the form and checked backend apply narrower duplicate checks for baseline counts. [Database helper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/database_helper.dart) · [Stock Take provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/providers/st_local_provider.dart)

## Cross-cutting operator tools

Stock and document information are remote lookups; scanner input can populate a search or line item. Firebase messaging supports notifications; Bluetooth printing and biometric login are optional device integrations. These assist workflows without changing server authority over claims and uploaded records. [Scanner feature](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/scanner) · [Printer feature](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/bluetooth_printer) · [Authentication services](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/authentication/services)

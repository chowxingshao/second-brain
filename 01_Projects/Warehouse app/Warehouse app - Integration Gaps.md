---
created: 2026-11-16
status: active
tags: [warehouse, integration, risks]
---

# Warehouse app - Integration Gaps

Source-level observations at backend `5a2600d` and mobile `c26b8a5`, checked 2026-11-16. Recheck when either repository changes. Related: [[Warehouse app - Core Workflows]].

## Stock Take contract

The mobile app posts baseline Stock Take, Stock In and Stock Out to `StockTake/upload`, `StockTake/upload/stockin` and `StockTake/upload/stockout`. The checked backend defines only `POST /api/StockTake/upload`, `GET records` and `GET check-duplicate`. The two adjustment uploads have no matching action in this backend checkout. [Mobile entry types](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/models/stock_entry_type.dart) · [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/services/st_service.dart) · [Backend controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockTakeController.cs)

The mobile service comment says upload routes do not deduplicate. The backend service actually checks for a stock/location/bin count on the current UTC date and reports duplicate rows individually. The app's add form also checks for a duplicate pending baseline count. The dependable contract is **per-row acceptance**, with rejected rows remaining in the device queue. [Backend upload service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockTakeService/StockTakeService.cs) · [Mobile queue](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/providers/st_local_provider.dart)

## Progress Tracker API

Mobile `PTService` calls `/api/ProgressTracker/status`, `/roles`, `/start`, `/end`, `/cancel`, `/force-release` and `/my-documents`. The checked backend has no `ProgressTrackerController` or matching service. The local `PTTaskSession` table is an activity mirror; it cannot grant a server lock. Treat the feature as an unverified cross-repo integration. [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/progress_tracker/services/pt_service.dart) · [Backend controllers](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Controllers)

## Session and configuration drift

- `ConnectionSessionService` declares an eight-hour idle timeout and validation/cleanup methods. Active middleware and controller paths do not call those methods. The implemented invariant is an in-memory tenant credential lookup keyed by access token; restarting the API loses it. [Session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs)
- Mobile `ApiConfig.isLocal` is currently `false`, despite the repository guide stating otherwise. Follow the code when diagnosing endpoint selection. [API config](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/constants/api_config.dart)
- Backend `Program.cs` calls named CORS policies; no corresponding `AddCors` registration was found in the checked repository. This is a code-level concern, not a runtime test result. [Program](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Program.cs)
- Mobile verification calls `StockVerification/start-check` as an optional stage action. The checked backend controller has no such action. [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/services/sv_service.dart) · [Backend controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockVerificationController.cs)

## Recheck when integrating

Compare the mobile service routes with the deployed API's actual routes, then exercise login, a claim/upload cycle, a duplicate count and token refresh. These notes describe two pinned repositories; they do not establish which backend version a live environment runs.

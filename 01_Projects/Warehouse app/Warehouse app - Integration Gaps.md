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

The mobile payload includes a device-recorded `CreatedAt` and describes it as required. The checked backend create DTO has no `CreatedAt` field and the service stamps UTC time itself. If offline counts must retain their actual capture date, the deployed contract must be confirmed; this backend will store upload time instead. [Mobile payload](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/services/st_service.dart) · [Backend DTO](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/SCStockTakeDtos/SCStockTakeCreateDto.cs) · [Backend service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockTakeService/StockTakeService.cs)

## Return-task recovery

The mobile picking provider can recover outbound picks already claimed on the server but not saved locally. Its own comment says return-task recovery needs a `StockPickReturn/fetch-by-user` route first. The checked return controller has no such route. An interrupted return `take` therefore has a different recovery path from an interrupted outbound pick. [Mobile provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart) · [Return controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickReturnController.cs)

## Progress Tracker API

Mobile `PTService` calls `/api/ProgressTracker/status`, `/roles`, `/start`, `/end`, `/cancel`, `/force-release` and `/my-documents`. The checked backend has no `ProgressTrackerController` or matching service. The local `PTTaskSession` table is an activity mirror; it cannot grant a server lock. Treat the feature as an unverified cross-repo integration. [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/progress_tracker/services/pt_service.dart) · [Backend controllers](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Controllers)

## Session and configuration drift

- `ConnectionSessionService` declares an eight-hour idle timeout and validation/cleanup methods. Active middleware and controller paths do not call those methods. The implemented invariant is an in-memory tenant credential lookup keyed by access token; restarting the API loses it. [Session service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs)
- Mobile `ApiConfig.isLocal` is currently `false`, despite the repository guide stating otherwise. Follow the code when diagnosing endpoint selection. [API config](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/constants/api_config.dart)
- Backend `Program.cs` calls named CORS policies; no corresponding `AddCors` registration was found in the checked repository. This is a code-level concern, not a runtime test result. [Program](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Program.cs)
- Mobile verification calls `StockVerification/start-check` as an optional stage action. The checked backend controller has no such action. [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/services/sv_service.dart) · [Backend controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockVerificationController.cs)
- The active middleware reads a JWT and checks its expiry, but does not call a signature-validation method in that path. `BaseController` still requires an exact access-token key in its session dictionary to open a tenant database. Review both boundaries when evaluating authentication; a parseable token is not the whole authorization check. [Middleware](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/Middleware/Middleware.cs) · [Base controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/BaseController.cs)

## Integration checks with lasting value

1. Compare every mobile service route with the API version actually deployed. This is especially important for Stock Take adjustments, Progress Tracker stages and verification's `start-check`.
2. Exercise a full login with company/device selection and a protected warehouse lookup. This tests the Cloud Verification response, tenant credential and backend session as one chain.
3. Take a picking or check document from one operator and try to take it from another. Confirm only one server claim succeeds, then verify local save and release/upload behavior.
4. Upload a Stock Take batch containing one valid count and one same-day duplicate. Confirm the app removes only the accepted row and leaves the rejected row actionable.
5. Expire an access token, issue concurrent requests and confirm that the refresh response includes both new-token headers, the app retries once, and the tenant session follows the new key.

These notes describe two pinned repositories; they do not establish which backend version a live environment runs.

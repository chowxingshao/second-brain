---
created: 2026-11-16
tags: [warehouse, backend, stock-check]
status: active
---

# Warehouse-Application-Backend Module - Stock Check

Stock Check records planned or self-generated counts in `SCCheckPreMain` and `SCCheckPreDetail`. Existing tasks are claimed centrally, worked locally and uploaded back to the tenant database. Related: [[warehouse_application Feature - Stock Check]].

## Routes and lifecycle

`GET /api/StockCheck/main`, `history` and `detail-by-docNo` support discovery and review. `PUT take` requires `CheckBy`, performs an atomic claim and returns the main plus details. `PUT remove` clears `CheckBy`, `TakenBy` and the claim status. `PUT upload` and `batch-upload` save details and the main as complete, setting `TakenBy` from `CheckBy`. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockCheckController.cs)

For a self-generated check, the upload payload marks `IsNew`. The API obtains a legacy running number using `SCCHECK1`/`SCCHECK`, replaces the temporary document number on all details, then saves them. Existing tasks retain their document number and update existing records. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockCheckController.cs) · [Stock Check service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockCheckService/StockCheckService.cs)

The claim boundary matters more than the current screen layout: another operator must not claim an already taken check; the device must preserve edited details until a successful upload. The history endpoint reflects server-completed data, while the app's My Tasks list reads SQLite. [Mobile provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_check/providers/sc_local_provider.dart)

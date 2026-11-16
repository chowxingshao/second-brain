---
created: 2026-11-16
tags: [warehouse, mobile, stock-check]
status: active
---

# warehouse_application Feature - Stock Check

Stock Check works with `SCCheckPreMain` and `SCCheckPreDetail` to compare physical counts with planned rows. A check can be server-assigned or locally self-generated. Related: [[Warehouse-Application-Backend Module - Stock Check]], [[Warehouse app - Core Workflows]].

## Assigned work

The app queries new checks from `/StockCheck/main`. Taking a task calls the server, which atomically assigns `CheckBy` and returns the header and details. `SCLocalProvider` writes both to SQLite. My Tasks reads that local set, while History queries `/StockCheck/history`. Operators can search/sort/filter the local details and edit count lines before upload. [Service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_check/services/sc_service.dart) · [Local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_check/providers/sc_local_provider.dart)

The app can create a self-generated local check without first claiming a server document. On upload it sends main and detail rows, marks the check complete and lets the server replace the temporary number with a running number. Upload success deletes the local task; failure leaves it available for correction or retry. Removing an assigned task calls server `remove` before deleting the local copy. [Local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_check/providers/sc_local_provider.dart) · [Backend controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockCheckController.cs)

**Invariant:** local rows are the editable working set; the tenant database records the claimed owner and final accepted count. Avoid equating a local completion display with an uploaded server result. [Backend controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockCheckController.cs)

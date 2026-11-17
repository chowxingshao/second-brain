---
created: 2026-11-16
tags: [warehouse, mobile, stock-take]
status: active
---

# warehouse_application Feature - Stock Take

Stock Take is a SQLite-backed pending count queue. The app currently also models Stock In and Stock Out adjustments, but those additional routes are absent from the checked backend. Related: [[Warehouse-Application-Backend Module - Stock Take]], [[Warehouse app - Integration Gaps]].

## Local capture

`STLocalProvider` stamps a pending entry with the operator and device capture time, then saves it through `ScStockTakeRepository`. The form checks an existing pending baseline count for the same stock/location/bin and guides the user to edit it; the SQLite schema itself has no natural-key unique index for this table. Operators can search, edit, delete or select pending entries. Server history is separate from this local queue. [Local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/providers/st_local_provider.dart) · [Database helper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/database_helper.dart)

## Upload and reconciliation

The provider groups selected rows by entry type and sends each group to its own service path. It maps per-row results back to local IDs and deletes only successful rows; rejects stay queued. The backend currently defines only the baseline `/StockTake/upload` route, validates stock/location/bin/quantity/checker and rejects a same-day duplicate count. The mobile service's statement that no upload deduplicates is therefore stale for this backend. [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/services/st_service.dart) · [Provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/providers/st_local_provider.dart) · [Backend service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockTakeService/StockTakeService.cs)

The stable business idea is physical count capture followed by explicit upload and server validation. The adjustment/finalization model in mobile source is a current design direction, not evidence of an implemented backend contract in this repository. [Mobile entry types](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/models/stock_entry_type.dart) · [[Warehouse app - Integration Gaps]]

## Date meaning at this integration point

The device stamps a pending row when the operator records it and includes `CreatedAt` in its JSON upload. The checked backend create DTO omits that field and assigns `CreatedAt = DateTime.UtcNow` during insertion. A late sync therefore appears under the server upload day in this API, even though the device queue remembers the earlier capture time. This matters for same-day duplicate checks and date-filtered history. [Mobile provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/providers/st_local_provider.dart) · [Backend DTO](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Dtos/SCStockTakeDtos/SCStockTakeCreateDto.cs) · [Backend service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockTakeService/StockTakeService.cs)

---
created: 2026-11-16
tags: [warehouse, backend, picking-return]
status: active
---

# Warehouse-Application-Backend Module - Picking Return

Picking returns are a separate server workflow even though the Flutter app groups them with picking. They use `SCTaggingMain` and `SCTaggingDetail` and identify the receiving operator through `ReceiveBy`. Related: [[Warehouse-Application-Backend Module - Picking]], [[warehouse_application Feature - Picking and Returns]].

## HTTP contract

`GET /api/StockPickReturn/main`, `history` and `detail-by-docNo` expose return documents. `PUT take`, `remove`, `upload` and `batch-upload` control assignment and completion. The controller works through the tenant context selected by the access-token session. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickReturnController.cs)

## State changes

`take` requires `ReceiveBy` and atomically changes the header option to `T`; it returns the claimed main and its detail rows. `remove` clears the option, receiver and start time. Upload derives the final option from submitted details, stamps completion and updates the existing header and lines. The return service calculates the status separately from outbound picking; keep the two DTO/table contracts distinct. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickReturnController.cs) · [Return service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickReturnService/StockPickReturnService.cs)

For returns, `RecQty` is compared with the line's expected `Quantity`. All zero received quantities produce `X`; all lines at or above expected quantity produce `C`; mixed/short quantities produce `P`. This differs from outbound picking's `RequestQty` versus picked `Quantity` fields, even though the final option codes are shared. [Return service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickReturnService/StockPickReturnService.cs) · [Picking service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickService/StockPickService.cs)

Unlike the outbound picking controller, this return controller does not expose `fetch-by-user`. The current mobile provider consequently cannot reconcile a return claim lost between server success and local save. [Return controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickReturnController.cs) · [Mobile provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart)

**Integration rule:** the app's transaction-type switch selects the return service and tagging repositories. A picking document and a return document must not share one local table or upload DTO merely because the UI combines them. [Mobile services](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/stock_pick/services)

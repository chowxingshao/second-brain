---
created: 2026-11-16
tags: [warehouse, mobile, stock-movement]
status: active
---

# warehouse_application Feature - Stock Movement

Stock Movement records operator-initiated stock entries, including `IN` and `OUT`, and uploads them as new server documents. Related: [[Warehouse-Application-Backend Module - Stock Movement]], [[Warehouse app - Core Workflows]].

The app lets the operator identify stock, location and bin/shelf, set quantity and related movement details, then put an entry in a pending list. `StockMovementProvider` holds that list as a `List<StockMovementItem>` in memory. It can upload one entry or a snapshot of all pending entries; it clears entries only after a successful response. Because the list is not in SQLite, an app process restart can discard unsent entries. [Provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_movement/providers/sm_provider.dart)

`StockMovementService` posts to `/StockMovement/upload`, while history queries `/StockMovement/history`. The backend assigns a running number to each accepted row and registers an `IN` bin if needed. History is therefore a server record, not the in-memory pending list. Do not promise durable offline queueing for this feature without changing storage. [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_movement/services/sm_service.dart) · [Backend controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockMovementController.cs)

The exact entry form and recent-history presentation may change; the stable contract is stock/location/bin identification, an action and quantity, followed by a server upload and server-side history. [Mobile feature](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/stock_movement)

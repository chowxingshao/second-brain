---
created: 2026-11-16
tags: [warehouse, backend, stock-movement]
status: active
---

# Warehouse-Application-Backend Module - Stock Movement

Stock Movement writes operator-created `SCStockMovement` entries rather than claiming a pre-existing document. The mobile client collects entries and submits one or a batch. Related: [[warehouse_application Feature - Stock Movement]], [[Warehouse app - Core Workflows]].

`GET /api/StockMovement/history` pages committed movements. `POST /api/StockMovement/upload` takes a list of create DTOs, assigns a new `StkMove1`/`StkMove` running number to each item, inserts each row, and returns a single object for a one-item upload or a list for a batch. For `ActionType = IN`, the service registers the bin in shelf/bin tables if necessary. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockMovementController.cs) · [Service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockMovementService/StockMovementService.cs)

The current controller contains commented-out GET/PUT/DELETE document actions; they are not live routes. History is read from SQL Server, while the mobile pending list exists only in provider memory until the upload succeeds. Keep response-shape handling and that persistence difference in mind when changing the client. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockMovementController.cs) · [Mobile provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_movement/providers/sm_provider.dart)

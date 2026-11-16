---
created: 2026-11-16
tags: [warehouse, backend, stock-take]
status: active
---

# Warehouse-Application-Backend Module - Stock Take

Stock Take receives counted rows from the mobile offline queue. Its contract is per-row acceptance: a batch can contain both successes and failures. Related: [[warehouse_application Feature - Stock Take]], [[Warehouse app - Integration Gaps]].

## Routes

`GET /api/StockTake/records` pages uploaded counts. `GET check-duplicate` probes stock code, location and bin. `POST upload` accepts a list of `SCStockTakeCreateDto` and returns a result for each input index. No Stock In/Stock Out upload action is defined in this checked controller. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockTakeController.cs)

## Validation and persistence

For each row the service requires stock code, location, bin and checker; quantity cannot be negative. It verifies the stock, location and shelf/bin against lookup tables. It then searches for an existing count with the same stock/location/bin on the current UTC day. A duplicate is returned as a failed row. Valid rows are inserted with a server-stamped UTC `CreatedAt`; a database unique-index race is also reported as a duplicate. Invalid rows do not stop later rows in the batch. [Service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockTakeService/StockTakeService.cs) · [Repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Repositories/SCStockTakeRepository/SCStockTakeRepository.cs)

The mobile side retains rejected queue rows and deletes accepted ones. This makes result-index and success mapping part of the API contract. The current mobile model includes additional entry types and a device-recorded time that this backend does not implement as described in the mobile comments; confirm the deployed API before relying on those extensions. [Mobile queue](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/providers/st_local_provider.dart) · [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/services/st_service.dart)

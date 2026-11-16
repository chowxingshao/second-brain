---
created: 2026-11-16
tags: [warehouse, backend, utility, lookup]
status: active
---

# Warehouse-Application-Backend Module - Utility Lookups

The Utility controller supplies the reference data that makes scanning and document workflows usable: stock, bin/shelf, location, mobile users and document lookups. It is read through the same tenant session as task APIs. Related: [[warehouse_application Feature - Information and Scanning]], [[Warehouse-Application-Backend - Architecture]].

## Stock and place

Routes include `getStock`, `getStock/{code}`, `getAllStockLocBin`, `getAllStockLocation`, `getStockLocation/{code}`, `getAllBinShelf`, `getAllLocation`, `getBinShelf`, `getLocation`, `getStock-Bin` and `getStock-No-Bin`. `getStockInfoBinControl` and `getStockInfoNoBinControl` expose the two stock-information views selected by company bin-control behavior. The app uses these lookups to resolve scanned codes and validate location/bin choices before upload. [Utility controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/UtilityController.cs) · [Mobile utility service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/utility/services/utility_service.dart)

## Documents

`GetDocTypes` supplies transaction types. `GetDocInfo` requires a document type in the query `Search` field, then returns paged document summaries. `GetDocInfoDetail` requires a document type and a document number in `Filter1`. These routes feed Document Information; verification has additional related-invoice/picking discovery under its own controller. [Utility controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/UtilityController.cs) · [Utility service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/UtilityService/UtilityService.cs)

These are server lookups, not a locally synchronized master catalogue. The app may cache selections or recent searches, but committed warehouse quantities and document details remain tenant-database data. [Document service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/document_information/servcies/di_service.dart)

---
created: 2026-11-16
tags: [warehouse, mobile, lookup, scanning]
status: active
---

# warehouse_application Feature - Information and Scanning

Stock Information and Document Information are read-oriented tools over the tenant warehouse database. Scanner input helps find a code or enter a line; it does not itself commit stock. Related: [[Warehouse-Application-Backend Module - Utility Lookups]], [[warehouse_application - Architecture]].

## Stock information

`SIProvider` uses the signed-in company's `BinControl` setting to choose the appropriate stock-information query. The Utility service exposes stock, location, bin and stock-with/without-bin lookups. The stock search page accepts typed and hardware-scanner input; the returned quantity/location/bin information comes from the backend. [Stock information provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_information/providers/si_provider.dart) · [Search page](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_information/presentation/pages/si_search_page.dart) · [Utility service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/utility/services/utility_service.dart)

## Document information

`DIService` first queries document types, then document summaries and detail rows through `/Utility/GetDocTypes`, `/GetDocInfo` and `/GetDocInfoDetail`. Its separate local recent-search history is a convenience record, not the warehouse document itself. This feature can inspect documents without taking or altering them. [Document service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/document_information/servcies/di_service.dart) · [Recent-history service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/document_information/servcies/di_history_service.dart) · [Backend Utility controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/UtilityController.cs)

Scanner tooling includes camera/text recognition and hardware-keyboard scan input in feature pages. Barcode data can also be returned when taking a picking task. Keep code resolution and warehouse record mutation separate when changing scanner behavior. [Scanner feature](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features/scanner) · [Backend picking](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs)

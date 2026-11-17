---
created: 2026-11-17
tags: [warehouse, warehouse-mobile, feature, stock-information]
status: active
---

# warehouse-mobile Feature - Stock Information

A read-only lookup of where stock is and how much there is (module `WMA-SI`). Search by stock code or barcode, by location, or by bin, typed, camera-scanned or from a hardware scanner. The result lists nett quantity per location, or per location and bin when the company uses bin control.

Related: [[warehouse-mobile]] · [[warehouse-api Module - Utility Lookups]] · [[warehouse-mobile Feature - Utility]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Document Information]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [stock_information/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/stock_information) · [si_search_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_information/presentation/pages/si_search_page.dart) · [si_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_information/providers/si_provider.dart) · [utility_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/utility/services/utility_service.dart)

## Screen

`SISearchPage` has a search field (focused on entry so a hardware scanner can type into it), a scan button, and location and bin pickers. The list section shows the results.

The stock views on the server are heavy, so the page searches only on **submit**, a camera scan, a hardware-scanner Enter or a picked suggestion, never while typing. A global keyboard handler also catches hardware scans when no field has focus (see [[warehouse-mobile Feature - Scanner#Handheld (keyboard-wedge) scanners]]).

## API call

`GET /Utility/getStockInfo`, 100 rows per page:

| Query | Meaning |
| --- | --- |
| `search` | Stock code (partial) or exact barcode |
| `filter1` | Location |
| `filter2` | Bin |

The server picks the bin-controlled or location-only view from the company's bin control setting, which was cached at login (see [[warehouse-api Module - Utility Lookups#Stock information]]). With all three empty the phone answers itself with an empty page and makes no call. This also stops the provider's start-up `initialize()`, which runs before login, from hitting the API.

## Results

Each row: stock code, description, nett quantity, location, bin and barcode. When every row on the page is the same stock, the page shows one stock header (code, description, barcode) and the rows show only location, bin and quantity. When a partial code matched several stocks, each card names its own stock.

## Gotchas

- Bin control is cached at login. After the company setting changes, users must log in again to see the other layout.
- An unknown stock code returns `404` "No Stock Code matching ..." from the server, shown as an error.

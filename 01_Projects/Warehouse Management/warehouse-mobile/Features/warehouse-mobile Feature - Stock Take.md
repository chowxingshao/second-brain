---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, feature, stock-take]
status: active
---

# warehouse-mobile Feature - Stock Take

Physical stock counting per stock code, location and bin, plus stock that moves in or out while the count is running. The operator queues entries on the phone; they are saved in SQLite, so the queue survives a restart. The operator then uploads one, a selection or all. The server answers per row, and only rows it accepted leave the queue. A search screen lists counts already uploaded.

Related: [[warehouse-mobile]] · [[warehouse-api Module - Stock Take]] · [[warehouse-mobile Feature - Stock Movement]] · [[warehouse-mobile Feature - Utility]] · [[Warehouse Management - Core Workflows]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [stock_take/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/stock_take) · [st_local_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_take/providers/st_local_provider.dart) · [st_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_take/services/st_service.dart) · [stock_entry_type.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_take/models/stock_entry_type.dart) · [st_entry_form.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_take/presentation/forms/st_entry_form.dart)

## Screens

| Screen | Route | Purpose |
| --- | --- | --- |
| `STAddPage` | `/st/add` | Entry form; the `WMA-ST` tile opens here |
| `STEditPage` | `/st/edit` | Edit a queued entry |
| `STUploadPage` | `/st/upload` | The queue: search, select, upload one, selected or all, remove |
| `STSearchPage` | `/st/search` | Uploaded counts from the server |

## Entry types

| Type | Value | Upload route | Meaning |
| --- | --- | --- | --- |
| Stock Take | 1 | `POST /StockTake/upload` | The physical count, the baseline |
| Stock In | 2 | `POST /StockTake/upload/stockin` | Stock added during the count |
| Stock Out | 3 | `POST /StockTake/upload/stockout` | Stock removed during the count |

These are the API's legacy `EntryType` numbers, which differ from its stored action types. The API translates them (see [[warehouse-api Module - Stock Take#Two numbering schemes]]).

The model's doc comment still describes a server "finalise" step: `net = latest count + Σ in − Σ out`, counting only rows after that count. That describes the old `SC_Stock_Take` design. The current API stores counts and movements in two tables and computes nothing.

## Adding an entry

- Fields: type, stock code (verified through [[warehouse-mobile Feature - Utility|Utility]] lookups and scannable), location, bin and quantity ≥ 0.
- The last-used location is restored after an app restart.
- **Duplicate count guard:** before adding a **Stock Take** count, the form looks for a queued count of the same stock, location and bin (case and spaces ignored). If one exists, it sends the operator to edit that entry instead, because two counts of one bin contradict each other. Stock In and Stock Out are never de-duplicated; two of them simply add up.
- The entry is stamped with the operator's Check By and the **device time** (`createdAt`) when queued.

## Upload

1. Selected rows are grouped by type, and each group goes to its own route in one call. Body per row: `StockCode`, `Location`, `Bin`, `Quantity`, `CheckBy` (falls back to the signed-in user) and `CreatedAt` (the queued device time, formatted for the server).
2. The server validates each row (stock, location and bin must exist; quantity ≥ 0) and returns `StockTakeUploadResult` per row.
3. The phone matches each successful result back to a queued row by stock, location and bin, ignoring case and spaces. Each queued row can be claimed once. Matched rows are deleted from SQLite; failed rows stay with the server's message. A response with no per-row results is treated as all succeeded.
4. A second upload while one runs is refused.

## Search

`GET /StockTake/records` with `stockCode` (search), `location`, `bin`, `checkBy` and the date range, always with `entryType = 1`. Only **counts** are listed. Stock In and Stock Out uploaded here appear in [[warehouse-mobile Feature - Stock Movement|Stock Movement history]] instead, because the server stores them as movements. The checker filter offers up to 200 distinct names from recent records.

## Data

SQLite table `ScStockTake` (schema v6), with a natural-key index `idx_sc_stock_take_natural_key`.

## Known issues

1. The server does not de-duplicate. Uploading the same count twice, for example after a lost response, stores it twice.
2. Stock In and Stock Out uploaded here do not move the bin balance on the server, unlike the same action in Stock Movement (see [[warehouse-api Module - Stock Take#Known issues]]).
3. The model comment about server-side finalisation is out of date.

---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, stock-take]
status: active
---

# Warehouse-Application-Backend Module - Stock Take

Stock Take uploads physical counts per stock, location and bin, plus stock that moved in or out while the count was running. Counts go to `SC_Stock_Take_Adhoc`. Stock in and stock out during the count go to `sc_stock_movement` with `StkMove` numbers, the same table as [[Warehouse-Application-Backend Module - Stock Movement|Stock Movement]]. Each row is validated alone and reported back alone, so one bad row never fails the batch. The old `SC_Stock_Take` table and its once-per-day duplicate rule were removed in 2026-09/10.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend Module - Stock Movement]] · [[warehouse_application Feature - Stock Take]] · [[Warehouse app - Core Workflows]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [StockTakeController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/StockTakeController.cs) · [StockTakeService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockTakeService/StockTakeService.cs) · [adhoc repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCStockTakeAdhocRepository/SCStockTakeAdhocRepository.cs) · [StockTakeEntryType shim](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Enums/StockTakeEntryType.cs) · [SCStockTakeAdhoc model](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Models/SCStockTakeAdhoc.cs)

## Endpoints

Route prefix `api/StockTake`.

| Method and route | Purpose | Stored as |
| --- | --- | --- |
| `GET records` | Uploaded count rows | Reads `SC_Stock_Take_Adhoc` |
| `POST upload` | Physical counts | `SC_Stock_Take_Adhoc`, action `STOCKTAKE` |
| `POST upload/stockin` | Stock added during the count | `sc_stock_movement`, action `IN` |
| `POST upload/stockout` | Stock removed during the count | `sc_stock_movement`, action `OUT` |

The phone calls `records` and picks one of the three upload routes per entry type. All three take `List<SCStockTakeCreateDto>`: `StockCode`, `Location`, `Bin`, `Quantity` (decimal), `CheckBy`, `CreatedAt` (device count time).

## Two numbering schemes

The API still returns the old `EntryType` numbers so phones already in the field keep working. The stored action type numbers differ. Always translate; never copy a number across.

| Meaning | Legacy `EntryType` (wire) | Stored action type |
| --- | --- | --- |
| Stock take count | 1 | 3 `STOCKTAKE` |
| Stock in | 2 | 1 `IN` |
| Stock out | 3 | 2 `OUT` |

`StockTakeEntryTypeShim` does the translation. The code says to delete it once every device reads action types.

## Upload rules

Per row, in order:

1. **Validate.** Stock code, location, bin, `CheckBy` and `CreatedAt` are required. Quantity must be ≥ 0. The stock code must exist in `Stock`, the location in `Location` and the bin in `Shelf_Tbl`. A failure is written to that row's result and the loop moves on.
2. **Insert.** A count goes to `SC_Stock_Take_Adhoc` with `PickBy = CheckBy`, `CreatedAt` from the device and `UploadAt = now`. IN and OUT rows take a `StkMove` running number and go to `sc_stock_movement`.
3. **On a database error,** the pending insert is detached so later rows can still save, and the row is reported as failed.

There is **no duplicate check**: the same count can be uploaded twice. The response is `List<StockTakeUploadResultDto>` (`index`, `stockCode`, `location`, `bin`, `success`, `message`) with an overall `200`. The phone removes only the rows that succeeded.

## `GET records`

`StockTakeQueryDto` extends the paged query with exact-match `location`, `bin`, `checkBy` and `entryType`, plus date aliases (`fromDate`/`dateFrom`/`startDate` and `toDate`/`dateTo`/`endDate`) on `CreatedAt`. `search` matches stock code.

## Known issues

1. **Stock in and stock out never come back from `records`.** It reads only `SC_Stock_Take_Adhoc`, while IN and OUT rows are written to `sc_stock_movement`. Filtering by entry type 2 or 3 returns nothing.
2. **IN and OUT here skip the bin balance.** Unlike [[Warehouse-Application-Backend Module - Stock Movement#Upload step by step|Stock Movement upload]], these rows do not change `Stock_Loc_Bin.[Movement Qty]` and do not register bins. The same physical event updates the balance or not depending on which screen recorded it.
3. No duplicate protection.
4. A running number is used even when the insert then fails.

## Open questions

- Should `records` union `sc_stock_movement` for IN/OUT, and should these IN/OUT rows move `Movement Qty`?
- Who turns `SC_Stock_Take_Adhoc` rows into an adjustment (`AdjustmentNo` exists on the model but nothing here sets it)?

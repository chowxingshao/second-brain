---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, stock-movement]
status: active
---

# Warehouse-Application-Backend Module - Stock Movement

Stock Movement records stock put into or taken out of a location and bin outside a sales or purchase document. Each row is an operator-created entry. The phone queues entries and uploads them in one call. The server gives each IN or OUT row its own running number, keeps a running bin balance in `Stock_Loc_Bin.[Movement Qty]`, and registers new bins on IN. A third action type, STOCKTAKE, is accepted here too and is stored apart in `SC_Stock_Take_Adhoc` (see [[Warehouse-Application-Backend Module - Stock Take]]).

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend Module - Stock Take]] · [[Warehouse-Application-Backend Module - Utility Lookups]] · [[warehouse_application Feature - Stock Movement]] · [[Warehouse app - Core Workflows]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [StockMovementController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/StockMovementController.cs) · [StockMovementService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockMovementService/StockMovementService.cs) · [StockMovementActionType](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Enums/StockMovementActionType.cs) · [movement repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCStockMovementRepository/SCStockMovementRepository.cs) · [Stock_Loc_Bin repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/StockLocBinRepository/StockLocBinRepository.cs)

## Endpoints

Route prefix `api/StockMovement`. The mobile app calls both. Commented-out `GET`/`PUT`/`DELETE {documentNo}` actions in the controller are not live routes.

| Method and route | Purpose | Input |
| --- | --- | --- |
| `GET history` | Committed movement rows | `PagedQueryDto` |
| `POST upload` | Create one or more rows | `List<SCStockMovementCreateDto>` |

## Action types

`StockMovementActionTypeHelper.FromInput` accepts several spellings, ignoring case, spaces and underscores.

| Stored value | Accepted input | Effect |
| --- | --- | --- |
| `IN` | `1`, `IN` | New `StkMove` number, row in `sc_stock_movement`, bin registered, `Movement Qty + qty` |
| `OUT` | `2`, `OUT` | New `StkMove` number, row in `sc_stock_movement`, `Movement Qty − qty` |
| `STOCKTAKE` | `3`, `STOCKTAKE`, `TAKE`, `COUNT` | Row in `SC_Stock_Take_Adhoc`, no number, no quantity change |

Anything else fails with `400 "Unknown action type ..."`. Validation happens inside the loop, so rows before a bad one are already saved.

## Upload step by step

For each row, in order:

1. Parse the action type.
2. **STOCKTAKE:** map to `SCStockTakeAdhoc`, set `UploadAt = now`, insert, continue.
3. **IN / OUT:** take a running number (`DEPT = StkMove1`, type `StkMove`), map the row, set `DocumentNo`, the stored action type and `UploadAt = now`, insert into `sc_stock_movement`.
4. **IN only:** if the bin is new, add it to `Shelf_Tbl`; if the stock/bin/location triple is new, add a `Stock_BinNo` row with the next `Line` for that stock (max + 1).
5. **IN / OUT with a bin:** create the `Stock_Loc_Bin` row if missing (current qty 0, movement qty 0), then run one atomic `UPDATE ... SET [Movement Qty] = [Movement Qty] + @delta`. OUT can take the balance negative. Rows without a bin skip this step.

The response `data` is a single `SCStockMovementReadDto` when one row was sent and a list when several were. The client must handle both shapes.

## Request fields

`SCStockMovementCreateDto`: `StockCode` and `Location` (required), `Bin`, `Quantity` (decimal), `ActionType` (required), `ReferenceNo`, `Reason`, `PickBy`, `CreatedAt` (device time). The client's `DocumentNo` is ignored and replaced.

A check that every IN/OUT row has a Reference No is written but **commented out**, although the 2026-10-29 commit message says "reference no validation". Rows without a reference are accepted.

## `GET history`

- `search` is a case-insensitive "contains" on document no, reference no, reason, stock code, action type, location and bin.
- `filter1` = stock code, `filter2` = bin, `filter3` = action type (any accepted spelling), `filter4` = user (`PickBy`). All exact.
- The date range filters `CreatedAt` (device time). Sort defaults to `CreatedAt` **ascending**, so page 1 shows the oldest rows unless the client sends `sortAscending=false`.
- Reads `sc_stock_movement` only. STOCKTAKE rows sent through this endpoint are not in this history.

## Data touched

| Table | Written |
| --- | --- |
| `sc_stock_movement` | One row per IN/OUT, keyed by `DocumentNo` |
| `SC_Stock_Take_Adhoc` | One row per STOCKTAKE, identity key |
| `Stock_Loc_Bin` | `Movement Qty` delta; new rows at 0 |
| `Shelf_Tbl`, `Stock_BinNo` | New bins and stock/bin links on IN |
| `DocNo_setting_tbl` | Running number per IN/OUT row |

## Known issues

1. **No transaction.** Each row and each side table saves on its own. A failure on row n leaves rows 1..n−1 saved and their numbers used. The phone keeps the whole batch pending and may upload the saved rows again on retry.
2. No check for negative or zero quantity.
3. `Stock_BinNo.Line` is max + 1 without a lock; two concurrent IN uploads of a new bin for the same stock can collide.
4. The Reference No rule is disabled.

## Open questions

- Is `Movement Qty` read by the desktop system, and who resets it after a real stock take?
- Was the Reference No rule disabled on purpose?

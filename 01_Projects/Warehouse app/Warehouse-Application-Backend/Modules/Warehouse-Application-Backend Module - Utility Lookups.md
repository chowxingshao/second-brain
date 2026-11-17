---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, lookups]
status: active
---

# Warehouse-Application-Backend Module - Utility Lookups

Read-only lookups every other screen needs: stock codes and barcodes, locations, bins, stock balances by location and bin, mobile users, and a generic "find any document by type and number" search across eight legacy document tables. Nothing here writes. Stock balance lookups depend on the company's **bin control** setting (`Company.[Shelf Qty Control]`), which is cached on the session at login as `BinControl`.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend Module - Stock Movement]] · [[Warehouse-Application-Backend Module - Stock Verification]] · [[warehouse_application Feature - Information and Scanning]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [UtilityController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/UtilityController.cs) · [UtilityService / DocumentQueries](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/UtilityService/UtilityService.cs) · [StockRepository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/StockRepository/StockRepository.cs) · [DocType](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Enums/DocType.cs)

## Endpoints

Route prefix `api/Utility`. Codes in the path are URL-decoded first, because stock codes can contain `/`.

| Method and route | Returns | Notes |
| --- | --- | --- |
| `GET getStockInfo` | Paged `StockInfoReadDto` rows: stock code, description, nett qty, location, bin, barcode | Unified stock balance lookup, see below |
| `GET getStockInfoBinControl` | Paged unified rows for bin-controlled stock | Older form, still called by the phone |
| `GET getStock` | Paged stock with bin info, falls back to the `Stock` master when no bin row exists | |
| `GET getStock/{code}` | One `Stock` row | `404` if not found |
| `GET getStockLocation/{code}` | Locations holding one stock | `404` if none |
| `GET getStock-Bin` | Bins for the stock in `search` | `search` required (`400`), stock must exist (`404`) |
| `GET getStock-No-Bin` | The stock in `search` without bin breakdown | Used by Stock Movement |
| `GET getAllStockLocBin` / `getAllStockLocation` | Paged `Stock_Loc_Bin` / `Stock_Location` rows | |
| `GET getAllBinShelf` / `getBinShelf` | Paged `Shelf_Tbl` / all bins or one by `search` | `getBinShelf` with `search` returns `404` when not found |
| `GET getAllLocation` / `getLocation` | Paged `Location` / all or one by `search` | |
| `GET getAllMobileUsers` | Every row of `Mobile_User_tbl` | Includes Check By, Issue By, zone, branch and audit fields for every user |
| `GET GetDocTypes` | `[{ value, label }]` for the eight document types | Added 2026-10 |
| `GET GetDocInfo` | Paged document headers of one type | See below |
| `GET GetDocInfoDetail` | Lines of one document | See below |

## Stock information

`getStockInfo` takes `search` = stock code (partial) or exact barcode, `filter1` = location and `filter2` = bin. With all three empty it returns an empty page rather than the whole stock list. A non-empty code is first checked against the `Stock` master (`LIKE %code%` or exact barcode), giving `404 "No Stock Code matching ..."` when nothing matches.

Bin control comes from the session (`CurrentUser.BinControl`), falling back to the `Company` row:

- **Bin control on:** reads the database view `View_StockMaster_LocBinShelf`, one row per stock, location and bin.
- **Bin control off:** reads `View_StockMaster_Loc`, one row per stock and location.

Both views must exist on the tenant database. Results are paged in SQL, and the total comes from `COUNT(*) OVER ()` on the first row.

## Document information

`GetDocInfo`: `search` = document type (required), `filter1` = document-number keyword (`LIKE %keyword%`, parameterised). Each type maps to a fixed table:

| Type | Header table | Notes |
| --- | --- | --- |
| `SO` Sales Order | `SO_Tran_Main` | |
| `DO` Delivery Order | `AR_DO_Main_Tbl` | |
| `INV` Invoice | `AR_Invoice_Main` + `AR_Invoice_Main_Hist` | Posted invoices move to `_Hist`, so both are unioned |
| `REC` Stock Receive | `SC_Tran_Main` | Filtered by type |
| `TRF` Stock Transfer | `SC_Tran_Main` | Filtered by type |
| `POREC` PO Receive | `Po_batch_Receive_Main` | |
| `PICK` Picking | `AR_PICKING_Main_tbl` | |
| `PIR` Purchase Invoice | `AR_DRE_Main_tbl` | |

It returns customer or supplier code and name, document no and date, with a separate `COUNT(*)` for the total. Table and column names come from this fixed map, never from input, so the dynamic SQL is not injectable. `GetDocInfoDetail` (`search` = type, `filter1` = exact document no) reads the matching detail table. For `INV` it reads the live lines first and falls back to `AR_Invoice_Detail_Hist`.

## Known issues

1. `getAllMobileUsers` returns every user's profile to any signed-in user.
2. Bin control is cached at login, so a change to the company setting needs a fresh login.
3. Several overlapping stock endpoints remain (`getStock`, `getStockInfo`, `getStockInfoBinControl`, `getStock-Bin`, `getStock-No-Bin`). The 2026-10-27 commit unified them into `getStockInfo`, but the phone still calls the older ones.

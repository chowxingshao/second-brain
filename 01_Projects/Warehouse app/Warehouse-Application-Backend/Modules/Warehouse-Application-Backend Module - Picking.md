---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, picking]
status: active
---

# Warehouse-Application-Backend Module - Picking

Picking lets a warehouse operator claim an outbound picking document, pick its lines on the phone, and upload the picked quantities. The server sets the final status (Complete, Partial or No Stock) from the uploaded lines. A single upload also adjusts stock through a legacy stored procedure. The module works on the existing VB6-era tables `AR_PICKING_Main_tbl` and `AR_PICKING_Detail_tbl`. Any signed-in mobile user of the tenant can call every endpoint.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend - Architecture]] · [[Warehouse-Application-Backend Module - Picking Return]] · [[Warehouse-Application-Backend Module - Stock Verification]] · [[warehouse_application Feature - Picking and Returns]] · [[Warehouse app - Core Workflows]]

Last checked against source: 2026-11-17, commit `5a2600d` (2026-08-19).

Source: [StockPickController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs) · [StockPickService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickService/StockPickService.cs) · [main repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Repositories/ARPickingMainTblRepository/ARPickingMainTblRepository.cs) · [detail repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Repositories/ArPickingDetailTblRepository/ARPickingDetailTblRepository.cs) · [PickingOption](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Enums/PickingOption.cs)

## Endpoints

Route prefix `api/StockPick`. All calls need the `AccessToken` and `RefreshToken` headers (see [[Warehouse-Application-Backend - Authentication and Tenant Sessions]]). Responses use the `ApiResponseDto` envelope.

| Method and route | Purpose | Input | Used by mobile |
| --- | --- | --- | --- |
| `GET main` | Open documents waiting to be picked | `PagedQueryDto` | Yes |
| `GET history` | Finished documents, each with all its lines | `PagedQueryDto` | Yes |
| `GET fetch-by-user` | Documents this user has taken, with lines, to rebuild the phone's local list | `FetchByUserDto` (`checkBy`, `localCount`) | Yes |
| `GET detail-by-docNo` | Lines of one document | `PagedQueryDto`, `filter1` = document no | Yes |
| `PUT take` | Claim a document | `{ main: ARPickingMainTbl }` with `pickBy` | Yes |
| `PUT remove` | Release a claim | `{ main }` with document no and type | Yes |
| `PUT upload` | Submit one picked document | `{ main, detail[] }` | Yes |
| `PUT batch-upload` | Submit several documents | list of `{ main, detail[] }` | Defined in the app's service layer, never called |

## Status model

`Option` on the main row is a one-letter code. Convert it with `PickingOptionHelper`, never by hand.

| Code | Meaning | Set by |
| --- | --- | --- |
| `""` (empty) | New, waiting to be picked | Desktop system; `remove` resets to this |
| `N` | New (display only) | Never matched by `main` or `take`, see gaps |
| `T` | Taken | `take` |
| `C` | Complete: every line picked ≥ requested | `upload` |
| `P` | Partial: something picked, at least one line short | `upload` |
| `X` | No stock: nothing picked on any line | `upload` |

Status on upload comes from `GetPickingStatus(details)`: if no line has `Quantity > 0` it is `X`; else if every line has `Quantity ≥ RequestQty` it is `C`; otherwise `P`. Nulls count as 0. Over-picking a line still counts as complete.

## Rules per endpoint

### `GET main`

- Only rows with `Option = ""` and `DoReturnNo = ""`.
- `search` is case-insensitive "contains" on document no, transaction type, customer code and name, sales no and picker.
- `filter1` = zone (exact, case-insensitive). `filter2` = picker (exact).
- Date range applies to `DateCompleted`, which is empty for open documents, so a date range on this list returns nothing.
- Default sort by document no; page size defaults to 100, capped at 1,000.

### `GET history`

- Rows with `Option` in `C`, `P`, `X` and `DoReturnNo = ""`. Taken (`T`) documents are not history.
- Search runs in two phases: first it finds document numbers whose lines match stock code, description, location, bin or basket, then it ORs those into the header search. A search for a stock code therefore finds every document containing it.
- Returns `ARPickingCombine` items: `arPickingMainTbl` plus all `arPickingDetailTbls` for that document, not only the matching lines.
- Date range filters `DateCompleted`.

### `GET fetch-by-user`

- `checkBy` is required; `400` without it.
- Returns documents with `Option = T`, `PickBy = checkBy` and `DoReturnNo = ""`, with all lines.
- **Fast path:** if the caller sends `localCount` and it equals the server's total, the response is an empty page with the real `TotalCount`. The comparison is by count only, so a phone that holds the right number of the wrong documents is told it is in sync.

### `GET detail-by-docNo`

`filter1` (document no) is required; otherwise `400 "Document Number required, (filter1)"`. `search` narrows the lines.

### `PUT take`

1. `pickBy` is required (`400`).
2. One atomic `UPDATE ... WHERE DocumentNo, TransactionType AND Option = ''` sets `Option = T`, `PickBy`, `DateStart = now` and `TimeStart` (12-hour text, for example `03:15 PM`). No read-then-write, so two phones cannot both win.
3. If no row changed, the server re-reads the row: `404` if it does not exist, otherwise `400 "has already been taken by '<PickBy>'"`.
4. Returns the updated header and all lines. Each line's `BarCode` is filled from the `Stock` master when the stock has a barcode.

### `PUT remove`

Clears `Option`, `PickBy`, `DateStart` and `TimeStart`. It does **not** check who holds the claim or the current status, so any user can release anyone's claim, or reset a finished (`C`/`P`/`X`) document back to new.

### `PUT upload`

1. Server sets `Option` from the lines, `Post = "Y"`, `DateCompleted = now`, `TimeCompleted` (12-hour text).
2. `404` if the header does not exist.
3. Copies the whole client header onto the stored row and saves it.
4. Saves each client detail row by key (document no, type, line). A line whose key does not exist is skipped silently (`UpdateAsync` returns false, the controller ignores it).
5. If the stored header's `FromDocType` is exactly `""`, calls `SP_Update_JOPick_Qty_StockCode` once per line with stock code, bin, location, picked qty, requested qty, `BaseRate = 1`, `Status = "U"`. A `NULL` `FromDocType` skips this step.

There is no check that the uploader holds the claim, and no check that the document was taken at all.

### `PUT batch-upload`

Same as `upload` for each item, with `documentNo` and at least one line required per item. **It never calls `SP_Update_JOPick_Qty_StockCode`**, so batch-uploaded picks would not adjust stock. The app does not call this endpoint today, so the gap is latent.

## Data touched

| Table | Key | Written fields |
| --- | --- | --- |
| `AR_PICKING_Main_tbl` | `Document No` + `Transaction Type` | `Option`, `PickBy`, `DateStart`, `TimeStart`, `Post`, `DateCompleted`, `TimeCompleted`, and any other field the client sends on upload |
| `AR_PICKING_Detail_tbl` | + `Line` | Every field the client sends, notably `Quantity` (picked) and `Basket` |
| `Stock` | `StockCode` | Read only, for barcodes |
| Stock balances | via `SP_Update_JOPick_Qty_StockCode` | Picked quantity per stock, location and bin |

Picking lines also supply the basket shown during [[Warehouse-Application-Backend Module - Stock Verification|stock verification]] (`GetBasketByInvoiceAsync`).

## Errors

| Case | Status and message |
| --- | --- |
| Missing `pickBy` / `checkBy` / `filter1` | `400` with the field name |
| Document not found | `404 "Picking Document <no> not found."` |
| Already taken or already finished | `400 "has already been taken by '<PickBy>'"` (the same message is used for finished documents) |
| SQL date conversion error 241 | `400` with a hint about date columns |
| Anything else | `500 "An unexpected error occurred"` |

## Known issues

1. **No transaction.** Header, each line and each stored-procedure call save separately. A failure halfway leaves the header marked complete with some lines or stock updates missing.
2. **No ownership check** on `upload` or `remove`.
3. **Client overwrites everything.** Upload maps the full client header and line objects onto the stored rows, so a client bug can overwrite fields the server never meant to accept.
4. **`batch-upload` skips the stock update** (see above).
5. **`N` status is unreachable.** `main` and `take` match only `Option = ""`; a document stored as `N` never appears and cannot be taken, although the display helper calls it "New".
6. **`UpdateAvailableQty` null check is inverted** (`details != null || details.Any()`); a null list throws instead of being skipped. Unreachable from upload because `GetPickingStatus` rejects an empty list first.
7. Times are stored as 12-hour strings from the server's local clock.

## Open questions

- Is `FromDocType = ""` the intended trigger for the stock update, and should `NULL` count as empty?
- Should `remove` be allowed on finished documents or by users other than the picker?
- Does the desktop system ever write `N`, and should the mobile list include it?

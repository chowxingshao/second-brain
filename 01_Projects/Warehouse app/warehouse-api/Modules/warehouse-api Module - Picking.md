---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, picking]
status: active
---

# Warehouse-Application-Backend Module - Picking

Picking lets a warehouse operator claim an outbound picking document (a job order, "JO"), pick its lines on the phone, and upload the picked quantities. The server sets the final status (Complete, Partial or No Stock) from the uploaded lines. A single upload also adjusts stock through a legacy stored procedure. Claim, release and upload also drive the PICK stage of the [[Warehouse-Application-Backend Module - Progress Tracker|Progress Tracker]] on sites that have the TV display switched on. Tables: `AR_PICKING_Main_tbl` and `AR_PICKING_Detail_tbl`. Any signed-in mobile user of the tenant with a Check By code can call every endpoint.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend - Architecture]] · [[Warehouse-Application-Backend Module - Picking Return]] · [[Warehouse-Application-Backend Module - Progress Tracker]] · [[Warehouse-Application-Backend Module - Stock Verification]] · [[warehouse_application Feature - Picking and Returns]] · [[Warehouse app - Core Workflows]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [StockPickController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/StockPickController.cs) · [StockPickService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockPickService/StockPickService.cs) · [PickProgressService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockPickService/PickProgressService.cs) · [main repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/ARPickingMainTblRepository/ARPickingMainTblRepository.cs) · [detail repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/ArPickingDetailTblRepository/ARPickingDetailTblRepository.cs) · [PickingOption](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Enums/PickingOption.cs)

## Endpoints

Route prefix `api/StockPick`. All calls need the `AccessToken` and `RefreshToken` headers (see [[Warehouse-Application-Backend - Authentication and Tenant Sessions]]). Responses use the `ApiResponseDto` envelope.

| Method and route | Purpose | Input | Mobile calls it |
| --- | --- | --- | --- |
| `GET main` | Open documents waiting to be picked | `PagedQueryDto` | Yes |
| `GET history` | Finished documents, each with all its lines | `PagedQueryDto` | Yes |
| `GET fetch-by-user` | Documents this user has taken, with lines, to rebuild the phone's local list | `FetchByUserDto` (`checkBy`, `localCount`) | Yes |
| `GET detail-by-docNo` | Lines of one document | `PagedQueryDto`, `filter1` = document no | Yes |
| `PUT take` | Claim a document | `{ main }` with document no and transaction type | Yes |
| `PUT remove` | Release a claim | `{ main }` with document no and type | Yes |
| `PUT upload` | Submit one picked document | `{ main, detail[] }` | Yes |
| `PUT batch-upload` | Submit several documents | list of `{ main, detail[] }` | Service method exists, no screen calls it |

## Status model

`Option` on the main row is a one-letter code. Convert it with `PickingOptionHelper`, never by hand.

| Code | Meaning | Set by |
| --- | --- | --- |
| `""` (empty) | New, waiting to be picked | Desktop system; `remove` resets to this |
| `N` | New (display label only) | Never matched by `main` or `take`, see known issues |
| `T` | Taken | `take` |
| `C` | Complete: every line picked ≥ requested | `upload` |
| `P` | Partial: something picked, at least one line short | `upload` |
| `X` | No stock: nothing picked on any line | `upload` |

`GetPickingStatus(details)` decides the upload status: no line with `Quantity > 0` gives `X`; every line with `Quantity ≥ RequestQty` gives `C`; anything else gives `P`. Nulls count as 0. Over-picking a line still counts as complete.

## Rules per endpoint

### `GET main`

- Only rows with `Option = ""` and `DoReturnNo = ""`.
- `search` is a case-insensitive "contains" on document no, transaction type, customer code and name, sales no and picker.
- `filter1` = zone (exact, case-insensitive). `filter2` = picker (exact).
- The date range filters `DateCompleted`, which is empty for open documents, so a date range on this list returns nothing.
- Sorted by document no by default. Page size defaults to 100, capped at 1,000.

### `GET history`

- Rows with `Option` in `C`, `P`, `X` and `DoReturnNo = ""`. Taken (`T`) documents are not history.
- Two-phase search. First it collects document numbers whose lines match stock code, description, location, bin or basket. Then it ORs those into the header search, so searching a stock code finds every document containing it.
- Returns `ARPickingCombine` items: `arPickingMainTbl` plus every `arPickingDetailTbls` line of that document, not only the matching lines.
- The date range filters `DateCompleted`.

### `GET fetch-by-user`

- `checkBy` is required (`400`). The server does **not** compare it with the session user, so a caller can list anyone's taken documents.
- Returns documents with `Option = T`, `PickBy = checkBy` and `DoReturnNo = ""`, with all lines.
- **Fast path:** if `localCount` equals the server's total, the response is an empty page carrying the real `TotalCount`. The check compares counts only, so a phone holding the right number of the wrong documents is told it is in sync.

### `GET detail-by-docNo`

`filter1` (document no) is required, otherwise `400 "Document Number required, (filter1)"`. `search` narrows the lines.

### `PUT take`

1. Needs a session user with a Check By code (`401` otherwise, see [[Warehouse-Application-Backend - Authentication and Tenant Sessions#Check By]]). `main` is required.
2. Starts the PICK stage on the Progress Tracker first (owner mode, no role check). A tracker conflict stops the take with `409`.
3. One atomic `UPDATE ... WHERE DocumentNo, TransactionType AND Option = ''` sets `Option = T`, `PickBy` = **the session's Check By** (the client value is ignored), `DateStart = now` and `TimeStart` as 12-hour text such as `03:15 PM`. There is no separate read first, so two phones cannot both win.
4. If nothing changed, the tracker claim is cancelled again (best effort; a failure is only logged). The row is re-read and the call returns `404` if it does not exist, otherwise `400 "has already been taken by '<PickBy>'"`.
5. Returns the header and all lines. Each line's `BarCode` is filled from the `Stock` master when the stock has one.

### `PUT remove`

Cancels the PICK stage on the tracker, then clears `Option`, `PickBy`, `DateStart` and `TimeStart`. The picking row itself has no ownership or status check: a user who passes the tracker step can release anyone's claim or reset a finished (`C`/`P`/`X`) document to new. On sites without the tracker, nothing stops it.

### `PUT upload`

1. Server sets `Option` from the lines, `Post = "Y"`, `DateCompleted = now` and `TimeCompleted` (12-hour text).
2. `404` if the header does not exist.
3. Ends the PICK stage on the tracker (starts it first if needed).
4. Saves each client line by key (document no, type, line). A line whose key does not exist is skipped silently.
5. Copies the whole client header onto the stored row and saves it.
6. If the stored header's `FromDocType` is exactly `""`, calls `SP_Update_JOPick_Qty_StockCode` once per line with stock code, bin, location, picked qty, requested qty, `BaseRate = 1` and `Status = "U"`. A `NULL` `FromDocType` skips this step.

### `PUT batch-upload`

Same as `upload` for each item. Each item needs `documentNo` and at least one line. It **does not touch the Progress Tracker and never calls `SP_Update_JOPick_Qty_StockCode`**, so batch-uploaded picks would neither complete PICK nor adjust stock. The mobile app has a service method for it but no screen calls it, so the gap is latent.

## Data touched

| Table | Key | Written fields |
| --- | --- | --- |
| `AR_PICKING_Main_tbl` | `Document No` + `Transaction Type` | `Option`, `PickBy`, `DateStart`, `TimeStart`, `Post`, `DateCompleted`, `TimeCompleted`, plus any other field the client sends on upload |
| `AR_PICKING_Detail_tbl` | + `Line` | Every field the client sends, notably `Quantity` (picked) and `Basket` |
| `Stock` | `StockCode` | Read only, for barcodes |
| `SC_PICK_DESPATCH_TV` | Document no + type | PICK stage columns, through the tracker |
| Stock balances | `SP_Update_JOPick_Qty_StockCode` | Picked quantity per stock, location and bin |

Picking lines also supply the basket shown during [[Warehouse-Application-Backend Module - Stock Verification|stock verification]].

## Errors

| Case | Status and message |
| --- | --- |
| No session or no Check By code | `401` |
| Missing `main` / `checkBy` / `filter1` | `400` naming the field |
| Document not found | `404 "Picking Document <no> not found."` |
| Already taken or already finished | `400 "has already been taken by '<PickBy>'"`; the same message is used for finished documents |
| Progress Tracker conflict | `409` with the tracker's message |
| Anything unexpected | `500 "An unexpected error occurred"` |

## Known issues

1. **No transaction.** Tracker write, each line, the header and each stored-procedure call save separately. A failure halfway leaves PICK marked complete and the header uploaded with some lines or stock updates missing.
2. **No ownership check** on `upload`, `remove` or `fetch-by-user` in this module.
3. **Client overwrites everything.** Upload maps the full client header and line objects onto the stored rows.
4. **`batch-upload` skips the tracker and the stock update.**
5. **`N` status is unreachable.** `main` and `take` match only `Option = ""`.
6. **Inverted null check** in `UpdateAvailableQty` (`details != null || details.Any()`). Unreachable today because `GetPickingStatus` rejects an empty list first.
7. Times are stored as 12-hour strings from the server's local clock.

## Open questions

- Is `FromDocType = ""` the intended trigger for the stock update, and should `NULL` count as empty?
- Should `remove` work on finished documents or for users other than the picker?
- Does the desktop system ever write `N`?

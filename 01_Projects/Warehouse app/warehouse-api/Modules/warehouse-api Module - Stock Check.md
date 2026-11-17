---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, stock-check]
status: active
---

# Warehouse-Application-Backend Module - Stock Check

Stock Check records a physical check of what sits in a location and bin. A supervisor can issue a check document from the desktop system for an operator to take, or the operator can create a new one on the phone. Either way the phone uploads the counted lines, and the server stores them as a completed check. Lines can add stock codes that were not on the original document. Tables: `SC_Check_Pre_Main` (with the database trigger `TG_SCCheck_MobileInsert`) and `SC_Check_Pre_Detail`. Nothing here changes stock balances.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend - Architecture]] · [[warehouse_application Feature - Stock Check]] · [[Warehouse app - Core Workflows]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14). This controller has not changed since 2026-08.

Source: [StockCheckController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/StockCheckController.cs) · [StockCheckService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockCheckService/StockCheckService.cs) · [main repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCCheckPreMainRepository/SCCheckPreMainRepository.cs) · [detail repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCCheckPreDetailRepository/SCCheckPreDetailRepository.cs) · [create DTO](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Dtos/SCCheckPreMainDtos/SCCheckPreMainCreateDto.cs)

## Endpoints

Route prefix `api/StockCheck`. The mobile app calls all of them.

| Method and route | Purpose | Input |
| --- | --- | --- |
| `GET main` | Issued checks waiting to be taken | `PagedQueryDto` |
| `GET history` | Past checks | `PagedQueryDto` |
| `GET detail-by-docNo` | Lines of one check | `filter1` = document no |
| `PUT take` | Claim an issued check | `{ main }` with `checkBy` |
| `PUT remove` | Release a claim | `{ main }` |
| `PUT upload` | Submit one check (existing or new) | `{ main: SCCheckPreMainCreateDto, detail[] }` |
| `PUT batch-upload` | Submit several | list of the same |

## Status

`Status` (not `Option`) holds the code: `N` new/issued, `T` taken, `C` completed. The repository also knows `P`, but nothing in this API sets it.

## Rules per endpoint

### `GET main` and `GET history`

- `main` lists `Status = N`.
- `history` lists `Status = P` only. **Uploads set `C`, so checks finished on the phone never appear in history** unless another system changes them to `P`.
- `search` is a case-insensitive "contains" on document no, transaction type, location, bin, status and mobile user. The date range filters `DocumentDate`.

### `PUT take`

- `checkBy` required (`400`).
- Atomic `UPDATE ... WHERE Status <> 'T'` sets `Status = T` and `TakenBy` from the client's `takenBy`. The guard only rejects documents that are already taken, so **a completed (`C`) check can be taken again**. A client that sends `checkBy` but no `takenBy` leaves `TakenBy` empty.
- Not found → `404`; otherwise `400 "has already been taken by '<CheckBy>'"`.

### `PUT remove`

Sets `Status = N` and clears `CheckBy` and `TakenBy`, then **maps the client's header over the row**. If the client sends its `checkBy`, the clear is undone. No ownership check.

### `PUT upload`

1. Server sets `Status = C` and `TakenBy = CheckBy`.
2. If `isNew = true`, takes a running number from `DocNo_setting_tbl` (`DEPT = SCCHECK1`, type `SCCHECK`) and writes it on the header and every line.
3. Saves lines first: a line with `NewStock = "Y"` is inserted, any other is updated by key (document no, type, line).
4. Saves the header. A new header is inserted as `T` and then updated to `C` (two writes, so the database trigger sees both). An existing one is looked up (`404` if missing) and overwritten with the client's fields.

`batch-upload` does the same per item, but requires `documentNo` even when `isNew = true` (the client must send a placeholder) and at least one line.

## Create DTO defaults

`SCCheckPreMainCreateDto` fills `TransactionType = SCCHECK`, `DocumentDate` = today, `CurrentMonth` = first of the month, `IssueTime` as `yyyy/MM/dd HH:mm`, `StockUpdate = 1`, `FirstCreateDate` = now and `IsNew = false`. These defaults are evaluated on the API server, not the phone.

## Data touched

| Table | Key | Notes |
| --- | --- | --- |
| `SC_Check_Pre_Main` | `DocumentNo` + `TransactionType` | Has trigger `TG_SCCheck_MobileInsert`; EF is told about it so inserts avoid `OUTPUT` |
| `SC_Check_Pre_Detail` | + `Line` (decimal) | Configured without SQL `OUTPUT` clause |
| `DocNo_setting_tbl` | `DEPT` + `Transaction Type` | Running number, see [[Warehouse-Application-Backend - Architecture#Document numbers]] |

## Known issues

1. History filters on `P`, which this API never writes.
2. `take` can re-claim completed checks.
3. `remove` re-applies client fields after clearing them.
4. No ownership check on `remove` or `upload`; no transaction around lines and header.
5. A running number is consumed even if the later inserts fail.

## Open questions

- Does the desktop system move completed checks from `C` to `P`, or is the history filter a bug?
- Should `take` refuse completed checks?

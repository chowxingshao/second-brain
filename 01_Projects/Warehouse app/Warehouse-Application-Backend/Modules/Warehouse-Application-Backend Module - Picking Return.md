---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, picking-return]
status: active
---

# Warehouse-Application-Backend Module - Picking Return

Picking Return lets an operator claim a goods-return document (stock coming back to the warehouse), count what was received on the phone, and upload the received quantities. It mirrors [[Warehouse-Application-Backend Module - Picking|Picking]] almost line for line, on the tables `SC_Tagging_Main` and `SC_Tagging_Detail`. Two differences: the claim field is `ReceiveBy`, and an upload changes no stock balance. It has no Progress Tracker stage. Any signed-in mobile user of the tenant can call every endpoint.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend Module - Picking]] · [[warehouse_application Feature - Picking and Returns]] · [[Warehouse app - Core Workflows]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14). This controller has not changed since 2026-08.

Source: [StockPickReturnController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/StockPickReturnController.cs) · [StockPickReturnService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockPickReturnService/StockPickReturnService.cs) · [main repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCTaggingMainTblRepository/SCTaggingMainTblRepository.cs) · [detail repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCTaggingDetailTblRepository/SCTaggingDetailTblRepository.cs)

## Endpoints

Route prefix `api/StockPickReturn`.

| Method and route | Purpose | Input | Mobile calls it |
| --- | --- | --- | --- |
| `GET main` | Open return documents | `PagedQueryDto` | Yes |
| `GET history` | Finished returns with matching lines | `PagedQueryDto` | Yes |
| `GET detail-by-docNo` | Lines of one return | `filter1` = document no | Yes |
| `PUT take` | Claim a return | `{ main }` with `receiveBy` | Yes |
| `PUT remove` | Release a claim | `{ main }` | Yes |
| `PUT upload` | Submit one counted return | `{ main, detail[] }` | Yes |
| `PUT batch-upload` | Submit several returns | list of `{ main, detail[] }` | Service method exists, no screen calls it |

There is no `fetch-by-user` here. The mobile code notes that restoring a phone's taken returns needs one (see [[Warehouse app - Integration Gaps]]).

## Status

Same `Option` codes as Picking (`""` new, `T` taken, `C`/`P`/`X` finished). Status on upload compares `RecQty` (received) with `Quantity` (expected) per line: nothing received gives `X`, every line `RecQty ≥ Quantity` gives `C`, otherwise `P`.

## Rules per endpoint

- **`main`:** `Option = ""`. `search` is a case-insensitive "contains" on document no, transaction type, customer code and name, and receiver. `filter1` = zone, `filter2` = receiver. The date range filters `DocumentDate`.
- **`history`:** `Option` in `C` or `P` only. Returns with nothing received (`X`) never appear in history. Each item is `SCTaggingCombine` (`scTaggingMain` + `scTaggingDetail`). Unlike picking history, the search also filters the **lines** returned, so a searched document shows only its matching lines.
- **`detail-by-docNo`:** `filter1` required (`400`).
- **`take`:** `receiveBy` is required and **comes from the client** (picking switched to the session's Check By; returns did not). Atomic `UPDATE ... WHERE Option = ''` sets `T`, `ReceiveBy`, `DateStart`, `TimeStart`. Not found → `404`; otherwise `400 "has already been taken by '<ReceiveBy>'"`. Returns header and lines.
- **`remove`:** clears `Option`, `ReceiveBy`, `DateStart`, `TimeStart`. No ownership or status check.
- **`upload`:** server sets `Option`, `DateCompleted`, `TimeCompleted`. It does **not** set `Post`. Saves the header, then each line by key (unknown keys skipped silently). No stock update.
- **`batch-upload`:** validates `documentNo` and lines per item, saves like `upload`, then maps each saved header to `ARPickingMainTbl` for the response. No AutoMapper map exists from `SCTaggingMain` to `ARPickingMainTbl`, so **the first item is saved and then the call fails with `500`**. Latent while no screen calls it.

## Data touched

| Table | Key | Written |
| --- | --- | --- |
| `SC_Tagging_Main` | `DocumentNo` + `TransactionType` | `Option`, `ReceiveBy`, dates and times, plus any client field on upload |
| `SC_Tagging_Detail` | + `Line` | Every client field, notably `RecQty` |

## Known issues

1. `batch-upload` is broken by the wrong response type (see above).
2. `ReceiveBy` is trusted from the client, so a phone can claim in another user's name.
3. No transaction and no ownership check, as in Picking.
4. Returns finished as `X` are invisible in history.

## Open questions

- Should returns post stock (as picking does through `SP_Update_JOPick_Qty_StockCode`), or does the desktop system post them later?
- Is leaving out `X` from history intended?

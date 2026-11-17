---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, feature, stock-check]
status: active
---

# warehouse-mobile Feature - Stock Check

Counting what actually sits in one location and bin. There are two ways in: take a check a supervisor issued from the desktop system, or start a **self-generated** check on the phone for any location and bin. Either way the operator enters the counted quantity per stock code, can add stock found in the bin that was not listed, and uploads. Taken and self-generated checks live in SQLite until upload succeeds.

Related: [[warehouse-mobile]] · [[warehouse-api Module - Stock Check]] · [[warehouse-mobile Feature - Utility]] · [[Warehouse Management - Core Workflows]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [stock_check/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/stock_check) · [sc_local_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_check/providers/sc_local_provider.dart) · [sc_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_check/services/sc_service.dart) · [sc_check_pre_detail.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_check/models/sc_check_pre_detail.dart) · [repo guide: stock-check-data-flow.md](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/docs/stock-check-data-flow.md)

## Screens

| Screen | Purpose |
| --- | --- |
| `SCNewChecksPage` | Issued checks from the server (`GET /StockCheck/main`); take one |
| `SCAddNewDocumentPage` | Start a self-generated check: location and bin required |
| `SCMyChecksPage` | Checks on this phone; search, sort, filter, date range; upload one or all; remove |
| `SCMyCheckDetailsPage` / `SCEditPage` | Lines of one check; enter counted quantity; add or delete user-added stock |
| `SCCheckDetailsPage` | Lines of an issued check before taking it |
| `SCCheckHistoryPage` / `SCHistoryDetailPage` | Server history |

## Data

SQLite tables `SCCheckPreMain` and `SCCheckPreDetail`. A line carries `computedQty` (system quantity), `actualQty` (counted) and `newStock` (`Y` when the operator added it).

## Flow

### Take an issued check

`PUT /StockCheck/take` with `checkBy` and `takenBy` = the user's Check By and `status = T`. The response's header and lines are saved locally.

### Self-generated check

1. Location and bin are required.
2. The phone makes a **local document number** from a seed: user name, else Issue By, else Check By, else user code, else mobile user. It tries up to 100 candidates until one is not already in SQLite.
3. The header is saved with `status = T`, `checkBy`, `takenBy`, `issueBy`, `mobileUser` and `isNew = true`.
4. On upload the server replaces the local number with a real `SCCHECK` running number (see [[warehouse-api Module - Stock Check]], upload rules).

### Adding stock found in the bin

The phone looks up stock in that location and bin through [[warehouse-mobile Feature - Utility|the utility service]] (`fetchStockBin`) and adds a line with `newStock = Y`. Only `Y` lines can be deleted; listed lines can only be counted.

### Upload

- **One:** `PUT /StockCheck/upload` with `status = C`, `checkBy` and `takenBy`. Lines are required unless the check is self-generated. A self-generated check may be uploaded empty to record an empty bin.
- **All:** `PUT /StockCheck/batch-upload` for every local check (optionally filtered by search). On success the local rows are deleted.

### Remove

A self-generated check is only deleted locally. An issued check calls `PUT /StockCheck/remove` with `status = N` and empty `checkBy`/`takenBy`, so the API's habit of re-applying client fields does no harm here. Then the local copy is deleted.

## Known issues

1. **"Upload all" fails for an empty self-generated check.** The API's batch upload requires at least one line per item, while single upload accepts none.
2. History on the server shows status `P` only, while uploads set `C`, so checks finished here never appear in history (see [[warehouse-api Module - Stock Check]]).
3. The No-Bin variant (`WMA-SC-NB`) has no screen in this build.

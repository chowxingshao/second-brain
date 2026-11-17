---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, feature, picking]
status: active
---

# warehouse-mobile Feature - Picking and Returns

The `stock_pick` slice covers two jobs that share screens: **Pick List** (outbound picking jobs, `AR_PICKING` tables) and **Pick Return** (goods coming back, `SC_Tagging` tables). An operator claims a document from the server list, and its header and lines are saved to SQLite. The operator then picks line by line or with **Quick Add** scanning into baskets, optionally prints pick sheets and labels, and uploads. The server sets the final status; the phone deletes its local copy after a successful upload.

Related: [[warehouse-mobile]] · [[warehouse-api Module - Picking]] · [[warehouse-api Module - Picking Return]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Bluetooth Printer]] · [[warehouse-mobile Feature - Progress Tracker]] · [[Warehouse Management - Core Workflows]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [stock_pick/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/stock_pick) · [sp_local_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_pick/providers/sp_local_provider.dart) · [sp_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_pick/services/sp_service.dart) · [sp_return_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_pick/services/sp_return_service.dart) · [quick_add_scanner_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_pick/presentation/pages/quick_add_scanner_page.dart) · [sp_print_documents.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_pick/printing/sp_print_documents.dart)

## Screens

| Screen | Purpose |
| --- | --- |
| `SPNewPicksPage` | Server list of open documents (Pick List and Pick Return tabs), 5 per page; take a document |
| `SPMyPicksPage` | Documents taken onto this phone; upload, remove, print the whole pick |
| `SPMyPickDetailsPage` | Lines of one taken document: sort, filter, edit, Quick Add, choose lines for labels |
| `SPEditPage` | Edit one line's picked quantity and basket |
| `QuickAddScannerPage` / `QuickAddHandheldPage` | Scan items into baskets, camera or hardware scanner |
| `SPPickHistoryPage` / `SPHistoryDetailPage` | Server history with lines, 100 per page |

## State

| Provider | Role |
| --- | --- |
| `SPProvider` | Server open lists for both tabs |
| `SPLocalProvider` | SQLite working set, take, upload, remove, reconcile, sort and filter |
| `SPHistoryProvider` | Server history |

SQLite tables: `ARPickingMainTbl`, `ARPickingDetailTbl`, `SCTaggingMain`, `SCTaggingDetail`. Unique natural-key indexes stop a repeated download from duplicating lines.

## Flow

### Take

1. The user must have a **Check By** code. Without one the app shows a dialog saying to set it in the Greenplus system and log in again, then stops quietly.
2. Pick: `PUT /StockPick/take`. The app sends `pickBy` = Check By, but the server now uses the session's Check By anyway. Return: `PUT /StockPickReturn/take`, where the app's `receiveBy` **is** what the server stores.
3. The response's header and lines are saved locally. Pick lines arrive with `BarCode` filled from the stock master.

### Work

- Editing a line updates SQLite only. After every edit the phone recomputes the header status from all lines and writes it into the local `option` as a word: `Over` if any line is over-picked, else `Partial` if any is part-picked, else `Pending` if any is untouched, else `Completed`. The server ignores this and computes its own letter on upload (see [[warehouse-api Module - Picking#Status model]]).
- Sort: database order, outstanding first (pending → partial → over → completed), or completed first. Filter by line status. Separate settings per tab.

### Quick Add

- Opens the camera scanner by default, or a hardware-scanner text field when Settings → Handheld Barcode Scanner is on ([[warehouse-mobile Feature - Settings]]).
- Only stock codes on the document are accepted. A scanned **barcode** is mapped back to its stock code through the lines' `BarCode` values.
- Each stock is capped at its remaining quantity (requested minus already picked); further scans are rejected.
- Items are grouped by **basket**. In camera mode a basket is required before scanning; in handheld mode it is optional.
- Leaving with unsaved scans asks first. On confirm, partial scans are returned and saved.

### Upload

`PUT /StockPick/upload` or `/StockPickReturn/upload` with the local header and every local line. Only on success are the local rows deleted. On failure everything stays on the phone for a retry.

### Remove

`PUT .../remove`, then the local rows are deleted. The server releases the claim (and the tracker's PICK stage).

### Reconcile

On entering My Picks, `syncMissingPicksFromServer()` runs in the background. It calls `GET /StockPick/fetch-by-user` with this user's Check By, page size 200, and the local count. It adds documents the server says this user holds but the phone lacks, for example when the app was killed between the take response and the local write. It never deletes local work, swallows all errors so it cannot break offline use, and is guarded against running twice at once. **Returns have no reconcile**, because the API has no `fetch-by-user` for returns.

## Printing

`sp_print_documents.dart` builds two kinds of output for [[warehouse-mobile Feature - Bluetooth Printer|the Bluetooth printer]], in the app's language:

- **Pick sheet:** header plus every line, read straight from SQLite so an active search never shortens it. Paper wide enough gets a table; narrow paper gets one stacked block per line.
- **Labels:** one per chosen line, or one per picked unit (`matchPickedQty`, floored, at least 1, capped at 99 per line). Each physical label is numbered "n / N".

## Known issues

1. The batch-upload service methods exist but no screen calls them. The API versions are broken anyway (see [[warehouse-api Module - Picking]] and [[warehouse-api Module - Picking Return]]).
2. A return taken on one phone cannot be restored on another, because there is no reconcile for returns.
3. The reconcile compares counts only, through the API's `localCount` fast path, so a phone holding the right number of the wrong documents is not repaired.
4. New Picks shows 5 documents per page across all zones; there is no zone filter.

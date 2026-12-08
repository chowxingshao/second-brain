---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, feature, picking]
status: active
---

# warehouse-mobile Feature - Picking and Returns

The `stock_pick` slice covers two jobs that share screens: **Pick List** (outbound picking jobs, `AR_PICKING` tables) and **Pick Return** (goods coming back, `SC_Tagging` tables). An operator claims a document from the server list, and its header and lines are saved to SQLite. The operator then picks line by line or with **Quick Add** scanning into baskets, optionally splits a pick line across several bins (Pick List, when Multiple Bin Picking is on), prints pick sheets and labels, and uploads. The server sets the final status; the phone deletes its local copy after a successful upload.

Related: [[warehouse-mobile]] · [[warehouse-api Module - Picking]] · [[warehouse-api Module - Picking Return]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Bluetooth Printer]] · [[warehouse-mobile Feature - Progress Tracker]] · [[warehouse-mobile Feature - Settings]] · [[Warehouse Management - Core Workflows]]

Last checked against source: 2026-12-08 (mobile `2bff1be`, backend `f0db4dd`)

Source: [stock_pick/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/2bff1be/lib/features/stock_pick) · [sp_local_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/providers/sp_local_provider.dart) · [sp_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/services/sp_service.dart) · [sp_return_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/services/sp_return_service.dart) · [sp_bin_allocation.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/models/sp_bin_allocation.dart) · [sp_bin_allocations.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/presentation/widgets/sp_bin_allocations.dart) · [sp_edit_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/presentation/pages/sp_edit_page.dart) · [quick_add_scanner_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/presentation/pages/quick_add_scanner_page.dart) · [sp_print_documents.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_pick/printing/sp_print_documents.dart)

## Screens

| Screen | Purpose |
| --- | --- |
| `SPNewPicksPage` | Server list of open documents (Pick List and Pick Return tabs), 5 per page; take a document |
| `SPMyPicksPage` | Documents taken onto this phone; upload, remove, print the whole pick |
| `SPMyPickDetailsPage` | Lines of one taken document: sort, filter, edit, Add Bin, Quick Add, choose lines for labels |
| `SPEditPage` | Edit one line's picked quantity (or its bin list) and basket; asks "Save changes?" when leaving with unsaved edits |
| `showSPBinAllocationForm` | Bottom sheet to add or edit one bin and its quantity (type or scan the bin, type or scan the quantity) |
| `QuickAddScannerPage` / `QuickAddHandheldPage` | Scan items into baskets, camera or hardware scanner |
| `SPPickHistoryPage` / `SPHistoryDetailPage` | Server history with lines, 100 per page |

## State

| Provider | Role |
| --- | --- |
| `SPProvider` | Server open lists for both tabs |
| `SPLocalProvider` | SQLite working set, take, upload, remove, reconcile, sort and filter |
| `SPHistoryProvider` | Server history |

SQLite tables: `ARPickingMainTbl`, `ARPickingDetailTbl`, `SCTaggingMain`, `SCTaggingDetail`. Unique natural-key indexes stop a repeated download from duplicating lines.

`ARPickingDetailTbl` carries a nullable `bin_allocations` text column (JSON array of `{binShelfNo, quantity}`), added in local schema version 12. `NULL` means no bins are recorded (never edited, saved with the setting off, or saved as a bin-less single row), and the single `bin_shelf_no` describes the line. Pick Return tables have no bin allocations.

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
- Each stock is capped at its remaining quantity (requested minus already picked); further scans are rejected. Scanned quantity goes onto the line's first bin when the line has bins (see [[#Multiple Bin Picking]]).
- Items are grouped by **basket**. In camera mode a basket is required before scanning; in handheld mode it is optional.
- Leaving with unsaved scans asks first. On confirm, partial scans are returned and saved.

### Upload

`PUT /StockPick/upload` or `/StockPickReturn/upload` with the local header and every local line. Each Pick List line carries `binAllocations` (an array, empty unless the line was saved with bins; a line saved from the bin editor sends one entry per bin, even if it is only the default bin), alongside `binShelfNo` and the summed `quantity`. The backend at `f0db4dd`, unchanged at `572bd7c`, has no `binAllocations` property, so it ignores the split and deducts the whole quantity from `binShelfNo`; see [[Warehouse Management - Integration Gaps]]. Only on success are the local rows deleted. On failure everything stays on the phone for a retry.

### Remove

`PUT .../remove`, then the local rows are deleted. The server releases the claim (and the tracker's PICK stage).

### Reconcile

On entering My Picks, `syncMissingPicksFromServer()` runs in the background. It calls `GET /StockPick/fetch-by-user` with this user's Check By, page size 200, and the local count. It adds documents the server says this user holds but the phone lacks, for example when the app was killed between the take response and the local write. It never deletes local work, swallows all errors so it cannot break offline use, and is guarded against running twice at once. **Returns have no reconcile**, because the API has no `fetch-by-user` for returns.

## Multiple Bin Picking

A Pick List line can be filled from more than one bin, for example 2 from `A-01` and 5 from `B-03`. The feature is behind **Settings → Multiple Bin Picking** (`sp_multi_bin_enabled`, off by default, stored per device; see [[warehouse-mobile Feature - Settings]]). Pick Return is never multi-bin.

**Data**
- `ARPickingDetailTbl.binAllocations` is a list of `SPBinAllocation` (`binShelfNo`, `quantity`). `binShelfNo` on the line stays the pick list's default bin; the app never changes it.
- When the line has a default bin, it is always the first allocation. It cannot be removed or renamed; its quantity may be 0.
- The line's `quantity` is the sum of its allocations. A line with no bins recorded has an empty list, and its single bin is shown from `binShelfNo`.
- A single allocation with no bin (documents that arrive without `binShelfNo`) is stored as an empty list, so quantity-only picking still works.
- Decoding is lenient: null, blank or malformed JSON gives an empty list, and quantities sent as strings parse.

**Screens**
- **Card:** with the setting on, each Pick List card shows **Add Bin** beside **Edit**. Add Bin saves at once: the card's quantity rises by the new bin's quantity. A line with more than one bin shows "N bins" in the Bin Shelf field and a bin / quantity table below it.
- **Edit screen:** with the setting on, or on a line that already has several bins, the quantity box is replaced by a bin list. Each row has Edit and Remove (the default bin has no Remove, and the last row cannot be removed). The **Total Picked Quantity** is derived from the rows and is green when it equals Request Qty, red otherwise. Turning the setting off never hides bins already recorded. With the setting off and a single-bin line, the editor is the original quantity box, and saving clears any stored bins.
- **Add / edit sheet:** the bin is chosen from the bin dropdown or scanned. The same bin twice (ignoring case and spaces) is rejected with a "Bin already added" warning. A bin is required once the line has more than one row; the default bin is locked and only its quantity changes.
- **Save checks:** at least one row; every row needs a bin when there is more than one; the total cannot be negative. The picked total is not forced to match Request Qty.

**Quick Add and auto-fill**
- Both only know a line's total. On a multi-bin line they put the difference on the first bin (the default bin), so the bins still add up.
- If the other bins already hold more than the new total, auto-fill refuses with "This line is picked from several bins. Change the quantities on the edit screen." and Quick Add skips that stock with a warning that its bins do not add up and should be fixed on the edit screen (the other scanned stocks still save).

**Leaving the edit screen**
- The back button and the system back gesture leave at once when nothing changed. Otherwise a "Save changes?" dialog offers Save Changes or Discard; dismissing it keeps the user on the screen. This applies to Pick Return edits too.

## Printing

`sp_print_documents.dart` builds two kinds of output for [[warehouse-mobile Feature - Bluetooth Printer|the Bluetooth printer]], in the app's language:

- **Pick sheet:** header plus every line, read straight from SQLite so an active search never shortens it. Paper wide enough gets a table; narrow paper gets one stacked block per line.
- **Labels:** one per chosen line, or one per picked unit (`matchPickedQty`, floored, at least 1, capped at 99 per line). Each physical label is numbered "n / N".

## Known issues

1. The batch-upload service methods exist but no screen calls them. The API versions are broken anyway (see [[warehouse-api Module - Picking]] and [[warehouse-api Module - Picking Return]]).
2. A return taken on one phone cannot be restored on another, because there is no reconcile for returns.
3. The reconcile compares counts only, through the API's `localCount` fast path, so a phone holding the right number of the wrong documents is not repaired.
4. New Picks shows 5 documents per page across all zones; there is no zone filter.
5. Pick sheets and labels print only the line's default bin and location, never the per-bin split.

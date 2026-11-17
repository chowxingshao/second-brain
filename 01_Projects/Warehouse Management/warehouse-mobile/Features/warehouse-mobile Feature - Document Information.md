---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, mobile, feature, document-information]
status: active
---

# warehouse-mobile Feature - Document Information

Document Information (module code `WMA-DI`, feature prefix `DI`) lets an operator open any of eight legacy document types (sales order, delivery order, invoice, stock receive, stock transfer, PO receive, picking, purchase invoice), list documents of that type, open one document's stock lines, and tick the lines off as a **paper-free check**. The tick marks and remarks are a device-only convenience: nothing is uploaded, nothing on the server changes, and the progress expires at midnight. The feature only reads server data through three `Utility` routes.

Related: [[warehouse-mobile]] · [[Warehouse Management]] · [[warehouse-mobile - Architecture]] · [[warehouse-api Module - Utility Lookups]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Stock Information]] · [[warehouse-mobile Feature - Dashboard]] · [[Warehouse Management - Integration Gaps]]

Last checked against source: 2026-11-17 (mobile `15d7a74`, backend `f0db4dd`)

## What it does

| Use case | Screen | Server call |
| --- | --- | --- |
| See today's checking summary and the three most recent documents | `DIHomePage` | none (SharedPreferences) |
| Pick a document type | `DIHomePage` grid | `GET /api/Utility/GetDocTypes` |
| List documents of a type, newest first, paged | `DIDetailPage` | `GET /api/Utility/GetDocInfo` |
| Find a document by typing or scanning its number | `DIDetailPage` search card | `GetDocInfo` with `filter1` |
| Open a document's stock lines | `DIStockPage` | `GET /api/Utility/GetDocInfoDetail` |
| Tick lines, scan a line to tick it, add per-line remarks | `DIStockPage` | none (saved locally) |
| Resume or delete today's progress | `DIHistoryPage`, Recent Progress card | `GetDocInfoDetail` again on resume |

Entry points: the module tile `WMA-DI` on the module selection page and the named route `/document-information`; both build `DIPage`. See [[warehouse-mobile Feature - Dashboard]].

## Screens

Slice `lib/features/document_information/` (the services folder is misspelled `servcies/`).

- **`DIPage`**: thin wrapper that hands `DIProvider.currentTabIndex` to `DIHomePage`.
- **`DIHomePage`** (file `di_main_page.dart`):
  - *Today Summary* card: document count, checked/total lines across all saved progress, completed count, a progress bar and chips for In Progress / Completed / History.
  - *Recent Progress* card: the first three saved progress entries; tapping one resumes it straight into `DIStockPage`. "View all history" opens `DIHistoryPage`.
  - *Document Types* grid: 2, 3 or 4 columns by width. Tapping a type calls `DIProvider.openDocType` and pushes `DIDetailPage`.
  - Pull-to-refresh reloads the types and the local progress.
- **`DIDetailPage`** (title "Documents"): summary card (type label and code, record count, page x/y, sort chip, active search chip), a *Find Document* card with a search bar and a **Scan** button, then a paged card list (`DIListSection`) with Customer Code/Name, Supplier Code/Name, Status and Document Date per card. Tapping a card opens `DIStockPage`. Leaving the page resets the provider to the type list (`backToDocTypes`).
- **`DIStockPage`** ("Stock Detail Verification"):
  - Header card: document number, customer or supplier name, doc type, type label, status, date, reference no, customer and supplier codes and names, remarks.
  - *Stock Row Progress* card: checked x of y rows and a percentage bar.
  - Search bar (filters rows locally by stock code or description) with a **Scan** button.
  - One row per line: checkbox, stock code (struck through when ticked), description, chips for Qty, Basket, Bin/Shelf, Location, a per-row scan button and a remark toggle.
  - App-bar menu: Check all, Uncheck all, Clear remarks.
- **`DIHistoryPage`**: today's saved documents grouped by doc type, with a search box (document no, customer, supplier, type label or code), a summary card, swipe-left to delete one entry, and a clear-all button with a confirmation dialog. Tapping an entry pops it back to `DIHomePage`, which resumes it.
- **`DIBarcodePage`**: the feature's own camera scanner (see [Scanning](#scanning)).

## State

`DIProvider` extends the shared `PagedListProvider<DocumentInformationItem>` and is registered in `main.dart`'s `MultiProvider` (created lazily, then `initialize()` fetches the first page).

| Field | Meaning |
| --- | --- |
| `_isViewingDocInfo` | `false` = the item list holds document **types**; `true` = it holds **documents** of `_selectedDocType`. One list is reused for both. |
| `_selectedDocType`, `_selectedDocTypeLabel` | Set by `openDocType`, cleared by `backToDocTypes`. Also used by `DIStockPage` to key saved progress. |
| `_currentTabIndex` | 0 Search, 1 Recent, 2 Details, 3 History. Only 0 is reachable (see gotchas). |
| `query` | Starts at page 1, size 10, `sortBy: Label`. `openDocType` switches to `search = docType`, `sortBy: DocumentNo` descending, filters cleared. |

`DIStockPage` keeps its own widget state: the loaded lines, `_checkedMap` and `_remarksMap` keyed by **row index as a string** ("0", "1", …), the expanded-remark set and a highlighted row.

## API calls

All calls go through `BaseApiService` with the `AccessToken`/`RefreshToken` headers. The backend `UtilityController` sits behind the token middleware like every non-`Auth` route.

| Mobile method | Route | Sent | Returned and used |
| --- | --- | --- | --- |
| `DIService.fetchSearch` | `GET /api/Utility/GetDocTypes` | nothing | Array of `{ Value, Label }` built from the backend `DocType` enum and its `[Description]`. The app filters and pages this list **client-side** (page size 10). |
| `DIService.fetchDocInfo` | `GET /api/Utility/GetDocInfo` | `Search` = type code (required), `page`, `pageSize`, `sortAscending`, `sortBy`, optional `filter1` (typed or scanned text) | Paged `DocumentInfo`: `DocumentNo`, `CustomerCode`, `CustomerName`, `SupplierCode`, `SupplierName`. |
| `DIService.fetchDocInfoDetail` | `GET /api/Utility/GetDocInfoDetail` | `Search` = type code, `filter1` = document no (both required; the app returns its own 400 without calling the server if either is blank) | List of `DocumentNo`, `StockCode`, `Description`, `Quantity`, `Basket`, `BinShelfNo`, `Location`. Rows with neither a document no nor a stock code are dropped. |
| `DIService.fetchRecent`, `fetchHistory` | none | | Stubs that return an empty page with message "Document Information API is not implemented yet." |

### Backend behaviour the screens depend on

Type codes accepted by `UtilityService.ParseDocType` (case-insensitive), with the tables each reads:

| Code | Label | Header source (`GetDocInfo`) | Line source (`GetDocInfoDetail`) |
| --- | --- | --- | --- |
| `SO` | Sales Order | `SO_Tran_Main` | `so_Tran_Detail` |
| `DO` | Delivery Order | `AR_DO_Main_Tbl` | `ar_DO_detail_tbl` |
| `INV` | Invoice | `AR_Invoice_Main` **plus** posted `AR_Invoice_Main_Hist` (live row wins) | `ar_invoice_Detail`, falling back to `AR_Invoice_Detail_Hist` only when the live table has no rows; `Basket` joined from the picking detail via the line's `Pick No` |
| `REC` | Stock Receive | `SC_Tran_Main` where transaction type `REC` | `sc_tran_detail` |
| `TRF` | Stock Transfer | `SC_Tran_Main` where transaction type `TRF` | `sc_tran_detail` |
| `POREC` | PO Receive | `Po_batch_Receive_Main` (supplier columns only) | `Po_batch_Receive_Detail` |
| `PICK` | Picking | `AR_PICKING_Main_tbl` where `option NOT IN ('T','X','')`, ordered by first create date | `AR_PICKING_Detail_tbl` (the only type with a real `Basket`) |
| `PIR` | Purchase Invoice | `AR_DRE_Main_tbl` | `View_AR_DRE_Tran` |

- `GetDocInfo` builds a `COUNT(*)` query and an `OFFSET … FETCH` page. `filter1` becomes `[Document No] LIKE %keyword%`; nothing else is searched. Order is fixed per type (document date then number, descending); the request's `sortBy`/`sortAscending` are ignored. Page size is clamped to 1–1000 by `PagedQueryDto`.
- An unknown or blank type returns `400` "Document type (Search) is required." or "Invalid document type: '…'". A blank `filter1` on the detail route returns `400` "Document No is required."
- Both routes URL-decode `Search`/`filter1` a second time (`Uri.UnescapeDataString`) before binding them as SQL parameters.

## Local storage

Progress lives in **SharedPreferences**, not SQLite, under the key `document_information_history`: a string list of JSON `DocumentInformationHistoryItem`s.

| Field | Notes |
| --- | --- |
| `docType`, `docTypeLabel`, `documentNo` | `docType` + `documentNo` is the identity; saving replaces an existing entry and moves it to the top. |
| `customerName`, `supplierName`, `documentDate` | Copied from the list card when the document was opened. |
| `accessedAt` | Set to now on every save. |
| `totalItems`, `checkedItems` | Line counts at save time. |
| `checkedMap`, `remarks` | Keyed by row index. |
| `status` | `in_progress` or `completed`; recalculated on save as completed when `checkedItems >= totalItems > 0`. |

Rules:

- `DIStockPage` saves after loading lines and after every tick, check-all, remark keystroke or clear.
- **Expiry**: `getHistories()` drops every entry whose `accessedAt` is before local midnight and rewrites the list. Progress therefore lasts until the end of the day it was last touched. The clear-all dialog says so ("all document progress saved today").
- On reopen, ticks and remarks are restored by row index; rows with a remark open with the remark box expanded.

## Offline behaviour

- Listing types, listing documents and opening lines all need the server. A failed type load shows an error card with Retry; a failed line load shows "Failed to Load Stock Rows" with Retry.
- Ticks and remarks are saved locally even when offline, but a document cannot be reopened offline because resuming re-fetches the lines.
- Nothing is queued for upload. Document Information has no pending-work concept and never writes to the tenant database.

## Scanning

DI does not use the shared `ScannerPage`. `DIBarcodePage` embeds the shared `BarcodeScanner` widget from [[warehouse-mobile Feature - Scanner|the scanner feature]] (since 2026-10; it replaced a `qr_code_scanner_plus` view) with the DI accent colour, no capture sound, and a frame that turns green or red after each scan. It stays open after a scan and takes an `onValidate` callback:

- valid scan: green banner "Match", success beep (`Scan.mp3`), pops with the code after 500 ms;
- invalid scan: red banner "Not Match", warning beep (`Warning2.mp3`), banner clears after 2 seconds and scanning continues.

| Where | Validation | Result |
| --- | --- | --- |
| `DIDetailPage` **Scan** | any non-empty code | Written to the search box and sent as `filter1`, so the list narrows to document numbers **containing** the scanned text. |
| `DIStockPage` search-bar **Scan** | code equals some line's stock code (trimmed, case-insensitive) | Clears the text filter, scrolls to the first matching row and highlights it amber for 2 seconds. Does **not** tick the row. |
| `DIStockPage` row scan button | code equals **that** row's stock code | Ticks the row. |

There is no hardware-scanner handler in this feature. A keyboard-wedge scanner works only when a search field has focus; on `DIDetailPage` the Enter key submits the search immediately, otherwise typing is debounced by 350 ms. See [[warehouse-mobile Feature - Scanner]].

## Validation and edge cases

- `openDocType` throws "Document type is missing." for a type card without a code; the home page shows it as a snackbar.
- Stock-code matching is exact on the stock code. A product barcode that differs from the stock code never matches; DI has no barcode lookup.
- A scanned code that matches a row hidden by the current text filter shows "is filtered out by your search."; one that matches nothing shows "not found in this document."
- `GetDocInfoDetail` sometimes answered with the type list in a misrouted deployment. The service detects a response where every row has `Value` and `Label` but no `StockCode`, and fails with "GetDocInfoDetail returned document types instead of stock rows. Please verify backend route mapping/deployment for this environment."
- Quantities are shown as integers when whole, otherwise as decimals; blanks show `-`.

## Gotchas and known issues

- **Date, status, reference and remarks are always `-` on cards and the header.** The backend `DocumentInfo` model maps only document number and the four customer/supplier fields; the SQL selects `[document date]` but no property receives it. The mobile model reads `DocumentDate`, `Status`, `ReferenceNo` and `Remarks`, which never arrive.
- **Search scope mismatch.** The search hint says "Search document no, customer or supplier"; the server matches `filter1` against the document number only.
- **Sort chips mislead.** The page shows "Sort: DocumentNo / Desc", but the server ignores the sort parameters and orders by document date (picking: first create date).
- **Scroll-to-scanned row is off by five.** `_headerItemCount` returns 8 when interactive sections show, but the list has only 3 header widgets (the mode banner is commented out). The scroll target lands five rows past the match or beyond the end of the list; the amber highlight still marks the right row.
- **Progress keyed by row index.** If the server returns lines in a different order (none of the detail queries has `ORDER BY`), restored ticks attach to the wrong lines.
- **Dead navigation.** `DIBottomNavBar` (Search/Recent/Details/History) and `DIQueryActions` (filter dialog for type code/description) are not used anywhere. `DIScaffold` ignores its `onNavigate` argument, so tabs 1–3 and the stubbed `fetchRecent`/`fetchHistory` are unreachable.
- `REC` and `TRF` lines both read `sc_tran_detail` by document number without a transaction-type filter. If the two types ever share a number, lines would mix.
- The `INV` basket join matches picking lines by stock code within the linked pick; a stock on two picking lines of that pick would duplicate the invoice line.
- `PICK` lists exclude taken (`T`), no-stock (`X`) and blank options, so a document currently being picked on another device is not visible here.

## Open questions

- Is the tick-and-remark checklist meant to stay device-only, or should it become a server record (for example a verification log)? Nothing in either repo stores it.
- Should `GetDocInfo` return document date and status, and search customer/supplier names as the mobile hint promises?
- Were the Recent/History tabs and the filter dialog abandoned, or waiting for backend routes?

## Source

- [document_information/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/document_information) · [di_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/servcies/di_service.dart) · [di_history_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/servcies/di_history_service.dart) · [di_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/providers/di_provider.dart)
- [di_main_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/presentation/pages/di_main_page.dart) · [di_detail_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/presentation/pages/di_detail_page.dart) · [di_stock_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/presentation/pages/di_stock_page.dart) · [di_history_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/presentation/pages/di_history_page.dart) · [di_barcode_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/presentation/pages/di_barcode_page.dart)
- [document_information_history_item.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/document_information/models/document_information_history_item.dart) · [paged_query.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/models/paged_query.dart)
- Backend: [UtilityController.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/UtilityController.cs) · [UtilityService.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/UtilityService/UtilityService.cs) · [DocumentInfo.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Models/DocumentInfo.cs) · [DocumentType.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Enums/DocumentType.cs)

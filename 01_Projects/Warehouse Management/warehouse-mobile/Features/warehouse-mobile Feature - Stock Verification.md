---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, mobile, feature, stock-verification]
status: active
---

# warehouse-mobile Feature - Stock Verification

Stock Verification (module code `WMA-SV`, prefix `SV`) checks that the goods packed for an invoice or picking document match what the document bills. The operator picks or scans a source document, the app downloads its lines as **expected quantities**, the operator scans or types what is actually in the box, and the app compares the two line by line. Everything is built and edited in local SQLite; one upload sends header, checked lines and the comparison to the backend, which stores them as a new `PACKCHK` document. Several related documents for the same customer can be grouped into one task. Saving a verification also claims the Progress Tracker `CHECK` stage for the source document.

Related: [[warehouse-mobile]] · [[Warehouse Management]] · [[warehouse-api Module - Stock Verification]] · [[warehouse-mobile Feature - Progress Tracker]] · [[warehouse-mobile Feature - Utility]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Picking and Returns]] · [[warehouse-mobile - Architecture]] · [[Warehouse Management - Core Workflows]] · [[Warehouse Management - Integration Gaps]]

Last checked against source: 2026-11-17 (mobile `15d7a74`, backend `f0db4dd`)

## What it does

| Use case | Where | Server call |
| --- | --- | --- |
| Create a verification from a transaction type and reference number | `SVCreateForm` | `GET /Utility/GetDocInfoDetail`, `GET /StockVerification/get-related-doc-main`, `PUT /StockVerification/start-check` |
| Create a verification by scanning a document barcode | `SVScannerPage` | same as above |
| Group related invoices and pickings of the same customer into one task | Related-documents sheet | `get-related-doc-main` |
| Add or edit a checked line (stock, description, quantity, bin) | `SVDetailFormPage` | Utility stock and bin lookups only |
| Quick-scan: each scan adds +1 to a stock line | `SVDetailTab` | none (local) |
| Auto-fill checked lines from the expected lines | `SVCompareTab` | none (local) |
| Upload one, one group, or every local verification | My Verifications, Grouped Documents | `POST /StockVerification/upload`, `POST /StockVerification/batch-upload` |
| Delete a local verification or group | My Verifications, Grouped Documents | `PUT /ProgressTracker/cancel` (CHECK release) |
| Browse uploaded verifications and open their detail and compare | `SVVerificationHistoryPage`, `SVDetailPage` (read-only) | `GET /StockVerification/history`, `GET /StockVerification/detail-compare-by-docNo` |

Any operator whose account carries the `WMA-SV` module sees the tile; the app applies no further role check. See [[warehouse-mobile Feature - Dashboard]] for module gating.

## Screens

Routes are registered in [route_config.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/constants/route_config.dart). Every SV page uses `SVScaffold` with a three-tab bottom bar: **My Verifications**, **Scanner**, **Verification History**.

| Screen | Route | Purpose |
| --- | --- | --- |
| `SVMyVerificationsPage` | `/sv/my-verifications` | Module home. Lists local verifications from SQLite; grouped ones collapse into one "Grouped Verification" card showing the first three document numbers, a **Suggested Start** (first member whose compare status is not Completed) and the combined task status. Per-card Upload, Delete, View. Local search on document number and customer name (300 ms debounce). Sort sheet: newest/earliest added, document number A–Z/Z–A, document date newest/oldest. **Add New** opens the create form. **Upload All (n)** uploads every local verification. |
| `SVCreateForm` | `/sv/create` | Pick a transaction type (`TransactionTypeDropdown`) and a reference number (`ReferenceOptionDropdown`), see a summary card (customer and supplier code/name, date = today). Selecting a reference immediately checks for related documents; if more than one comes back, the grouping sheet opens. **Save Record** creates one verification, or a grouped set. |
| Related-documents sheet | `SVRelatedDocsGroupSheet` | Checkbox list grouped by transaction type, labelled with source ("Current Invoice", "Related Invoice", "Related Picking") and customer name. The current document is always ticked and cannot be unticked. **Do Not Group** returns only the current document. |
| `SVScannerPage` | `/sv/scanner` | Barcode-only scanner (no mode switching). Parses a document payload, resolves type and reference through Utility lookups, offers grouping, creates the verification, then opens the detail page on the **Compare** tab. A duplicate opens the existing local verification instead. |
| `SVGroupedDocumentsPage` | `/sv/grouped-documents` (args: `groupId`, fallback document numbers) | One group's members as "Step n of N" cards with a **Start First** chip on the recommended member and per-member matched progress ("3/5 item(s) completed"). Upload Group, Delete Group, per-member Upload and Delete. Deleting a member or the group first offers **Upload Instead**. |
| `SVDetailPage` | `/sv-detail` (args: `documentNo`, `initialTabIndex`, `loadFromHistoryApi`) | Header card (collapses on scroll) plus two tabs: **In Progress** (`SVDetailTab`, checked lines) and **Compare** (`SVCompareTab`). With `loadFromHistoryApi` it is read-only and loads from the server. |
| `SVDetailFormPage` | pushed from the In Progress tab | Add or edit a checked line. Stock code field with type-ahead and scanner, description, quantity, bin/shelf dropdown with scanner. |
| `SVVerificationHistoryPage` | `/sv/history` | Paged server list of uploaded verifications with server-side search. Each card shows the **reference number** (first populated of SO, DO, Inv, GR, Pick, Pick Return No) because the server replaced the document number with a `PACKCHK` number. Tapping opens `SVDetailPage` read-only. |

## State

| Provider | Kind | Holds |
| --- | --- | --- |
| `SVProvider` | `ChangeNotifierProxyProvider<UtilityProvider, SVProvider>` in [main.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/main.dart) | Local main, detail, compare and combined records; `viewState` and `errorMessage`; current keyword and sort; a per-document compare-summary cache; `progressTrackerWarnings`. Uses `UtilityProvider` to load transaction types, reference options and document lines. The proxy's `update` keeps the previous instance, so the `UtilityProvider` captured at creation is reused for the app's life. |
| `SVHistoryProvider` | `PagedListProvider<SCPackingMain>` | Server history pages; initial sort `documentDate` descending. |

Repositories (GetIt lazy singletons, [injection_container.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/injection_container.dart)): `SCPackingMainRepository` (SQLite plus all remote calls), `SCPackingDetailRepository`, `SCPackingCompareRepository`. All three extend `GenericRepository<T>`.

## API calls

All calls go through `SVService` (`BaseApiService`, `AccessToken`/`RefreshToken` headers, 30 s timeout) unless noted. Paths are relative to the API base `/api`.

| Method | Route | Sent | Used for | Response handling |
| --- | --- | --- | --- | --- |
| GET | `/StockVerification/get-related-doc-main` | `Search` = transaction type (PK, PICKING, PICK LIST normalised to `PICK`), `filter1` = document number, `page=1`, `pageSize=100` | Related-document discovery | Paged list holding one object with `currentInvoice`, `invoiceList`, `pickingList`. Each entry's main is read from `invoiceMains`, `pickingMains`, `documentMain` or `main`. A missing type is inferred: source "picking" or prefix `PK`/`PICK` → `PICK`; "invoice" or prefix `INV` → `INV`. Empty data → current document only. `success=false` throws. |
| PUT | `/StockVerification/start-check` | The `SCPackingMain` header JSON with every `transactionType` key removed | Claim Progress Tracker `CHECK` after Save Record | Failure only adds a warning snackbar ("Progress Tracker: CHECK not started"). The API skips untracked documents silently. |
| POST | `/StockVerification/upload` | One `SCPackingCombine`: `documentNo`, `scPackingMain`, `scPackingDetail[]`, `scPackingCompare[]` | Upload one verification, or a one-member group | `success=false` throws and the local copy stays. Success deletes the local main, detail and compare rows. The returned message is not shown, so the app never learns the `PACKCHK` number. |
| POST | `/StockVerification/batch-upload` | Array of `SCPackingCombine` | Upload a group (2+ members) or **Upload All** | As above; all members are deleted locally only when the whole call succeeds. |
| GET | `/StockVerification/history` | Paged query (`page`, `pageSize`, `search`, `sortBy=documentDate`, `sortAscending=false`) | History list | `PagedResponse<SCPackingMain>`. |
| GET | `/StockVerification/detail-compare-by-docNo` | `search` = document number, `page=1`, `pageSize=1000` | Read-only detail page | Paged list wrapping one combine; the app picks the item whose `documentNo` matches, otherwise the first. |
| PUT | `/ProgressTracker/cancel` (via `PTRepository`) | `documentNo`, `transactionType` (the source type stored locally), `stage=CHECK`, `confirmTakeOver=false` | Release `CHECK` when a local verification is deleted | Failure only warns ("Progress Tracker: CHECK not released"). Skipped when the local record has no transaction type. |
| POST | `/StockVerification/check-status` | `[{ documentNo, transactionType }]` | Before creating, and to mark related documents | Any document whose CHECK stage is already complete is refused: "X has already completed the Check stage (by Y at Z)." Related-document lists show those entries as done. |
| GET | `/StockVerification/reference-options` | `search` = type, `filter1` = keyword | Reference-number dropdown in the create form | Like `GetDocInfo`, plus a `checkCompleted` flag per document. Always fetched fresh, never cached. |
| PUT | `/StockVerification/release` | `SCPackingMain` header | Release records taken under the removed "take from server" flow (`isAssigned`) | **No such route in the API: always `404`.** |
| GET | `/Utility/GetDocTypes`, `/Utility/GetDocInfo`, `/Utility/GetDocInfoDetail` (via `UtilityProvider`) | Detail: `search` = transaction type, `filter1` = document number, `pageSize=500` | Transaction-type and reference dropdowns; expected lines | See [[warehouse-mobile Feature - Utility]] and [[warehouse-api Module - Utility Lookups]]. |
| GET | `/Utility/getStockInfoBinControl`, `/Utility/getStock/{code}`, `/Utility/getAllBinShelf` | Stock and bin lookups | Line form type-ahead, validation, bin dropdown | Shared Utility widgets. |

Upload payload preparation (`_toUploadPayload`):

- Every `transactionType`/`TransactionType` key is stripped from header, lines and compare rows, so the server falls back to its default `PACKCHK` for all three tables.
- `Line` is converted from the local `double` to an integer.
- Blank bin numbers become `''`; a blank `PickBy` on a line or compare row is filled with the signed-in user's `userName`.
- Header JSON keys follow the backend casing quirks: `picNo` (pick number), `firstCreateUserID`, `inpuT_DEVICE` (always `M`). `groupId` and `groupOrder` are also sent.

## Local storage

Tables are created by [DatabaseHelper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/database/database_helper.dart) in `warehouse.db` (schema version 11). The `group_id` and `group_order` columns arrived in the v2 migration. None of the three tables has a unique index; uniqueness is enforced in code.

| Table | Columns | Key used by code |
| --- | --- | --- |
| `SC_Packing_Main` | `id`, `document_no`, `transaction_type` (source document type, e.g. `INV`, `PICK`), `document_date`, `issue_by`, `so_no`, `do_no`, `inv_no`, `gr_no`, `pick_no`, `pick_return_no`, `customer`, `customer_name`, `issue_name`, `first_create_user_id`, `input_device`, `supplier_code`, `supplier_name`, `group_id`, `group_order` | `document_no` |
| `SC_Packing_Detail` (checked lines) | `id`, `document_no`, `transaction_type`, `line` (REAL), `stock_code`, `quantity`, `particular`, `bin_no`, `pick_by` | `document_no` + `line` |
| `SC_Packing_Compare` (expected vs checked) | `id`, `document_no`, `transaction_type`, `line` (INTEGER), `stock_code`, `particular`, `bin_no`, `basket`, `bill_qty`, `pack_qty`, `diff_qty`, `status`, `pick_by` | `document_no` |

The local `document_no` is the **source document number** (the invoice or pick number). The server replaces it on upload.

## Creating a verification

`SVProvider.createVerification` ([source](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_verification/providers/sv_provider.dart)):

1. Requires a transaction type and reference number. Normalises `PK`, `PICKING`, `PICK LIST` and `PICKLIST` to `PICK`.
2. Refuses if any local main already has that document number: "Verification X already exists locally." Since 2026-10 it also asks the server (`check-status`) and refuses a document whose Progress Tracker CHECK stage is already complete. A document not on the tracker, or on a site with the TV display off, can still be verified and uploaded more than once.
3. Loads the document's lines through `UtilityProvider.loadDocumentInfoDetails` (`GetDocInfoDetail`, up to 500 rows).
4. Builds one compare row per line that has a stock code or document number: `bill_qty` = line quantity, `pack_qty` = 0, status `Not Check`, plus description, bin and basket. No lines → "No document detail rows were returned for X."
5. Builds the header. The reference number is copied into the field that matches the type: `SO`/`SALES ORDER` → `so_no`, `DO`/`DELIVERY ORDER` → `do_no`, `INV`/`INVOICE` → `inv_no`, `REC`/`GR`/`GOODS RECEIPT` → `gr_no`, `PK`/`PICK`/`PICK LIST`/`PICKING` → `pick_no`, `PICK RETURN`/`PICKRETURN`/`PICK RETURN NOTE`/`PICKRTN` → `pick_return_no`. `issue_by` comes from the signed-in user's `issueBy`.
6. Inserts header and compare rows in one SQLite transaction. No detail rows exist yet.
7. Calls `start-check` (best effort), then reloads the list.

**Grouped creation** (`createGroupedVerifications`) runs the steps above per selected document, all sharing a `group_id` of `SVG<microseconds><first two document numbers, alphanumerics only>` and a `group_order` of 1..n. For each document it tries a list of candidate types in order (normalised type, raw type, `PICK`/`PK` for pickings, `INV` for invoices, then the form's type). It moves to the next candidate only when the error is "no detail rows" or a Utility load failure. An "already exists locally" error counts as **skipped**. The result reports created, skipped and failed counts; the form treats "nothing created and nothing skipped" as an error.

**Related documents** come from the backend: the current invoice (live table first, posted history as fallback), other invoices of the same customer dated from the day before the invoice date to the end of that date (live and posted, live wins), and pickings of the same customer in that window that are not option `K` or `X` and have no invoice number yet. The backend throws `404 Invoice not found` when the scanned document is not an invoice. The form then warns "Unable to check related documents now. Continuing with a single task." and saves a single verification. See [[warehouse-api Module - Stock Verification]].

## Checked lines and the compare logic

- **Add or edit a line** (`saveSCPackingDetail`, `updateSCPackingDetail`): stock codes are matched case-insensitively after trimming. Adding a stock that already has a line **merges** into it (quantities add; incoming description, bin and type win). Editing a line to a stock code held by another line merges the two and deletes the edited one. `pick_by` defaults to the signed-in `userName`. A new line number is `MAX(line)+1`.
- **Quick scan +1** (`quickAddFromScan`): a scan adds 1 to an existing line for that stock. With no line yet, it creates one only if the stock appears in the compare rows with `bill_qty > 0`; otherwise "Stock code not found in document." Blank codes and codes wrapped in quotes are cleaned first.
- **Auto fill** (`autoFillSCPackingDetailsFromCompare`): after a confirm dialog, **deletes all checked lines** and recreates one per compare row with a stock code and `bill_qty > 0`, quantity = `bill_qty`. Disabled in history mode.
- **Delete a line** removes it and re-syncs the compare.
- **Re-sync** (`_syncCompareRecordsForDocument`, run after every change and on every detail load) rebuilds the compare rows from scratch:
  - expected rows are grouped by stock code; `bill_qty` = sum of the group; `pack_qty` = sum of checked quantities for that stock;
  - a stock that is checked but not on the document becomes a `Wrong Stock` row with `bill_qty = 0`;
  - previously generated `Wrong Stock` rows (bill 0) are dropped first, and rows where both quantities are 0 disappear;
  - lines are renumbered 1..n;
  - duplicate checked lines for the same stock are first merged into the lowest line number.

| Condition (bill vs pack, epsilon 0.000001) | Status |
| --- | --- |
| bill 0, pack > 0 | `Wrong Stock` |
| bill > 0, pack 0 | `Not Check` |
| pack = bill | `Completed` |
| pack > bill | `Over Supply` |
| pack < bill | `Partial Supply` |

`diff_qty` is always `|bill − pack|`, so it does not say whether the difference is over or short; the status does.

**Document summary** (`SCPackingCompareSummary`): document items = rows with `bill_qty > 0`. Overall status priority: no rows → `No Compare`; every document item Completed and no issues → `Completed`; else the first of `Wrong Stock`, `Partial Supply`, `Over Supply`, `Not Check`; else `In Progress`. Group cards sum member summaries.

## Upload

| Action | Provider method | Endpoint |
| --- | --- | --- |
| Single card Upload (with confirm) | `uploadVerification` | `upload` |
| Group Upload | `uploadGroupedVerifications` | `upload` for one member, `batch-upload` for more |
| Upload All | `batchUploadVerification` (every local main) | `batch-upload`, even for a single record |

Each request is rebuilt from SQLite immediately before sending. Local rows are deleted in one transaction only after `success=true`. The upload never calls the Progress Tracker: the commit message of `177d182` states the backend's upload flow completes `CHECK`.

There is **no completeness gate**: a verification with `Not Check`, `Partial Supply` or `Wrong Stock` rows uploads exactly as it stands.

## Offline and pending behaviour

- Creation needs the network (lines come from `GetDocInfoDetail`); related-document lookup and `start-check` failures do not block it.
- Once created, all checked-line editing, quick scan, auto fill and compare work offline against SQLite.
- Local verifications survive restarts and stay until uploaded or deleted. There is no background sync; uploading is always a user action.
- A failed upload leaves the local data intact for retry.

## Scanning

- **Document scan** (camera on `SVScannerPage`, or since 2026-11 a handheld trigger scan on My Verifications and the detail page). Both feed `sv_document_scan_import.dart`, which parses the payload, offers related documents to group, creates the task or tasks, and opens the result. A scan of a document that already exists locally opens it. Accepted payloads:
  - a URI or query string;
  - JSON;
  - inline `key:value`/`key=value` pairs;
  - a pair delimited by `|`, `,`, `;` or a newline, or exactly two whitespace-separated tokens.

  Type keys: `search`, `transactiontype`, `transaction_type`, `doctype`, `doc_type`, `type`. Number keys: `filter1`, `recno`, `rec_no`, `documentno`, `document_no`, `docno`, `document`, `doc`. A payload without both values returns to My Verifications with "Invalid scan format. Include transaction type (Search) and document number (filter1)."
- **Line form**: the stock code and bin/shelf fields have their own scanner buttons (`StockTextField`, `BinShelfDropdown`); a scanned stock fills the description and a default bin from the Utility lookup.
- **OCR** (redesigned 2026-10 around stock-code spellings): text scans go through the selection sheet described in [[warehouse-mobile Feature - Scanner#Text (OCR) behaviour]], and the result is matched against the document's stock codes.
- **Quick scan +1** (`ScannerPage` with camera/text switching, `popAfterScan: false`): scans are queued and applied one at a time; a refused scan plays the warning sound (`457c60d`). On exit a snackbar reports added and ignored counts.

See [[warehouse-mobile Feature - Scanner]] for the shared scanner.

## Validation and edge cases

- Line form: description required; quantity must be > 0; bin/shelf required; save waits for stock-code validation to finish.
- Upload, delete and Upload All always ask for confirmation. Cards are disabled while busy.
- Duplicate document: the create form reports the error; the scanner opens the existing local verification on the Compare tab.
- Grouped Documents page falls back to the passed document numbers when the stored group has one member or fewer.
- Local lookups use `document_no LIKE ?` with no wildcards, so matching is case-insensitive for ASCII.

## Gotchas and known issues

- `start-check`, `check-status`, `reference-options` and `ProgressTracker/cancel` all exist in API `f0db4dd`, and upload completes CHECK on the server (`CheckProgressService.EndOnUploadAsync`). They were missing only from the stale checkout read on 2026-11-16. The legacy `release` call is the remaining dead route. See [[Warehouse Management - Integration Gaps]].
- **Claim and release address different keys.** Start sends the header and expects the server to resolve the tracker row from the reference fields; cancel sends the local `document_no` plus the source `transaction_type`. If the server resolves the two differently, a released CHECK stays locked.
- **The `PACKCHK` number never reaches the device.** The backend's success message is built before the running number is assigned, and the app discards it anyway. Users find uploads in History by reference number.
- **History search** on the backend matches document number, transaction type, SO No, DO No, customer code/name and supplier name, but **not** Inv No, GR No or Pick No. Searching history for an invoice or pick number therefore misses most verifications.
- **Read-only detail can mix documents.** `detail-compare-by-docNo` filters lines and compare rows with a `contains` match across several columns, so `PACKCHK001` also returns rows of `PACKCHK0010`. The app takes the returned lists as they are.
- **Batch upload is not atomic on the server.** `batch-upload` calls `SaveChanges` after each document. If a later document fails, earlier ones are already stored while the app keeps all of them locally, so a retry uploads duplicates under new numbers.
- `groupId` and `groupOrder` are sent but the backend `SCPackingMain` has no such columns, so grouping exists only on the device.
- History shows every user's verifications: the backend filters by `IssueBy` only when `filter1` is set, and the app never sets it.
- `SVProvider` holds a field comment saying "a refused PACK claim only warns"; since `177d182` the stage is `CHECK`.
- The backend's `search-invoice` and `invite-user-notification-by-email` actions are not called anywhere in the app. The app does not print from this feature.

## Open questions

- Should a verification with unchecked or wrong-stock rows be uploadable?
- Should the app block re-verifying a document that already has an uploaded `PACKCHK`?
- Is the email invite (backend `invite-user-notification-by-email`, MQTT topics) meant to be wired into the app, for example for a TV display?

## Source

- [stock_verification feature](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/stock_verification)
- [sv_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_verification/providers/sv_provider.dart)
- [sv_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_verification/services/sv_service.dart)
- [sv_scanner_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_verification/presentation/pages/sv_scanner_page.dart)
- [sv_related_doc_main.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_verification/models/sv_related_doc_main.dart)
- [sc_packing_compare_summary.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_verification/models/sc_packing_compare_summary.dart)
- Backend: [StockVerificationController.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/StockVerificationController.cs) · [StockVerificationService.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockVerificationService/StockVerificationService.cs) · [SCPackingMainRepository.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCPackingMainRepository/SCPackingMainRepository.cs)

---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, mobile, feature, stock-verification]
status: active
---

# warehouse-mobile Feature - Stock Verification

Stock Verification (module code `WMA-SV`, prefix `SV`) checks that the goods packed for an invoice or picking document match what the document bills. The operator picks or scans a source document, the app downloads its lines as **expected quantities**, and the operator counts each stock line by scanning (+1 per scan) or typing a total on a keypad. The app compares counted against expected line by line. Everything is built and edited in local SQLite; before upload the operator reviews the saved counts, and one upload sends header, counted lines and the comparison to the backend, which stores them as a new `PACKCHK` document. Related documents for the same customer can be grouped into one task, if the operator turns that on in Settings. Saving a verification also claims the Progress Tracker `CHECK` stage for the source document.

Related: [[warehouse-mobile]] · [[Warehouse Management]] · [[warehouse-api Module - Stock Verification]] · [[warehouse-mobile Feature - Progress Tracker]] · [[warehouse-mobile Feature - Utility]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Picking and Returns]] · [[warehouse-mobile - Architecture]] · [[Warehouse Management - Core Workflows]] · [[Warehouse Management - Integration Gaps]]

Last checked against source: 2026-12-08 (mobile `2bff1be`, backend `572bd7c`)

## What it does

| Use case | Where | Server call |
| --- | --- | --- |
| Create a verification from a transaction type and reference number | `SVCreateForm` | `GET /StockVerification/reference-options`, `POST /StockVerification/check-status`, `GET /Utility/GetDocInfoDetail`, `PUT /StockVerification/start-check` |
| Create a verification by scanning a document barcode (camera, or a handheld trigger scan on the home list) | `SVScannerPage`, `SVMyVerificationsPage` | same as above |
| Group related invoices and pickings of the same customer into one task (off by default) | Related-documents sheet | `GET /StockVerification/get-related-doc-main` |
| Count a stock line: Quick Scan +1, keypad total, or the Add Detail form | `SVCountList` on `SVDetailPage` | Utility stock and bin lookups only |
| Review saved counts when leaving the detail page or before an upload | `SVFeedback.review` | none (local) |
| Upload one, one group, or every local verification | Home list, Grouped Documents | `POST /StockVerification/upload`, `POST /StockVerification/batch-upload` |
| Delete a local verification or group | Home list, Grouped Documents | `PUT /ProgressTracker/cancel` (CHECK release) |
| Browse uploaded verifications by date, open one read-only | `SVVerificationHistoryPage`, `SVDetailPage` | `GET /StockVerification/history`, `GET /StockVerification/detail-compare-by-docNo` |

Any operator whose account carries the `WMA-SV` module sees the tile; the app applies no further role check. See [[warehouse-mobile Feature - Dashboard]] for module gating.

## Screens

Routes are registered in [route_config.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/constants/route_config.dart). The home, scanner and history pages use `SVScaffold` with a three-tab bottom bar: **My Verifications**, **Scanner**, **Verification History**. The detail page hides the bar.

| Screen | Route | Purpose |
| --- | --- | --- |
| `SVMyVerificationsPage` | `/sv/my-verifications` | Module home, one card per **task**: a single verification or a saved group. A header row shows the task count and **Upload All**. Status chips filter the list with counts: All, Pending (pending plus in progress), Needs review, Ready to upload. Search (document number, customer name, 300 ms debounce) starts minimised beside **Sort** and **Add New** and expands on tap; a match on one member keeps its whole saved group. Sort sheet: newest/earliest added, document number A–Z/Z–A, document date newest/oldest. A handheld trigger scan on this page imports a document like the camera does, and a refused scan plays the warning sound. Pull to refresh. |
| `SVTaskCard` | (card) | Title (document number, or "Grouped Verification · n"), customer or supplier name, document date, the source reference when it differs from the document number, and for groups the member numbers. A status badge, "n / m lines matched" with a progress bar, and a breakdown line (Pending lines, Short count, Over count, Wrong Stock). **Start checking** (**Resume checking** once any line is complete) opens the task; **Upload** and **Remove** act on it. |
| `SVCreateForm` | `/sv/create` | Pick a transaction type (`TransactionTypeDropdown`) and a reference number (`ReferenceOptionDropdown`), see a summary card (customer and supplier code/name, date = today). With **Group Related Documents** on, selecting a reference looks up related documents and opens the grouping sheet when more than one comes back; with it off the lookup never runs. **Save Record** is disabled while a lookup is in flight and creates one verification, or a grouped set. |
| Related-documents sheet | `SVRelatedDocsGroupSheet` | Checkbox list grouped by transaction type, labelled with source ("Current Invoice", "Related Invoice", "Related Picking") and customer name. The current document is always ticked and cannot be unticked. Documents whose CHECK stage is complete are greyed out. **Do Not Group** returns only the current document. |
| `SVScannerPage` | `/sv/scanner` | Barcode-only scanner (no mode switching). Parses a document payload, resolves type and reference through Utility lookups, offers grouping (only when the setting is on), creates the verification, then opens the detail page. A duplicate opens the existing local verification instead. |
| `SVGroupedDocumentsPage` | `/sv/grouped-documents` (args: `groupId`, fallback document numbers) | One group's members as "Step n of N" cards with a **Start First** chip on the recommended member (the first whose compare status is not Completed) and per-member matched progress ("3/5 item(s) completed"). Upload Group, Delete Group, per-member Upload and Delete. Deleting a member or the group first offers **Upload Instead**. Uploads go through the same review dialog as the home list. |
| `SVDetailPage` | `/sv-detail` (argument: the document number; `loadFromHistoryApi` and `reviewIssues` are constructor flags) | A header card, then the count list. The card opens **collapsed** with a "Tap to view details" hint; a tap expands it, and scrolling down (or pushing against the end of a short list) collapses it again. The back button, the system back and **Complete Verification** all run the completion review. With `loadFromHistoryApi` it is read-only and loads from the server. |
| `SVDetailFormPage` | pushed by **Add Detail** | Add a counted line. Stock code field with type-ahead and scanner, description, quantity, bin/shelf dropdown with scanner. |
| `SVVerificationHistoryPage` | `/sv/history` | Paged server list of uploaded verifications, five per page, with date chips, server-side search and a sort sheet. See [[#History]]. |

### Count list

`SVCountList` is the one counting screen (the old In Progress and Compare tabs are gone). It lists one row per stock code, merging the document's expected lines with what has been counted:

- Header: "n / m lines done" with a progress bar, over the lines that are on the document.
- Each `SVCountLineCard` shows stock code, description, bin, expected, counted and a status badge: **Pending count**, **Completed**, **Short count**, **Over count**, **Counted** (counted, no expected quantity) or **Stock not in original document**. A line whose compare status is `Wrong Stock`, or that has a count but no expected line, is the last kind. A line with no count at all is Pending; a line explicitly counted as 0 is Short.
- Tap a line to open the **keypad sheet** (`SVQuantitySheet`): enter the counted **total** (it replaces the saved quantity; 0 is allowed), use +1/+5/+10, and see the expected quantity and the live status badge before **Save**. The trash icon removes a counted line after a confirm.
- Bottom actions: **Quick Scan +1**, **Add Detail**, **Complete Verification**. They are disabled while a count action is running or the list is loading.
- On the detail page a handheld trigger scan counts +1 like a Quick Scan barcode and shows "Added X (+1)", or a warning with the refusal reason and the warning sound. Scans are applied one at a time in order.
- Read-only (history): the list is built from the server's compare rows, counted = recorded pack quantity (an untouched `Not Check` row shows as not counted), and there are no count actions or exit review.

## State

| Provider | Kind | Holds |
| --- | --- | --- |
| `SVProvider` | `ChangeNotifierProxyProvider<UtilityProvider, SVProvider>` in [main.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/main.dart) | Local main, detail, compare and combined records; `viewState` and `errorMessage`; current keyword and sort; a per-document compare-summary cache that feeds the home cards and filters; `progressTrackerWarnings`. Uses `UtilityProvider` to load transaction types, reference options and document lines. The proxy's `update` keeps the previous instance, so the `UtilityProvider` captured at creation is reused for the app's life. |
| `SVHistoryProvider` | `PagedListProvider<SCPackingMain>` | Server history pages (five per page); initial sort `documentDate` descending; the pending search text, which any sort, date, page or refresh action also applies. Not loaded at app start: the history page loads Today when it mounts. |
| `AppSettingsProvider` | app-wide | The two Stock Verification switches, see [[#Settings this feature reads]]. |

Repositories (GetIt lazy singletons, [injection_container.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/injection_container.dart)): `SCPackingMainRepository` (SQLite plus all remote calls), `SCPackingDetailRepository`, `SCPackingCompareRepository`. All three extend `GenericRepository<T>`.

## API calls

All calls go through `SVService` (`BaseApiService`, `AccessToken`/`RefreshToken` headers, 30 s timeout) unless noted. Paths are relative to the API base `/api`.

| Method | Route | Sent | Used for | Response handling |
| --- | --- | --- | --- | --- |
| GET | `/StockVerification/get-related-doc-main` | `Search` = transaction type (PK, PICKING, PICK LIST normalised to `PICK`), `filter1` = document number, `page=1`, `pageSize=100` | Related-document discovery | Paged list holding one object with `currentInvoice`, `invoiceList`, `pickingList`. Each entry's main is read from `invoiceMains`, `pickingMains`, `documentMain` or `main`. A missing type is inferred: source "picking" or prefix `PK`/`PICK` → `PICK`; "invoice" or prefix `INV` → `INV`. Empty data → current document only. `success=false` throws. |
| PUT | `/StockVerification/start-check` | The `SCPackingMain` header JSON with every `transactionType` key removed | Claim Progress Tracker `CHECK` after Save Record | Failure only adds a warning snackbar ("Progress Tracker: CHECK not started"). The API skips untracked documents silently. |
| POST | `/StockVerification/upload` | One `SCPackingCombine`: `documentNo`, `scPackingMain`, `scPackingDetail[]`, `scPackingCompare[]` | Upload one verification, or a one-member group | `success=false` throws and the local copy stays. Success deletes the local main, detail and compare rows. The returned message is not shown, so the app never learns the `PACKCHK` number. |
| POST | `/StockVerification/batch-upload` | Array of `SCPackingCombine` | Upload a group (2+ members) or **Upload All** | As above; all members are deleted locally only when the whole call succeeds. |
| GET | `/StockVerification/history` | Paged query (`page`, `pageSize=5`, `search`, `sortBy=documentDate`, `sortAscending`, `fromDate`, `toDate` as ISO-8601 local timestamps) | History list | `PagedResponse<SCPackingMain>`. A page past the end (records removed meanwhile) is refetched at the last page. A failure surfaces as "Unable to load verification history. Please try again." |
| GET | `/StockVerification/detail-compare-by-docNo` | `search` = document number, `page=1`, `pageSize=1000` | Read-only detail page | Paged list wrapping one combine. The app accepts it only if the wrapper's document number matches, the header's number matches, every detail and compare row carries that document number and the header's transaction type, and there is no next page. Otherwise: "Verification document was not found." or "History detail is incomplete or does not match the selected document. Please update the server and try again." |
| PUT | `/ProgressTracker/cancel` (via `PTRepository`) | `documentNo`, `transactionType` (the source type stored locally), `stage=CHECK`, `confirmTakeOver=false` | Release `CHECK` when a local verification is deleted | Failure only warns ("Progress Tracker: CHECK not released"). Skipped when the local record has no transaction type. |
| POST | `/StockVerification/check-status` | `[{ documentNo, transactionType }]` | Before creating, and to mark related documents | Any document whose CHECK stage is already complete is refused: "X has already completed the Check stage (by Y on D)." A failed lookup blocks creation, but only leaves related-document entries unmarked. |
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

Tables are created by [DatabaseHelper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/core/database/database_helper.dart) in `warehouse.db` (schema version 12; the v12 step only adds a picking column, so the three tables below are as they were). The `group_id` and `group_order` columns arrived in the v2 migration. None of the three tables has a unique index; uniqueness is enforced in code.

| Table | Columns | Key used by code |
| --- | --- | --- |
| `SC_Packing_Main` | `id`, `document_no`, `transaction_type` (source document type, e.g. `INV`, `PICK`), `document_date`, `issue_by`, `so_no`, `do_no`, `inv_no`, `gr_no`, `pick_no`, `pick_return_no`, `customer`, `customer_name`, `issue_name`, `first_create_user_id`, `input_device`, `supplier_code`, `supplier_name`, `group_id`, `group_order` | `document_no` |
| `SC_Packing_Detail` (checked lines) | `id`, `document_no`, `transaction_type`, `line` (REAL), `stock_code`, `quantity`, `particular`, `bin_no`, `pick_by` | `document_no` + `line` |
| `SC_Packing_Compare` (expected vs checked) | `id`, `document_no`, `transaction_type`, `line` (INTEGER), `stock_code`, `particular`, `bin_no`, `basket`, `bill_qty`, `pack_qty`, `diff_qty`, `status`, `pick_by` | `document_no` |

The local `document_no` is the **source document number** (the invoice or pick number). The server replaces it on upload.

## Creating a verification

`SVProvider.createVerification` ([source](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/providers/sv_provider.dart)):

1. Requires a transaction type and reference number. Normalises `PK`, `PICKING`, `PICK LIST` and `PICKLIST` to `PICK`.
2. Asks the server (`check-status`) and refuses a document whose CHECK stage is already complete: "X has already completed the Check stage (by Y on D)." It **fails closed**: if the status cannot be fetched, creation stops with "Unable to confirm check status for X." Then refuses if any local main already has that document number: "Verification X already exists locally." A document not on the tracker, or on a site with the TV display off, can still be verified and uploaded more than once.
3. Loads the document's lines through `UtilityProvider.loadDocumentInfoDetails` (`GetDocInfoDetail`, up to 500 rows).
4. Builds one compare row per line that has a stock code or document number: `bill_qty` = line quantity, `pack_qty` = 0, status `Not Check`, plus description, bin and basket. No lines → "No document detail rows were returned for X."
5. Builds the header. The reference number is copied into the field that matches the type: `SO`/`SALES ORDER` → `so_no`, `DO`/`DELIVERY ORDER` → `do_no`, `INV`/`INVOICE` → `inv_no`, `REC`/`GR`/`GOODS RECEIPT` → `gr_no`, `PK`/`PICK`/`PICK LIST`/`PICKING` → `pick_no`, `PICK RETURN`/`PICKRETURN`/`PICK RETURN NOTE`/`PICKRTN` → `pick_return_no`. `issue_by` comes from the signed-in user's `issueBy`.
6. Inserts header and compare rows in one SQLite transaction. No detail rows exist yet.
7. Calls `start-check` (best effort), then reloads the list.

**Grouped creation** (`createGroupedVerifications`) runs the steps above per selected document, all sharing a `group_id` of `SVG<microseconds><first two document numbers, alphanumerics only>` and a `group_order` of 1..n. For each document it tries a list of candidate types in order (normalised type, raw type, `PICK`/`PK` for pickings, `INV` for invoices, then the form's type). It moves to the next candidate only when the error is "no detail rows" or a Utility load failure. An "already exists locally" error counts as **skipped**. A document refused because its CHECK stage is complete is counted as **already checked**. The result reports created, skipped, already-checked and failed counts; the form treats "nothing created and nothing skipped" as an error.

Grouping runs only when **Group Related Documents** is on in Settings. With it off, the create form and the document scan import skip the related-document lookup and make one verification. Groups already saved on the device still show as groups.

**Related documents** (setting on) come from the backend: the current invoice (live table first, posted history as fallback), other invoices of the same customer dated from the day before the invoice date to the end of that date (live and posted, live wins), and pickings of the same customer in that window that are not option `K` or `X` and have no invoice number yet. The backend throws `404 Invoice not found` when the scanned document is not an invoice. The form then warns "Unable to check related documents now. Continuing with a single task." and saves a single verification. A lookup that finishes after the setting is turned off, or after the selection changed, is discarded. See [[warehouse-api Module - Stock Verification]].

## Counting and the compare logic

- **Quick Scan +1** (`quickAddFromScan`): one SQLite transaction writes the counted line and its comparison row together, so a failed write keeps the old count. A scan adds 1 to the stock's counted line.
  - An exact stock-code match wins. Otherwise the code is compared ignoring separators and case (`30.2011` matches `30 2011` through `stockCodeKey`). A spelling that matches two lines is refused and names both.
  - With no counted line yet, it creates one only if the stock is on the document with `bill_qty > 0`; otherwise "Stock code not found in document." Blank codes and codes wrapped in quotes are cleaned first.
  - A scan that lands above the expected quantity is still added, flagged as over, and plays the warning sound.
- **Keypad total** (`SVQuantitySheet`): saving sets the line's quantity to the entered total. Editing a line to a stock code held by another line merges the two and deletes the edited one.
- **Add Detail** (`saveSCPackingDetail`, `updateSCPackingDetail`): stock codes are matched case-insensitively after trimming. Adding a stock that already has a counted line **merges** into it (quantities add; incoming description, bin and type win). `pick_by` defaults to the signed-in `userName`. A new line number is `MAX(line)+1`.
- **Delete a line** removes it and re-syncs the compare; an expected line goes back to Pending.
- **Re-sync** (`_syncCompareRecordsForDocument`, run after every change except a Quick Add reload, on every detail load and in every review) rebuilds the compare rows from scratch:
  - expected rows are grouped by stock code; `bill_qty` = sum of the group; `pack_qty` = sum of counted quantities for that stock;
  - a stock that is counted above 0 but not on the document becomes a `Wrong Stock` row with `bill_qty = 0`;
  - previously generated `Wrong Stock` rows (bill 0) are dropped first, and rows where both quantities are 0 disappear;
  - lines are renumbered 1..n;
  - duplicate counted lines for the same stock are first merged into the lowest line number.

| Condition (bill vs pack, epsilon 0.000001) | Status |
| --- | --- |
| bill 0, pack > 0 | `Wrong Stock` |
| bill > 0, pack 0, no counted line for the stock | `Not Check` |
| bill > 0, pack 0, a counted line exists (counted as 0) | `Partial Supply` |
| pack = bill | `Completed` |
| pack > bill | `Over Supply` |
| pack < bill | `Partial Supply` |

`diff_qty` is always `|bill − pack|`, so it does not say whether the difference is over or short; the status does. The count list shows the same outcome as Short count, Over count and so on.

**Document summary** (`SCPackingCompareSummary`): document items = rows with `bill_qty > 0`. Overall status priority: no rows → `No Compare`; every document item Completed and no issues → `Completed`; else the first of `Wrong Stock`, `Partial Supply`, `Over Supply`, `Not Check`; else `In Progress`. Group cards sum member summaries.

**Task status** on the home list (`SVTaskStatus.fromSummary`): no summary or no rows → Pending count; any issue (wrong, short or over) → Needs review; every document item Completed and none unchecked → Ready to upload; otherwise In progress if anything is complete, else Pending count.

## Completion review

Leaving the detail page by the back button, the system back or **Complete Verification** runs `reviewVerifications`, which re-syncs the compare from SQLite and reads it fresh:

- A document that is no longer local, has no stock lines ("There are no stock lines to verify. Please check the document."), or whose counts cannot be classified fails the review. The error dialog offers **Retry** or **Return Home**.
- If every expected line is Completed, nothing is unresolved, the app returns to My Verifications and shows a "Verification complete" dialog that closes itself after 2 seconds.
- Otherwise a **Verification needs attention** dialog lists the counts of Pending, Short, Over, Unexpected and Unresolved lines. **Keep Verifying** stays on the page, which then shows only unresolved lines ("Showing items needing attention", **Show all items** to undo). **Proceed with Issues** returns home with the counts kept as entered.
- A pending count save finishes, and handheld scans already received land, before the review reads the counts.

## Upload

| Action | Provider method | Endpoint |
| --- | --- | --- |
| Single card Upload | `uploadVerification` | `upload` |
| Group Upload | `uploadGroupedVerifications` | `upload` for one member, `batch-upload` for more |
| Upload All | `batchUploadVerification` (a snapshot of every local main taken at review time) | `batch-upload`, even for a single record |

Every upload goes through `SVUploadFlow`, one at a time:

1. **Checking saved counts** runs the same review as completion, over the selected documents. Upload All reviews every local verification, not just the ones the filter chips show.
2. A dialog follows. With nothing unresolved it asks "Upload these saved counts?" (**Upload** / **Cancel**). With issues it lists them per document and offers **Keep Verifying** (opens the first affected document with only its unresolved lines, and uploads nothing) or **Upload with Issues**. With several affected documents, **Review this document** picks one.
3. **Uploading verifications** sends the request, then an "Upload successful" dialog shows the number of documents. A failure shows "Unable to complete upload" with **Retry**, which repeats the review before sending.

Each request is rebuilt from SQLite immediately before sending. Local rows are deleted in one transaction only after `success=true`. The upload never calls the Progress Tracker: the commit message of `177d182` states the backend's upload flow completes `CHECK`.

There is **no completeness gate**: after the operator accepts the issues dialog, a verification with `Not Check`, `Partial Supply` or `Wrong Stock` rows uploads exactly as it stands.

## History

`SVVerificationHistoryPage` lists uploaded verifications from the server.

- **Date chips** (the same as Pick History): Today, Yesterday, Last 7 Days, Last 30 Days, This Week, Last Week, This Month, Last Month, and **Custom** (a picker that reaches back to 1900). The page opens on **Today**, every time, and sends `fromDate` (start of day) and `toDate` (end of day). The newest request wins, so the list never shows all dates under a lit Today chip.
- The date filter applies to the header's `documentDate`, which the phone sets to the day the verification was created. It is not the upload time.
- **Search** (350 ms debounce, submit applies at once; hint "Search document, reference or company") and **Sort** (newest first or oldest first, always by `documentDate`). Any date, sort, page or refresh action also applies search text still waiting on the debounce.
- Backend search (at `572bd7c`) matches document number, transaction type, SO No, DO No, **Inv No, GR No, Pick No, Pick Return No**, customer code and name, and supplier name. Ties on date are ordered by document number, so page boundaries are stable.
- Controls show "Loading verification history...", then "n records", numbered paging, and, when a refresh fails with rows on screen, a banner "Could not refresh history. Showing previous results." with **Retry**. A failed new search clears the old rows.
- `SVHistoryCard` title is the **reference number** (first populated of SO, DO, Inv, GR, Pick, Pick Return No, with its label), because the server replaced the document number with a `PACKCHK` number. The `PACKCHK` number shows as "Verification No" when different. Then customer and supplier name, document date, issued by, and an **Uploaded** badge. Tapping opens `SVDetailPage` read-only.

## Offline and pending behaviour

- Creation needs the network: the lines come from `GetDocInfoDetail` and the check-status call must succeed. Related-document lookup and `start-check` failures do not block it.
- Once created, all counting, review and compare work offline against SQLite. Upload needs the network.
- Local verifications survive restarts and stay until uploaded or deleted. There is no background sync; uploading is always a user action.
- A failed upload leaves the local data intact for retry.

## Scanning

- **Document scan** (camera on `SVScannerPage`, or a handheld trigger scan on My Verifications). Both feed `sv_document_scan_import.dart`, which parses the payload, offers related documents to group (setting on), creates the task or tasks, and opens the result. A scan of a document that already exists locally opens it. Accepted payloads:
  - a URI or query string;
  - JSON;
  - inline `key:value`/`key=value` pairs;
  - a pair delimited by `|`, `,`, `;` or a newline, or exactly two whitespace-separated tokens.

  Type keys: `search`, `transactiontype`, `transaction_type`, `doctype`, `doc_type`, `type`. Number keys: `filter1`, `recno`, `rec_no`, `documentno`, `document_no`, `docno`, `document`, `doc`. A payload without both values returns to My Verifications with "Invalid scan format. Include transaction type (Search) and document number (filter1)."
- **Add Detail form**: the stock code and bin/shelf fields have their own scanner buttons (`StockTextField`, `BinShelfDropdown`); a scanned stock fills the description and a default bin from the Utility lookup.
- **Quick Scan +1** (`ScannerPage` with a **Barcode** and a **Text (OCR)** mode, opened from the count list):
  - Barcode mode is tap-to-scan with a large preview and stays open. Each tap adds +1 through `quickAddFromScan`; a scan that arrives while the previous one is still saving is not applied. A footer shows the last result ("Counted n · Expected m", or the refusal reason) and a list under it shows each stock added in this session with its +1 total, newest first. A refused or over-expected scan plays the warning sound. On exit a snackbar reports added and ignored counts.
  - Text mode closes the scanner after one capture, because OCR misreads. The text goes through the selection sheet described in [[warehouse-mobile Feature - Scanner#Text (OCR) behaviour]]: the user picks which spelling is the stock code, and only a line on this document (`bill_qty > 0`) can be chosen. The choice gets +1 like a barcode scan; **Scan again** reopens the scanner on Text mode.
- The handheld trigger scan on the detail page runs the same checks as a barcode scan, one scan at a time.

See [[warehouse-mobile Feature - Scanner]] for the shared scanner.

## Settings this feature reads

Both live in [[warehouse-mobile Feature - Settings]], stored in secure storage by `UserPreferencesStorage` and exposed by `AppSettingsProvider`. Both default to off.

| Setting | Storage key | Provider getter | Effect |
| --- | --- | --- | --- |
| Group Related Documents | `sv_related_grouping_enabled` | `svRelatedGroupingEnabled` | Gates the related-document lookup and grouping sheet in the create form and in document scan import. Applies to new imports only; saved groups keep showing as groups. |
| Stock Verification Auto Fill | `sv_auto_fill_enabled` | `svAutoFillEnabled` | Shows the **Auto Fill** button in `SVCompareTab`. See below. |

`SVCompareTab` (compare cards plus the Auto Fill panel) is still in the source and has a widget test, but no screen mounts it any more, so the Auto Fill switch changes nothing a user can see. `autoFillSCPackingDetailsFromCompare` also remains in the provider: after a confirm it deletes every counted line and recreates one per compare row with a stock code and `bill_qty > 0`, quantity = `bill_qty`.

No Stock Verification page reads the handheld-scanner setting: the trigger-scan listener on the home and detail pages is always on.

## Validation and edge cases

- Add Detail form: description required; quantity must be > 0; bin/shelf required; save waits for stock-code validation to finish. The keypad sheet accepts any total from 0 up.
- Delete (card or group) always asks for confirmation, and upload always shows the review dialog. Cards are disabled while busy.
- Duplicate document: the create form reports the error; the scanner and the home scan open the existing local verification.
- Grouped Documents page falls back to the passed document numbers when the stored group has one member or fewer.
- Local lookups use `document_no LIKE ?` with no wildcards, so matching is case-insensitive for ASCII.
- Counting actions are serialised: only one runs at a time, and the page waits for a pending one before leaving.

## Gotchas and known issues

- `start-check`, `check-status`, `reference-options` and `ProgressTracker/cancel` all exist in API `572bd7c`, and upload completes CHECK on the server (`CheckProgressService.EndOnUploadAsync`). The legacy `release` call is the remaining dead route: the controller has no such action. See [[Warehouse Management - Integration Gaps]].
- **Claim and release address different keys.** Start sends the header and expects the server to resolve the tracker row from the reference fields; cancel sends the local `document_no` plus the source `transaction_type`. If the server resolves the two differently, a released CHECK stays locked.
- **The `PACKCHK` number never reaches the device.** The backend's success message is built before the running number is assigned, and the app discards it anyway. Users find uploads in History by reference number.
- **History detail is exact on `572bd7c`, and the app checks it anyway.** The backend now loads the header by document number, then lines and compare rows by that number and the header's transaction type, with no row cap (a test covers 1001 lines). It answers `404` "Verification document was not found." for an unknown number and `400` for a blank one. The app still ignores `page`/`pageSize` for this call and rejects any response that mixes documents or transaction types, which is what a server older than `572bd7c` returns for prefix matches.
- **Batch upload is not atomic on the server.** `batch-upload` calls `SaveChanges` after each document. If a later document fails, earlier ones are already stored while the app keeps all of them locally, so a retry uploads duplicates under new numbers.
- `groupId` and `groupOrder` are sent but the backend `SCPackingMain` has no such columns, so grouping exists only on the device.
- History shows every user's verifications: the backend filters by `IssueBy` only when `filter1` is set, and the app never sets it.
- `SVProvider` holds a field comment saying "a refused PACK claim only warns"; since `177d182` the stage is `CHECK`.
- **Auto Fill is a setting without a screen.** See [[#Settings this feature reads]]: `SVCompareTab` is unmounted, so enabling the setting does nothing visible.
- **Upload All ignores the filter chips.** It reviews and uploads every local verification, including ones the current chip hides.
- The backend's `search-invoice` and `invite-user-notification-by-email` actions are not called anywhere in the app. The app does not print from this feature.

## Open questions

- Should a verification with unchecked or wrong-stock rows be uploadable, beyond the accept-the-issues dialog?
- Should the Auto Fill setting and `SVCompareTab` be removed, or wired back into the count list?
- Should the app block re-verifying a document that already has an uploaded `PACKCHK`?
- Is the email invite (backend `invite-user-notification-by-email`, MQTT topics) meant to be wired into the app, for example for a TV display?

## Source

- [stock_verification feature](https://github.com/WeiYuanGreenStem/warehouse_application/tree/2bff1be/lib/features/stock_verification)
- [sv_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/providers/sv_provider.dart)
- [sv_count_list.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/presentation/widgets/sv_count_list.dart)
- [sv_upload_flow.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/presentation/widgets/sv_upload_flow.dart)
- [sv_feedback.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/presentation/widgets/sv_feedback.dart)
- [sv_history_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/presentation/pages/sv_history_page.dart)
- [sv_verification_review.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/models/sv_verification_review.dart)
- [sv_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/services/sv_service.dart)
- [sv_scanner_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/presentation/pages/sv_scanner_page.dart)
- [sv_related_doc_main.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/models/sv_related_doc_main.dart)
- [sc_packing_compare_summary.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/2bff1be/lib/features/stock_verification/models/sc_packing_compare_summary.dart)
- Backend: [StockVerificationController.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Controllers/StockVerificationController.cs) · [StockVerificationService.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Services/StockVerificationService/StockVerificationService.cs) · [SCPackingMainRepository.cs](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Repositories/SCPackingMainRepository/SCPackingMainRepository.cs)

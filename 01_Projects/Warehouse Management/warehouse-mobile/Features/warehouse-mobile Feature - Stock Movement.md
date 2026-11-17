---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, mobile, feature, stock-movement]
status: active
---

# warehouse-mobile Feature - Stock Movement

Stock Movement (module code `WMA-SM`) lets an operator log ad-hoc **Stock In** and **Stock Out** entries for one stock code at one bin, collect them in an upload queue, and post them to the server, which numbers each entry and writes one `sc_stock_movement` row per entry. There is no server document to claim: every entry is new. The queue lives **only in provider memory**, so it does not survive an app restart. Business rules, the running number and the bin-registration side effect are in [[warehouse-api Module - Stock Movement]].

Related: [[warehouse-mobile]] · [[Warehouse Management]] · [[warehouse-mobile - Architecture]] · [[warehouse-api Module - Stock Movement]] · [[warehouse-mobile Feature - Utility]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Stock Take]] · [[warehouse-mobile Feature - Dashboard]] · [[Warehouse Management - Core Workflows]] · [[Warehouse Management - Integration Gaps]]

Last checked against source: 2026-11-17 (mobile `15d7a74`, backend `f0db4dd`)

## What it does

| Use case | Who | Where |
| --- | --- | --- |
| Pick Stock In or Stock Out, fill the form, add to queue | Any user with `WMA-SM` | `SMLogMovementPage` + `StockMovementEntryForm` |
| See the last 5 server movements of the stock being entered | Same | Form panel, `fetchRecentHistoryByStockCode` |
| Review, remove, upload one or upload all queued entries | Same | `SMUploadPage` |
| Search uploaded movements by stock, bin, action, user, date | Same | `SMHistoryPage` |

There is no role gate inside the feature. Access is decided by whether the login response lists the `WMA-SM` module (see [[warehouse-mobile Feature - Dashboard]]).

## Screens

Three tabs share `SMScaffold` and `SMBottomNavBar` (Log Movement, Upload, History). The Upload tab shows a badge with the pending count. Tabs use `pushReplacementNamed`, so they replace each other rather than stack.

| Screen | Route | Purpose |
| --- | --- | --- |
| `SMLogMovementPage` | `/sm-log-movement` | Landing page from the module menu. A Stock In / Stock Out selector (`StockMovementActionSection`); tapping the selected action again clears it. With no action selected an empty state asks for one. Selecting an action shows the entry form keyed by action, so switching action resets the form. |
| `SMUploadPage` | `/sm-upload` | The in-memory queue, newest first. Per item: stock code, reason, reference, action, quantity, bin, location, saved time. Per-item Upload and Remove; Upload All. Every action asks for confirmation. |
| `SMHistoryPage` | `/sm-history` | Paged server history (10 per page, newest first) with search, Advanced Search sheet and removable filter chips. |

### Entry form fields

| Field | Widget | Rule |
| --- | --- | --- |
| Stock Code | `StockTextField` | Required. Verified against the server (`GET /Utility/getStock/{code}`) 500 ms after typing stops, or immediately after a scan. Add is disabled until it is valid. |
| Location | `LocationDropdown` | Required. Searchable paged options from `GET /Utility/getAllLocation`. On open the form also calls `GET /Utility/getLocation` and auto-selects when there is only one, otherwise the last location used in this app session is restored. |
| Bin / Shelf | `BinShelfDropdown` with scanner, `validateOnScan: true` | Required. A scanned code must exist in `Shelf_Tbl`, otherwise the warning sound plays and it is refused. The label is "Destination" for In and "Source" for Out. |
| Quantity | `AppNumberInput` | Integer, minimum 1, default 1. |
| Reason | Dropdown | Required. Stock In: Good Receive, Stock Return, Branch Transfer, Bin Transfer, Stock Adjustment, Other. Stock Out: Sales Order, Delivery Order, Invoice, Purchase Order, Stock Packing, Branch Transfer, Bin Transfer, Adjustment, Stock Return, Stock Unusable, Other. |
| Reference No | Text field with scan button | Optional. Scanner opens in barcode mode with switching to text recognition allowed. |
| Remarks | — | Kept in form state but the input is commented out, and the value is never put on the queue item. |

A summary card echoes action, stock, description, current quantity, bin and quantity, and a hint line lists missing fields ("Missing: Valid Stock Code, Location, …"). Add to Queue resets every field except location.

## State

| Provider | Scope | Holds |
| --- | --- | --- |
| `StockMovementProvider` | App-wide `ChangeNotifierProvider` in `main.dart` | `List<StockMovementItem>` queue (newest inserted at index 0), `isUploading`, `uploadErrorMessage`. No SQLite, no secure storage. |
| `SMHistoryProvider` | App-wide, `PagedListProvider<SCStockMovement>`, `initialize()` at app start | Server history pages. Also `fetchAvailableUsers` for the user filter. |

`SCStockMovementRepository` is a thin remote pass-through to the service; it has no local table. `StockMovementService` and the repository are GetIt lazy singletons.

### Queue item

`StockMovementItem` built on Add: `referenceNo` (the typed reference, or `-` when blank), `reason`, `stockCode`, `quantity`, `actionType` (`IN` or `OUT`), `location`, `bin`, `status` = `Pending Upload`, `createdDate` = device now. `documentNo` and `pickBy` are left empty and resolved at upload time.

## API calls

| Call | Method and route | Sent | Used by |
| --- | --- | --- | --- |
| Upload | `POST /api/StockMovement/upload` | JSON array, one object per entry (below) | Upload one, Upload All |
| History | `GET /api/StockMovement/history` | `page`, `pageSize`, `sortBy=CreatedAt`, `sortAscending`, `search`, `filter2` (bin), `filter3` (action), `filter4` (user), `fromDate`, `toDate`, plus ignored aliases | History tab |
| Recent 5 | Same history route | `pageSize=5`, `search=<stock code>`, newest first | Entry form panel |
| Stock check | `GET /api/Utility/getStock/{code}` | URL-encoded code | `StockTextField` |
| Locations | `GET /api/Utility/getAllLocation` (dropdown, paged) and `GET /api/Utility/getLocation` (auto-select; `pageSize=500` ignored by server) | — | Form |
| Bins | `GET /api/Utility/getAllBinShelf` (dropdown, paged) and the same route with `search` for scan validation | — | `BinShelfDropdown` |

### Upload payload per entry

| Field | Value sent |
| --- | --- |
| `DocumentNo` | The item's document number, else its reference number, else `TEMP`. A blank reference is stored as `-`, which the cleaner treats as empty, so normal entries send `TEMP` or the typed reference. The server overwrites it with a running number. |
| `ReferenceNo` | Typed reference, else `""`. |
| `Reason` | Selected reason. |
| `StockCode` | Verified code. |
| `Quantity` | Number, always positive (decimal since 2026-10; the server column is decimal). The direction is carried by `ActionType`, not by sign. |
| `ActionType` | `IN` or `OUT`. |
| `PickBy` | First non-blank of the signed-in user's `issueBy`, `checkBy`, `userName`, `userCode`, else `Unknown`. Resolved **at upload time**, not at capture time. |
| `Location` | The signed-in user's `branchCode` when it is set, **otherwise** the location chosen on the form. |
| `Bin` | Selected bin, else the location. |

`CreatedAt` is not sent. The backend DTO defaults it to server local `DateTime.Now`, so history shows upload time, not capture time.

### Response handling

The server returns one object for a one-item upload and an array for a batch. The service accepts both and maps them back to `StockMovementItem`. On `success` the provider removes the uploaded item (or clears the whole queue for Upload All). On failure nothing is removed and `uploadErrorMessage` is set. The Upload All snackbar counts returned rows.

## Offline and pending behaviour

- The queue is **memory only**. Killing the app, an OS process kill or a crash loses every unsent entry. Navigating between screens or modules keeps it, because the provider sits at the app root.
- Nothing is written to SQLite for this feature; `DatabaseHelper` has no movement table.
- The queue is **not cleared on logout**. If another user signs in within the same process, the earlier entries are uploaded under the new user's `PickBy` and branch.
- Upload needs connectivity; there is no background retry. A concurrent second upload is refused with "Upload is already in progress."
- Server history is a separate list; a queued entry is not history until upload succeeds.

## Scanning

- Stock code: scanner button in `StockTextField`, plus typing with suggestions (2+ characters, 300 ms debounce, from `getStockInfoBinControl`). Success and warning sounds come from `ScannerAudio`.
- Bin / shelf: scanned value is checked against `GET /Utility/getAllBinShelf?search=` and the master spelling is adopted.
- Reference No: barcode or text recognition through `ScannerPage`.
See [[warehouse-mobile Feature - Scanner]] and [[warehouse-mobile Feature - Utility]].

## History filters

| UI control | Query field sent | Server behaviour |
| --- | --- | --- |
| Search box (400 ms debounce) | `search` and alias `stockCode` | `search` is a contains-match over document no, reference, reason, stock code, action, location and bin. `stockCode` is ignored. |
| Bin | `filter2` and alias `bin` | Exact match on `bin` via `Filter2`. |
| Action (In / Out) | `filter3` and alias `actionType` | Exact match via `Filter3`. |
| User | `filter4` and alias `pickBy` | Exact match via `Filter4`. Options are the distinct `PickBy` values in the newest 200 records. |
| Date preset: Today, Last 7 days, Last 30 days, All time, Custom | `fromDate`, `toDate` plus `dateFrom`, `DateFrom`, `FromDate`, `startDate`, `StartDate`, `dateTo`, `DateTo`, `ToDate`, `endDate`, `EndDate` | Backend reads only `FromDate` / `ToDate` (case-insensitive), compares on date and includes the whole end day. |
| Sort Newest / Oldest | `sortBy=CreatedAt`, `sortAscending` | Sort on `CreatedAt`. |

## Validation and edge cases

- Client: stock must be server-verified, location and bin present, quantity at least 1, reason chosen.
- Server: `DocumentNo`, `StockCode`, `ActionType`, `Location` are `[Required]`; model validation runs before the insert. An empty `Location` (no branch code and no form location) returns 400.
- The server does not check that the stock, location or bin exist, and does not check quantity on hand for Stock Out.
- Batch upload is **not transactional**: each entry is numbered and saved separately. If entry 3 of 5 fails, entries 1 and 2 are already committed, the app sees a failure and keeps all 5 queued, and a retry creates duplicates of 1 and 2.
- `IN` entries register the bin in `Shelf_Tbl` and the stock/bin/location in `Stock_BinNo` when missing. Since 2026-10 both `IN` and `OUT` also move `Stock_Loc_Bin.[Movement Qty]` by the quantity (`OUT` can take it negative). See [[warehouse-api Module - Stock Movement]].

## Gotchas

- **The Location dropdown is overridden at upload** whenever the user profile has a `branchCode`. The queue card shows the chosen location; the server stores the branch code, and `IN` bin registration uses it too.
- `PickBy` follows whoever is signed in when Upload is pressed.
- History rows are labelled by `SMActionType` (`IN`, `OUT`, `STOCKTAKE`). History reads `sc_stock_movement`, so it also shows the stock in and stock out rows uploaded from [[warehouse-mobile Feature - Stock Take|Stock Take]], with their own `StkMove` numbers. Stock take counts live in another table and never appear here.
- Recent history searches with `search=<code>` (contains-match), keeps exact stock-code matches, and falls back to **all** returned rows when none match exactly. A short code can therefore show another stock's movements.
- `SMHistoryPage` seeds its bin text box from `filter1` but applies the bin filter on `filter2`.
- `SMHistoryProvider` calls `initialize()` when the app starts, before login, so the first history request can fail until the tab is refreshed.
- `StockMovementBinShelfLookupItem` is fully commented out and `StockMovementStockLookupItem` and the service's `getStock-No-Bin` / `getBinShelf` constants are unused.

## Open questions

- Should the queue move to SQLite like Stock Take, so entries survive a restart?
- Is overriding the chosen location with `branchCode` intended, or a leftover from before the Location dropdown existed?
- Should Stock Out be checked against stock on hand? The server now moves `Stock_Loc_Bin.[Movement Qty]` but lets it go negative.
- Should the device capture time be sent and kept, as Stock Take now does?

## Source

- [Provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/providers/sm_provider.dart) · [History provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/providers/sm_history_provider.dart) · [Service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/services/sm_service.dart)
- [Entry form](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/presentation/forms/sm_entry_form.dart) · [Log page](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/presentation/pages/sm_log_movement_page.dart) · [Upload page](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/presentation/pages/sm_upload_page.dart) · [History page](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/presentation/pages/sm_history_page.dart)
- [Queue item model](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/models/stock_movement_item.dart) · [History model](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/stock_movement/models/sc_stock_movement.dart)
- Operator guides in the repo: [User Guide (EN)](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/docs/Stock_Movement_User_Guide_EN.md) · [Simple Guide (EN)](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/docs/Stock_Movement_Simple_Guide_EN.md)
- Backend: [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/StockMovementController.cs) · [Service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/StockMovementService/StockMovementService.cs) · [Repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/SCStockMovementRepository/SCStockMovementRepository.cs) · [Create DTO](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Dtos/SCStockMovementDtos/SCStockMovementCreateDto.cs)

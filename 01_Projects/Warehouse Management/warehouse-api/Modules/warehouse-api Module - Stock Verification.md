---
created: 2026-11-16
tags: [warehouse, warehouse-backend, module, stock-verification]
status: active
---

# warehouse-api Module - Stock Verification

Stock Verification checks a packed order against its source document, usually an invoice, before it leaves. The phone builds the whole verification locally: the header, the lines it scanned and an expected-versus-scanned comparison. It then uploads all three, and the server stores them under a new `PACKCHK` number in `SC_Packing_Main`, `SC_Packing_Detail` and `SC_Packing_Compare`. Verification also owns the CHECK stage of the [[warehouse-api Module - Progress Tracker|Progress Tracker]]: creating a verification starts CHECK, uploading it ends CHECK. A newer server-driven variant of the same tables, where VB6 creates the jobs, is [[warehouse-api Module - Packing Check]].

Related: [[warehouse-api]] · [[warehouse-api Module - Packing Check]] · [[warehouse-api Module - Progress Tracker]] · [[warehouse-api Module - Utility Lookups]] · [[warehouse-mobile Feature - Stock Verification]] · [[Warehouse Management - Core Workflows]]

Last checked against source: 2026-12-09, commit `572bd7c` on `main` (2026-11-30). Written from the code; nothing built or run.

Source: [StockVerificationController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Controllers/StockVerificationController.cs) · [StockVerificationService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Services/StockVerificationService/StockVerificationService.cs) · [CheckProgressService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Services/StockVerificationService/CheckProgressService.cs) · [invoice repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Repositories/ARInvoiceMainTblRepository/ARInvoiceMainTblRepository.cs) · [SCCompareStatus](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Enums/SCCompareStatus.cs) · [SCPackingMainRepository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Repositories/SCPackingMainRepository/SCPackingMainRepository.cs) · [SCPackingDetailRepository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Repositories/SCPackingDetailRepository/SCPackingDetailRepository.cs) · [SCPackingCompareRepository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/Repositories/SCPackingCompareRepository/SCPackingCompareRepository.cs) · [HistoryRepositoryTests](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/572bd7c/tests/StockVerification.History.Tests/HistoryRepositoryTests.cs)

## Endpoints

Route prefix `api/StockVerification`.

| Method and route | Purpose | Mobile calls it |
| --- | --- | --- |
| `GET history` | Uploaded verifications (headers) | Yes |
| `GET detail-compare-by-docNo` | Header, lines and comparison of one verification, by exact number | Yes |
| `GET get-related-doc-main` | An invoice, sibling invoices and picking jobs of the same customer around that date | Yes |
| `GET search-invoice` | One invoice (live or posted) with its lines | No |
| `GET reference-options` | Paged source documents of one type, each flagged if CHECK is already done | Yes |
| `POST check-status` | Whether CHECK is done for a list of documents | Yes |
| `PUT start-check` | Start CHECK for the source document of a verification just created on the phone | Yes |
| `POST upload` | Store one verification | Yes |
| `POST batch-upload` | Store several | Yes |
| `POST invite-user-notification-by-email` | Ask Cloud Verification to notify other users to join a verification | No |

The phone also calls `PUT release`, which **does not exist** (a leftover from a removed "take" flow; it returns `404`).

## Finding the source document

### `GET get-related-doc-main`

Query: `filter1` = invoice no (URL-decoded), `search` = its transaction type, optional dates.

1. Looks the invoice up in the live table `AR_Invoice_Main`, then in the posted table `AR_Invoice_Main_Hist`. Posting moves an invoice to `_Hist`, so both are searched. `404 "Invoice not found"` if neither has it.
2. Loads its lines from `AR_Invoice_Detail` or `AR_Invoice_Detail_Hist`. Each line's basket comes from the picking line with the same stock and `PickNo`, one query per line.
3. Sets `filter3` = the invoice's customer and, without a date, anchors on the invoice date.
4. **Sibling invoices:** same customer, document date within ±1 day of the anchor, live and posted, excluding the current one, each with lines and baskets.
5. **Picking jobs:** same customer, ±1 day, `Option` not `K` or `X`, no invoice number yet, each with lines.

Returns one `RelatedDocMainResponseDto` (`currentInvoice`, `invoiceList`, `pickingList`) wrapped in a one-item page.

### `GET reference-options`

`search` = document type (`SO`, `DO`, `INV`, `REC`, `TRF`, `POREC`, `PICK`, `PIR`), `filter1` = document-no keyword. It runs the same paged document query as [[warehouse-api Module - Utility Lookups#Document information|Utility GetDocInfo]], then adds `checkCompleted`, `checkCompletedBy` and `checkCompletedAt` per row from the tracker.

### `POST check-status`

Body: list of `{ documentNo, transactionType }`, at least one, capped at a fixed maximum. Answers from `SC_PICK_DESPATCH_TV`. The phone refuses to create a verification for a document whose CHECK is already complete. The server does **not** refuse it on upload, on purpose: a worker's finished local work is never rejected.

## Uploading

### `PUT start-check`

Body: the `SCPackingMain` header. The server resolves the source document from the header's reference columns (the header's own type is always `PACKCHK`). It then starts CHECK for the session user, in owner mode with no role check. An untracked document, or a site with the TV display off, is skipped silently. A tracker conflict returns `409`; the phone keeps its local record anyway.

### `POST upload`

Body `SCPackingCombine`: `scPackingMain`, `scPackingDetail[]` and `scPackingCompare[]`.

1. Ends CHECK on the tracker first, starting it if needed. If the tracker refuses, nothing is written and no number is used.
2. Takes a running number (`DEPT = PACKCHK`, type `PACKCHK`) in a loop until it finds one that is not already a `SC_Packing_Main` key. A wrong running-number setting therefore burns numbers silently until it passes the existing rows.
3. Writes that number on the header, every line and every comparison row.
4. Adds all of them to the context and calls **one `SaveChanges`**, so header, lines and comparison commit together.

The response has **no data**. Its message reads `Verification Document <no> Created Successfully`, but `<no>` is the client's value from before the server assigned the number. **The phone never learns the number it created.**

### `POST batch-upload`

The same per item, with one `SaveChanges` per item. Items before a failure stay saved.

## Comparison statuses

`SC_Packing_Compare.[Status]` uses the words `Completed`, `Not Check`, `Partial Supply`, `Over Supply` and `Wrong Stock`. The phone computes them. `SCCompareStatus` names the same five cases. Packing Check writes the same words, so VB6 reads both the same way.

## Reading back

Both reads were reworked at `572bd7c` (commit `ba53e4d`, 2026-11-11, merged 2026-11-30).

### `GET history`

- `search`: a case-insensitive "contains" on document no, transaction type, SO no, DO no, **INV no, GR no, PIC no, Pick Return no**, customer code, customer name and supplier name. The four bold fields were added at `572bd7c`, so a verification can now be found by its source invoice, goods receipt, picking or picking-return number.
- `filter1`: issued by, an exact match that ignores case.
- `fromDate` / `toDate` filter `DocumentDate`. The end date is inclusive: anything before midnight of the next day passes.
- Sorting uses the requested column (default: document no), then document no as a tie-breaker. Before `572bd7c`, rows with the same date had no fixed order, so paging could show a row twice or skip it.

### `GET detail-compare-by-docNo`

`search` is the verification number, trimmed.

1. Blank number: `400` "Document number is required."
2. Loads the header by **exact** document number. None: `404` "Verification document was not found."
3. Loads every line and every comparison row with that number **and** the header's transaction type, ordered by line. There is no page cap: the response always holds the whole document (a test covers 1001 lines).
4. Returns one `SCPackingCombine` wrapped in a one-item page (`page`, `pageSize` and `totalCount` are all `1`). Paging parameters are ignored.

Before `572bd7c`, each of the three tables was searched with a "contains" and paged separately, so `PACKCHK0001` also pulled in lines from `PACKCHK00010`, and a long verification was cut off at the page size.

### Tests

`572bd7c` added the backend's first test project, `tests/StockVerification.History.Tests` (xUnit on in-memory SQLite). It covers only these two reads: each source-reference field is searchable, the detail queries exclude prefix matches and other transaction types without truncating, and equal dates page in a stable order with an inclusive end date. Run it with `dotnet test tests/StockVerification.History.Tests/StockVerification.History.Tests.csproj`.

## Invite by email

`invite-user-notification-by-email` requires `documentNo`, `companyCode`, `applicationCode`, `host`, `mqttUserTopic`, `mqttQueryTopic` and at least one email. It posts to Cloud Verification's `Notification/send` with the caller's access token, adding `action` (default `invite_user`), the document no and the MQTT topics to the push data. No mobile screen calls it on `main`. See [[cloudverification-api - Notifications#Firebase push|cloudverification-api - Notifications]] for the sending side.

## Known issues

1. Upload returns no document number, and its message shows the wrong one.
2. CHECK is ended before the verification rows are written. If the write then fails, the tracker shows CHECK complete with no verification stored.
3. `foreach` over `scPackingDetail` and `scPackingCompare` throws on a missing list (`500`) instead of a clear `400`.
4. N+1 queries for baskets on related documents.
5. The phone calls a `release` route that no longer exists.

Fixed at `572bd7c`: `detail-compare-by-docNo` matched document numbers partially and truncated long documents; `history` could not find a verification by its INV, GR, PIC or Pick Return number, and its pages were unstable on equal dates. See [[#Reading back]].

## Open questions

- Should upload return the created document number?
- Is `invite-user-notification-by-email` used by another client, or is it for a feature on a branch (`wy-mqtt-sv`)?

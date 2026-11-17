---
created: 2026-11-17
tags: [warehouse, warehouse-mobile, feature, utility]
status: active
---

# warehouse-mobile Feature - Utility

Shared lookups and input widgets that other features build forms from: stock code fields with suggestions and scan-to-fill, location and bin pickers, document type and reference pickers. It also holds the OCR-tolerant stock-code matching used wherever a label is read by camera. It has no screen or module tile of its own. Everything calls `/api/Utility` on [[warehouse-api]].

Related: [[warehouse-mobile]] · [[warehouse-api Module - Utility Lookups]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Stock Information]] · [[warehouse-mobile Feature - Document Information]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [utility/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/utility) · [utility_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/utility/services/utility_service.dart) · [utility_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/utility/providers/utility_provider.dart) · [stock_code_matcher.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/utility/services/stock_code_matcher.dart) · [stock_text_field.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/utility/presentation/widgets/stock_text_field.dart) · [stock_code_choice_sheet.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/utility/presentation/widgets/stock_code_choice_sheet.dart)

## Service methods

| Method | Route | Used by |
| --- | --- | --- |
| `fetchStockInfo` | `getStockInfo` | [[warehouse-mobile Feature - Stock Information]] |
| `fetchStockCodeSuggestions` | `getStockInfoBinControl` | Stock code type-ahead |
| `fetchStockWithBinInfo` | `getStock` | Stock dropdown |
| `fetchStockByCode` | `getStock/{code}` (URL-encoded) | Verifying a typed or scanned code |
| `fetchStockBin` | `getStock-Bin` | Stock Check: adding stock found in a bin |
| `fetchStockNoBin` | `getStock-No-Bin` | Stock Movement |
| `fetchBinShelf`, `verifyBinShelf`, `fetchBinShelfOptions` | `getAllBinShelf`, `getBinShelf` | Bin pickers and scan validation |
| `fetchLocation`, `fetchLocationOptions` | `getAllLocation`, `getLocation` | Location pickers |
| `fetchDocTypes`, `fetchDocInfo`, `fetchDocInfoDetail` | `GetDocTypes`, `GetDocInfo`, `GetDocInfoDetail` | Document Information, Stock Verification create form |

`UtilityProvider` caches some of these (document types and reference options) for the forms. Stock Verification reads it through a proxy provider.

## Widgets

| Widget | Purpose |
| --- | --- |
| `StockTextField` | Stock code input: type-ahead suggestions, scan button, verification after a 500 ms pause, accepts a code from a camera or handheld scan |
| `StockCodeSuggestions` | The suggestion list under the field |
| `StockCodeChoiceSheet` | Confirms which stock an OCR scan meant (below) |
| `StockDropdown` | Pick a stock from a paged list |
| `LocationDropdown` | Pick a location |
| `BinShelfDropdown` | Pick or scan a bin |
| `TransactionTypeDropdown` | Pick a document type |
| `ReferenceOptionDropdown` | Pick a document number of the chosen type |
| `ShelfTblDropdownOld` | Older bin picker, kept in the code |

## OCR-tolerant stock codes

OCR misreads labels, so text read by camera is **never applied as is**:

1. `StockCodeMatcher` makes every spelling of the scanned text that differs only in separators. `30.2011` gives `30.2011`, `302011`, `30 2011`, `30-2011` and `30/2011`. Commas count as separators, because OCR often reads a printed dot as a comma.
2. Each spelling is looked up against the stock master.
3. One existing spelling is accepted. Several are offered in `StockCodeChoiceSheet`: the code exactly as read on top (found or not), then choosable matches as cards, then the rest in a quiet group.
4. Inside a document (Quick Scan in Stock Verification), only lines on that document can be chosen. The document's own matching lines are offered even when the server cannot confirm them.
5. The field changes only after the user picks.

`stockCodeKey()` (separators removed, upper case) is how codes that differ only in separators or case compare equal. Packing Check uses the same idea when matching scans to invoice lines.

## Tests

`stock_code_matcher_test`, `stock_code_choice_sheet_test`, `stock_text_field_scan_test` and `ocr_code_candidates_test`.

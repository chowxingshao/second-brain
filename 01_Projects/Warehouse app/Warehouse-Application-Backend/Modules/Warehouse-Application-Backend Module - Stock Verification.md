---
created: 2026-11-16
tags: [warehouse, backend, stock-verification]
status: active
---

# Warehouse-Application-Backend Module - Stock Verification

Stock Verification creates packing/check documents and compares counted lines with related invoice or picking documents. The server persists `SCPackingMain`, `SCPackingDetail` and `SCPackingCompare`; the mobile app prepares the document locally first. Related: [[warehouse_application Feature - Stock Verification]], [[Warehouse app - Integration Gaps]].

## Source documents

`GET /api/StockVerification/get-related-doc-main` finds an invoice and related invoices/picks, using the invoice date when no query date is supplied. `search-invoice` also looks through posted invoice history when the live document is gone. `history` and `detail-compare-by-docNo` read uploaded verification and comparison data. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockVerificationController.cs) · [Verification service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockVerificationService/StockVerificationService.cs)

## Upload

`POST upload` accepts one `SCPackingCombine`; `POST batch-upload` accepts several. The API allocates a `PACKCHK` running number, assigns it to the header and every detail/compare row, inserts all three record types and saves. This is a **new server document** workflow, unlike picking upload, which edits an existing one. The invite-by-email action is separate from the record upload. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockVerificationController.cs)

The mobile service also calls `start-check`, but this controller does not expose it at the checked commit. The local verification draft and normal upload still have defined routes; avoid assuming the progress-stage call is backed by this API. [Mobile service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/services/sv_service.dart)

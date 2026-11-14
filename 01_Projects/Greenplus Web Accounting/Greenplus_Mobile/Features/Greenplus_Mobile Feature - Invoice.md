---
created: 2026-11-14
status: active
tags: [greenplus, mobile, workshop, invoice]
---

# Greenplus_Mobile Feature - Invoice

Source: [invoice feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_invoice). See [[Greenplus_Mobile - Backend Contract]].

## Billing flow

The [form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_invoice/presentation/screens/invoice_form_screen.dart) has **Invoice**, **Stock**, **Payment** and **Images** sections. Stock includes a vehicle blueprint and shared line editor; images use before/after grouping. It can start from vehicle inspection or job sheet, or as a new document. A transfer populates a new unsaved form for review. The form also offers VIN/mileage maintenance-schedule suggestions for stock lines.

The invoice is the stock-moving workshop document. Serial-tracked lines need exactly one selected serial for each unit; batch-tracked lines need batch quantities that add up to line quantity. The pickers call `/api/StockSerial/Available` and `/api/StockBatch/Available`. On edit, the [data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_invoice/data/datasources/invoice_remote_data_source.dart) reads the previous serials, batches and tracking type so an ordinary resave does not drop them. `TrackingType` is read-only metadata; serial and batch selections are submitted in `Children[i]`.

Multipart save uses `Parent`, `Children`, `WKInvoiceImages` and top-level `BlueprintImageFile`. Each line's `WarrantyPeriod` must survive read/edit/save because the backend rewrites line rows. The invoice's edit lock is the module-period lock; it does not adopt the quotation's `isTransfer` lock. The [contract guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/15-backend-contract.md) explains these backend invariants.

## Change points

- Preserve serial/batch picks, warranty, pricing and tax fields on existing invoice edits.
- Keep inventory validation distinct from quotation and job-sheet stock lines, which do not move stock.
- Check transfer source mapping and payment totals when adding invoice fields.

## Invoice contract and limits

`/api/WKInvoice` exposes list, `Get`, save, delete and duplicate-document check. Its `Get` model includes `Parent`, `Children`, `WKInvoiceImages`, defaults and lock flags. The save uses multipart; stock selections flatten into `Children[i]`, with nested serials or batches. The [invoice field audit](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/workshop_field_audit/wk_invoice.md) records why `PaymentMethodRefID`, `ModuleID`, line cost/quantity, tax adjustments and warranty fields need careful round trips.

The backend supports multiple payment lines in `Payments`, but the current mobile form sends the older single-payment fields and has no split-payment editor. The backend explicitly accepts that older shape. `PaymentMethodRefID` is carried through the model even though the form's payment picker still uses the cash-sales chart-account lookup. This is a functional scope limit of the mobile UI, not proof that the backend lacks multi-payment support.

Stock lookup for document lines asks for active, non-hidden items but can still resolve an existing cancelled/withdrawn item by ID so an old invoice remains editable. Serial/batch availability also needs context from the saved row or transferred document. A missing nested selection is a save validation failure, not a transport error.


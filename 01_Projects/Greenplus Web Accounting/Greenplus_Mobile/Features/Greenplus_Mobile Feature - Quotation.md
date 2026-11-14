---
created: 2026-11-14
status: active
tags: [greenplus, mobile, workshop, quotation]
---

# Greenplus_Mobile Feature - Quotation

Source: [quotation feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_quotation). See [[Greenplus_Mobile - Document Transfers]].

## Quote preparation

The [form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_quotation/presentation/screens/quotation_form_screen.dart) has **Quotation** header, **Stock** line editor and **Images**. Shared `AddStockForm` supplies item rows; the image picker is a plain image grid. It can start empty or receive a prefill from a vehicle inspection. The transfer is applied only while adding a new record, then staff review and save it.

The list also supports a job-order-to-quotation route and a quotation-to-job-sheet route. The receiving flow selects an eligible source for the current registration, carries the document number and maps `MainData`, `Details` and `Images` into the destination form. See [[Greenplus_Mobile - Document Transfers]] for the cross-document rules.

The quotation's `isTransfer` state locks editing, unlike an inspection's `isTransfer` flag. Module lock also affects editability. The [remote data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_quotation/data/datasources/quotation_remote_data_source.dart) saves multipart `Parent`, `Children` and `WKQuotationImages` fields through the Greenplus API. It must preserve existing loaded rows and image metadata during edit.

## Change points

- Review both inbound inspection/job-order and outbound job-sheet transfer routes when changing quotation fields.
- Keep the document's lock rule distinct from inspection and invoice.
- Preserve source identifiers and all price/tax fields when a loaded quote is saved again.

## Quote contract

`/api/WKQuotation` exposes list, `Get`, save, delete and `ItemFilter`; unlike job order, there is no quotation duplicate-document endpoint in the mobile registry. `Get` returns a nested `model` with `Parent`, `Children` and `WKQuotationImages`, plus defaults and lock flags. `save` submits those parts as multipart form data. Keep `ModifiedDate`, document prefix/running number and source identifiers when updating a quote.

The header carries customer, registration, model, project, estimated completion, contact, currency and total/tax information. The form shows stock lines, but the saved header also includes computed totals and values supplied by defaults or the backend. The [quotation field audit](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/workshop_field_audit/wk_quotation.md) records why fields such as customer email, fax and total/tax values need explicit read/write treatment even if they are not prominent in the UI.

Transfer from an inspection seeds a quotation; transfer onward to a job sheet uses eligible-item selection. A transferred quote opens read-only. The route and the record's lock flags are therefore part of the editing contract, not merely navigation details.


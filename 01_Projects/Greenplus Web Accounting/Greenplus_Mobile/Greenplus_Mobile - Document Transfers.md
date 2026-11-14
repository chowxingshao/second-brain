---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, workshop, documents]
---

# Greenplus_Mobile - Document Transfers

Source: [workshop feature code at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop), reviewed 2026-11-14. Related: [[Greenplus_Mobile - Workshop Features]] · [[Greenplus_Mobile - Backend Contract]].

## Implemented handoffs

| Source | Destination | Entry point and data |
| --- | --- | --- |
| Appointment | Job order | The [appointment list](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_appointment/presentation/screens/appointment_list_screen.dart) fetches transfer data and opens a new job-order form with a header prefill. If the vehicle is not registered, it offers registration, links the new registration to the appointment, then retries once. A locked appointment cannot transfer. |
| Job order | Quotation | The [job-order list](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_order/presentation/screens/job_order_list_screen.dart) resolves the registration from the full record, fetches transferable items for that registration, matches the source document number, and opens a new quotation with the matching payload. |
| Vehicle inspection | Quotation, job sheet, invoice | Each destination list opens the [inspection picker](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/shared/document_transfer/presentation/screens/inspection_transfer_picker_screen.dart), then opens its own new-document form with the selected payload. |
| Quotation | Job sheet | The [job-sheet list](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_sheet/presentation/screens/job_sheet_list_screen.dart) opens the [quotation picker](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/shared/document_transfer/presentation/screens/quotation_transfer_picker_screen.dart), then a new job-sheet form. |
| Job sheet | Invoice | The job-sheet list matches its document number in the registration's transferable-item response and opens a new invoice with that payload. |

The inspection and quotation pickers require a registration and at least one selected source. They combine the first selection's `MainData` with all selected `Details` and `Images`. The shared [`DocumentTransferPayload`](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/shared/document_transfer/domain/entities/document_transfer_payload.dart) parses that `{MainData, Details, Images}` shape. The destination form applies it as a prefill; the user still saves the new document. Appointment → job order uses a separate header-only prefill.

## Maintenance implications

Transfers depend on the selected registration, source document number, and backend item-filter response. A missing registration or unmatched document is shown as a transfer error. When changing a source document or save payload, check both its outbound action and each destination's `_applyTransfer` mapping. The [quotation](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_quotation/presentation/screens/quotation_form_screen.dart), [job-sheet](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_sheet/presentation/screens/job_sheet_form_screen.dart) and [invoice](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_invoice/presentation/screens/invoice_form_screen.dart) forms each interpret the shared payload for their own fields.

Some source comments still describe later features as missing. The list actions and form routes above are present in the pinned code.

## Two transfer payload families

Appointment → job order is a header-only path. `GetForTransfer` supplies vehicle/customer/appointment values; the job-order form receives a dedicated prefill with no details or media. An unregistered appointment first creates registration and calls `LinkVehicle` so the job order has a real registration reference.

The other document paths use a `DocumentTransferPayload` with `MainData`, `Details` and `Images`. Picker selections share one main/header source and concatenate the selected line and image arrays. The destination's `_applyTransfer` maps these into its own domain record, including stock detail conversion; it does not simply forward the original wire object. Because the destination may have fields absent from the shared payload, staff complete those fields before save. Job-sheet mechanic and advisor are one example.

## Eligibility and failure modes

The picker needs a registration because eligible sources are fetched for that vehicle. An unmatched source document number, empty selection, locked source or missing registration prevents the handoff. A transfer can also mark the source read-only, but each document's lock rule is different: inspection checks `transferredBy` and module lock; quotation checks transfer state; job sheet checks transfer, module lock and downstream consumers; invoice checks module lock. See the individual feature notes for each rule.

When debugging a transfer, trace **list action → registration/source lookup → picker payload → route arguments → destination `_applyTransfer` → destination save**. A picker that opens successfully does not prove the destination's body preserved every required field.

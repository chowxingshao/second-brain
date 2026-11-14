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

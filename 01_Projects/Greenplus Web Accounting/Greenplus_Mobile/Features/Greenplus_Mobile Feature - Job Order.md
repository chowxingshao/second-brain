---
created: 2026-11-14
status: active
tags: [greenplus, mobile, workshop, job-order]
---

# Greenplus_Mobile Feature - Job Order

Source: [job-order feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_job_order). See [[Greenplus_Mobile - Document Transfers]].

## Work intake

The [form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_order/presentation/screens/job_order_form_screen.dart) is organized into **Job Order**, **Blueprint & Warning Lights**, **Checklist**, **Stock** and **Images**. The header captures vehicle, customer and service context. The blueprint and 14-light dashboard record vehicle condition. The advisor checklist and customer complaints describe work intake. Stock lines use the shared stock editor; images use the plain grid, rather than the before/after image layout used by job sheets and invoices.

Three similarly named concepts have different data: the advisor checklist, warning lights and a stock checklist template. They should not be collapsed into one structure. Current source allows editing stock `Children` on a job order. An older pre-migration comment says otherwise; the current form, record and multipart data source are the relevant implementation.

## Transfers and save

An appointment creates a new job order with **header-only** prefill: registration, vehicle model and brand, customer/contact, remarks, mileage and source appointment ID. The normal shared `DocumentTransferPayload` carries lines and images and is not used for this path. The job-order list also supports handoff to quotation through the registration's transferable-item filter and source document number.

The [remote data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_order/data/datasources/job_order_remote_data_source.dart) sends multipart fields under `Parent`, `Children`, `WKJobOrderImages`, `WarningLights` and nested `Inspections[i].Items[j]`. Its blueprint upload key is `BlueprintImage`; invoice and job sheet use `BlueprintImageFile`. Transfer or module-lock state can make an existing record read-only.

## Change points

- Keep price/tax and other loaded fields in round-trip saves; the [field audit](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/docs/workshop_field_audit) documents earlier data-loss gaps.
- Check blueprint, warning-light and inspection serializers separately from stock lines.
- Keep the appointment prefill and job-order-to-quotation filter aligned with document identifiers.

## Document contract

`/api/WKJobOrder` exposes list, `Get`, save, delete, duplicate-document check and `ItemFilter`. A new form loads defaults, then applies any appointment header prefill. The form's five sections assemble a single document with nested sets: `Children` stock lines, `WarningLights`, inspection categories/items, images and blueprint media. The backend rewrites warning lights and inspections from the submitted arrays, so an edit must send complete sets rather than only changed rows.

`AppointmentID` is a create-time handoff field: the backend can mark the originating appointment Done when it saves the new job order. The current [form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_order/presentation/screens/job_order_form_screen.dart) and [remote data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_order/data/datasources/job_order_remote_data_source.dart) carry it. The older [field audit](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/workshop_field_audit/wk_job_order.md) says this flow was absent at the time of that audit; current code supersedes that statement.

The job-order DTO includes amounts, currency/forex, tax and line price fields that may not be directly editable in every section. The field audit describes an earlier loss of roughly 20 pricing/tax values in `toJobOrderDetail()`. When altering stock lines, compare `Get` mapping and multipart serialization so a routine save does not zero server-owned or web-entered values.


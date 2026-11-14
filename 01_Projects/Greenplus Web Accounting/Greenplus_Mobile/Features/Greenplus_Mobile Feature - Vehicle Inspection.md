---
created: 2026-11-14
status: active
tags: [greenplus, mobile, workshop, inspection]
---

# Greenplus_Mobile Feature - Vehicle Inspection

Source: [vehicle inspection feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_vehicle_inspection). See [[Greenplus_Mobile - Document Transfers]].

## Inspection flow

The [form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_vehicle_inspection/presentation/screens/vehicle_inspection_form_screen.dart) records a mechanic's findings for a registered vehicle. **Details** holds the vehicle, customer, mechanic, advisor and document information. **Checklist** holds customer complaints and item-level findings through [InspectionChecklistInput](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_vehicle_inspection/presentation/widgets/inspection_checklist_input.dart). Checklist templates are a separate setup concern; a finding belongs to this inspection record.

The list supports new, edit and view, and offers transfer into quotation, job sheet and invoice. The shared inspection picker selects one or more eligible inspections for a registration and combines the first selected `MainData` with all selected `Details` and `Images`. The destination form creates a **new** document with that prefill; the selection is not itself the save.

An inspection becomes read-only when `transferredBy` is nonempty or the accounting module period is locked. `isTransfer` means it originated from another document and does not alone trigger this lock. This differs from the quotation and job-sheet lock rules. The [data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_vehicle_inspection/data/datasources/vehicle_inspection_remote_data_source.dart) also handles a missing job-order reference as an expected empty result, rather than treating every `status:false` as a fatal network error.

## Change points

- Maintain the distinction between inspection checklist data and job-order checklists.
- Check the source picker and all three destination forms when changing transfer fields.
- Some comments in this form describe job-order integration as future work; check the current routes and list actions before relying on those comments.

## Wire and checklist model

Unlike image-bearing workshop documents, inspection save is **plain JSON** with a `Parent` and `Details` array. Its `/api/WKVehicleInspection` controller exposes list, `Get`, save, delete, duplicate-document check, transfer data/item filter and reference-by-document lookup. The [endpoint registry](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart) also names `GetFromJobOrder`; a declared endpoint alone does not prove a user-facing creation path.

The parent carries registration, customer, model/brand, mileage, mechanic, service advisor, complaints, document date and cancellation state. Checklist detail rows carry each item finding. The read path includes hidden identifiers and document-number metadata needed on update; the backend checks `ModifiedDate` for concurrent edits. The [field audit](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/workshop_field_audit/wk_vehicle_inspection.md) found the currently modeled parent fields preserved at the audit point.

An inspection consumed by a later document shows a read-only explanation. A missing reference is a normal lookup result in one code path; make sure that case does not become a generic failure banner if the network interceptor changes.


---
created: 2026-11-14
status: active
tags: [greenplus, mobile, workshop, job-sheet]
---

# Greenplus_Mobile Feature - Job Sheet

Source: [job-sheet feature at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_job_sheet). See [[Greenplus_Mobile - Backend Contract]].

## Execution record

The [form](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_sheet/presentation/screens/job_sheet_form_screen.dart) has **Job Sheet** header, **Stock** with a vehicle blueprint, and **Images** in before/after layout. It supports new, edit and view, and can start from either a quotation or vehicle inspection. That transfer fills common header, stock and image data; mechanic and service advisor must be chosen separately because the shared transfer payload does not contain them.

The VIN/mileage maintenance schedule picker can suggest stock items through the shared stock form's pending-items hook. Blueprint annotation opens an editor and returns an image for the job sheet. `WKJobsheetRepairs` are loaded and carried forward without a dedicated editing UI. The lock rule combines `isTransfer`, module-period lock and nonempty `transferredBy`.

The [remote data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_job_sheet/data/datasources/job_sheet_remote_data_source.dart) uses multipart `Parent`, `WKJobsheetDetails`, `WKJobsheetRepairs`, `WKJobsheetImages` and `BlueprintImageFile`. The backend recreates detail rows on save. For a completed line, `CompletedBy` and `CompletedDate` must be returned from the loaded record; omitting them silently restamps the line with the latest editor and time. Newly completed lines may leave those fields null for the backend to stamp.

## Downstream and change points

The job-sheet list can transfer an eligible record into a new invoice using its registration and source document number. Change line status and completion metadata together with both DTO round-trip and invoice transfer logic. Keep the before/after images and repairs array when editing an existing sheet.

## Status and saved fields

The `/api/WKJobsheet` endpoint family has list, `Get`, save, delete, `ItemFilter` and `updateDetailStatus`. The lowercase `sheet` spelling is intentional in the registry. `Get` distinguishes parent, `WKJobsheetDetails`, `WKJobsheetRepairs` and images. Job-sheet status shown in the form is derived by the backend from `JobsheetStatusID`; it is not an independent editable status field.

The backend saves monetary totals and tax fields even when the form is mainly about workshop execution. The [job-sheet field audit](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/workshop_field_audit/wk_job_sheet.md) documents an earlier bug that zeroed totals and dropped tax-adjustment fields on a read/edit/save cycle. The current mappings preserve these fields; changing the shared `StockDetail` conversion can reintroduce the loss across job sheet, quote and invoice.

Completion metadata is a separate invariant from aggregate status. Updating a line to done lets the backend stamp a new completion time; resaving an already-done line must return its original `CompletedBy`/`CompletedDate`. The `updateDetailStatus` action and full-document save must agree on that behavior.


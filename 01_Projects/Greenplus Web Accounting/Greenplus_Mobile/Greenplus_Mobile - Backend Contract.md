---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, backend, api]
---

# Greenplus_Mobile - Backend Contract

Source: [contract guide at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/15-backend-contract.md) and the linked implementation, reviewed 2026-11-14. Related: [[Greenplus_Mobile]] · [[Greenplus_Mobile - API and Networking]].

The mobile client speaks to a long-lived Greenplus API with several different wire conventions. These are part of the working contract. A generic request builder would change data the backend expects.

| Contract point | What the client does | Source |
| --- | --- | --- |
| In-band failure | [GsStatusInterceptor](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/interceptors/gs_status_interceptor.dart) treats HTTP 2xx with top-level `status: false`, `0` or `"false"` as a failure; it leaves `status: 409` for duplicate-login handling | [interceptor](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/interceptors/gs_status_interceptor.dart) |
| Expected negative answers | Some lookup data sources turn a specific `status: false` back into a meaningful domain result, such as “registration not duplicate” or “no inspection reference” | [registration data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_registration/data/datasources/registration_remote_data_source.dart), [inspection data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/workshop/wk_vehicle_inspection/data/datasources/vehicle_inspection_remote_data_source.dart) |
| Save bodies | Masters may need an `item` envelope plus top-level fields, flattened fields only, or a document-specific JSON/multipart body | [GsSaveBody](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/gs/gs_save_body.dart) |
| Multipart | Document uploads flatten nested fields with dotted/indexed names such as `Parent.X` and `Children[0].Y`; the blueprint file key differs between document types | [GsFormData](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/gs/gs_form_data.dart) |
| Dates and IDs | A sentinel date can stand in for null on save; `compressedId` from VIN lookup is an external vehicle key reused for maintenance-schedule queries | [JSON helpers](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/gs/json_helpers.dart), [VIN feature](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/vin) |
| Paths and hosts | Endpoint casing varies; report generation can use a separate host | [API registry](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart), [Env](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/config/env.dart) |

The [full preservation checklist](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/15-backend-contract.md) names the save shape and field-level exceptions per feature. Check the corresponding Greenplus backend controller before changing a request body. The [backend repository](https://github.com/greenstem-web/Greenplus_Backend) contains matching workshop controllers such as [WKJobOrder](https://github.com/greenstem-web/Greenplus_Backend/blob/48ae5568/GreenplusAPI/Controllers/WKJobOrderController.cs) and [WKJobsheet](https://github.com/greenstem-web/Greenplus_Backend/blob/48ae5568/GreenplusAPI/Controllers/WKJobsheetController.cs).

## Save-shape map

| Shape | Current use | Consequence of changing it |
| --- | --- | --- |
| `GsSaveBody.withItemEnvelope` duplicates fields at top level and under `item` | Car brand/model, inventory brand, mechanic, advisor, job-sheet status, service/visit type, time-slot exception | Removing either copy can stop controller model binding |
| `GsSaveBody.flattened` sends top-level fields without `item` | UOM, category, item type and workshop checklist item | Adding an envelope changes the bound request |
| Raw or custom JSON | Appointment, registration, vehicle inspection, time-slot settings and inspection checklist | Each has its own expected query/body split or whole-object layout |
| `GsFormData` multipart | Stock item, job order, quotation, job sheet, invoice | Nested and file keys must use the document's precise names |

The [contract guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/15-backend-contract.md) predates Vehicle Type's addition; inspect that feature directly. `GsFormData` flattens nested maps/lists to names such as `Parent.X`, `Children[0].Y` and `Inspections[0].Items[1].ItemKey`, omitting nulls. Job order uploads a `BlueprintImage`; job sheet and invoice upload `BlueprintImageFile`. The image slots can carry supported video media through the shared picker, with client size/type limits.

## Fields that must survive edits

- **Registration:** the backend writes all Additional Info fields on every save, even for a company whose section is hidden. Omission clears web-entered data.
- **Job sheet:** the backend recreates detail rows; omit `CompletedBy` and `CompletedDate` and a completed row gets restamped during an unrelated edit.
- **Invoice:** serial/batch selections are required for tracked stock and must be read back on edit. `WarrantyPeriod` on invoice lines and stock items must also round-trip. `TrackingType` is metadata supplied by stock, not a field to write.
- **Stock item:** distributor-managed items are read-only from mobile because the backend rejects save/delete and sync owns them.
- **Dates/VIN:** `0001-01-01T00:00:00` is used where a backend non-nullable date needs an empty value; `compressedId` is a VIN-service key reused for maintenance schedule queries, not an ordinary registration ID.

The repository's [workshop field audits](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/docs/workshop_field_audit) explain prior silent data loss in document round trips. A form field's absence from the screen is not evidence that its DTO field can be removed.

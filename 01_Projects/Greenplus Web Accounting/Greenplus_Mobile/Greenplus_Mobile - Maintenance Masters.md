---
created: 2026-11-14
status: active
tags: [greenplus, mobile, maintenance, backend]
---

# Greenplus_Mobile - Maintenance Masters

Source: [maintenance feature tree at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/maintenance), [endpoint registry](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart) and [contract guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/15-backend-contract.md). Related: [[Greenplus_Mobile - Workshop Features]] and [[Greenplus_Mobile - Backend Contract]].

## Why these masters matter

Maintenance records supply dropdowns and business rules used in the seven workshop documents. They are not seven more document types: changing a mechanic, visit type, vehicle type, stock item or time slot changes what staff can select or book elsewhere. Each feature has its own data source, repository, Riverpod controller and screen under `lib/features/maintenance`.

| Feature folder | API base | Role in the app | Save convention |
| --- | --- | --- | --- |
| `brand` | `/api/Brand` | Inventory/item brand; distinct from vehicle car brand | Item envelope |
| `car_brand` | `/api/CarBrand` | Vehicle make, used by registration | Item envelope |
| `car_model` | `/api/CarModel` | Vehicle model filtered by car brand | Item envelope |
| `category` | `/api/Categories` | Stock category; plural API base | Flattened |
| `inspection_checklist` | `/api/WKInspectionChecklist` | Whole inspection checklist tree | Bespoke whole-object |
| `item_type` | `/api/ItemType` | Stock item classification | Flattened |
| `jobsheet_status` | `/api/WKJobsheetStatus` | Job-sheet status choices | Item envelope |
| `mechanic` | `/api/Mechanic` | Mechanic selection for workshop work | Item envelope |
| `service_advisor` | `/api/ServiceAdvisor` | Advisor selection for intake and documents | Item envelope |
| `stock_item` | `/api/Stock` | Inventory item, shelves, alternates, images and warranty | Bespoke multipart |
| `time_slot_exception` | `/api/WKTimeSlotException` | Exceptions to booking availability | Item envelope |
| `time_slot_setting` | `/api/WKTimeSlotSetting` | Week/slot schedule and availability | Bespoke whole-week |
| `type_of_service` | `/api/WKTypeOfService` | Service classification on documents | Item envelope |
| `uom` | `/api/UOM` | Unit of measure for stock and lines | Flattened |
| `vehicle_type` | `/api/WKVehicleType` | Vehicle type, including registration Additional Info | Item envelope |
| `visit_type` | `/api/WKVisitType` | Visit classification | Item envelope |

The older backend-contract guide counts 15 masters because vehicle type was added later. Current [vehicle-type feature](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/maintenance/vehicle_type), route and endpoint registry make the current count 16. Its [data source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/features/maintenance/vehicle_type/data/datasources/vehicle_type_remote_data_source.dart) uses `GsSaveBody.withItemEnvelope`.

## Special behavior

- **Stock item:** `Parent`, `StockShelfChildren`, `StockAlternateChildren` and `StockImages` are multipart fields. A distributor-managed item opens view-only because the backend rejects edits and deletes. `WarrantyPeriod` must survive an edit or the saved default warranty clears. Document-line stock lookup uses `activeOnly=true` and `excludeDistributorHidden=true`, while a previously selected item remains resolvable by ID.
- **Time-slot setting and exception:** the appointment form queries availability for a selected date and lets the backend validate again on save. These settings affect whether an appointment can actually be booked, not merely which chip looks selectable.
- **Inspection checklist:** this master controls template structure. An inspection's per-vehicle findings are stored in [[Greenplus_Mobile Feature - Vehicle Inspection]] and a job-order advisor checklist is a different concept.
- **Code checking:** most simple masters have duplicate-code checks, but time-slot exception, time-slot setting and inspection checklist do not. Verb casing differs even within a single controller; use exact strings from `ApiEndpoints`.

## Maintenance checklist

When adding or changing a master, read its endpoint constants, DTO, remote data source and form together. Confirm the request body shape and whether the value is consumed by a document picker. A successful API response alone does not prove a form round trip preserved fields that another client wrote.


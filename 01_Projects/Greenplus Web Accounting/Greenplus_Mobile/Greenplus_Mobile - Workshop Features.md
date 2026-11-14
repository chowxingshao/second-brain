---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, workshop, features]
---

# Greenplus_Mobile - Workshop Features

Source: [feature tree at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features), reviewed 2026-11-14. Related: [[Greenplus_Mobile]] · [[Greenplus Web Accounting - Mobile and Web]].

## Workshop documents

| Record | What staff capture | Feature note |
| --- | --- | --- |
| Appointment | Booking date, available slot, customer and registered or walk-in vehicle | [[Greenplus_Mobile Feature - Appointment]] |
| Registration | Vehicle identity, owner, mileage, next service and optional commercial-vehicle data | [[Greenplus_Mobile Feature - Registration]] |
| Vehicle inspection | Mechanic findings and complaints against a checklist | [[Greenplus_Mobile Feature - Vehicle Inspection]] |
| Job order | Intake, condition blueprint, warning lights, checklist and stock lines | [[Greenplus_Mobile Feature - Job Order]] |
| Quotation | Proposed stock/service lines, prices and images | [[Greenplus_Mobile Feature - Quotation]] |
| Job sheet | Work execution, line status, repairs and before/after images | [[Greenplus_Mobile Feature - Job Sheet]] |
| Invoice | Bill, payment and stock-moving lines with serial/batch picks | [[Greenplus_Mobile Feature - Invoice]] |

The seven primary workshop document feature folders are [appointment](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_appointment), [vehicle registration](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_registration), [vehicle inspection](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_vehicle_inspection), [job order](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_job_order), [quotation](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_quotation), [job sheet](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_job_sheet) and [invoice](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/wk_invoice). Each has its own domain, data and presentation code. The [endpoint registry](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart) maps these screens to Greenplus workshop controllers.

These records connect through explicit transfer and reference flows. [Shared document-transfer UI](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/shared/document_transfer) includes pickers for carrying information between documents; document-specific repository code preserves the backend's required body shape. [VIN support](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/vin), [vehicle service records](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/vehicle_service_record), and [stock detail](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/shared/stock_detail) support the wider workflow.

## Maintenance and setup

There are **16 current folders** under [maintenance](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/maintenance): brand, car brand, car model, category, inspection checklist, item type, job sheet status, mechanic, service advisor, stock item, time-slot exception, time-slot setting, type of service, unit of measure, vehicle type and visit type. Most expose list/form flows; some have specialized settings or whole-object saves.

[[Greenplus_Mobile - Maintenance Masters]] maps each of these folders to its controller and save shape. The distinction matters because a stock item is a multipart, image-bearing inventory record, while time-slot settings and inspection checklists save whole structures instead of ordinary list rows.

The repository [overview](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/01-overview.md) still says 15 masters. Current [Vehicle Type routes](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/app/router/app_router.dart) and [API entries](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart) confirm the sixteenth feature. Use the current code count when planning changes.

## Other app areas

[Dashboard](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/dashboard), [customer](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/customer), [profile](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/profile), [reports](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/reports) and [text scanner](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/text_scanner) complete the staff workflow. The app also has [localization](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/l10n) for English, Malay and Chinese.

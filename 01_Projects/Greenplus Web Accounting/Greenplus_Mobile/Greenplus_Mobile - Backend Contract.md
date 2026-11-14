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

---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, api, networking]
---

# Greenplus_Mobile - API and Networking

Source: [network layer at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/core/network), reviewed 2026-11-14. Related: [[Greenplus_Mobile]] · [[Greenplus_Mobile - Backend Contract]].

## Request pipeline

Feature data sources use [BaseApi](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/base_api.dart), which wraps Dio and returns typed `Result<T>` values. [dio_client.dart](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/dio_client.dart) installs interceptors in order: bearer auth and one-time refresh/replay, Greenplus server flags, in-band `status: false` handling, typed error normalization, then logging. A separate Dio/BaseApi pair handles report generation using `REPORT_BASE_URL`, falling back to the main API URL when unset.

The [central endpoint registry](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/network/api_endpoints.dart) preserves the real backend path strings and their inconsistent casing. Data sources should reference these constants rather than infer a new path from a neighboring feature.

| Surface | Example routes in the registry | Owner in Mobile |
| --- | --- | --- |
| Session | `/oauth/token`, `/OAuth/RefreshToken`, `/api/UserCompany/switch` | [auth](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/auth) and [switch company](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/switch_company) |
| Lookups | `/api/Utilities/...` | [utility](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/utility) and document pickers |
| Workshop records | `/api/WKAppointment`, `/api/WKRegistration`, `/api/WKJobOrder`, `/api/WKJobsheet`, `/api/WKQuotation`, `/api/WKInvoice` | [workshop features](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop) |
| Setup/master data | `/api/WKVehicleType` and other maintenance controllers | [maintenance features](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/maintenance) |
| Reports and VIN | Report endpoints and `/api/Vin/hwvin` | [reports](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/reports), [VIN](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/vin) |

The [Greenplus backend controllers](https://github.com/greenstem-web/Greenplus_Backend/tree/48ae5568/GreenplusAPI/Controllers) provide the server counterpart. Some report generation uses a second configured host, so endpoint and host selection are separate decisions. See [[Greenplus_Mobile - Backend Contract]] for the body and response conventions that matter when changing calls.

## Response and retry behavior

An HTTP 2xx does not guarantee success: `GsStatusInterceptor` converts top-level `status:false`, numeric `0` or string `"false"` into a typed error. Some data sources intentionally reinterpret this as an expected negative lookup, such as “registration number is not duplicate” or “inspection reference absent.” An HTTP 409 during login has a separate duplicate-session prompt. Do not move these cases into a single generic toast.

On 401, the auth interceptor sends one refresh request through a separate Dio instance. Concurrent failed calls share that refresh, then their original requests replay once through the normal chain. A second 401 does not loop indefinitely. Refresh-token rotation makes the single-flight guard material. The report client uses its own configured host and does not participate in the same main-host refresh replay.

## Endpoint families to check

The registry has document-specific paths beyond basic list/get/save/delete: appointment status and vehicle link, registration duplicate checks and vehicle lookups, inspection transfer/reference, document item filters, VIN/OCR, stock serial/batch availability, and document navigation neighbors. For instance, registration uses `/api/WKRegistration`, while appointments use `/api/Appointment`; a naming guess would be wrong. `/api/WKJobsheet` has lowercase `sheet`, whereas `/api/WKJobOrder` follows another spelling. Preserve the exact registry strings and consult the matching backend controller before changing a path.

For a failing feature, inspect host selection, bearer token, endpoint casing, response `status`, request shape and feature-specific recovery in that order. A green HTTP status with `status:false` is an application failure, while a report-host 401 has different retry behavior from a main-host 401.

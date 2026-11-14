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

---
created: 2026-11-14
status: active
tags: [despatch, backend, api]
---

# Despatch_Backend - API Reference

Route map from [controllers at `ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Controllers), reviewed 2026-11-14. Paths below include the backend's `/api` prefix. This is a grouped navigation reference; request and response fields remain in the linked controllers and DTOs.

| Controller | Routes and purpose |
| --- | --- |
| [Auth](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) | `POST /api/auth/mobile-login`, `mobile-auto-login`, `mobile-logout`, `website-login`, `forget-password`, `verify-otp`, `reset-password`: Cloud Verification bridge and Despatch session creation |
| [Consignment](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentController.cs) | `GET/POST /api/Consignment`; `GET/PUT/DELETE /api/Consignment/{id}`; `POST reserve/{code}`, `unreserve/{code}`, `unreserve-all`, `collect/{code}`, `start/{code}`, `complete/{code}`, `optimize-route`, `reset-and-optimize-route`, `assign` |
| [ConsignmentDetail](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentDetailController.cs) | Detail CRUD and full-detail reads: `GetAllConsignmentWithFullDetails`, `GetAllConsignmentWithFullDetailsByDispatcher`, `GetConsignmentWithFullDetailsByCode/{code}`, `GetConsignmentWithFullDetailsByToken/{token}` |
| [Route](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/RouteController.cs) | `POST /api/Route/confirm`, `GET /api/Route/active` |
| [Tracking](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs) | `POST /api/Tracking/breadcrumbs/batch`, `GET /api/Tracking/breadcrumbs` |
| [Dispatcher](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/DispatcherController.cs) | Dispatcher CRUD, current dispatcher lookup and status update |
| [Report](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ReportController.cs) | `GET /api/Report/dispatcher-summary` |
| [Customer](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/CustomerController.cs) | `PUT /api/Customer/UpdateLocation` |
| [User](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/UserController.cs) | `POST /api/user/uploadProfileImage` |
| [Mqtt](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/MqttController.cs) | Status, publish, publish JSON, subscribe and unsubscribe endpoints; [startup](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs) currently comments out the MQTT service registration |

## Contracts and access

Most data controllers use [BaseController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) to return an `ApiResponseDto` with success, data, message and status code. Completed auth login responses are a different shape containing tokens and a session ID. [Startup middleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Program.cs) excludes `/api/auth` from its custom token/session check; other paths require it. Controller attributes alone do not describe the whole access rule.

See [[Despatch_Backend - Auth and Sessions]] and [[Despatch_Backend - Consignment and Route Flow]] for semantics.

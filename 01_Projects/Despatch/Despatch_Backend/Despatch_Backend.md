---
created: 2026-11-14
status: active
tags: [despatch, backend, dotnet, cloud-verification]
---

# Despatch_Backend

Repository: [Despatch_Backend](https://github.com/greenstem-web/Despatch_Backend). Source reviewed at [`ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391) on 2026-11-14.

## Notes

- [[Despatch_Backend - Architecture]] - layers, request pipeline, tenant selection and external services.
- [[Despatch_Backend - Data Model]] - consignment, dispatcher, route, stop and breadcrumb records.
- [[Despatch_Backend - Auth and Sessions]] - Cloud Verification login bridge and request sessions.
- [[Despatch_Backend - Consignment and Route Flow]] - delivery state changes, route generation and notifications.
- [[Despatch_Backend - API Reference]] - grouped controller route map.
- [[Despatch_Backend - Tracking and Persistence]] - tenant unit-of-work lifecycle, breadcrumb ingestion and reads.

The ASP.NET Core API behind [[Despatch_Mobile]] and [[Despatch_Frontend|Despatch Web]]. It handles consignments, dispatchers, route confirmation and optimization, tracking breadcrumbs, reports and customer data. Its data layer uses DevExpress XPO against the selected customer's database.

Google Distance Matrix and Routes APIs are central to delivery planning; see [[Despatch - Maps and Route Planning]].

## Cloud Verification connection

This repository is Despatch's direct bridge to [[Cloud Verification]]. Its [auth controller](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs) forwards mobile login, auto-login, logout and website login to Cloud Verification. Password reset steps are forwarded too. The [mobile login request](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Dtos/AuthenticationDtos/MobileLoginRequestDto.cs) defaults `ApplicationCode` to `DPA`.

Cloud Verification's step flags are returned to Mobile for company selection, device registration or approval, and force login. On full success, the backend turns the returned database credential into an in-memory [connection session](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs) and returns its ID with the token. The session selects the tenant database for later requests. The backend also creates the dispatcher in that database if absent; registration failure is nonfatal.

For protected requests, [authentication middleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/AuthenticationMiddleware.cs) requires a token and `X-Session-Id`. [User middleware](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/Middleware/UserMiddleware.cs) refreshes expired mobile access tokens through Cloud Verification. [Consignment assignment](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs) sends a Cloud Verification notification for `DPA` to the selected dispatcher's email.

See [[Despatch - Cloud Verification Integration]] for the full flow and [[cloudverification-api - Mobile Login Flow]] for Cloud Verification's checks.

## Business API

- [Consignments](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentController.cs): CRUD, reserve, collect, start, complete, optimize route and assign eligible returns.
- [Routes](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/RouteController.cs): confirm and fetch an active route.
- [Tracking](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs): upload and read location breadcrumbs.
- [Reports](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ReportController.cs): dispatcher summary.

## Operational note

Connection sessions are held in process memory and expire after eight hours without access. A restart or a request routed to another backend instance without shared session state can make an otherwise valid Cloud Verification token unusable until the user logs in again.

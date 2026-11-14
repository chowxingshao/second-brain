---
created: 2026-11-14
status: active
tags: [despatch, backend, data-model]
---

# Despatch_Backend - Data Model

Source: [models at `ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Models), reviewed 2026-11-14. Related: [[Despatch_Backend]] · [[Despatch_Backend - Architecture]].

## Tenant and identity

[[Cloud Verification]] chooses the company and returns database connection details at login. Despatch Backend holds those details in a [connection session](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConnectionSessionService/ConnectionSessionService.cs). The session ID selects the customer database for XPO queries. The [dispatcher model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Dispatcher.cs) records code, name, email, contact, status, optional device token and last activity. Mobile login creates a dispatcher row if none exists for that email.

## Core records

| Record | Key and links | Purpose |
| --- | --- | --- |
| [Consignment](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Consignment.cs) | `ConsignmentCode`; references customer, reserved dispatcher and assigned dispatcher | Delivery state, timestamps, return reason, customer link token, proof image URLs and route geometry |
| [ConsignmentDetail](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/ConsignmentDetail.cs) | Detail code; consignment and stock codes | Stock line and quantity |
| [Customer](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Customer.cs) | Customer code | Customer identity, delivery address and coordinates |
| [DispatchRoute](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/DispatchRoute.cs) | Route code; dispatcher code | Versioned multi-stop plan, origin, overall polyline, totals and lifecycle state |
| [DispatchRouteStop](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/DispatchRouteStop.cs) | Stop code; route and consignment codes | Confirmed stop order, coordinates, leg geometry and cumulative ETA |
| [Breadcrumb](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Breadcrumb.cs) | Client-generated breadcrumb code | Dispatcher GPS fix with capture and receipt times; duplicate upload is idempotent |

## Status and history

Consignment statuses in the [model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Consignment.cs) are `Created`, `Reserved`, `Collected`, `OnTheWay`, `Completed`, `Returned` and `Cancelled`. Return is also represented by `IsReturn`, `ReturnReason` and `ReturnDesc`. Dispatcher status is `Offline`, `Available`, `ReadyForDelivery`, `OutForDelivery` or `Busy`.

Route re-optimization creates a new route version and supersedes the old one. A route stop does not store its own delivery status; readers derive that from the referenced consignment. Breadcrumbs are append-only, and their client-generated key allows retrying a batch after a lost acknowledgement.

See [[Despatch_Backend - Consignment and Route Flow]] for the operations that change these records.

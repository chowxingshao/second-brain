---
created: 2026-11-14
status: active
tags: [despatch, backend, consignment, routes]
---

# Despatch_Backend - Consignment and Route Flow

Source: [ConsignmentService at `ef73391`](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs), reviewed 2026-11-14. Related: [[Despatch_Backend - Data Model]] · [[Despatch_Mobile - Delivery Workflow]] · [[Despatch_Frontend - Operations Screens]].

## Dispatcher journey

1. A new consignment starts as `Created`. A dispatcher can reserve it; the backend records `ReservedBy` and the reservation time. Reserving an item assigned to someone else or already collected is rejected.
2. Collection records the assigned dispatcher and collection time. The route can then be optimized from the dispatcher's position. A confirmation response can be required if a new action would reset an optimized route.
3. The dispatcher confirms an ordered multi-stop route. The backend stores a [DispatchRoute](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/DispatchRoute.cs) header and [stops](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/DispatchRouteStop.cs). Re-optimization supersedes the previous active route rather than rewriting its history.
4. Starting a consignment moves it into delivery and computes a route from the current position. Completion records remarks and uploaded proof images. The [consignment model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Consignment.cs) also carries return fields and final status.

The [route service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/RouteService/RouteService.cs) calls Google Distance Matrix to rank destinations by distance from the origin, then Google Routes for road geometry and estimates. Its multi-stop path falls back to Haversine calculations if the route API fails; that fallback is an estimate rather than a road path. See [[Despatch - Maps and Route Planning]].

## Web assignment and notification

The operations dashboard calls `POST /api/Consignment/assign` with consignment and dispatcher codes. The backend updates the tenant consignment, then asks [[Cloud Verification]] to send a `DPA` notification to the assigned dispatcher's email. The notification is started without waiting for its result, so assignment does not depend on push delivery.

## Tracking

[[Despatch_Mobile]] sends batches of GPS breadcrumbs to [TrackingController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs). The client-generated breadcrumb ID makes repeated batch uploads safe. [[Despatch_Frontend|Despatch Web]] reads breadcrumbs for the driven path and separately subscribes to MQTT for current position. See [[Despatch_Frontend - Live Tracking]].

The authoritative operations are in [ConsignmentController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentController.cs) and [RouteController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/RouteController.cs).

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

The operations dashboard calls `POST /api/Consignment/assign` with consignment and dispatcher codes **for a return consignment**. [AssignConsignment](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs) rejects an ordinary consignment, an already assigned return, or an unknown dispatcher. A successful return assignment records the dispatcher and collection time, sets status to `Collected`, then asks [[Cloud Verification]] to send a `DPA` notification. Assignment does not depend on push delivery.

## Transition rules that affect the UI

| Action | Preconditions and consequence |
| --- | --- |
| Reserve | Only an unreserved, uncollected consignment; reserves to the current dispatcher. If the dispatcher has already optimized work, the service returns a confirmable reset warning unless `force` is used. |
| Unreserve / unreserve all | The current dispatcher may release only their own uncollected reservations; bulk release targets reserved work. |
| Collect | Cannot take another dispatcher's collection or reservation. An optimized route can trigger the same confirmable reset path. |
| Start | Requires this dispatcher to have collected the consignment. Multiple on-hand items require route optimization; an existing OnTheWay consignment blocks starting another. Sets the consignment `OnTheWay`, stores single-destination route data, creates a customer-page token and marks the dispatcher `OutForDelivery`. |
| Complete | Requires current dispatcher and `OnTheWay`. Repeating completion of an already completed item returns success. Accepts up to five image files, each an image below 10 MB; stores remarks, proof URLs and completion time. Dispatcher becomes `ReadyForDelivery` if more work remains, otherwise `Available`. |

These rules live in [ConsignmentService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs); a client-side button state is not authority. `canRetry` represents a confirmable operation and is surfaced by Mobile's typed error path.

## Optimization versus confirmation

`optimize-route` proposes an order from the dispatcher's current origin. It does not by itself persist a confirmed route. `POST /api/Route/confirm` persists a versioned header and ordered stops after the dispatcher accepts an order. [GetActiveRoute](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs) joins saved stop rows back to current consignments so stop status is live. A fallback plan with no overall road polyline still has distance/ETA estimates; the reader infers fallback from the missing polyline.

## Tracking

[[Despatch_Mobile]] sends batches of GPS breadcrumbs to [TrackingController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs). The client-generated breadcrumb ID makes repeated batch uploads safe. [[Despatch_Frontend|Despatch Web]] reads breadcrumbs for the driven path and separately subscribes to MQTT for current position. See [[Despatch_Frontend - Live Tracking]].

The authoritative operations are in [ConsignmentController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentController.cs) and [RouteController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/RouteController.cs).

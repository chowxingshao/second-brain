---
created: 2026-11-17
tags: [despatch, despatch-api, module, route]
status: active
---

# despatch-api Module - Route

Ordering a dispatcher's collected consignments into a delivery run and storing it as a versioned multi-stop route. The phone first asks for a suggested order (**optimize**). The dispatcher can change it, then **confirms** it, and the API asks Google Routes for one route through every stop in that order. The confirmed route, with per-leg geometry and running ETAs, is what the website's live tracking draws. Re-confirming replaces the route with a new version.

Related: [[despatch-api]] · [[despatch-api Module - Consignment]] · [[despatch-api Module - Tracking]] · [[despatch-api - Data Model]] · [[Despatch Management - Maps and Route Planning]] · [[despatch-mobile - Delivery Workflow]] · [[despatch-web - Live Tracking]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [RouteController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/RouteController.cs) · [ConsignmentController (optimize)](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ConsignmentController.cs) · [RouteService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/RouteService/RouteService.cs) · [ConsignmentService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/ConsignmentService/ConsignmentService.cs) · [DispatchRoute model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/DispatchRoute.cs)

## Endpoints

| Method and route | Purpose |
| --- | --- |
| `POST api/Consignment/optimize-route` | Suggest an order for my collected consignments; body = origin `{ latitude, longitude }` |
| `POST api/Consignment/reset-and-optimize-route` | The same, also re-ordering a consignment already on the way |
| `POST api/Route/confirm` | Confirm an order: `{ origin, consignmentCodes[] }` → new active route |
| `GET api/Route/active?dispatcherCode=` | My active route, or another dispatcher's when `dispatcherCode` is given (website). `data: null` when none |

All use the company's Google Maps API key from the caller's token claim.

## Optimize

1. If I still hold **reserved** (not collected) consignments, a confirmable error lists them (`canRetry`).
2. Needs at least one `Collected` or `OnTheWay` consignment.
3. With one consignment, it is returned as is.
4. With several, `OptimizeRouteForMultipleConsignmentsAsync` calls the Google **Distance Matrix** API from the origin to every customer. It then **sorts by driving distance from the origin**, nearest first. This is not a true route optimisation: it never considers stop-to-stop distances, so a run can zig-zag.
5. If Distance Matrix fails or is not enabled (`REQUEST_DENIED`), it falls back to straight-line (haversine) distance and estimates time at **40 km/h**.
6. The dispatcher becomes `ReadyForDelivery`, which unlocks Start (see [[despatch-api Module - Consignment#State machine]]).

The response lists consignments with distance and minutes from the origin. Nothing is stored except the dispatcher's status.

## Confirm

1. Needs at least one code. Each code must be mine, `Collected` or `OnTheWay`, with customer coordinates. Others are **skipped silently**, and if none remain: "No valid consignments to build a route."
2. Calls Google Routes `computeRoutes` once with every stop as a waypoint **in the given order** (`optimizeWaypointOrder = false`, drive, traffic-aware). The field mask asks for duration, distance, overall polyline and legs.
3. Every active route of this dispatcher is set to `Superseded`, with `SupersededAt` and `SupersededByRouteCode`.
4. Inserts the new `DispatchRoute` (version = highest previous + 1, `Active`, origin, overall polyline, totals) and one `DispatchRouteStop` per stop (order, consignment, customer and coordinate snapshot, leg polyline, **cumulative ETA in minutes**), all in one XPO commit.
5. If Google fails, the route is still stored with a **null overall polyline**. That null is the only marker of a fallback route.

## Active route

Returns the header plus stops. Each stop's delivery status is read **live from its consignment**, not frozen in the stop row, so a completed delivery shows as completed on the route at once.

## Known issues

1. "Optimize" is a nearest-to-start sort, not a route optimisation.
2. Any signed-in user can read any dispatcher's active route through `dispatcherCode`.
3. Invalid codes in a confirm are dropped without telling the caller which ones.
4. `RouteStatus.Completed` and `Cancelled` exist, but nothing sets them: a finished run stays `Active` until the next confirm supersedes it.

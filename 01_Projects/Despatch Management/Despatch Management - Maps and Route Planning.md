---
created: 2026-11-14
status: active
tags: [despatch, google-maps, routes, tracking]
---

# Despatch Management - Maps and Route Planning

**Mapping is a defining part of Despatch.** Delivery planning depends on Google's routing and distance services, and the operations dashboard uses Google Maps to display the resulting plans beside live and recorded driver movement. [[Cloud Verification]] supplies identity and company context; Despatch uses that context to get map configuration and delivery data.

Last checked against source: 2026-11-17. Source reviewed: [backend `ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391), [web `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb), [mobile `503b7f7`](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7). No map or route API was called while writing this note.

## Which part uses Google

| Part | Google or map role | Source |
| --- | --- | --- |
| [[despatch-api]] | Reads a Google Maps key from the authenticated token claim; calls Distance Matrix for distance/duration while ordering consignments and Routes API `computeRoutes` for road geometry and estimates | [RouteService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/RouteService/RouteService.cs), [PrincipalClaimsService](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/PrincipalClaimsService/PrincipalClaimsService.cs) |
| [[despatch-web\|Despatch Web]] | Renders Google Maps markers and polylines; decodes Backend geometry and overlays MQTT positions and breadcrumbs | [Map component](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/Map.js), [LocationPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) |
| [[despatch-mobile]] | Requests route optimization/confirmation from Backend, records GPS and opens an installed navigation app such as Google Maps or Waze | [ConsignmentRemoteDataSource](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/consignment/data/datasources/consignment_remote_data_source.dart), [dispatch detail screen](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_detail_screen.dart) |

Mobile does not embed the web dashboard's Google map. It uses `map_launcher` to hand navigation to an installed app. The backend is where Google's route and distance HTTP APIs are called.

## Plan, actual journey and fallback

1. Mobile sends the dispatcher's origin and selected consignments to Backend. Backend obtains the map key from the token and asks Distance Matrix for distances and durations. The current optimization sorts each destination by its distance from the original starting point; it does not solve for the shortest overall trip.
2. On confirmation, Backend asks Routes API for the ordered trip and stores an overall encoded polyline plus per-stop leg metrics in `DispatchRoute` and `DispatchRouteStop`. Starting a single consignment can also store a route to that destination.
3. Web decodes and draws the planned polylines. Independently, Mobile publishes current GPS fixes through MQTT and uploads buffered breadcrumbs to Backend. Web shows the live marker and actual driven path beside the plan.

If Distance Matrix is denied or fails, Backend uses straight-line Haversine distance and an estimated travel time for ordering. If multi-stop Routes API fails, it also returns Haversine-based estimates with no road polyline. These fallbacks keep a planning response available but lose road geometry and traffic-aware accuracy.

## Map configuration and operational concern

Cloud Verification stores company Google Maps settings and includes map values in auth data; [[cloudverification-api - Authentication#Claim names (Models/JwtClaims.cs)|cloudverification-api - Authentication]] records map claims in mobile tokens. Backend reads the key from a token claim. The web [map utility](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/utils/mapUtils.js) reads the company's map key and map ID from the logged-in company object. The [map component](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/Map.js) currently logs the key in the browser console. Review API key restrictions and remove that logging if the key is meant to be controlled; no key value is recorded in this vault.

Related detail: [[despatch-api Module - Consignment]] · [[despatch-web - Live Tracking]] · [[despatch-mobile - Tracking and Sync]].

## What Google contributes at each stage

The backend's [single-destination path](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/RouteService/RouteService.cs) posts a driving request to `directions/v2:computeRoutes` with traffic-aware routing and asks for duration, distance, encoded polyline and legs. It requires valid customer coordinates. A failed single-destination call currently throws; the multi-stop fallback described above is a separate code path.

For a multi-stop plan, optimization obtains distance information from Google for destinations relative to the start and sorts them nearest-first; it never weighs stop-to-stop distance (see [[despatch-api Module - Route#Optimize]]). The confirmed order is then sent to Routes API with `optimizeWaypointOrder: false`: Google draws and measures the order the dispatcher confirmed, rather than reordering it. The backend stores the overall polyline and stop-leg information. This distinction matters when comparing the proposal with the saved route.

The web [LocationPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) shows per-consignment route polylines, a selected dispatcher's confirmed overall route and the actual breadcrumb trail in different colours. It polls OnTheWay consignments every 30 seconds and selected route/breadcrumb data every 30 seconds. Its breadcrumb query uses a recent six-hour window and up to 5,000 points. [PlaybackOverlay](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/PlaybackOverlay.js) can replay up to 20,000 points for a consignment, with a planned path, faint full trail and highlighted travelled segment. These visual layers answer different questions; a live MQTT dot alone does not prove the driven path.

## Change and failure checklist

- If a dispatcher cannot optimize, inspect tenant Google key claim, customer coordinates, Distance Matrix response and whether Haversine fallback was used.
- If a route has estimates but no road line, check the multi-stop Routes API response and stored polyline before blaming the map component.
- If a live marker appears without a trail, inspect MQTT versus the breadcrumb batch endpoint and local mobile queue separately.
- If the web map is blank, check the company map key/map ID delivered at login, browser Google Maps loading, and the data layers. A browser-visible key needs appropriate Google restrictions.
- Mobile navigation is delegated to installed apps through `map_launcher`; changing web map rendering does not change turn-by-turn navigation.

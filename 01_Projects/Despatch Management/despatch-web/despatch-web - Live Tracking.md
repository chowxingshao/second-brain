---
created: 2026-11-14
status: active
tags: [despatch, frontend, tracking, mqtt]
---

# despatch-web - Live Tracking

Source: [location page at `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js), reviewed 2026-11-14. Related: [[despatch-web]] · [[despatch-mobile - Tracking and Sync]] · [[despatch-api - Data Model]].

The dashboard combines two paths that answer different questions:

The [map component](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/Map.js) uses Google Maps to render markers and route polylines. Backend calculates the planned route with Google's APIs; Web displays it beside actual movement. See [[Despatch Management - Maps and Route Planning]].

| Data | Source | Used for |
| --- | --- | --- |
| Latest dispatcher position | [[despatch-mobile]] publishes to MQTT; [useMqttService](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js) subscribes | Current marker and last-seen time |
| Consignments and delivery points | [useConsignmentDetail](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignmentDetail.js) calls Despatch Backend | Active jobs, customer markers and per-consignment planned route |
| Confirmed multi-stop route | [useActiveRoute](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useActiveRoute.js) calls `GET /api/Route/active` | Ordered stop markers and planned overall polyline |
| Driven path | [useBreadcrumbs](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useBreadcrumbs.js) calls `GET /api/Tracking/breadcrumbs` | Actual path overlay and replay |

The MQTT topic is `greenstem/{companyCode}/{dispatcherCode}/location`. [Mobile publishes](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/mqtt/live_location_publisher.dart) a fix; Web subscribes to all dispatchers of the logged-in company or one selected dispatcher. The company code comes from the signed-in token. Missing or stale fixes are expected when a dispatcher is not actively tracking.

The [location page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) polls consignment status and the selected dispatcher's route/breadcrumb path periodically. It draws planned route geometry separately from the actual driven path. The [customer tracking page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) uses a tokenized consignment lookup and the same MQTT position stream for one dispatcher.

Cloud Verification supplies login and company identity through [[despatch-api]], but GPS data flows through MQTT and the Despatch tracking API. See [[Despatch Management - Cloud Verification Integration]].

## Location page composition

[LocationPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) requests OnTheWay consignments at mount and every 30 seconds. Selecting a dispatcher requests the last six hours of breadcrumbs (up to 5,000) plus the active multi-stop route, refreshing both every 30 seconds. A five-second clock updates last-seen labels without waiting for a new MQTT message. It creates dispatcher, delivery and numbered route-stop markers, then overlays per-consignment routes, the selected route's overall path and the actual breadcrumb trail.

The map palette distinguishes these layers: orange/yellow for individual planned routes, green for selected multi-stop plan and blue for actual travel. The [Map component](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/Map.js) loads Google Maps through `@vis.gl/react-google-maps`, draws advanced markers and creates Google Polyline objects for decoded geometry. It reads the company API key and map ID from the saved login company object.

[PlaybackOverlay](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/PlaybackOverlay.js) requests up to 20,000 breadcrumbs for one consignment. Its controls step through points, switch speed and compare the planned line with a faint full actual trail and highlighted travelled portion. It uses the captured timestamp and optional speed on the current point. Playback is historical HTTP data, not replayed MQTT messages.

## Interpretation and gaps

No live dot can mean the dispatcher has no active OnTheWay job, location permission is blocked or MQTT is disconnected. A dot without a trail can mean the HTTP queue has not synced. A planned line without a trail means a route was generated but actual GPS history is absent or outside the query window. The Location page currently sets its return count to `0` with a TODO; do not treat that displayed value as a measured count.

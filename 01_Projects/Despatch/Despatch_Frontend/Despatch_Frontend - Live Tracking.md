---
created: 2026-11-14
status: active
tags: [despatch, frontend, tracking, mqtt]
---

# Despatch_Frontend - Live Tracking

Source: [location page at `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js), reviewed 2026-11-14. Related: [[Despatch_Frontend]] · [[Despatch_Mobile - Tracking and Sync]] · [[Despatch_Backend - Data Model]].

The dashboard combines two paths that answer different questions:

The [map component](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/Map.js) uses Google Maps to render markers and route polylines. Backend calculates the planned route with Google's APIs; Web displays it beside actual movement. See [[Despatch - Maps and Route Planning]].

| Data | Source | Used for |
| --- | --- | --- |
| Latest dispatcher position | [[Despatch_Mobile]] publishes to MQTT; [useMqttService](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js) subscribes | Current marker and last-seen time |
| Consignments and delivery points | [useConsignmentDetail](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignmentDetail.js) calls Despatch Backend | Active jobs, customer markers and per-consignment planned route |
| Confirmed multi-stop route | [useActiveRoute](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useActiveRoute.js) calls `GET /api/Route/active` | Ordered stop markers and planned overall polyline |
| Driven path | [useBreadcrumbs](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useBreadcrumbs.js) calls `GET /api/Tracking/breadcrumbs` | Actual path overlay and replay |

The MQTT topic is `greenstem/{companyCode}/{dispatcherCode}/location`. [Mobile publishes](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/mqtt/live_location_publisher.dart) a fix; Web subscribes to all dispatchers of the logged-in company or one selected dispatcher. The company code comes from the signed-in token. Missing or stale fixes are expected when a dispatcher is not actively tracking.

The [location page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) polls consignment status and the selected dispatcher's route/breadcrumb path periodically. It draws planned route geometry separately from the actual driven path. The [customer tracking page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) uses a tokenized consignment lookup and the same MQTT position stream for one dispatcher.

Cloud Verification supplies login and company identity through [[Despatch_Backend]], but GPS data flows through MQTT and the Despatch tracking API. See [[Despatch - Cloud Verification Integration]].

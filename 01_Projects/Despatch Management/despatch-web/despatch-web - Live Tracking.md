---
created: 2026-11-14
status: active
tags: [despatch, despatch-web, maps, tracking]
---

# despatch-web - Live Tracking

The `/location` map. Every dispatcher on the road appears as a live dot fed **directly by MQTT**, alongside the customers of every consignment on the way. Clicking a dispatcher highlights their customers and draws two lines: the route they were told to drive (the confirmed multi-stop route) and the path they actually drove (GPS breadcrumbs from the last 6 hours). A playback overlay replays the trail.

Related: [[despatch-web]] · [[despatch-web - Architecture]] · [[despatch-api Module - Route]] · [[despatch-api Module - Tracking]] · [[despatch-mobile - Tracking and Sync]] · [[Despatch Management - Maps and Route Planning]]

Last checked against source: 2026-11-17, commit `92225eb`.

Source: [LocationPage.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) · [Map.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/Map.js) · [PlaybackOverlay.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/components/maps/PlaybackOverlay.js) · [useMqttService.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js) · [useBreadcrumbs.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useBreadcrumbs.js) · [useActiveRoute.js](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useActiveRoute.js)

## Data sources

| What | Source | Refresh |
| --- | --- | --- |
| Live dispatcher positions | MQTT `greenstem/<companyCode>/+/location`: `{ dispatcherCode, userProfileImage, lat, lng, timestamp }`, retained messages included | Push |
| Consignments on the way and their customers | `GET /api/ConsignmentDetail/GetAllConsignmentWithFullDetails?status=OnTheWay` | Every 30 s |
| Selected dispatcher's planned route | `GET /api/Route/active?dispatcherCode=` | Every 30 s while selected |
| Selected dispatcher's driven path | `GET /api/Tracking/breadcrumbs?dispatcherCode=&from=<now − 6 h>&limit=5000` | Every 30 s while selected |

A 5-second clock re-renders "last seen" times on the markers.

## Behaviour

- One marker per dispatcher that has published a position, showing the profile image. Clicking it toggles selection.
- Customer markers come from consignment data. Those belonging to the selected dispatcher are highlighted.
- Selecting a dispatcher draws the **planned** route (overall polyline and stops in order) and the **driven** path (breadcrumbs, oldest to newest).
- **Playback** steps through the breadcrumbs at a base tick, with speed controls, showing each point's recorded speed. The planned route stays visible for comparison.
- The Google Maps key and map id come from the signed-in company and are printed to the console when the map loads.

## Gotchas

- Live positions bypass the API entirely: what the map shows depends only on the broker and the phone publishing to it.
- The breadcrumb call caps at 5,000 rows **oldest first**. A dispatcher with more than 5,000 fixes in 6 hours shows a trail that stops short of their current position (see [[despatch-api Module - Tracking#Known issues]]).
- A dispatcher whose phone has not published since the page opened has no live dot, even when they are on the way.
- Anyone holding the hard-coded broker credentials can watch the same feed for every company (see [[despatch-web - Architecture#MQTT client]]).

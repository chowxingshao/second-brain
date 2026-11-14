---
created: 2026-11-14
status: active
tags: [despatch, mobile, delivery, routes]
---

# Despatch_Mobile - Delivery Workflow

Source: [features at `5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features), reviewed 2026-11-14. Related: [[Despatch_Mobile]] · [[Despatch_Backend - Consignment and Route Flow]] · [[Despatch - Maps and Route Planning]].

## Dispatcher screens

- [Dashboard](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/dashboard) shows the signed-in dispatcher's work and summary.
- [Collect](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/collect) handles finding and collecting consignments.
- [Dispatch](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/dispatch) handles reservation, route planning, confirmation, start and proof of delivery.
- [History](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/history) reads finished consignments; [Profile](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/profile) handles dispatcher details and status.

The [consignment remote data source](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/consignment/data/datasources/consignment_remote_data_source.dart) reads full details from `/ConsignmentDetail` and sends actions to `/Consignment`. Actions include reserve, unreserve, collect, start, complete, optimize and reset route. Confirmation uses `/Route/confirm`; active route lookup uses `/Route/active`. Completion uploads remarks and proof images as multipart data.

## Google Maps and navigation

Mobile sends its current position and selected consignments to Backend for optimization. [[Despatch_Backend]] calls Google's Distance Matrix and Routes APIs, then returns order, estimates and route geometry. The [dispatch detail screen](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/dispatch/presentation/screens/dispatch_detail_screen.dart) uses `map_launcher` to open an installed map app for turn-by-turn directions; Mobile does not render the same embedded Google map as Web.

Starting an `OnTheWay` job also activates GPS tracking, detailed in [[Despatch_Mobile - Tracking and Sync]]. [[Despatch_Frontend|Despatch Web]] displays the planned route and driver's progress. See [[Despatch - Maps and Route Planning]].

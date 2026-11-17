---
created: 2026-11-14
status: active
tags: [despatch, mobile, delivery, routes]
---

# despatch-mobile - Delivery Workflow

Source: [features at `503b7f7`](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features), reviewed 2026-11-14. Related: [[despatch-mobile]] · [[despatch-api - Consignment and Route Flow]] · [[Despatch Management - Maps and Route Planning]].

## Dispatcher screens

- [Dashboard](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/dashboard) shows the signed-in dispatcher's work and summary.
- [Collect](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/collect) handles finding and collecting consignments.
- [Dispatch](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/dispatch) handles reservation, route planning, confirmation, start and proof of delivery.
- [History](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/history) reads finished consignments; [Profile](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/profile) handles dispatcher details and status.

The [consignment remote data source](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/consignment/data/datasources/consignment_remote_data_source.dart) reads full details from `/ConsignmentDetail` and sends actions to `/Consignment`. Actions include reserve, unreserve, collect, start, complete, optimize and reset route. Confirmation uses `/Route/confirm`; active route lookup uses `/Route/active`. Completion uploads remarks and proof images as multipart data.

## Google Maps and navigation

Mobile sends its current position and selected consignments to Backend for optimization. [[despatch-api]] calls Google's Distance Matrix and Routes APIs, then returns order, estimates and route geometry. The [dispatch detail screen](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_detail_screen.dart) uses `map_launcher` to open an installed map app for turn-by-turn directions; Mobile does not render the same embedded Google map as Web.

Starting an `OnTheWay` job also activates GPS tracking, detailed in [[despatch-mobile - Tracking and Sync]]. [[despatch-web|Despatch Web]] displays the planned route and driver's progress. See [[Despatch Management - Maps and Route Planning]].

## Screen-level handoff

The [Collect screen](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/collect/presentation/screens/collect_screen.dart) offers QR scanning and manual code entry. It requests camera permission before opening the scanner, uppercases/trims codes, pauses after a scan and resumes after a failed hard action. The controller fetches reserved and collected work for the dispatcher. A backend `canRetry` response opens a confirmation dialog; accepting resends `collect` with `force: true`.

The [Dispatch list](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_screen.dart) separates the current OnTheWay item from collected items. It shows a warning banner when tracking is blocked by location service, permission or notification permission, with a settings action. [ConsignmentDetailController](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/controllers/consignment_detail_controller.dart) owns reserve, unreserve, start, optimize and confirm actions. It takes the current GPS origin for route requests. Confirmed order is passed to Backend; route suggestion alone does not save a route.

[DispatchDetailScreen](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_detail_screen.dart) handles one OnTheWay consignment. For navigation it checks customer coordinates and installed map apps, opens the only app directly or shows a picker, then asks it for turn-by-turn directions. For completion it opens a sheet for remarks and proof photos; [DispatchDetailController](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/controllers/dispatch_detail_controller.dart) sends the completion call. Backend enforces status and image limits. The History screen reads completed work; it does not mutate completed consignments.

## State transitions and business guard

The backend owns the state machine: `Created → Reserved → Collected → OnTheWay → Completed`, with return/cancel branches. Reserve and collect can require confirmation if existing route optimization will be reset. Start requires collection by this dispatcher; with multiple on-hand consignments it can demand optimization, and it blocks starting while another item is OnTheWay. Completion is idempotent if already completed. Mobile should refresh the relevant list and active-job provider after state changes so the tracking controller starts or stops promptly.

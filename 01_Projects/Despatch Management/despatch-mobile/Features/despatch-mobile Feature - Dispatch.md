---
created: 2026-11-17
tags: [despatch, despatch-mobile, feature, dispatch, delivery]
status: active
---

# despatch-mobile Feature - Dispatch

The delivery run. The Dispatch tab lists the driver's collected consignments in route order, with the one on the way pinned as a card. From a consignment's detail the driver reserves, unreserves, collects, **optimizes and confirms the route**, and **starts** a delivery. From the on-the-way card they open turn-by-turn navigation in Google Maps, Waze or another installed map app, and **complete** the delivery with remarks and up to five proof photos. Starting a delivery switches GPS tracking on; completing the last one switches it off.

Related: [[despatch-mobile]] · [[despatch-api Module - Consignment]] · [[despatch-api Module - Route]] · [[despatch-mobile - Tracking and Sync]] · [[Despatch Management - End-to-End Delivery]] · [[Despatch Management - Maps and Route Planning]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [dispatch feature](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features/dispatch) · [dispatch_screen.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_screen.dart) · [consignment_detail_screen.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/consignment_detail_screen.dart) · [dispatch_detail_screen.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_detail_screen.dart) · [route_storage.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/consignment/data/route_storage.dart) · [form_multi_image_picker.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/widgets/forms/form_multi_image_picker.dart)

## Screens

| Screen | Route | Purpose |
| --- | --- | --- |
| `DispatchScreen` | `/dispatch` (tab) | Collected list ordered by the stored route, plus the on-the-way card; skeleton, error with retry, empty state; a blocked-tracking banner with a Fix button |
| `ConsignmentDetailScreen` | `/consignment-detail` | Reserve, unreserve, collect, start; optimize and confirm the route |
| `DispatchDetailScreen` | `/dispatch-detail` | The delivery on the way: navigation and Complete Delivery |

## API calls

| Action | Route |
| --- | --- |
| Reserve / unreserve / unreserve all | `POST /Consignment/reserve/{code}?force=`, `unreserve/{code}`, `unreserve-all` |
| Collect | `POST /Consignment/collect/{code}?force=` |
| Optimize | `POST /Consignment/optimize-route` (origin = current position); `reset-and-optimize-route` to include the one on the way |
| Confirm route | `POST /Route/confirm { origin, consignmentCodes }` |
| Active route | `GET /Route/active` |
| Start | `POST /Consignment/start/{code}` (origin = current position) |
| Complete | `POST /Consignment/complete/{code}` multipart: `remarks` (default "No Remarks"), images |
| Detail | `GET /ConsignmentDetail/GetConsignmentWithFullDetailsByCode/{code}` |

## Flow

1. **Optimize.** The app takes one GPS fix and asks the API for a suggested order (nearest to the start first; see [[despatch-api Module - Route#Optimize]]). The suggestion is shown for the driver to accept.
2. **Confirm.** The same origin is reused, so the driver is not asked for location twice, and the order is sent to `Route/confirm`. Both the suggested and the confirmed route are saved in secure storage (`route_storage.dart`), so the list keeps its order after a restart.
3. **Start.** Needs the driver's current position. The API builds the single-delivery route and the customer link and marks the consignment on the way. The app then refreshes `activeJobsProvider`, which starts tracking.
4. **Navigate.** `map_launcher` lists installed map apps; Google Maps and Waze get the customer's coordinates as the destination.
5. **Complete.** Remarks plus 0 to 5 photos from camera or gallery (`FormMultiImagePicker`, limit 5 to match the API). On success the active-jobs provider refreshes; with nothing else on the way, tracking stops.

### Confirmable errors

When the API answers with `canRetry` (driver not `Available`; several consignments on hand and no optimized route; reservations not yet collected), the screen asks "continue anyway?" and resends with `force=true` where the endpoint supports it.

## Gotchas

- Only one delivery can be on the way at a time; the API refuses a second Start.
- Completion sends no location, and the API ignores the `NewLatitude`/`NewLongitude` fields anyway, so a wrong customer pin must be fixed separately.
- The stored route order lives on the phone. A route confirmed on another phone is not reflected until `Route/active` is read again.

---
created: 2026-11-17
tags: [despatch, despatch-mobile, feature, collect]
status: active
---

# despatch-mobile Feature - Collect

Taking consignments on hand at the warehouse. The driver scans the consignment's QR code or types its code, and the app calls **collect**. The screen also lists the driver's reserved and collected consignments, so they can see what is still to pick up.

Related: [[despatch-mobile]] · [[despatch-mobile Feature - Dashboard]] · [[despatch-mobile Feature - Dispatch]] · [[despatch-api Module - Consignment]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [collect_screen.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/collect/presentation/screens/collect_screen.dart) · [collect_controller.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/collect/presentation/controllers/collect_controller.dart) · [consignment_remote_data_source.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/consignment/data/datasources/consignment_remote_data_source.dart)

## Screen

`/collect-consignment`: a QR scanner (`qr_code_scanner_plus`) with a toggle to manual entry, and below it the list of my **Reserved** and **Collected** consignments (`GetAllConsignmentWithFullDetailsByDispatcher?status=Reserved&status=Collected`).

## Flow

1. Camera permission is checked; if denied, a dialog offers to open settings.
2. A scan or typed code calls `POST /Consignment/collect/{code}`. An empty manual code gives a warning.
3. If the driver is not `Available` (a route is already optimized or a delivery is running), the API returns a confirmable error. The app asks to continue and resends with `?force=true`.
4. On success: a success message, and the list reloads.

The API refuses collecting a consignment that is collected already or reserved by someone else (see [[despatch-api Module - Consignment#State machine]]). Collecting does not require reserving first.

## Gotchas

- The QR content is used as the consignment code as is. A label with any other content collects nothing and shows the API's not-found message.
- `qr_code_scanner_plus` is a different scanner library from the one the warehouse app uses; fixes do not carry over.

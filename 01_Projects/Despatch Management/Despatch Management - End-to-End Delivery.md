---
created: 2026-11-16
status: active
tags: [despatch, workflow, architecture, integration]
---

# Despatch Management - End-to-End Delivery

This note follows one consignment across [[despatch-api]], [[despatch-mobile]] and [[despatch-web]]. Identity and tenant selection come from [[Cloud Verification]]; route estimates and map geometry come from Google; live and historical positions use two Despatch tracking paths. Sources were read at [Backend `ef73391`](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391), [Mobile `503b7f7`](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7) and [Web `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb). This is a source-level account, not a runtime verification.

## 1. Identity and tenant database

1. A dispatcher signs in on Mobile, or an operator signs in on Web. Both clients post to [Despatch auth routes](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/AuthController.cs), rather than to Cloud Verification directly.
2. Backend forwards the attempt to Cloud Verification with the `DPA` application code. Mobile can encounter company choice, device remarks, device approval or force-login steps before token success. Web can also need company selection. See [[Despatch Management - Cloud Verification Integration]].
3. On successful login, Backend retains the Cloud Verification-provided database credential in a process-memory connection session. The client gets a token and session ID, not a database password.
4. Later HTTP calls send both bearer token and `X-Session-Id`. Custom middleware validates them and selects the tenant database. An eight-hour idle session expiry or Backend restart means a still-present browser/mobile token alone cannot read tenant work.

**Invariant:** company selection is part of the security/data boundary. An operations request never chooses a database by sending an arbitrary connection string.

## 2. Work becomes available

The [Consignment](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Consignment.cs) and [ConsignmentDetail](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Models) records hold delivery identity, customer, stock lines, coordinates, status and return fields. Web's [Consignment page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ConsignmentPage.js) reads full-detail rows, filters them and opens details/customer links. Mobile's [dashboard and collection screens](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features) read the same tenant through the shared consignment repository.

For a normal delivery, Mobile reserves and collects work through Backend. Backend checks ownership and current status on every action. A confirmable response can warn that accepting new work resets an already optimized route; Mobile shows that choice and retries with `force` only after confirmation. See [[despatch-api Module - Consignment]] and [[despatch-mobile Feature - Dispatch]].

For a **return consignment**, Web's [assignment page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/AssignDispatcher.js) can choose a dispatcher. `POST /api/Consignment/assign` rejects ordinary deliveries and already assigned returns. On success, the tenant record is assigned and Backend asks Cloud Verification to send a `DPA` notification. The notification alerts a dispatcher; the tenant record remains the source of truth.

## 3. Plan the route

Mobile asks Backend to optimize the collected work from the dispatcher's current position. The [route service](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Services/RouteService/RouteService.cs) uses Google Distance Matrix to obtain travel estimates and ranks destinations by distance from that starting point. This is an origin-based order proposal, not a global shortest-tour solver. If Google's distance response fails, Haversine straight-line estimates provide a fallback.

The dispatcher confirms an order through `POST /api/Route/confirm`. Backend then calls Google's Routes API for that specified order, with waypoint reordering disabled, and saves a DispatchRoute header and ordered stop rows. A Routes API failure on this multi-stop path can leave estimates without a road polyline. `GET /api/Route/active` joins the saved stops with current consignment statuses. Web's Location page draws the planned route and stops. See [[Despatch Management - Maps and Route Planning]].

| Stage | Authoritative data | What a missing map line means |
| --- | --- | --- |
| Optimization proposal | Backend response | Google road geometry may not yet have been confirmed or persisted |
| Confirmed route | Tenant `DispatchRoute` and stops | Google Routes failure may have left Haversine-only estimates |
| Single consignment start | Consignment route fields | Single-destination routing is a separate path from multi-stop fallback |
| Driven journey | Breadcrumb rows | No historical GPS upload/query in the selected time window |

## 4. Deliver, track and complete

Starting work requires ownership and the right status. Backend sets `OnTheWay`, creates a customer-page token, stores the single-destination route and updates dispatcher status. Mobile's long-lived tracking controller starts because it sees an OnTheWay job, independent of which tab is open. It captures GPS fixes into a Drift queue and sends gzipped batches with client-generated IDs. Backend acknowledges accepted/rejected IDs, treats duplicate IDs as accepted and stores valid rows in the tenant database. This is the **durable trail**.

At the same time, Mobile publishes its newest position to `greenstem/{companyCode}/{dispatcherCode}/location` over MQTT. Web subscribes for the company or selected dispatcher and moves the **live marker**. MQTT reconnect keeps the latest position rather than replaying old positions. The trail and live marker can therefore diverge temporarily without implying the same component failed. See [[despatch-mobile - Tracking and Sync]], [[despatch-api Module - Tracking]] and [[despatch-web - Live Tracking]].

Completion posts remarks and up to five proof images to Backend. Each image must pass type and 10 MB checks. Backend records proof and completion time; repeating a completed request is accepted idempotently. Dispatcher status becomes ReadyForDelivery if other work remains, otherwise Available. Mobile refreshes its lists and active-job state, which can stop capture while the queued breadcrumbs still drain.

## 5. What the operator and customer see

Web's Location page combines OnTheWay consignments, confirmed route, breadcrumbs and MQTT. It polls consignment/route/history data; a five-second clock updates last-seen labels. Planned per-consignment geometry, confirmed multi-stop geometry and the blue actual path are separate overlays. The playback overlay requests up to 20,000 points for a consignment and steps through capture time, rather than replaying the MQTT topic.

The [customer page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) uses a tokenized consignment URL and a live dispatcher stream. The frontend route sits outside `ProtectedRoute`, but Backend's outer middleware currently exempts only `/api/auth` and `/swagger`. Its token-only detail action may therefore still demand an operations session before `[AllowAnonymous]` is reached. The live dispatcher dot also needs a company code that the page reads from a staff token, and its ETA is never filled in. This is an inference from source, not a tested production result; see [[despatch-web - Auth and Customer Access#Customer page]].

## Where to debug a failed journey

| Symptom | First checks |
| --- | --- |
| Login succeeded but lists fail | Despatch session ID, idle/restart, token refresh and tenant middleware |
| Return assignment fails | `isReturn`, current assignment, dispatcher existence and Cloud Verification notification result |
| Route estimate exists but no polyline | Google Routes response, fallback branch and stored route geometry |
| No live marker | Active OnTheWay job, mobile location readiness, MQTT connection/topic and Web company subscription |
| Marker moves but playback is empty | Drift queue, gzip upload, per-ID ack, breadcrumb query window and dispatcher/consignment filter |
| Customer URL fails without sign-in | Outer middleware exemption versus tokenized controller action |

The key project difference is the **Google Maps dependency across planning and operations UI**. Cloud Verification determines who can access the tenant; it does not calculate routes, store GPS breadcrumbs or run the map. Those are Despatch responsibilities layered on top of its identity and company context.

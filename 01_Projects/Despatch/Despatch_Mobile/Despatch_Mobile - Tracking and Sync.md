---
created: 2026-11-14
status: active
tags: [despatch, mobile, tracking, mqtt]
---

# Despatch_Mobile - Tracking and Sync

Source: [tracking code at `5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/core/tracking), reviewed 2026-11-14. Related: [[Despatch_Mobile]] · [[Despatch_Frontend - Live Tracking]] · [[Despatch - Maps and Route Planning]].

The [active jobs provider](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/active_jobs_provider.dart) asks Despatch Backend for the dispatcher's `OnTheWay` consignments. A long-lived [TrackingController](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/tracking_controller.dart) starts or stops the position stream with that job state. Each location fix feeds two paths:

1. **Durable trail:** [BreadcrumbStore](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/breadcrumb_store.dart) buffers fixes in a Drift database. [BreadcrumbSyncWorker](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/breadcrumb_sync_worker.dart) uploads gzipped batches to `/Tracking/breadcrumbs/batch`, retries after failures, and can continue draining after active tracking stops. Client-generated IDs make backend ingestion idempotent.
2. **Live position:** [LiveLocationPublisher](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/mqtt/live_location_publisher.dart) publishes the latest fix to the company's dispatcher MQTT topic. This is best-effort current location for the Web map, not the stored trail.

[[Despatch_Frontend|Despatch Web]] reads saved breadcrumbs from [[Despatch_Backend]] for the actual driven path, and subscribes to MQTT for a live marker. Google route polylines are the *planned* path; breadcrumbs are what the dispatcher actually drove. See [[Despatch_Frontend - Live Tracking]].

The [tracking configuration](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/tracking_config.dart) controls sampling and sync thresholds. [LocationSource](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/location_source.dart) owns platform GPS access.

## Lifecycle and failure recovery

`TrackingController` has idle, starting, active, blocked and stopping states. It listens to active OnTheWay jobs, not to whether a tracking screen is open. It checks service and permission readiness, starts the GPS stream, Drift sync worker and MQTT connection, and shows a blocked state when location cannot run. A watchdog restarts a silent stream after three requested intervals. On app resume, it rechecks permission/readiness and flushes queued rows. Stopping an active job closes the stream and MQTT connection but triggers an immediate backlog flush. Logout stops tracking.

## Durable queue protocol

[BreadcrumbStore](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/breadcrumb_store.dart) enqueues capture-time UTC fixes with client IDs, claims a batch as in-flight, marks accepted IDs synced, releases unresolved IDs, resets stale in-flight rows and purges old synced rows. [BreadcrumbSyncWorker](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/breadcrumb_sync_worker.dart) flushes on a timer, connectivity recovery and backlog threshold. It gzip-encodes JSON, posts to `/Tracking/breadcrumbs/batch`, reads per-ID acknowledgements and backs off from 5 seconds up to 300 seconds after failures. The backend treats duplicate IDs as accepted, making retry safe.

## Live position protocol

[LiveLocationPublisher](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/mqtt/live_location_publisher.dart) sends `{dispatcherCode, userProfileImage, lat, lng, timestamp}` to `greenstem/{companyCode}/{dispatcherCode}/location`. If MQTT disconnects, it keeps only the newest pending fix and publishes that on reconnect; it does not replay stale locations. The stored breadcrumb queue remains independent. This is why Web can show a recent trail without a live dot, or a dot before a batch reaches the API.

## Diagnostic order

1. Confirm an OnTheWay job is returned for the signed-in dispatcher.
2. Check location service, runtime permissions and the blocked state in Dispatch.
3. Check whether fixes enter the local queue; then inspect batch acknowledgements and retry backlog.
4. Check MQTT connection/topic and company/dispatcher identity separately from HTTP.
5. Compare Web's selected dispatcher, time window and breadcrumb filters with the uploaded capture times.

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

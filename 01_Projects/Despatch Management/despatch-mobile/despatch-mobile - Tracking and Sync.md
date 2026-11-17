---
created: 2026-11-14
status: active
tags: [despatch, despatch-mobile, tracking, mqtt]
---

# despatch-mobile - Tracking and Sync

While a consignment is on the way, the phone records GPS fixes and sends them two ways at once. A **durable trail** goes to [[despatch-api]] in gzipped batches from a local Drift queue. A **live position** goes straight to the MQTT broker for [[despatch-web - Live Tracking|the website's map]]. One long-lived `TrackingController` owns the GPS stream and the MQTT connection, so leaving a screen never stops tracking.

Related: [[despatch-mobile]] · [[despatch-mobile - Architecture]] · [[despatch-api Module - Tracking]] · [[despatch-web - Live Tracking]] · [[despatch-mobile Feature - Dispatch]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [tracking_controller.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/tracking/tracking_controller.dart) · [active_jobs_provider.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/tracking/active_jobs_provider.dart) · [location_source.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/tracking/location_source.dart) · [breadcrumb_store.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/tracking/breadcrumb_store.dart) · [breadcrumb_sync_worker.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/tracking/breadcrumb_sync_worker.dart) · [breadcrumb_table.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/tracking/breadcrumb_table.dart) · [mqtt_connection.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/mqtt/mqtt_connection.dart) · [live_location_publisher.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/mqtt/live_location_publisher.dart) · [env.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/config/env.dart)

## When tracking runs

`activeJobsProvider` lists my `OnTheWay` consignments, normally at most one. `TrackingController` (Riverpod, keep-alive) starts tracking when that list becomes non-empty and stops when it empties. Start and Complete invalidate the provider. There is no on-duty or break switch.

States: `idle → starting → tracking(lastFixAt) → blocked(reason) → stopping`.

- `blocked` names the problem: location service off, permission denied, permission "while in use" only, and so on. The dispatch screen shows a banner with a **Fix** button that opens the right settings page.
- A **watchdog** restarts the GPS stream when it dies or goes silent.
- Only the `resumed` app-lifecycle event is handled; `inactive` and `paused` do nothing.
- On Android the stream runs with a foreground-service notification, so it survives the screen turning off.

## GPS settings

From the `.env` file; defaults shown.

| Setting | Default | Meaning |
| --- | --- | --- |
| `TRACKING_DISTANCE_FILTER_METERS` | 25 | Minimum movement between fixes |
| `TRACKING_ANDROID_INTERVAL_SECONDS` | 15 | Android update interval (iOS uses the distance filter only) |
| `TRACKING_SYNC_INTERVAL_SECONDS` | 60 | Periodic upload |
| `TRACKING_BATCH_SIZE` | 500 | Rows per upload |
| `TRACKING_PENDING_FLUSH_THRESHOLD` | 200 | Upload early once this many are waiting |
| `TRACKING_PURGE_AFTER_HOURS` | 24 | Delete synced rows older than this |

## Durable trail

1. Each fix gets a client id (`uuid`) and is stored in Drift table `Breadcrumbs`: id, client breadcrumb id (unique), consignment, latitude, longitude, accuracy, speed, heading, captured time (UTC), state and attempts.
2. `BreadcrumbSyncWorker` runs on a timer and whenever the backlog passes the threshold. It runs **independently of tracking**, so buffered fixes still upload after a delivery ends.
3. **Claim:** a transaction moves up to 500 `pending` rows to `inflight`, so two flushes never send the same row.
4. **Send:** gzip `POST /Tracking/breadcrumbs/batch` through `BaseApi`, so the normal auth and token-refresh interceptors apply.
5. **Acknowledge:** ids in `acceptedIds` are marked synced. On failure the batch rolls back to `pending` with attempts + 1, and after **10** attempts a row becomes `dead` and is never sent again.
6. On startup, rows left `inflight` by a killed process go back to `pending`.
7. Synced rows older than 24 h are purged.

The API treats a repeated id as accepted (see [[despatch-api Module - Tracking#Upload]]), so a retry after a lost reply is safe.

## Live position

- `MqttConnection` holds one `MqttServerClient` over WebSocket (`MQTT_URL`, port 9001 by default), connected **only while tracking**.
- Client id `despatch-<company>-<dispatcher>-<device>` is stable, so a reconnect replaces the broker's old session instead of stacking a new one.
- On connect it publishes `{"status":"online"}` and registers a retained Last Will `{"status":"offline"}` on `greenstem/<company>/<dispatcher>/status`.
- Reconnect backoff pauses while the phone is offline and restarts the moment connectivity returns. An intentional disconnect does not reconnect.
- `LiveLocationPublisher` publishes `{ dispatcherCode, userProfileImage, lat, lng, timestamp }` (timestamp in **local** time) to `greenstem/<company>/<dispatcher>/location`. While disconnected it keeps **only the newest** fix, so the map never replays a stale backlog. The full history still reaches the API through the trail.

## Security

- The MQTT username and password come from the `.env` file, which is **bundled into the app**. Anyone who unpacks the APK or IPA can read them. They are the same credentials the website ships in its browser code (see [[despatch-web - Architecture#MQTT client]]), and the `.env.example` itself warns not to put secrets there.
- With those credentials anyone can publish fake positions for any dispatcher, or subscribe to every company's drivers.

## Known issues

1. Broker credentials are effectively public (above).
2. Rows marked `dead` after 10 failures are silently lost from the trail.
3. The live payload's local-time timestamp is ambiguous across time zones.
4. iOS updates depend on the distance filter only; a stationary driver sends nothing, which the website shows as "last seen" ageing.

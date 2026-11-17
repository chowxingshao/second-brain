---
created: 2026-11-17
tags: [despatch, despatch-api, module, tracking]
status: active
---

# despatch-api Module - Tracking

GPS breadcrumbs from dispatchers' phones. The phone records fixes, queues them, and uploads them in batches, gzipped when it can. Each fix carries an id the phone made, so a batch can be resent after a lost reply without creating duplicates. The website reads the stored trail to draw the path a dispatcher actually drove and to replay history.

Related: [[despatch-api]] · [[despatch-api Module - Route]] · [[despatch-api - Data Model]] · [[despatch-mobile - Tracking and Sync]] · [[despatch-web - Live Tracking]]

Last checked against source: 2026-11-17, commit `ef73391`.

Source: [TrackingController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs) · [TrackingRepo](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Repositories/TrackingRepository/TrackingRepo.cs) · [Breadcrumb model](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Models/Breadcrumb.cs) · [Tracking DTOs](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Dtos/TrackingDtos)

## Endpoints

| Method and route | Purpose |
| --- | --- |
| `POST api/Tracking/breadcrumbs/batch` | Upload a batch. The body may be gzip-compressed (`Content-Encoding: gzip`, handled by `UseRequestDecompression`) |
| `GET api/Tracking/breadcrumbs?consignmentCode=&dispatcherCode=&from=&to=&limit=` | Read a trail |

## Upload

Body `BreadcrumbBatchDto`: `companyCode`, `deviceId`, `breadcrumbs[]`, plus `dispatcherCode`, which is ignored because the dispatcher comes from the token. Each item: `clientBreadcrumbId`, `consignmentCode`, `lat`, `lng`, `accuracy`, `speed`, `heading`, `capturedAt`.

Per item:

1. No id → skipped (it cannot be acknowledged).
2. Coordinates outside valid latitude and longitude → `rejectedIds`.
3. Id already stored → `acceptedIds`, nothing inserted. This makes retries safe.
4. Otherwise inserted with `CapturedAt` (device time, converted to UTC) and `CreatedAt` (server receipt, UTC).

One XPO commit for the batch. The response is `{ acceptedIds, rejectedIds, serverTime }` with the message "n breadcrumb(s) stored". An empty batch gives an error. The phone deletes acknowledged ids from its queue.

`CompanyCode` is taken **from the body**, not the token, so a phone can tag fixes with any company code. The rows still land in the session's own tenant database.

## Read

- At least one of `consignmentCode` or `dispatcherCode` is required.
- Optional `from` and `to` filter `CapturedAt` in UTC.
- Ordered by capture time, oldest first, capped at `limit` (default 5,000, range 1–20,000).
- Any signed-in user can read any dispatcher's trail.

## Data

`Breadcrumb`: key `BreadcrumbCode` (the phone's id), dispatcher, company, consignment, latitude, longitude, accuracy, speed, heading, `CapturedAt`, `CreatedAt`, device id. Rows are append-only; nothing in the API updates or deletes them.

## Known issues

1. No retention: the table grows forever.
2. `limit` caps the oldest rows first, so a long trail cut at 5,000 shows the start of the day and drops the latest positions. Callers wanting "where is he now" must pass `from`.
3. No role check on reads.

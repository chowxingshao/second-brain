---
created: 2026-11-14
status: active
tags: [despatch, backend, tracking, persistence]
---

# Despatch_Backend - Tracking and Persistence

Source: [TrackingController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs), [TrackingRepo](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Repositories/TrackingRepository/TrackingRepo.cs), [BaseController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/BaseController.cs) and [models](https://github.com/greenstem-web/Despatch_Backend/tree/ef73391/DespatchAPI/Models) at `ef73391`. Related: [[Despatch_Backend - Architecture]] · [[Despatch_Mobile - Tracking and Sync]] · [[Despatch_Frontend - Live Tracking]].

## Tenant unit of work

Custom middleware puts the validated Despatch session ID into request context. BaseController resolves its database credential and opens a DevExpress XPO `UnitOfWork` for that tenant. Read helpers dispose without committing; mutation helpers commit after the action. This is the boundary behind consignments, dispatcher records, routes and breadcrumbs. A client cannot select the database by supplying a connection string.

## Breadcrumb ingestion

Mobile queues each GPS fix with a client-generated ID and sends a gzipped JSON batch. Startup's request decompression runs before model binding. [TrackingController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/TrackingController.cs) rejects an empty batch and takes the dispatcher code from the authenticated principal, not from the payload. [TrackingRepo](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Repositories/TrackingRepository/TrackingRepo.cs) checks each row: missing ID is skipped, invalid latitude/longitude is rejected, an already-stored ID is acknowledged as accepted, and a new valid row is saved. The response separates accepted and rejected IDs and gives server time.

The stored row has `CapturedAt` in UTC from the device, `CreatedAt` at server receipt, consignment code, company code, device ID, dispatcher code, coordinates and optional accuracy/speed/heading. The client ID is the primary key; resending a batch after a timeout must not duplicate rows. The app does not update or delete these persisted breadcrumbs.

## Trail reads

`GET /api/Tracking/breadcrumbs` requires at least a consignment code or dispatcher code, accepts optional UTC `from`/`to`, orders by captured time, and clamps `limit` to 1–20,000 with 5,000 by default. Web's Location page queries a selected dispatcher in a six-hour window and overlays the resulting actual path. Its playback overlay queries by consignment for a longer trail. MQTT supplies only the latest live fix; this endpoint supplies recorded history.

## Maintenance implications

When a trail is missing, separate the stages: mobile GPS readiness, local Drift queue, gzip upload, per-ID acknowledgement, XPO write and web read filter. A live MQTT marker can work while any historical stage is broken. Conversely, queued breadcrumbs can upload later even if the broker was disconnected. See [[Despatch - Maps and Route Planning]].

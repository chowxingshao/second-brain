---
created: 2026-11-14
status: active
tags: [despatch, flutter, mobile, cloud-verification]
---

# Despatch_Mobile

Repository: [Despatch_Mobile](https://github.com/greenstem-web/Despatch_Mobile). Source reviewed at [`5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be) on 2026-11-14.

## Notes

- [[Despatch_Mobile - Architecture]] - Flutter layers, DI, routing and current source layout.
- [[Despatch_Mobile - Auth and Sessions]] - the Cloud Verification login steps through Backend.
- [[Despatch_Mobile - Delivery Workflow]] - collect, route, navigate and complete.
- [[Despatch_Mobile - Tracking and Sync]] - durable breadcrumbs and live MQTT fixes.
- [[Despatch_Mobile - Configuration and Release]] - flavors, startup and release workflow.

Flutter app for the dispatcher. It collects consignments, optimizes and confirms delivery routes, navigates to customers, records delivery proof, and shares live location with [[Despatch_Frontend|Despatch Web]]. The repository's [engineering docs](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/docs) cover architecture and deployment.

The app gets route plans from Backend's Google APIs and opens an installed map app for navigation. See [[Despatch - Maps and Route Planning]].

## Cloud Verification connection

The app calls [[Despatch_Backend]] at `/auth/mobile-login` and `/auth/mobile-auto-login`; the backend forwards authentication to [[Cloud Verification]]. A login sends email, password, a stable device ID and, when available, a push token. The backend supplies Cloud Verification application code `DPA`. Cloud Verification can ask for company selection, device remarks, device approval or force login. Mobile's login UI handles those responses and retries with the requested information.

On success, Mobile stores the access token, refresh token, Despatch session ID and user in secure storage. Its network interceptor sends `Authorization`, `X-Session-Id` and `X-Refresh-Token` to Despatch Backend; it does not receive the tenant database password. The token and session tie the dispatcher to the company database selected by Cloud Verification. See [[Despatch - Cloud Verification Integration]] and [[cloudverification-api - Mobile Login Flow]].

## Delivery and tracking

- The [consignment features](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features) cover collection, dispatch and history through the Despatch API.
- The app buffers GPS breadcrumbs for upload to Despatch Backend and [publishes live fixes](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/mqtt/live_location_publisher.dart) to the company and dispatcher MQTT topic. Despatch Web subscribes to that topic for the live map.
- The [auth data source](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/auth/data/datasources/auth_remote_data_source.dart) contains the backend login, auto-login and password recovery calls; [security docs](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/docs/06-security-and-auth.md) describe the login states.

## Documentation drift

- The repository [README](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/README.md) says the default Flutter entry point is obsolete, while current [main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/main.dart) boots the dev flavor. Its [architecture doc](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/docs/02-architecture.md) places consignment code under `core`, while current source places it under `features/consignment`. See [[Despatch_Mobile - Architecture]].

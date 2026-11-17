---
created: 2026-11-14
status: active
tags: [despatch, flutter, mobile, cloud-verification]
---

# despatch-mobile

Repository: [despatch-mobile](https://github.com/greenstem-web/Despatch_Mobile). Source reviewed at [`503b7f7`](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7) on 2026-11-14.

## Notes

- [[despatch-mobile - Architecture]] - Flutter layers, DI, routing and current source layout.
- [[despatch-mobile - Auth and Sessions]] - the Cloud Verification login steps through Backend.
- [[despatch-mobile - Delivery Workflow]] - collect, route, navigate and complete.
- [[despatch-mobile - Tracking and Sync]] - durable breadcrumbs and live MQTT fixes.
- [[despatch-mobile - Configuration and Release]] - flavors, startup and release workflow.
- [[despatch-mobile - Feature Guide]] - screens and actions for onboarding, dashboard, collection, dispatch, history and profile.
- [[despatch-mobile - UI and Theme]] - themes, shared widgets, list states and navigation composition.

Flutter app for the dispatcher. It collects consignments, optimizes and confirms delivery routes, navigates to customers, records delivery proof, and shares live location with [[despatch-web|Despatch Web]]. The repository's [engineering docs](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/docs) cover architecture and deployment.

The app gets route plans from Backend's Google APIs and opens an installed map app for navigation. See [[Despatch Management - Maps and Route Planning]].

## Cloud Verification connection

The app calls [[despatch-api]] at `/auth/mobile-login` and `/auth/mobile-auto-login`; the backend forwards authentication to [[Cloud Verification]]. A login sends email, password, a stable device ID and, when available, a push token. The backend supplies Cloud Verification application code `DPA`. Cloud Verification can ask for company selection, device remarks, device approval or force login. Mobile's login UI handles those responses and retries with the requested information.

On success, Mobile stores the access token, refresh token, Despatch session ID and user in secure storage. Its network interceptor sends `Authorization`, `X-Session-Id` and `X-Refresh-Token` to Despatch Backend; it does not receive the tenant database password. The token and session tie the dispatcher to the company database selected by Cloud Verification. See [[Despatch Management - Cloud Verification Integration]] and [[cloudverification-api - Mobile Login Flow]].

## Delivery and tracking

- The [consignment features](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features) cover collection, dispatch and history through the Despatch API.
- The app buffers GPS breadcrumbs for upload to Despatch Backend and [publishes live fixes](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/mqtt/live_location_publisher.dart) to the company and dispatcher MQTT topic. Despatch Web subscribes to that topic for the live map.
- The [auth data source](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/auth/data/datasources/auth_remote_data_source.dart) contains the backend login, auto-login and password recovery calls; [security docs](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/docs/06-security-and-auth.md) describe the login states.

## Documentation drift

- The repository [README](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/README.md) says the default Flutter entry point is obsolete, while current [main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/main.dart) boots the dev flavor. Its [architecture doc](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/docs/02-architecture.md) places consignment code under `core`, while current source places it under `features/consignment`. See [[despatch-mobile - Architecture]].

## Product boundaries

This app has one signed-in role: dispatcher. It does not implement an operations admin role or an embedded route-planning map. [[Cloud Verification]] determines whether the user, company, device and session may log in; Despatch Backend returns business data and performs Google route requests. Mobile owns the driver's interaction flow and GPS capture/queue. Web consumes the resulting route and location data.

## Maintenance priorities

1. Preserve the multi-step Cloud Verification login protocol and Despatch session headers.
2. Keep `canRetry` confirm-and-retry behavior on reserve and collect actions; do not convert a confirmable warning to a generic error.
3. Treat live MQTT position and stored HTTP breadcrumbs separately. A driver should still leave an eventual trail after broker disruption.
4. Test map-app launch with valid and missing delivery coordinates. Backend route geometry and installed turn-by-turn navigation are separate paths.
5. Cross-check source against repository guides before moving code: the guides still mention the former `core/consignment` location.

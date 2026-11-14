---
created: 2026-11-14
status: active
tags: [despatch, mobile, flutter, architecture]
---

# Despatch_Mobile - Architecture

Source: [Flutter code at `5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib), reviewed 2026-11-14. Related: [[Despatch_Mobile]] · [[Despatch_Mobile - Delivery Workflow]] · [[Despatch_Mobile - Tracking and Sync]].

## App shape

The app starts in [main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/main.dart) or an explicit dev/prod entry point. [bootstrap.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/bootstrap.dart) initializes Firebase, loads flavor configuration, builds dependencies, restores the saved session and starts the app. The [router](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/app/router) uses session and onboarding state to guard screens.

The current stack includes Riverpod for screen state, GetIt for long-lived services, Dio for HTTP, `go_router` for navigation, Freezed DTOs, Drift for GPS breadcrumb storage and secure storage for credentials. These dependencies are declared in [pubspec.yaml](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/pubspec.yaml).

| Layer | Current source | Responsibility |
| --- | --- | --- |
| UI | [features](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features) | Auth, onboarding, dashboard, collection, dispatch, history and profile screens/controllers |
| Shared consignment domain and data | [features/consignment](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/consignment) | Entities, repository, remote data sources and DTOs used across several screens |
| Cross-cutting services | [core](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/core) | Session, networking, config, error/result, DI, tracking and MQTT |
| Reusable UI | [shared](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/shared) | Theme and common widgets |

The normal data path is **screen → Riverpod controller → repository interface → implementation → remote data source → Dio BaseApi → [[Despatch_Backend]]**. [DI registrations](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/di/injector.dart) own long-lived services; [providers](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/di/providers.dart) expose them to controllers.

## Source versus repository documentation

The repository's [architecture document](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/docs/02-architecture.md) still says shared consignment code lives in `core/consignment`; at this commit it lives in [`features/consignment`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/consignment). The [README](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/README.md) says plain `flutter run` uses an obsolete entry point, but current [main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/main.dart) boots the dev flavor. The vault follows current source.

This was a source review only; no build or device run was performed.

## Startup and navigation in detail

[Bootstrap](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/bootstrap.dart) initializes Firebase before environment loading, dependency setup and session restoration. Firebase is mandatory here because login supplies a device FCM token; missing native configuration is a startup failure. The app has explicit dev/prod entry points, while `main.dart` currently defaults to dev.

The [router](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/app/router/app_router.dart) reacts to splash, onboarding and session state. Authenticated navigation uses a four-branch `StatefulShellRoute`: Home, Collect, Dispatch, History. Profile, consignment detail and dispatch detail are pushed over the shell. [MainShell](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/app/shell/main_shell.dart) seeds the keep-alive tracking controller so navigation does not stop GPS capture during a delivery.

## Layer and state rules

The shared [consignment repository](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/consignment/domain/repositories/consignment_repository.dart) is used by dashboard, collect, dispatch and history. Its current location is `features/consignment`, even though old doc comments and the architecture guide still call it `core/consignment`. Profile and auth own separate repositories. Screens watch Riverpod providers; GetIt builds long-lived services such as storage, session, Dio/BaseApi, repositories, Drift and MQTT. Data sources return `Result<T>` rather than making screens catch Dio exceptions.

List controllers map successful repository results into Riverpod async state. Action methods return `Result` directly so a screen can distinguish a `RetryableException` from a hard failure. [CollectScreen](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/collect/presentation/screens/collect_screen.dart) uses that distinction for a confirmation dialog and a `force: true` retry. A new action must preserve this envelope-driven behavior.

## Long-lived tracking path

[TrackingController](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/tracking_controller.dart) is a keep-alive Riverpod notifier, not screen state. It listens to `activeJobsProvider` and starts location capture when an OnTheWay consignment exists. It owns one stream, watchdog and app-lifecycle listener. Each fix goes to a durable Drift breadcrumb queue and a latest-only MQTT publisher. See [[Despatch_Mobile - Tracking and Sync]].

## Change guide

| Change | Touchpoints |
| --- | --- |
| API contract | Endpoint/data source, DTO/entity mapping, repository, controller error branch and Backend counterpart |
| New shell screen | Route constant, shell branch/nav, controller provider, localized strings and AppScaffold composition |
| Login step | Cloud Verification response shape, auth repository/outcome, screen prompt, saved session and backend proxy |
| Tracking behavior | Active-job detection, permission readiness, stream restart, local queue, sync worker and MQTT publisher |
| Visual component | Theme extensions, component theme, shared widget and English/Malay/Chinese labels |

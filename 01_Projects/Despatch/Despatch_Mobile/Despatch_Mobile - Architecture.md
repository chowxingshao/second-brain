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

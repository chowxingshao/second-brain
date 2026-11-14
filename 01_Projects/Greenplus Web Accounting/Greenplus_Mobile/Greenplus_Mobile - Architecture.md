---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, flutter, architecture]
---

# Greenplus_Mobile - Architecture

Source: [Greenplus_Mobile at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873), reviewed 2026-11-14. Related: [[Greenplus_Mobile]] · [[Greenplus_Mobile - API and Networking]].

## App shape

This is a Flutter client for workshop and accounting operations. [Bootstrap](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/bootstrap.dart) loads the selected environment, configures dependencies, restores the session and starts the app. [main.dart](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/main.dart) defaults to the development flavor; separate entries select staging and production.

| Layer | Source | Responsibility |
| --- | --- | --- |
| App | [router](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/app/router), [session epoch scope](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/app/session_epoch_scope.dart) | Public/authenticated routes and rebuilding state after identity or company changes |
| Features | [feature folders](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features) | Auth, customer, dashboard, maintenance, workshop documents, reports and profile |
| Core | [core](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/core) | Configuration, session, Dio networking, result/error, storage and DI |
| Shared UI | [shared](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared) | Theme tokens, reusable widgets, drawer, loading states and media helpers |

Each business feature follows a **presentation → domain ← data** slice: a screen watches a Riverpod controller; a repository interface separates the UI from its implementation; a remote data source calls the API and maps DTOs to domain entities. [GetIt registrations](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/di/injector.dart) build long-lived services, while [Riverpod providers](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/di/providers.dart) expose those services and own UI state. Network and repository calls return `Result<T>`; screens render loading, data or typed errors.

## Navigation and UI

[App router](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/app/router/app_router.dart) guards auth routes and uses the dashboard as the sole top-level authenticated screen. Other destinations are pushed over it. The [AppDrawer](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/widgets/layouts/app_drawer/app_drawer.dart) groups Workshop, Customer, Maintenance and Account destinations. The app uses shared theme and widget primitives rather than separate page-specific design systems.

## Data and external boundaries

The main Dio client talks to the Greenplus API. A separate report base URL can serve PDF/report generation. Access and refresh tokens live in secure storage; Drift and preferences hold other app state. Push notifications are optional at startup. See [[Greenplus_Mobile - Auth and Company Switching]], [[Greenplus_Mobile - Backend Contract]] and [[Greenplus_Mobile - Configuration and Release]].

The repository's [architecture guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/02-architecture.md) has deeper class-level detail. This vault note follows code at the pinned commit; no app run was performed.

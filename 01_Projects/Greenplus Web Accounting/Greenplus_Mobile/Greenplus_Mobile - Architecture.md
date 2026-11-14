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

## Request and state path

For a typical document list, the route builds a screen; its controller/provider asks the feature repository for data; the repository calls a remote data source; the data source uses the shared API client and maps response DTOs into domain records. The controller exposes loading, data and error through Riverpod. Add/edit/view forms follow the same route with a typed mode and optional record ID. Transfer routes add a typed prefill rather than mutating the source record in place. The [feature guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/07-features.md) walks through this slice pattern using car brand.

| Change | Likely touchpoints |
| --- | --- |
| New field on a document | Domain entity, DTO read mapping, save mapping, form control, transfer mapping, backend controller |
| New backend endpoint | `ApiEndpoints`, remote data source, repository contract/implementation, provider, error handling |
| New drawer destination | Router name/path, guard, menu/access code, drawer group, screen |
| Company switch behavior | Session token replacement, session epoch, provider reset, dashboard navigation |
| New media field | Picker, temporary file handling, `GsFormData` key, server upload binder |

The distinction between a domain record and a wire DTO is deliberate. Some backend fields must be read and written even when a form does not display them, especially registration Additional Info, job-sheet completion stamps and invoice warranty or serial/batch data. Treating the visible controls as the whole record causes data loss on resave.

## Dependency and error rules

The [architecture guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/02-architecture.md) describes the inward dependency rule: presentation depends on domain contracts, while data implements those contracts. Domain entities should not import DTOs or Flutter UI. Data sources and repositories return `Result<T>`; the network error mapper turns Dio failures into typed `AppException`s. Controllers turn a failed result into an async error state, and shared error views render it. Unexpected framework errors go to the bootstrap logging handlers.

GetIt is built once for infrastructure: environment, logger, secure and key-value storage, database, session, Dio, BaseApi, notification service and repositories. Registration order matters because session and storage precede Dio, and Dio precedes BaseApi. Widgets and controllers consume thin Riverpod providers, which makes them reactive and overrideable in tests. The [DI source](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/di/injector.dart) and [providers](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/di/providers.dart) show both sides of that boundary.

## Boot sequence and app shell

1. `bootstrap.dart` enters a guarded zone, initializes Flutter and the shared motion/system-UI defaults.
2. It tries Firebase initialization; absence of push configuration does not stop this app from opening.
3. It loads the selected flavor's environment and builds the GetIt dependency graph.
4. It stores the resolved API URL for notification background work, installs framework error handlers and restores session tokens.
5. `app.dart` creates `MaterialApp.router` under a Riverpod scope, with the chosen theme world, font, locale, global loading and skeleton scopes.
6. `GoRouter` listens to session and splash state. Public auth routes redirect away after login; protected routes return to auth when the session ends.

The dashboard is the one top-level authenticated route. Workshop documents, maintenance screens, profile and company switching are pushed over it. The drawer is the main menu and groups Workshop, Customer, Maintenance and Account destinations. This structure differs from Despatch Mobile's four-branch shell, so navigation patterns from that app should not be copied mechanically into Greenplus.

## Feature boundaries

| Feature group | Source ownership | Main dependencies |
| --- | --- | --- |
| Auth and company | [auth](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/auth), [switch_company](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/switch_company) | Session, OAuth and UserCompany APIs, provider reset |
| Workshop documents | [workshop](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop) | Shared document transfer, stock detail, media, VIN and backend contract |
| Maintenance setup | [maintenance](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/maintenance) | Master controllers and utility dropdowns |
| Customer and reports | [customer](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/customer), [reports](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/reports) | Customer/AR APIs and separate report host |
| Shared UI | [theme/widgets](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared) | Semantic tokens, form/list/feedback components and localized labels |

The feature tree also includes VIN, service history and workshop checklist support that are not standalone document types. VIN registration lookup and maintenance suggestions use different endpoints. The service-record slice reads past invoices for a vehicle; it does not create a new document.

## Boundaries to keep in mind

The API supplies authoritative workshop documents, validation and tenant context. `SessionEpochScope` prevents stale provider state crossing a company change, while the database cache is not a working offline document repository. Navigation visibility uses roles and access gates, but server authorization remains the final boundary. Reports can use another host and do not automatically share the main API's token-refresh replay behavior. See [[Greenplus_Mobile - Storage and State]], [[Greenplus_Mobile - Auth and Company Switching]] and [[Greenplus_Mobile - API and Networking]].

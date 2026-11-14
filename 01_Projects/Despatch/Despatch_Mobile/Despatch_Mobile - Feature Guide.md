---
created: 2026-11-14
status: active
tags: [despatch, mobile, features, workflow]
---

# Despatch_Mobile - Feature Guide

Source: [current feature tree at `5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features) and [router](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/app/router/app_router.dart). This guide follows current source where older repository docs still use `core/consignment`. Related: [[Despatch_Mobile - Architecture]] · [[Despatch_Mobile - Delivery Workflow]].

## Feature ownership

| Feature | Screens/state | Data and main actions |
| --- | --- | --- |
| [Auth](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/auth) | Login, company selection, device remarks/approval, forgot password, OTP and reset password | Own repository/data source; staged Despatch Backend login, saved session and recovery |
| [Onboarding](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/onboarding) | Permission steps | Camera, location, notification and biometric readiness before normal use |
| [Dashboard](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/dashboard) | Home summary and All/Reserved/Collected tabs | Reads shared consignments for the signed-in dispatcher |
| [Collect](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/collect) | QR/manual entry and current collection list | Reuses consignment repository; collect, confirm-and-force retry |
| [Dispatch](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/dispatch) | Dispatch list, consignment detail, OnTheWay detail, route confirmation sheet | Reserve/unreserve, optimize/confirm route, start, open navigation, complete with proof |
| [History](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/history) | Completed work list | Read-only shared consignment query |
| [Profile](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/profile) | Dispatcher identity/status, avatar, theme and logout | Own profile repository; status and image update |
| [Consignment](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be/lib/features/consignment) | Shared domain/data, no top-level screen | Entity, DTO, repository and remote calls used across dashboard, collect, dispatch and history |

## Four-tab journey

The [shell](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/app/shell/main_shell.dart) keeps Home, Collect, Dispatch and History as stateful branches. Home shows counts and filtered work. Collect scans QR or accepts a manual code; both normalize it before calling the backend. Dispatch separates an active OnTheWay card from collected items, exposes tracking blockers, and opens details for reserve/route/start actions. History lists finished work. Profile and detail pages are pushed over the shell, so leaving a detail page does not tear down background tracking.

## Shared consignment contract

The [repository interface](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/consignment/domain/repositories/consignment_repository.dart) includes full-detail queries, collect/reserve/unreserve, start/complete, optimize/reset optimization, route confirmation and active-route lookup. The [remote data source](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/consignment/data/datasources/consignment_remote_data_source.dart) maps these to Despatch Backend. A screen controller translates `Result` into loading/error/data for reads; action results remain inspectable for confirmable failures.

## Status, proof and navigation

Backend is authoritative for `Created`, `Reserved`, `Collected`, `OnTheWay`, `Completed` and return/cancel states. Starting work sends the driver's current GPS origin; completing sends remarks and image paths as multipart proof. The backend permits up to five valid images below 10 MB each. The [dispatch detail](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/features/dispatch/presentation/screens/dispatch_detail_screen.dart) launches installed map apps using customer coordinates; it does not render a Google map widget. The [tracking controller](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/tracking/tracking_controller.dart) derives its active state from OnTheWay work, not the visible tab.

## Cross-feature checks

- Reserve/collect/start/complete must invalidate affected list providers and active-job state.
- A new status must be mapped in the domain enum, status chip/progress UI, dashboard/history filters and backend contract.
- A new proof field must be carried through form, repository, multipart data source and backend DTO.
- An auth or company change must update MQTT topic identity and avoid reusing stale tracking state.

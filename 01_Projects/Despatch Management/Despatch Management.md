---
created: 2026-11-11
status: active
tags: [project, despatch]
---

# Despatch Management

Despatch manages consignments from assignment through collection, routing, delivery and tracking. Its three repositories form one app: a .NET API, a Flutter dispatcher app and a React operations dashboard.

Related: [[Cloud Verification]] · [[Despatch Management - Cloud Verification Integration]] · [[Cloud Verification Ecosystem]]

**What makes Despatch distinct:** it uses Google's Distance Matrix and Routes APIs to plan deliveries, and Google Maps on the web to compare planned routes with live and recorded driver movement. Mobile opens an installed navigation app for directions. See [[Despatch Management - Maps and Route Planning]].

## Project Overview

**Added to vault**: 2026-11-11
**Status**: Active
**Repositories**:

- [despatch-api](https://github.com/greenstem-web/Despatch_Backend)
- [despatch-web](https://github.com/greenstem-web/Despatch_Frontend)
- [despatch-mobile](https://github.com/greenstem-web/Despatch_Mobile)

The web app is also called **Despatch_Web**; its Git repository is `despatch-web`.

## Repository notes

- [[despatch-api]] - tenant-aware API and direct Cloud Verification integration.
- [[despatch-mobile]] - Flutter dispatcher workflow and live location publishing.
- [[despatch-web|Despatch Web]] - React operations dashboard and live map.

[[Despatch Management - Cloud Verification Integration]] maps login, tenant selection, session handling and dispatcher notifications across these repositories.

[[Cloud Verification Ecosystem - Login Handoffs]] compares that login path with Warehouse; [[Cloud Verification Ecosystem - Sessions and Refresh]] maps their different request headers and product sessions.

[[Despatch Management - Maps and Route Planning]] maps the Google APIs, web map, mobile navigation and tracking data.

[[Despatch Management - End-to-End Delivery]] follows a consignment from Cloud Verification login through assignment, Google route planning, mobile delivery, GPS tracking and web/customer views, with failure checks for each handoff.

## How the three repositories cooperate

1. Cloud Verification authenticates a dispatcher or operations user and selects the company. Despatch Backend retains the company's database credential behind a Despatch session ID.
2. The web dashboard creates or assigns delivery work against that tenant database. Backend asks Cloud Verification to send an assignment notification to the mobile dispatcher.
3. Mobile reserves, collects, optimizes, starts and completes consignments through Backend. Backend enforces transitions and uses Google routing services; Mobile opens installed navigation apps.
4. During an active delivery, Mobile sends buffered GPS history to Backend and publishes the latest fix over MQTT. Web combines that live fix with stored breadcrumbs and planned Google routes.

The product boundary matters: Cloud Verification supplies identity, company, device/session policy and notification transport. Despatch owns consignments, routes, dispatchers, maps and tracking. These paths are mapped in [[Despatch Management - Cloud Verification Integration]] and [[Despatch Management - Maps and Route Planning]].

## Note map

| Repository | Start | Deeper notes |
| --- | --- | --- |
| API | [[despatch-api]] | Architecture, auth/sessions, data model, consignment/route flow, API reference, tracking/persistence |
| Dispatcher app | [[despatch-mobile]] | Architecture, auth, feature guide, delivery workflow, tracking/sync, UI/theme, release |
| Operations web | [[despatch-web]] | Architecture, auth/customer access, operations screens, live tracking, UI/components |


## Progress Log

### 2026-11-16 - Shared authentication handoffs mapped

- Linked [[Cloud Verification Ecosystem]] so Despatch's product session, mobile login and website login can be compared with Warehouse without repeating the shared Cloud Verification flow here.

### 2026-11-16 - Cross-repository journey completed

- Added [[Despatch Management - End-to-End Delivery]] so the identity, tenant, route, assignment, tracking and customer-view handoffs can be followed in one source-backed account. This makes the Google Maps dependency and Cloud Verification boundary easier to trace when a delivery fails.

### 2026-11-14 - Architecture and Google Maps notes added

- Expanded Backend, Mobile and Web into architecture, auth, workflow, tracking and API notes.
- Mapped Google's Distance Matrix and Routes calls, the web map, mobile navigation and the fallback estimates in [[Despatch Management - Maps and Route Planning]].

### 2026-11-14 - Repositories and Cloud Verification mapped

- Reviewed all three Despatch repositories and documented their connection to [[Cloud Verification]].

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

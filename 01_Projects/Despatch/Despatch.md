---
created: 2026-11-11
status: active
tags: [project, despatch]
---

# Despatch

Despatch manages consignments from assignment through collection, routing, delivery and tracking. Its three repositories form one app: a .NET API, a Flutter dispatcher app and a React operations dashboard.

Related: [[Cloud Verification]] · [[Despatch - Cloud Verification Integration]]

**What makes Despatch distinct:** it uses Google's Distance Matrix and Routes APIs to plan deliveries, and Google Maps on the web to compare planned routes with live and recorded driver movement. Mobile opens an installed navigation app for directions. See [[Despatch - Maps and Route Planning]].

## Project Overview

**Added to vault**: 2026-11-11
**Status**: Active
**Repositories**:

- [Despatch_Backend](https://github.com/greenstem-web/Despatch_Backend)
- [Despatch_Frontend](https://github.com/greenstem-web/Despatch_Frontend)
- [Despatch_Mobile](https://github.com/greenstem-web/Despatch_Mobile)

The web app is also called **Despatch_Web**; its Git repository is `Despatch_Frontend`.

## Repository notes

- [[Despatch_Backend]] - tenant-aware API and direct Cloud Verification integration.
- [[Despatch_Mobile]] - Flutter dispatcher workflow and live location publishing.
- [[Despatch_Frontend|Despatch Web]] - React operations dashboard and live map.

[[Despatch - Cloud Verification Integration]] maps login, tenant selection, session handling and dispatcher notifications across these repositories.

[[Despatch - Maps and Route Planning]] maps the Google APIs, web map, mobile navigation and tracking data.


## Progress Log

### 2026-11-14 - Architecture and Google Maps notes added

- Expanded Backend, Mobile and Web into architecture, auth, workflow, tracking and API notes.
- Mapped Google's Distance Matrix and Routes calls, the web map, mobile navigation and the fallback estimates in [[Despatch - Maps and Route Planning]].

### 2026-11-14 - Repositories and Cloud Verification mapped

- Reviewed all three Despatch repositories and documented their connection to [[Cloud Verification]].

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

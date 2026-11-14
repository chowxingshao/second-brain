---
created: 2026-11-14
status: active
aliases: [Despatch_Web, Despatch Web]
tags: [despatch, react, web, cloud-verification]
---

# Despatch_Frontend

**Despatch Web** is the React operations dashboard. Its repository is [Despatch_Frontend](https://github.com/greenstem-web/Despatch_Frontend); source reviewed at [`92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb) on 2026-11-14.

## Notes

- [[Despatch_Frontend - Architecture]] - React routes, hooks, services and data flow.
- [[Despatch_Frontend - Operations Screens]] - dispatcher, consignment, assignment, return and report views.
- [[Despatch_Frontend - Live Tracking]] - Google map, planned route, MQTT position and breadcrumbs.
- [[Despatch_Frontend - Auth and Customer Access]] - Cloud Verification website login and customer tracking link.

The app shows consignments, dispatcher assignments, returns, reports and a live location map. It reads operational data from [[Despatch_Backend]] and subscribes to location messages published by [[Despatch_Mobile]].

The Google map is a defining screen: it displays planned route polylines beside live dispatcher markers and the recorded path. See [[Despatch - Maps and Route Planning]].

## Cloud Verification connection

The [login hook](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useAuth.js) calls Despatch Backend's `/api/auth/website-login`, optionally sending a company code after a company selection response. The backend calls [[Cloud Verification]] at `website/auth/login`. On completed login, Web receives a token, a Despatch session ID and company information; backend retains the tenant database credential. Web stores the token and session ID and sends `Authorization` and `X-Session-Id` on later API calls via its [base API service](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/baseapi.js).

Cloud Verification therefore determines the company context for the dashboard, while Despatch Backend uses that context for consignment and dispatcher data. Web does not call Cloud Verification directly. See [[Despatch - Cloud Verification Integration]].

## Operations views

- [App routes](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/App.js) include dispatcher, consignment, return, report, assignment and location pages.
- The [location page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) combines live dispatcher fixes, planned routes, actual breadcrumbs and delivery markers. The [MQTT service](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/services/useMqttService.js) subscribes to company-scoped dispatcher location topics published by Mobile.
- Consignment and route changes go through Despatch Backend. When an assignment is made, the backend asks Cloud Verification to notify the assigned dispatcher.

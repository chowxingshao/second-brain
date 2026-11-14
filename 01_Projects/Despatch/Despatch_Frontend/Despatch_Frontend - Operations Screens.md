---
created: 2026-11-14
status: active
tags: [despatch, frontend, screens, workflow]
---

# Despatch_Frontend - Operations Screens

Source: [pages at `92225eb`](https://github.com/greenstem-web/Despatch_Frontend/tree/92225eb/src/pages), reviewed 2026-11-14. Related: [[Despatch_Frontend]] · [[Despatch_Backend - API Reference]].

| Screen | Main source | Backend data or action |
| --- | --- | --- |
| Dispatcher | [DispatcherPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/DispatcherPage.js), [useDispatcher](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useDispatcher.js) | Dispatcher list, records and status |
| Consignment | [ConsignmentPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ConsignmentPage.js), [useConsignmentDetail](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignmentDetail.js) | Full-detail list, search, status filtering and customer links |
| Detail | [ConsignmentDetail](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ConsignmentDetail.js) | Customer, stock, delivery and status detail |
| Assignment | [AssignDispatcher](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/AssignDispatcher.js), [useConsignment](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignment.js) | `POST /api/Consignment/assign` for a return consignment; backend triggers a Cloud Verification dispatcher notification |
| Returns | [ReturnPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReturnPage.js) | Filters return consignments and return reasons |
| Reports | [ReportPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReportPage.js), [useReport](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useReport.js) | Dispatcher summary with period and dispatcher filters |
| Location | [LocationPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) | Current MQTT positions, consignments, active routes and breadcrumbs; detail in [[Despatch_Frontend - Live Tracking]] |

## Assignment handoff

The operator selects a dispatcher for a **return consignment**. [useConsignment](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignment.js) sends the assignment to [[Despatch_Backend]]. The backend rejects an ordinary consignment, updates an eligible return in the selected tenant, and asks [[Cloud Verification]] to send a `DPA` notification. The dispatcher then sees the work through [[Despatch_Mobile]]. See [[Despatch_Backend - Consignment and Route Flow]].

The [customer page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) is a separate token-based delivery view, described in [[Despatch_Frontend - Auth and Customer Access]].

## List behavior

[ConsignmentPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ConsignmentPage.js) requests full details whenever selected statuses change. It then filters the returned rows client-side by consignment code, customer name/code/address and dispatcher code/name. Selecting a row opens a detail side panel; the page also opens a generated customer link for a consignment. The status filter covers Created, Reserved, Collected, OnTheWay, Completed, Returned and Cancelled.

[ReturnPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReturnPage.js) initially fetches Created consignments, then keeps those marked `isReturn` and not completed. It filters by return reason and the same text fields, and navigates to `/assign/:consignmentCode`. [AssignDispatcher](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/AssignDispatcher.js) fetches dispatcher rows, searches code/name/email, posts the selected dispatcher code and returns to the Returns list after success. Backend enforces the return-only rule even if the route is opened manually.

[DispatcherPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/DispatcherPage.js) uses the dispatcher hook for list/search. [ReportPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReportPage.js) loads dispatcher options and the dispatcher summary, with preset periods, custom dates and optional selected dispatchers. It renders summary cards and charts. The report hook's API parameters should be checked with [ReportController](https://github.com/greenstem-web/Despatch_Backend/blob/ef73391/DespatchAPI/Controllers/ReportController.cs) when filters change.

## Cross-screen handoff

An operator's return assignment changes the tenant consignment and triggers a Cloud Verification notification request. A dispatcher then sees it in Mobile's collection/dispatch flow. The web list is not driven by push; it reads Backend on fetch. The customer link is generated from a consignment token and opens `/customer`, whose actual anonymous backend access remains an integration question.

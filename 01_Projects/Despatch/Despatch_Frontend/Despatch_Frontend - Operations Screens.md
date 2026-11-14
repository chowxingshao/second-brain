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
| Assignment | [AssignDispatcher](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/AssignDispatcher.js), [useConsignment](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignment.js) | `POST /api/Consignment/assign`; backend triggers a Cloud Verification dispatcher notification |
| Returns | [ReturnPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReturnPage.js) | Filters return consignments and return reasons |
| Reports | [ReportPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/ReportPage.js), [useReport](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useReport.js) | Dispatcher summary with period and dispatcher filters |
| Location | [LocationPage](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/LocationPage.js) | Current MQTT positions, consignments, active routes and breadcrumbs; detail in [[Despatch_Frontend - Live Tracking]] |

## Assignment handoff

The operator selects a dispatcher for a consignment. [useConsignment](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/hooks/useConsignment.js) sends the assignment to [[Despatch_Backend]]. The backend updates the selected tenant's consignment and asks [[Cloud Verification]] to send a `DPA` notification. The dispatcher then sees the work through [[Despatch_Mobile]]. See [[Despatch_Backend - Consignment and Route Flow]].

The [customer page](https://github.com/greenstem-web/Despatch_Frontend/blob/92225eb/src/pages/CustomerPage.js) is a separate token-based delivery view, described in [[Despatch_Frontend - Auth and Customer Access]].

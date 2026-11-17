---
created: 2026-11-17
tags: [despatch, despatch-mobile, feature, dashboard]
status: active
---

# despatch-mobile Feature - Dashboard

The Home tab: the driver's day at a glance. Stat cards come from the driver's performance summary. Three tabs list consignments: **All** (every consignment of the company still waiting to be reserved), **Reserved** (mine) and **Collected** (mine). Tapping a card opens the consignment detail, where the driver reserves, collects or starts it.

Related: [[despatch-mobile]] · [[despatch-mobile Feature - Dispatch]] · [[despatch-mobile Feature - Collect]] · [[despatch-api Module - Consignment]] · [[despatch-api Module - Report]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [home_screen.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dashboard/presentation/screens/home_screen.dart) · [dashboard_controller.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dashboard/presentation/controllers/dashboard_controller.dart) · [consignment_remote_data_source.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/consignment/data/datasources/consignment_remote_data_source.dart) · [report_remote_data_source.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/consignment/data/datasources/report_remote_data_source.dart)

## Data

One `DashboardController` loads four things together, so the screen has one loading, error and data state:

| Part | Call |
| --- | --- |
| All | `GET /ConsignmentDetail/GetAllConsignmentWithFullDetails?status=Created` (every dispatcher's, company-wide) |
| Reserved | `GET /ConsignmentDetail/GetAllConsignmentWithFullDetailsByDispatcher?status=Reserved` |
| Collected | `GET /ConsignmentDetail/GetAllConsignmentWithFullDetailsByDispatcher?status=Collected` |
| Stat cards | `GET /Report/dispatcher-summary` (the API limits a phone token to its own dispatcher) |

Pull to refresh reloads all four. Each tab shows its count, a skeleton while loading, and its own empty message.

## Gotchas

- "All" pulls every waiting consignment of the company in one call, with lines and customers. It grows with the business.
- Nothing refreshes the lists when the website assigns a return, because the app does not handle pushes (see [[despatch-mobile - Architecture#Push notifications]]).

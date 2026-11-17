---
created: 2026-11-16
status: active
tags: [warehouse, mobile, flutter]
---

# warehouse-mobile

[Git repository](https://github.com/WeiYuanGreenStem/warehouse_application) · Source checked at `c26b8a5` on 2026-11-16. This Flutter app serves warehouse operators through task lists, scanners, local work queues, uploads and server history. It talks to [[warehouse-api]] for tenant data and indirectly to [[Cloud Verification]] through backend authentication. Related: [[Warehouse app]], [[Warehouse app - Core Workflows]].

## Start here

[[warehouse-mobile - Architecture]] explains startup, networking, state and SQLite. Feature notes follow the durable operator workflow rather than screen-by-screen implementation:

| Feature | Note |
| --- | --- |
| Login and session | [[warehouse-mobile Feature - Authentication]] |
| Picking and returns | [[warehouse-mobile Feature - Picking and Returns]] |
| Stock check | [[warehouse-mobile Feature - Stock Check]] |
| Stock verification | [[warehouse-mobile Feature - Stock Verification]] |
| Stock movement | [[warehouse-mobile Feature - Stock Movement]] |
| Stock take | [[warehouse-mobile Feature - Stock Take]] |
| Information and scanning | [[warehouse-mobile Feature - Information and Scanning]] |
| Progress Tracker | [[warehouse-mobile Feature - Progress Tracker]] |

## What persists

SQLite holds claimed picking/return/check documents, verification drafts, stock take entries and Progress Tracker activity rows. Token/user data is stored through the app's authentication storage. The current stock movement pending list is only an in-memory provider collection. Server history is fetched remotely; it is not the same thing as the pending local list. [Database helper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/database_helper.dart) · [Movement provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_movement/providers/sm_provider.dart)

## Boundaries

Feature services call the warehouse API through `BaseApiService`; repositories combine remote operations and SQLite CRUD; `ChangeNotifier` providers coordinate app state and screens. GetIt registers dependencies and `MultiProvider` exposes the providers. Firebase messaging, scanning, biometrics and Bluetooth printing assist the operator, but the core business contract is still claim/capture, work and upload. [DI](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/injection_container.dart) · [App startup](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/main.dart)

The mobile code contains Progress Tracker and Stock Take behavior beyond the older repository guide. It also expects several routes absent from the checked backend. See [[Warehouse app - Integration Gaps]] before describing those as deployed behavior.

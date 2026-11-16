---
created: 2026-11-16
tags: [warehouse, mobile, picking]
status: active
---

# warehouse_application Feature - Picking and Returns

One app feature supports two related document families. Outbound picking uses `ARPickingMainTbl`/`ARPickingDetailTbl`; return receiving uses `SCTaggingMain`/`SCTaggingDetail`. The backend keeps separate routes and tables. Related: [[Warehouse-Application-Backend Module - Picking]], [[Warehouse-Application-Backend Module - Picking Return]].

## Operator lifecycle

The app fetches available documents from `StockPick` or `StockPickReturn`. Taking a document calls the relevant server `take` route before saving the returned main and detail rows in SQLite. The outbound assignee is `PickBy`; return receiving uses `ReceiveBy`. A failed take does not create a valid claim. [Picking service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/services/sp_service.dart) · [Return service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/services/sp_return_service.dart) · [Local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart)

The operator edits local detail quantities/statuses while working. The local provider derives an overall display state from detail states, but final server upload recalculates the persisted option. Upload submits main plus lines to the proper endpoint and deletes the local copy only after success. Removing a task releases the server claim and clears its local working set. [Local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart) · [Backend picking](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs)

The provider can reconcile documents the server already considers taken by this operator back into local storage, which helps if the app was interrupted between a successful `take` response and the SQLite write. History remains a server query; it is distinct from local My Tasks. Natural-key indexes in the local database prevent duplicate downloaded document/line rows. [Local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart) · [Database helper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/database_helper.dart)

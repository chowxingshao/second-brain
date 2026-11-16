---
created: 2026-11-16
status: active
tags: [warehouse, architecture, workflow]
---

# Warehouse app - Core Workflows

The recurring pattern is **discover → claim or capture → work locally → upload → review server history**. It applies across the two repositories even when pages and controls change. Related: [[Warehouse app]], [[Warehouse-Application-Backend - Architecture]], [[warehouse_application - Architecture]].

## Data ownership

| Data | Authority | Device role |
| --- | --- | --- |
| Login, module access, token pair and tenant credential | Cloud Verification, mediated by the warehouse API | Store the returned identity and token pair. |
| Warehouse documents, stock, locations and bins | Tenant SQL Server through the warehouse API | Query lookups and server history. |
| Claimed picking, return and check tasks | Server for claim and final record | SQLite working copy of header and lines until upload or removal. |
| Verification drafts and stock take entries | Server after upload | SQLite draft or pending queue beforehand. |
| Stock movement pending entries | Server after upload | Provider-memory list beforehand; restart can lose it. |

## Document tasks

**Picking:** the server lists `ARPickingMainTbl` work. `take` atomically assigns `PickBy` and returns lines with barcode information. The app stores the header and `ARPickingDetailTbl` lines. Scans and quantity edits remain local until `upload` or `batch-upload`. The server derives the document option from line statuses, stamps completion and updates existing rows. `remove` releases a claim. [Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs) · [Mobile](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart)

**Picking return:** follows the same claim/work/upload shape on `SCTaggingMain` and `SCTaggingDetail`, using `ReceiveBy` as the assignee. The app combines it with Stock Pick, but the backend has a separate controller. [Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickReturnController.cs) · [Mobile](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/services/sp_return_service.dart)

**Stock check:** the server claims `SCCheckPreMain` with `CheckBy` and returns details. The app stores them in SQLite. It can also create a self-generated local check. Upload sends header and lines, sets the completed status and allocates a server running number for a new check. [Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockCheckController.cs) · [Mobile](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_check/providers/sc_local_provider.dart)

**Stock verification:** the app builds a local packing document with checked lines and comparison rows, sometimes from related source documents. Upload inserts `SCPackingMain`, `SCPackingDetail` and `SCPackingCompare` under a server-generated document number. History and detail comparison read server data. [Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockVerificationController.cs) · [Mobile](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_verification/providers/sv_provider.dart)

## Entry capture

**Stock movement:** the app collects movement entries, then posts one or all. The API assigns a running number per entry, inserts an `SCStockMovement` row and registers a bin for an `IN` movement when needed. Current pending entries are only in provider memory, unlike the SQLite-backed document features. [Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockMovementController.cs) · [Mobile](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_movement/providers/sm_provider.dart)

**Stock take:** the app saves pending counts in SQLite, groups them by entry type and uploads. The checked backend accepts baseline count uploads, validates each row and returns a result for each one. It rejects a duplicate stock/location/bin count for the same UTC day. The app drains accepted rows only. Its Stock In/Out upload routes currently have no matching backend action; see [[Warehouse app - Integration Gaps]]. [Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockTakeService/StockTakeService.cs) · [Mobile](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_take/providers/st_local_provider.dart)

## Authentication around every workflow

The app sends `AccessToken` and `RefreshToken` headers. When the access token expires, backend middleware refreshes through Cloud Verification and returns `409` with new-token headers. The mobile base API service stores the rotated pair and retries that request once. A `409` without those headers is a business conflict. [Backend middleware](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/Middleware/Middleware.cs) · [Mobile API service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/services/base_api_service.dart)

## What survives failure

| Interruption | Expected source-backed state | What to inspect |
| --- | --- | --- |
| Network drops before a document claim | No local task should be treated as server-owned. | Server `take` result and local main/detail rows. |
| Server claim succeeds, app closes before SQLite save | Server may still show the task assigned. Picking has a reconciliation path that re-downloads documents assigned to this operator. | `fetch-by-user` and `SPLocalProvider` reconciliation. |
| Network drops while editing a downloaded task | Previously downloaded header/details remain in SQLite. New server searches and claim/release calls still need connectivity. | Local repository, not server history. |
| Upload fails or returns business conflict | Keep local task or queue entry available for correction/retry. | API response and local delete condition. |
| Upload succeeds | Server becomes the durable record; mobile deletes the accepted local working set. | History endpoint and local cleanup. |
| App restarts with stock movement pending | The current provider-memory queue is lost. | `StockMovementProvider` rather than SQLite. |
| Backend restarts after login | Its tenant credential dictionary is empty; a stored mobile token alone does not restore it. | Auth/session handshake. |

[Picking reconciliation](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart) · [Backend sessions](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/ConnectionSessionService/ConnectionSessionService.cs) · [Movement queue](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_movement/providers/sm_provider.dart)

## Terms that should remain distinct

- **Available task:** a server document not yet owned by this operator.
- **Taken task:** a server claim exists; the app may have a local editable copy.
- **Pending local work:** rows waiting for upload. Their existence does not prove a server commit.
- **Uploaded document:** the server accepted an update or created a numbered record.
- **History:** a server query over committed data; it is not the app's local queue.
- **Progress stage:** a separate proposed server lock/state protocol. The checked backend does not implement its mobile routes.

These terms are more stable than the names of tabs or buttons. [Backend controllers](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Controllers) · [Mobile feature code](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features)

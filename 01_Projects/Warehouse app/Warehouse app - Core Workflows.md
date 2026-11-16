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

---
created: 2026-11-16
tags: [warehouse, backend, picking]
status: active
---

# Warehouse-Application-Backend Module - Picking

Picking works on existing `ARPickingMainTbl` headers and `ARPickingDetailTbl` lines. The API owns claim and final state; the app holds a working copy. Related: [[warehouse_application Feature - Picking and Returns]], [[Warehouse app - Core Workflows]].

## HTTP contract

`GET /api/StockPick/main` lists available work; `history` lists completed work; `fetch-by-user` locates work assigned to an operator; `detail-by-docNo` reads lines. `PUT take`, `remove`, `upload` and `batch-upload` mutate a document. The controller uses the common page/query envelope and `BaseController` tenant context. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs)

## Claim and completion

`take` requires `PickBy`, atomically changes `Option` to `T`, stamps start date/time and returns header plus lines. The service enriches returned lines with barcode data. A failed claim distinguishes a missing document from one already taken by another operator. `remove` clears the option, assignee and start fields. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs) · [Picking service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickService/StockPickService.cs)

On upload, the service derives the header option from the submitted detail quantities/statuses. The controller sets `Post = Y`, stamps completion, updates the existing header and each line, and conditionally updates available quantity for documents with empty `FromDocType`. Batch upload repeats that flow per document. The shared option vocabulary is `N` new, `T` taken, `C` complete, `P` partial and `X` no stock. [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs) · [Option helper](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Enums/PickingOption.cs)

The status calculation has a concrete rule: if every line has zero picked quantity, the document is `X`; if every line reaches its requested quantity, it is `C`; otherwise it is `P`. This is calculated server-side from uploaded details, so a local display label is only a preview. The take response adds barcode values by looking up each stock code in the tenant stock master. [Picking service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickService/StockPickService.cs)

For documents without a `FromDocType`, upload also calls a legacy stored procedure for each line to update available quantity. This side effect is specific to picking upload and belongs in integration checks when quantities appear inconsistent. [Picking service](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Services/StockPickService/StockPickService.cs) · [Controller](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/5a2600d/Controllers/StockPickController.cs)

**Invariant:** a successful server claim precedes local editing of an existing task. Local deletion follows confirmed upload or confirmed release, never an attempted request alone. [Mobile local provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/stock_pick/providers/sp_local_provider.dart)

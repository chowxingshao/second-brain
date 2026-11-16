---
created: 2026-11-16
tags: [warehouse, mobile, progress-tracker]
status: active
---

# warehouse_application Feature - Progress Tracker

The mobile feature models a document moving through role-based stages, with server-owned locks and a small local activity mirror. Its API routes are absent from the checked Warehouse backend, so this note describes the mobile contract only. Related: [[Warehouse app - Integration Gaps]], [[warehouse_application - Architecture]].

## Intended mobile flow

The operator scans a document, `PTService.fetchStatus` resolves its transaction type and stage state, and `fetchRoles` asks which stages the signed-in user may perform. The operator deliberately starts a stage, later ends or cancels it; a supervisor can request force release. `fetchMyDocuments` reads current server document state, not an event log. The app does not send an arbitrary staff ID for stage actions; it expects the server to use the authenticated session. [PT service](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/progress_tracker/services/pt_service.dart) · [Provider](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/progress_tracker/providers/pt_provider.dart)

`PTRepository` stores `PTTaskSession` rows in SQLite as recent activity. Only completion actions may be queued for later sync. Start and cancel are lock operations and are never queued for replay; a device cannot claim a stage offline and later pretend the server granted it. A natural-key index prevents a retried completion from creating duplicate local stage rows. [Repository](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/features/progress_tracker/repositories/pt_repository.dart) · [Database helper](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/database_helper.dart)

At backend commit `5a2600d`, no Progress Tracker controller exists. The server-owned lock, role check and completion endpoint should be verified against the actual deployed API before this workflow is described as operational. [Backend controller tree](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Controllers)

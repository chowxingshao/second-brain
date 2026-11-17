---
created: 2026-11-16
tags: [warehouse, warehouse-mobile, feature, progress-tracker]
status: active
---

# warehouse-mobile Feature - Progress Tracker

A scan-driven screen for moving an outbound document through **PICK → CHECK → PACK → DESPATCH**. The worker scans a document label and sees each stage's state and holder. They tap **Start** on the stage they are allowed to do, work with a live timer running, then tap **End** (with optional remarks) or **Cancel**. The server decides everything. The phone only keeps a local list of this user's recent completions. Module code `WMA-PT`; it is first in the module list.

Related: [[warehouse-mobile]] · [[warehouse-api Module - Progress Tracker]] · [[warehouse-mobile Feature - Picking and Returns]] · [[warehouse-mobile Feature - Stock Verification]] · [[warehouse-mobile - Architecture]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [progress_tracker/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/progress_tracker) · [pt_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/progress_tracker/providers/pt_provider.dart) · [pt_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/progress_tracker/services/pt_service.dart) · [pt_document_reference.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/progress_tracker/models/pt_document_reference.dart) · [pt_tracker_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/progress_tracker/presentation/pages/pt_tracker_page.dart) · [server_clock.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/core/services/server_clock.dart) · [repo plan: PROGRESS_TRACKER_PLAN.md](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/PROGRESS_TRACKER_PLAN.md)

## Screen

`PTTrackerPage`: scan or type a document, then a stage timeline and a progress bar (`pt_stage_timeline.dart`, `pt_stage_progress_bar.dart`), action buttons, the live timer and recent activity.

## State machine

`PTProvider` moves through `idle → resolving → resolved | blocked → active → idle`:

| Phase | Meaning |
| --- | --- |
| `idle` | Waiting for a scan |
| `resolving` | Asking the server about the scanned document |
| `resolved` | This user may start the next stage |
| `blocked` | Wrong role, an earlier stage is unfinished, or someone else holds it; the server's reason is shown |
| `active` | A stage is running and the clock is going |

**Scanning never changes anything on the server.** Start and End each need a deliberate tap, so a scanner that fires twice cannot start and end a stage in one go. A busy flag disables the buttons while a call runs, and leaving the screen is refused while a stage is on the clock.

## API calls

| Action | Route |
| --- | --- |
| Load my stages | `GET /ProgressTracker/roles` |
| Resolve a scan | `GET /ProgressTracker/status?documentNo=&transactionType=` |
| Start | `PUT /ProgressTracker/start` (`confirmTakeOver` when taking a stale claim) |
| End | `PUT /ProgressTracker/end` with remarks |
| Cancel | `PUT /ProgressTracker/cancel` |
| My documents | `GET /ProgressTracker/my-documents` |
| Force release | `PUT /ProgressTracker/force-release`; a service method exists, but no button calls it |

After every action the provider re-applies the status the server returns, so the screen always shows what the server actually did.

## Rules on the phone

- **Check By required.** `initialize()` refuses to run without one (`PTUserNotAssignedException`). That code is the actor written to the `<stage> By` columns and the key the claim lock compares. A blank one would match the "unclaimed" value and let anyone take the stage.
- **Barcode parsing** (`PTDocumentReference`): a label can carry a document number and a transaction-type token (short, all letters, such as `INV` or `PK`). Without a token the type defaults to `PK`, the picking default. The server also falls back to the number alone when it is unambiguous.
- **Take-over:** when the next stage is held by someone else and the claim is stale (12 hours by default on the server), the screen offers a take-over. It names the previous holder and sends `confirmTakeOver = true` only after the user confirms.
- **Timer:** shows `now − startedAt`, where `startedAt` is the server's time, corrected by `ServerClock` for the handheld's clock skew so a new stage opens at `00:00:00`.

## Local data

SQLite table `PTTaskSession` (schema v9): this user's completed stages, newest first, shown as recent activity. A unique natural key plus replace-on-conflict means a retried `end` overwrites the row rather than duplicating it.

## Related automatic stages

PICK and CHECK are also driven without this screen: by [[warehouse-mobile Feature - Picking and Returns|Picking]] (take, remove, upload) and by [[warehouse-mobile Feature - Stock Verification|Stock Verification]] (create, delete, upload). A worker may see PICK already running when they scan a document someone took in Picking.

## Known issues

- `force-release` has no button. A stuck stage held by an absent worker can only wait for the stale take-over or be cleared in the database. On the server, force-release itself has no permission check (see [[warehouse-api Module - Progress Tracker]]).
- Roles fail open on the server while `[Progress Roles]` is empty, so every worker sees every stage as allowed.

---
created: 2026-11-17
tags: [warehouse, warehouse-backend, module, progress-tracker]
status: active
---

# Warehouse-Application-Backend Module - Progress Tracker

The Progress Tracker follows each outbound document through four stages: **PICK → CHECK → PACK → DESPATCH**. It feeds the warehouse TV display. A worker scans a document, sees each stage's state, and starts or ends the stage they are assigned to. Every write is a guarded SQL `UPDATE` on one row of `dbo.SC_PICK_DESPATCH_TV`, so the stage order and the one-holder-per-stage lock hold even when two phones act at once. [[Warehouse-Application-Backend Module - Picking|Picking]] drives PICK and [[Warehouse-Application-Backend Module - Stock Verification|Stock Verification]] drives CHECK automatically. PACK and DESPATCH are driven from the tracker screen. Added 2026-08-24, reworked through 2026-11-14.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend Module - Picking]] · [[Warehouse-Application-Backend Module - Stock Verification]] · [[warehouse_application Feature - Progress Tracker]] · [[Warehouse app - Integration Gaps]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [ProgressTrackerController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/ProgressTrackerController.cs) · [ProgressTrackerService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ProgressTrackerService/ProgressTrackerService.cs) · [ProgressPipelineService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ProgressTrackerService/ProgressPipelineService.cs) · [PTStageColumns](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ProgressTrackerService/PTStageColumns.cs) · [ProgressStage](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Enums/ProgressStage.cs) · [ProgressRoles](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/ProgressTrackerService/ProgressRoles.cs) · [repository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/ProgressTrackerRepository/ProgressTrackerRepository.cs) · [roles SQL](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/docs/progress_tracker/progress_roles.sql)

## Endpoints

Route prefix `api/ProgressTracker`. The actor is always the session's Check By code. Request bodies carry no staff id on purpose: accepting one would let any phone act as another user.

| Method and route | Purpose | Mobile calls it |
| --- | --- | --- |
| `GET status?documentNo=&transactionType=` | Per-stage state of one scanned document | Yes |
| `GET roles` | Stages I may perform | Yes |
| `PUT start` | Claim and start a stage | Yes |
| `PUT end` | Complete a stage I hold | Yes |
| `PUT cancel` | Release my own claim without completing | Yes |
| `PUT force-release` | Release a stage someone else holds | Yes (service) |
| `GET my-documents` | Documents I am named on in any stage, current state only | Yes |

`PTStageActionDto`: `documentNo`, `transactionType`, `stage` (`PICK`/`CHECK`/`PACK`/`DESPATCH`; `DISPATCH` is accepted too), `remarks`, `confirmTakeOver`.

## The row and its columns

One row per document in `SC_PICK_DESPATCH_TV` (written by the desktop system when a document is generated to the TV display). Each stage has its own columns: `<Stage> Issue By/Date/Time`, `<Stage> By`, `<Stage> Taken Date/Time`, `<Stage> Start Date/Time`, `<Stage> Complete Date/Time` and `<Stage> By Remarks`. PICK spells its issue columns `Pick By Issue By/Date/Time`; that is not a typo. `PTStageColumns.Validate()` runs at startup and fails fast if a column is mapped twice.

### Stage state (derived, no status column per stage)

| State | Meaning |
| --- | --- |
| `NOT_STARTED` | No issue, taken, start or complete time |
| `ISSUED` | Assigned by a supervisor on the desktop, not picked up yet |
| `CLAIMED` | Taken by a worker, not started |
| `IN_PROGRESS` | Started, not completed |
| `COMPLETED` | Completed |

The API never writes the Issue columns. Those belong to the desktop's assignment workflow, and writing them would collapse ISSUED into CLAIMED.

### Document `[Status]` and `[Process]`

`[Status]` records exactly how far the document has got:

| Stage | On start | On end |
| --- | --- | --- |
| Pick | `P` | `PC` |
| Check | `IP` | `CD` |
| Pack | `C` | `PD` |
| Despatch | `R` | `S` |

`[Process]` holds the warehouse's own word while a stage is worked: `Picking`, `Checking`, `Packing`, `Despatch`.

## Rules

### Start

1. Requires a Check By code (`401`) and, from the tracker screen, the stage in my roles (`409 "You are not assigned to ..."`).
2. Looks the document up by number and type. If the scanned barcode carried no type or the wrong one, it falls back to the number alone, and accepts it when only one type matches (`400` if ambiguous, `404` if none).
3. Already `IN_PROGRESS` by me: returns success with `alreadyApplied` (idempotent retry).
4. Already `COMPLETED`: `409`.
5. Every applicable earlier stage must be completed: `409 "<doc> must be picked before it can be checked"`. The service checks this for the message, and the `UPDATE` checks it again for safety.
6. Held by someone else: `409 "currently being checked by X"`. When the claim is older than the stale limit, the message asks to confirm a take-over. Sending `confirmTakeOver = true` takes it, and the response reports `tookOver` and `previousHolder`.

The stale limit is `ProgressTracker:StaleClaimHours`. It is `0` in `appsettings.json`, which falls back to **12 hours**.

### End

Must be held by me (`409 "held by X, not you"`). Already completed by me returns success, because a lost response is the normal case on warehouse Wi-Fi. Already completed by someone else gives `409`. For PICK, `[From Trans No]` and `[From Trans Type]` record which picking job completed it.

### Cancel

Releases my own claim. Refused when the stage is completed (`409`), held by someone else (`409`), or the next stage has already started (`409`).

### Force release

Releases a stage held by someone else and appends an audit suffix to `<Stage> By Remarks` (trimmed to fit 255 characters). Refused only when the stage is already completed. The code comments call it a supervisor override, but **no role or supervisor check exists**: any signed-in user with a Check By code can force-release anyone's stage.

## Roles

`Mobile_User_tbl.[Progress Roles]` holds a CSV such as `PICK,CHECK`. The rule fails open:

| Value | Stages allowed |
| --- | --- |
| NULL or blank | All four |
| `NONE` | None |
| CSV | Only the recognised stages; an all-unrecognised value allows none |

The column is NULL for every existing user until a DBA fills it, so failing closed would stop every site at once. Roles filter the UI and give accountability. The stage order and the claim lock protect the data whatever the roles say.

When Picking or Stock Verification drives a stage, it uses owner mode, which skips the role check.

## When a stage is written automatically

[[Warehouse-Application-Backend Module - Picking|Picking]] (`take` → start PICK, `remove` → cancel, `upload` → end) and [[Warehouse-Application-Backend Module - Stock Verification|Stock Verification]] (`start-check` → start CHECK, `upload` → end) write the tracker only when:

- the document has a tracker row under that exact key, and
- the Company switch for its source type is on: `SO/DO/INV/Cash Generate To TV Display`. Job orders (`JO`) are always tracked because Company has no switch for them.

Otherwise they skip the tracker silently and the picking or verification write goes ahead.

## Known issues

1. **`force-release` has no permission check.**
2. Roles fail open while `[Progress Roles]` is NULL, so every user can act on every stage.
3. `my-documents` reports current state only. The table keeps one row per document, so there is no stage-by-stage history.
4. Writes target `SC_PICK_DESPATCH_TV`, named like a view. `BaseController` maps SQL errors 4405/4406/4436 ("view not updatable") to a `500` that says to target the base table or add an `INSTEAD OF` trigger. That suggests some tenants have hit this.

## Open questions

- Who should be allowed to force-release, and should that be a role in `[Progress Roles]`?
- Is `SC_PICK_DESPATCH_TV` a table or a view on each tenant?

---
created: 2026-11-17
tags: [warehouse, warehouse-backend, module, packing-check]
status: active
---

# Warehouse-Application-Backend Module - Packing Check

Packing Check (module code WMA-PK) is the server-driven way to check a packed invoice. The desktop VB6 system creates a waiting job in `SC_Packing_Main` and `SC_Packing_Detail`. A checker claims it on the phone, counts each line, and completes it. The server then writes counts, comparison rows and reasons back in one database transaction. It works on the same three tables as [[Warehouse-Application-Backend Module - Stock Verification|Stock Verification]], which is the older phone-driven flow. Added 2026-10-19.

Related: [[Warehouse-Application-Backend]] · [[Warehouse-Application-Backend Module - Stock Verification]] · [[Warehouse-Application-Backend - Architecture]] · [[warehouse_application]]

Last checked against source: 2026-11-17, commit `f0db4dd` (2026-11-14).

Source: [PackingCheckController](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Controllers/PackingCheckController.cs) · [PackingCheckService](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/PackingCheckService/PackingCheckService.cs) · [PackingCheckRules](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/PackingCheckService/PackingCheckRules.cs) · [PackingCheckOptions](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Services/PackingCheckService/PackingCheckOptions.cs) · [PackingCheckRepository](https://github.com/LaiGreenstem/Warehouse-Application-Backend/blob/f0db4dd/Repositories/PackingCheckRepository/PackingCheckRepository.cs) · [test data scripts](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/f0db4dd/docs/packing_check)

## Who can do what

Every write uses the **session's Check By code**, never a value from the client (`401` when the user has none, see [[Warehouse-Application-Backend - Authentication and Tenant Sessions#Check By]]). No role is checked: any user with a Check By code can take, release and complete jobs.

## Endpoints

Route prefix `api/PackingCheck`. The phone's `packing_check` feature calls all of them.

| Method and route | Purpose | Input |
| --- | --- | --- |
| `GET jobs` | Waiting jobs, oldest first | `PagedQueryDto` |
| `PUT take` | Claim a job (or retake my own, or take over a stale one) | `PKJobActionDto` (document no) |
| `PUT release` | Hand my job back to the queue | `PKJobActionDto` |
| `GET my-jobs` | Jobs I hold, with lines, to restore a reinstalled handheld | none |
| `POST complete` | Write my counted job back | `PKCompleteRequestDto` |
| `GET history` | Jobs in progress plus jobs completed on mobile, mine or everyone's | `PKHistoryQueryDto` (`mineOnly`) |
| `GET detail` | One job's lines | `documentNo` |

## Job status

Status words come from configuration (`PackingCheck` section in `appsettings.json`) because the VB6 step that creates waiting jobs was not built yet when this was written.

| Setting | Default | Meaning |
| --- | --- | --- |
| `TransactionType` | `PACKCHK` | Type of the job rows |
| `PendingStatus` | `Pending` | Waiting in the queue |
| `InProgressStatus` | `In Progress` | Claimed; holder in `[Last Modified UserID]` |
| `CompletedStatus` | `Completed` | Done; mobile completions also set `INPUT_DEVICE = 'M'` |
| `StaleClaimHours` | `0` | After this many hours another checker may take over a claim. `0` disables take-over: only the holder can release |

## Rules

### Take

One guarded `UPDATE SC_Packing_Main SET [Status] = In Progress ...` that matches when the job is `Pending`, or already `In Progress` by me (retake), or `In Progress` past the stale limit (take-over, only when enabled). Zero rows means `404` if the job is gone, otherwise `409` naming who holds or finished it. A take-over response reports the previous holder.

### Release

Guarded `UPDATE ... SET [Status] = Pending ... WHERE [Status] = In Progress AND holder = me`. Anything else is `404` or `409`.

### Complete

1. **Retry-safe.** If the job is already completed by me, the earlier result is returned (a lost response over Wi-Fi is normal).
2. Must be `In Progress` and held by me, otherwise `409`.
3. **Line checks** (`400`): every line must belong to the job, no negative counts, no line sent twice, and every detail line the phone took must be sent. A detail line the phone never had (VB6 added it after the take) is reported as such.
4. A line whose count differs from the invoice needs a **reason code**: `SHORT`, `OVER`, `DAMAGED`, `WRONG` or `OTHER`, stored in `SC_Packing_Detail.[PK Status]`.
5. **Extra parts** (scanned but not on the invoice) are resolved against the `Stock` master on the server. A part that is on the invoice must be counted on its line instead (`400`). Codes longer than the column fails with `400`.
6. **One transaction** inside EF's retry strategy: the guarded main update first (it holds the row lock, so the job cannot change hands mid-write), then detail quantities, comparison rows and extra-part lines. The remark is appended, so VB6's own text survives.
7. Detail `Quantity` becomes the packed count, VB6's convention for a finished check. The invoice quantity is kept in `SC_Packing_Compare.[Bill Qty]`.

The result reports how many lines mismatched.

### Compare status per line

`CompareStatus(billQty, packQty)`: equal gives `Completed`; bill 0 gives `Wrong Stock`; pack 0 gives `Not Check`; less gives `Partial Supply`; more gives `Over Supply`. These are the same words Stock Verification writes.

### History and detail

- `history` returns `In Progress` jobs plus `Completed` jobs with `INPUT_DEVICE = 'M'`. Checks finished on a PC are not listed. `mineOnly` restricts it to my Check By.
- `detail` returns the comparison rows once completed, otherwise the invoice lines. Barcode and bin come from the `Stock` master, because VB6 leaves them blank on the detail rows.

## Known issues

1. No role check: any user with a Check By code can take any job.
2. Take-over is off by default, so a job held by a dead handheld waits until its holder releases it or someone edits the row.

## Open questions

- Has the VB6 step that creates `Pending` jobs shipped, and does it write the configured words?
- Will Packing Check replace phone-driven Stock Verification, or will both stay?

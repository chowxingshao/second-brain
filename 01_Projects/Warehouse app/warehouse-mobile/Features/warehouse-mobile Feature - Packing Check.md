---
created: 2026-11-17
tags: [warehouse, warehouse-mobile, feature, packing-check]
status: active
---

# warehouse-mobile Feature - Packing Check

The checker's side of server-created packing jobs (module `WMA-PK`). The desktop VB6 system puts invoices in a shared queue. A checker takes one; the invoice lines become a checklist; scanning ticks them off. Lines that do not match get a reason, and the result goes back in one call. It was built in 2026-10 as a simpler replacement for [[warehouse-mobile Feature - Stock Verification|Stock Verification]]'s separate In Progress and Compare tabs: one checklist, scan to count.

Related: [[warehouse-mobile]] · [[warehouse-api Module - Packing Check]] · [[warehouse-mobile Feature - Stock Verification]] · [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Dashboard]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [packing_check/](https://github.com/WeiYuanGreenStem/warehouse_application/tree/15d7a74/lib/features/packing_check) · [pk_job_provider.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/packing_check/providers/pk_job_provider.dart) · [pk_check_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/packing_check/presentation/pages/pk_check_page.dart) · [pk_scan_resolver.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/packing_check/logic/pk_scan_resolver.dart) · [pk_line_rules.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/packing_check/logic/pk_line_rules.dart) · [pk_service.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/packing_check/services/pk_service.dart)

## Screens

| Screen | Purpose |
| --- | --- |
| `PKNewJobsPage` | The shared queue, oldest first. Refreshes every 15 s while visible and on app resume. First tap on Take wins |
| `PKMyJobsPage` | Jobs held on this phone, with progress and failed uploads. A card menu sends a job back to the queue |
| `PKCheckPage` | The checklist for one job |
| `PKCameraScanPage` | Continuous camera scanning for phones without a hardware scanner |
| `PKHistoryPage` / `PKHistoryDetailPage` | Jobs in progress plus jobs completed on mobile, mine or everyone's, starting on today |

The dashboard tile shows a **waiting-job count** that refreshes every 30 s and on resume, but only while the dashboard is the visible route.

## API calls

All through `PKService` to `/api/PackingCheck`. No call sends a checker name: the server stamps the session's Check By.

| Action | Route |
| --- | --- |
| Queue | `GET jobs` |
| Take | `PUT take` |
| Release | `PUT release` |
| Restore jobs on a reinstalled phone | `GET my-jobs` |
| Finish | `POST complete` |
| History | `GET history` (`mineOnly`) |
| History detail | `GET detail?documentNo=` |

`PKActionResult` maps a `409` to "someone else holds or finished the job" and a `404` to "the job is gone (cancelled in the office)".

## Counting

- **Scan matching** (`pk_scan_resolver.dart`), in order: stock-master barcode (spaces ignored, as on the server), then exact stock code (case ignored; VB6 has codes like `006-963/El`), then a code that differs only in separators. A spelling that fits more than one stock counts **nothing**, because guessing would count the wrong part.
- **Same stock on several lines:** lines fill in order, and once all are full the extra goes to the last one.
- **Large quantities:** when a line expects more than **5**, a scan opens a keypad instead of adding 1. The scan proves it is the right part; the checker types the count. Invoice quantities are `decimal(18,2)`, compared with a tolerance.
- **Parts not on the invoice** become extra lines.
- **Feedback:** the app plays its own good or problem sound. The scanner's beep only means "barcode read", not "right part". On camera, a result card shows for about 2 s, and the same code is accepted again after 0.8 s.
- **Handheld scanners:** a listener buffers keystrokes until Enter or Tab (see [[warehouse-mobile Feature - Scanner]]).
- Tapping a line types a count directly.

## Finishing

`PKFinishSheet` lists "N lines don't match", one reason per mismatched line, with the obvious one pre-selected, plus an optional remark:

| Line state | Reasons offered |
| --- | --- |
| Short | `SHORT`, `DAMAGED`, `OTHER` |
| Over | `OVER`, `OTHER` |
| Extra part | `WRONG`, `OTHER` |

The checker can always finish. Matched lines send no reason. The request carries every taken line plus extras, as the server requires (see [[warehouse-api Module - Packing Check#Complete]]).

## Local data

SQLite `PKJob` and `PKJobLine` (schema v11), written together in one transaction. A job stays on the phone until it is completed, released, or lost to a take-over by someone else. `my-jobs` restores held jobs after a reinstall.

## Tests

Thirteen `pk_*` test files cover line rules, scan resolution, quantity entry, the finish sheet, providers, layout and translations.

## Known issues

- Take-over of stale jobs is off on the server by default, so a job held by a lost phone stays held until its holder releases it.
- Packing Check and Stock Verification can both act on the same invoice. The phone does not warn when the other flow has already checked it.

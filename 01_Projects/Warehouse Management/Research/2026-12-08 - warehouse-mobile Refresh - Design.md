---
created: 2026-12-08
tags: [warehouse, warehouse-mobile, design, vault]
status: done
---

# warehouse-mobile refresh - design

Short design for bringing the [[warehouse-mobile]] notes up to date with the repository.

## Intent

The warehouse-mobile notes were last checked on 2026-11-17 at `15d7a74` (2026-11-04). `main` is now at `2bff1be` (2026-12-03): 12 commits, 51 files, about 6,600 lines added. The main changes:

- **Stock Verification rewrite**: new counting and Quick Add, grouped home, history with date chips, completion review, scan import.
- **Multiple-bin picking**: bin allocation on pick lines, with control settings.
- Smaller: scanner zoom and scan window, Packing Check sheets, Stock Check details, a custom date-range picker, Settings colours, and new settings and storage keys.

The backend notes are current. Its cited commit `f0db4dd` is on `main`; the 17 "newer" commits found in the survey are on an old `master` branch last changed 2026-05-06.

## Approaches

| Approach | Trade-off |
| --- | --- |
| **Update the affected notes in place (only sensible way)** | Each note stays the single truth for its feature. |
| A separate "changes since November" note | Rejected: splits one feature across two notes, and the old notes would still be wrong. |

## Scope

Update from the code at `2bff1be` (or the tip of `main` when work starts, recorded):

- [[warehouse-mobile Feature - Stock Verification]]: the rewrite.
- [[warehouse-mobile Feature - Picking and Returns]]: multiple-bin allocation and its settings.
- [[warehouse-mobile Feature - Scanner]], [[warehouse-mobile Feature - Packing Check]], [[warehouse-mobile Feature - Stock Check]], [[warehouse-mobile Feature - Settings]]: the smaller changes.
- [[warehouse-mobile - Architecture]]: shared widgets (date-range picker and sheet), local database and settings storage changes, if they change what the note says.
- [[Warehouse Management - Integration Gaps]]: only if multi-bin or Stock Verification changed what the phone sends the API.
- [[warehouse-mobile]] and [[Warehouse Management]]: the new commit, and a dated Progress Log entry with what changed.
- Every touched note gets `Last checked against source: 2026-12-08, commit <sha>.`

## Non-goals

- No backend note changes unless a phone change shows an API mismatch.
- No rewrite of notes the commits did not touch.
- Nothing built or run; written from the code, as before.

## Outcome

Backend `main` moved to `572bd7c` during the work, so the line saying the backend notes are current no longer holds; they were last fully checked at `f0db4dd`. See the 2026-12-08 entry in [[Warehouse Management#2026-12-08 - warehouse-mobile notes refreshed]].

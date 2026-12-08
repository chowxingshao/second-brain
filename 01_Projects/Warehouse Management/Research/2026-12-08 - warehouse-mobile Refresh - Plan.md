---
created: 2026-12-08
tags: [warehouse, warehouse-mobile, plan, vault]
status: draft
---

# warehouse-mobile Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring the warehouse-mobile notes the 12 commits since `15d7a74` touched up to date with `main`, in place.

**Architecture:** Each task reads the diff from `15d7a74` to the pinned commit for its feature's folders, then rewrites the affected sections of the existing note. Every mobile source link in a touched note is moved to the new commit. The checker from the gma-web plan verifies each note before the commit and push.

**Tech Stack:** Obsidian Markdown, git, Python 3 (checker only). warehouse_application is Flutter / Dart.

**Spec:** [[2026-12-08 - warehouse-mobile Refresh - Design]]

## Global Constraints

- Source: `https://github.com/WeiYuanGreenStem/warehouse_application`, branch `main`, pinned to its tip when Task 1 runs (`2bff1be` on 2026-12-08). If `main` has moved, use the new tip and record it.
- Backend: `https://github.com/LaiGreenstem/Warehouse-Application-Backend`, branch `main`, still at `f0db4dd`. Its old `master` branch is not a source.
- A touched note's check line becomes `Last checked against source: 2026-12-08 (mobile `<wsha>`, backend `f0db4dd`)`. Notes that cited no backend commit keep only the mobile one.
- Update in place. No "changes since" note, no rewrite of notes the commits did not touch, and no backend note edits unless a phone change shows an API mismatch.
- Written from the code; nothing built or run.
- Git URLs only; no local or scratch paths in notes. Commit and push after each task.

## Review Focus

1. **Old behaviour left beside new behaviour.** A reader expects the note to describe only what `main` does now. Each task's write step requires replacing superseded text, not appending to it.
2. **Mobile links left at `15d7a74` or pointing at moved files.** The checker fails any mobile link that is not at `<wsha>` or is missing at that commit.
3. **A new setting described in a feature note but missing from Settings** (multi-bin controls, the Stock Verification auto-fill and grouping settings). Task 4's Settings step cross-checks every setting key the earlier tasks named.
4. **A changed request body or endpoint not reflected in Integration Gaps.** Task 5 diffs `lib/core/constants/api_config.dart` and the request models, and compares them with the backend at `f0db4dd`.
5. **Tests in the diff that show intended behaviour the note misses** (`test/sv_*`, `test/sp_*`). Each task reads its feature's new tests as a spec of behaviour.

---

### Task 1: Clone and pin

**Files:** Create, outside the vault: `<scratch>/warehouse_application` (full clone).

**Interfaces:**
- Consumes: `check_notes.py` from Task 1 of [[2026-12-08 - gma-web Feature Notes - Plan]]. If the scratch folder was cleared, rebuild it from that interface.
- Produces: `<wsha>`, used by every later task.

- [ ] **Step 1:** Clone the repo. Run `git rev-parse --short=7 origin/main`. Expected: `2bff1be`, or a newer sha to record as `<wsha>`.
- [ ] **Step 2:** Run `git ls-remote https://github.com/LaiGreenstem/Warehouse-Application-Backend refs/heads/main`. Expected: a sha starting `f0db4dd`. If it differs, stop and report: the backend moved, and that is outside this plan.
- [ ] **Step 3:** Run `git diff --stat 15d7a74 <wsha> -- lib test`. Expected: about 51 `lib` files. Keep the list for Tasks 2–5.

### Tasks 2–5: Note updates

Each task follows the same steps.

| Task | Notes | Code to diff (`15d7a74..<wsha>`) |
| --- | --- | --- |
| 2 | [[warehouse-mobile Feature - Stock Verification]] | `lib/features/stock_verification/`, `test/sv_*`, `test/support/sv_*`, `test/support/fake_barcode_camera.dart` |
| 3 | [[warehouse-mobile Feature - Picking and Returns]] | `lib/features/stock_pick/` (including the `ar_picking_detail_tbl` model and the new `sp_bin_allocation*`), `test/sp_*`, `test/support/multi_bin_settings.dart` |
| 4 | [[warehouse-mobile Feature - Scanner]] · [[warehouse-mobile Feature - Packing Check]] · [[warehouse-mobile Feature - Stock Check]] · [[warehouse-mobile Feature - Settings]] · [[warehouse-mobile Feature - Authentication]] (only if `auth_page_layout.dart` changed what the note says) | `lib/features/{scanner,packing_check,stock_check,setting,authentication}/`, `lib/core/providers/app_settings_provider.dart`, `lib/core/storage/user_preferences_storage.dart`, `test/setting_page_colours_test.dart` |
| 5 | [[warehouse-mobile - Architecture]] · [[Warehouse Management - Integration Gaps]] (each only if affected) | `lib/core/presentation/widgets/`, `lib/core/database/database_helper.dart`, `lib/core/constants/api_config.dart`, `lib/core/localization/`, `lib/main.dart`, `test/system_nav_bar_inset_test.dart` |

**Interfaces:**
- Consumes: `<wsha>` and the diff list from Task 1.
- Produces: updated notes. Task 4's Settings step consumes every setting key named in Tasks 2 and 3. Task 6 consumes the one-line summary each task writes into its commit message.

- [ ] **Step 1: Read the diff and log** for the task's code (`git log --oneline 15d7a74..<wsha> -- <paths>`, `git diff 15d7a74 <wsha> -- <paths>`), and its new tests.
- [ ] **Step 2: Update the note.** Rewrite every section the change affects, and remove superseded text. Move every mobile source link in the note to `<wsha>`, and update the `Last checked` line. Task 4, Settings only: list every settings key the code reads, including those Tasks 2 and 3 named. Task 5: change Architecture only if the shared widgets, database or storage changes alter what it says. Change Integration Gaps only if a request or endpoint the phone uses changed against the backend at `f0db4dd`. If neither changes, record "no change needed" in the commit message.
- [ ] **Step 3: Check.** Run `check_notes.py --sha <wsha> --url https://github.com/WeiYuanGreenStem/warehouse_application` on each touched note. Expected: `OK <n> notes`. Then run `grep -c 'warehouse_application/blob/15d7a74'` on each touched note. Expected: `0`.
- [ ] **Step 4: Commit and push**, with the message `Refresh warehouse-mobile notes to <wsha>: <notes> — <one-line summary>`. Stage only the touched notes.

### Task 6: Index and project note

**Files:**
- Modify: `01_Projects/Warehouse Management/warehouse-mobile/warehouse-mobile.md`
- Modify: `01_Projects/Warehouse Management/Warehouse Management.md`
- Modify: this plan's and the design's frontmatter, to `status: done`

- [ ] **Step 1:** In [[warehouse-mobile]], update the `Last checked` line to `<wsha>` and its date. Describe Stock Verification and Picking in their new form wherever the index summarises them.
- [ ] **Step 2:** In [[Warehouse Management]], add `### 2026-12-08 - warehouse-mobile notes refreshed` to the Progress Log: from `15d7a74` to `<wsha>`, which notes changed and why, and that the backend's 17 "newer" commits are on the stale `master` branch. Adjust Next Actions if any are now done or new.
- [ ] **Step 3: Check.** Run `check_notes.py --sha <wsha>` on `warehouse-mobile.md`, and with `--skip-last-checked` on `Warehouse Management.md`. Expected: `OK` for each.
- [ ] **Step 4:** Set `status: done` on this plan and on the design.
- [ ] **Step 5: Commit and push**, with the message `Record the warehouse-mobile refresh`. Then `git status -sb`. Expected: nothing ahead of `origin/main`.

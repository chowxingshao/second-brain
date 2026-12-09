---
created: 2026-11-11
updated: 2026-12-08
status: active
tags: [project, warehouse, greenstem]
---

# Warehouse Management

Greenstem's warehouse management system for customers who run the VB6 desktop system: a Flutter handheld app ([[warehouse-mobile]]) over an ASP.NET Core API ([[warehouse-api]]) that works directly on each customer's own SQL Server database. Operators pick, receive returns, check bins, verify and pack-check orders, log stock movements and counts, and move documents through pick → check → pack → despatch for the warehouse TV display. Login, company choice, subscriptions and device approval come from [[Cloud Verification]].

Related: [[Work]] · [[Cloud Verification]] · [[Cloud Verification Ecosystem]] · [[Backend]] · [[Flutter]]

## Project Overview

**Added to vault**: 2026-11-11
**Status**: Active
**Repositories**:

| Vault name | GitHub repository | Notes |
| --- | --- | --- |
| `warehouse-api` | [LaiGreenstem/Warehouse-Application-Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend) | [[warehouse-api]] |
| `warehouse-mobile` | [WeiYuanGreenStem/warehouse_application](https://github.com/WeiYuanGreenStem/warehouse_application) | [[warehouse-mobile]] |

The vault uses short names for the two repos; the GitHub names are unchanged.

**Checked against**: mobile `2bff1be` (2026-12-03) on 2026-12-08; API `572bd7c` (2026-11-30) on 2026-12-09. The API notes were fully checked at `f0db4dd` (2026-11-14); the only code change since then is in Stock Verification, which was re-checked at `572bd7c`.

## Objectives

- Let warehouse staff do the VB6 system's warehouse jobs on a handheld, against the same database, without double entry.
- Keep working through patchy warehouse Wi-Fi: claimed work is held on the phone until upload.
- Show live progress of every outbound document on the warehouse TV display.

## Context

| Module (code) | What it is for | Notes |
| --- | --- | --- |
| Progress Tracker (`WMA-PT`) | Stage start and end per document | [[warehouse-mobile Feature - Progress Tracker]] · [[warehouse-api Module - Progress Tracker]] |
| Stock Pick (`WMA-SP`) | Picking jobs and returns | [[warehouse-mobile Feature - Picking and Returns]] · [[warehouse-api Module - Picking]] · [[warehouse-api Module - Picking Return]] |
| Stock Verification (`WMA-SV`) | Phone-built check of a packed invoice | [[warehouse-mobile Feature - Stock Verification]] · [[warehouse-api Module - Stock Verification]] |
| Packing Check (`WMA-PK`) | VB6-created packing jobs | [[warehouse-mobile Feature - Packing Check]] · [[warehouse-api Module - Packing Check]] |
| Stock Check (`WMA-SC`) | Bin counts, issued or ad hoc | [[warehouse-mobile Feature - Stock Check]] · [[warehouse-api Module - Stock Check]] |
| Stock Movement (`WMA-SM`) | Stock in and out | [[warehouse-mobile Feature - Stock Movement]] · [[warehouse-api Module - Stock Movement]] |
| Stock Take (`WMA-ST`) | Physical counts | [[warehouse-mobile Feature - Stock Take]] · [[warehouse-api Module - Stock Take]] |
| Stock Information (`WMA-SI`) | Stock by location and bin | [[warehouse-mobile Feature - Stock Information]] · [[warehouse-api Module - Utility Lookups]] |
| Document Information (`WMA-DI`) | Any document by type and number | [[warehouse-mobile Feature - Document Information]] · [[warehouse-api Module - Utility Lookups]] |

Shared notes:

- [[Warehouse Management - Core Workflows]]: the claim → work → upload pattern, data ownership, failure recovery.
- [[Warehouse Management - Integration Gaps]]: where the phone and the API disagree.

## Success Criteria

Not written down in either repository. Suggested: every module's upload is transactional and returns its document number; the phone and API route lists match; no tokens in server logs.

## Key Resources

- [[warehouse-api]] and [[warehouse-mobile]]: start here for each repo.
- [[warehouse-api - Authentication and Tenant Sessions]] and [[warehouse-mobile Feature - Authentication]]: the login chain support questions are usually about.
- [[Cloud Verification Ecosystem]]: why apps log in through their own backend.
- [[Mobile Release]]: release checklist; this app is released by hand.

## Progress Log

### 2026-12-09 - warehouse-api Stock Verification refreshed

- Brought [[warehouse-api Module - Stock Verification]] from `f0db4dd` to `572bd7c` (`main`, 2026-11-30). Written from the code; nothing built or run.
- `detail-compare-by-docNo` now loads one document by exact number and transaction type, returns every line (no page cap), and answers `400` for a blank number and `404` for an unknown one.
- `history` search now also covers INV, GR, PIC and Pick Return numbers, and equal dates page in a stable order. This corrects the earlier one-line pointer, which called the history change an "exact document lookup".
- The backend gained its first test project (Stock Verification history only); [[warehouse-api]] and [[warehouse-api - Architecture]] no longer say "no tests".
- `main` has not moved past `572bd7c`, and no other module's code changed, so the other API notes still match `main`.

### 2026-12-08 - warehouse-mobile notes refreshed

- Brought the mobile notes from `15d7a74` to `2bff1be` (`main`, 2026-12-03). Written from the code; nothing built or run.
- **Stock Verification** rewritten: one count list replaces the In Progress and Compare tabs, collapsed header card, review before upload, server-backed history, grouping that is off by default, handheld trigger scans.
- **Picking and Returns** updated: Multiple Bin Picking splits a pick line across bins (`bin_allocations` column, local schema 12).
- **Settings, Scanner, Architecture** updated for the new settings and structure. Packing Check, Stock Check and Authentication needed no change (only sheet padding).
- **Integration Gaps** gains item 9: multi-bin `binAllocations` are sent on upload, but the backend at `572bd7c` drops the split and deducts the whole quantity from the default bin.
- **Backend moved during the work:** `main` went from `f0db4dd` to `572bd7c` (3 commits: Stock Verification history lookup and reference-search fixes, plus a multiple-bin backend doc). The mobile Stock Verification note was re-verified at `572bd7c`. [[warehouse-api Module - Stock Verification]] was not refreshed; that is outside this refresh.
- The 17 "newer" backend commits seen in the survey are on the stale `master` branch (last change 2026-05-06), not `main`. They are not a source.
- `Auto Fill` (Stock Verification) has no visible effect: `SVCompareTab` is mounted on no screen.
- Commits: Stock Verification, Picking and Returns, Scanner and Settings, then Architecture and Integration Gaps.

### 2026-11-17 - Notes rebuilt against latest main; repos renamed in the vault

- **Decision:** the vault calls the repos `warehouse-api` and `warehouse-mobile`, at the owner's request, instead of the GitHub names `Warehouse-Application-Backend` and `warehouse_application`. Folders, note names and links were renamed. GitHub URLs keep the real names.
- **Why the rewrite:** the local checkouts were 23 (API) and 69 (mobile) commits behind `origin/main`. The 2026-11-16 notes therefore described August–September code and reported Progress Tracker, `start-check`, stock take in/out and `GetDocTypes` as missing. All of them exist on `main`.
- Pulled both repos (the mobile repo's two local edits, `isLocal = false` and version `2.2.5+39`, were stashed, not lost). Rewrote every API module note and every mobile feature note. Added Packing Check, Progress Tracker, Dashboard, Settings, Stock Information and Utility notes. Merged "Information and Scanning" into Stock Information, Document Information and Scanner.

### 2026-11-16 - First notes from both repositories

- Documented both repos around the claim → work → upload lifecycle and mapped the Cloud Verification login handoff.

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

## Open Questions

- Which customer sites run which API build, and which have the TV display switched on?
- Who should be allowed to force-release a tracker stage?
- Will Packing Check replace Stock Verification?
- Is there a deployment process for the API (IIS, service, container)? The repo does not say.

## Next Actions

- [ ] Ask the API owner about tokens in logs and the `force-release` permission gap.
- [ ] Ask the mobile owner to fix auto login and remove the `release` call.
- [ ] Before the next release: flip `isLocal` to `false`.
- [x] Refresh [[warehouse-api Module - Stock Verification]] to backend `572bd7c` (2026-12-09).
- [ ] Backend: implement multi-bin `binAllocations` on `PUT /StockPick/upload` (see [[Warehouse Management - Integration Gaps]] item 9).

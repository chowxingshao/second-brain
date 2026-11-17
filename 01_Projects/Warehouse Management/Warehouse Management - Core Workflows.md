---
created: 2026-11-16
status: active
tags: [warehouse, workflow]
---

# Warehouse Management - Core Workflows

The pattern every warehouse module repeats across the two repositories: **discover → claim or capture → work on the phone → upload → read server history**. This note maps each workflow to its phone and API notes, says who owns which data, and what survives a failure. Checked against API `f0db4dd` and mobile `15d7a74` on 2026-11-17.

Related: [[Warehouse Management]] · [[warehouse-api - Architecture]] · [[warehouse-mobile - Architecture]] · [[Warehouse Management - Integration Gaps]]

## Data ownership

| Data | Authority | Phone's role |
| --- | --- | --- |
| Login, modules, tokens, tenant database credential | [[Cloud Verification]], through the warehouse API | Stores tokens, user and module list; never sees the database credential |
| Documents, stock, locations, bins | Customer's SQL Server, through the API | Lookups and history |
| Claimed picking, return, check and packing jobs | API for the claim and the final record | SQLite working copy until upload or release |
| Verifications and stock take entries | API after upload | SQLite drafts and queue before |
| Stock movement entries | API after upload | **Memory only** before; lost on restart |
| Stage progress (pick, check, pack, despatch) | API (`SC_PICK_DESPATCH_TV`) | Recent completions only |

## Workflows

| Workflow | Shape | Phone | API |
| --- | --- | --- | --- |
| Picking | Claim → pick lines and Quick Add → upload; stock adjusted; PICK stage driven | [[warehouse-mobile Feature - Picking and Returns]] | [[warehouse-api Module - Picking]] |
| Picking return | Claim → receive lines → upload | [[warehouse-mobile Feature - Picking and Returns]] | [[warehouse-api Module - Picking Return]] |
| Stock check | Claim an issued check, or create one on the phone → count → upload | [[warehouse-mobile Feature - Stock Check]] | [[warehouse-api Module - Stock Check]] |
| Stock verification | Build a verification from an invoice on the phone → scan → upload as a new `PACKCHK`; CHECK stage driven | [[warehouse-mobile Feature - Stock Verification]] | [[warehouse-api Module - Stock Verification]] |
| Packing check | Claim a VB6-created job → scan the checklist → complete with reasons | [[warehouse-mobile Feature - Packing Check]] | [[warehouse-api Module - Packing Check]] |
| Stock movement | Capture in/out entries → upload; bin balance moved | [[warehouse-mobile Feature - Stock Movement]] | [[warehouse-api Module - Stock Movement]] |
| Stock take | Queue counts and in/out → upload per row | [[warehouse-mobile Feature - Stock Take]] | [[warehouse-api Module - Stock Take]] |
| Progress tracking | Scan → start → work → end, per stage | [[warehouse-mobile Feature - Progress Tracker]] | [[warehouse-api Module - Progress Tracker]] |
| Lookups | Stock, bins, locations, documents | [[warehouse-mobile Feature - Stock Information]], [[warehouse-mobile Feature - Document Information]], [[warehouse-mobile Feature - Utility]] | [[warehouse-api Module - Utility Lookups]] |

### How a claim works

Every claim is one guarded SQL `UPDATE ... WHERE <still free>` on the API, so two phones cannot both win. The loser gets `400` (picking, returns, checks) or `409` (packing check, tracker) naming the holder. The winner's response carries the header and lines, which the phone saves to SQLite at once. Releasing calls the API first and deletes the local copy after.

### How an upload works

The phone sends everything it holds for the document. The API recomputes the status itself (it ignores the phone's local status words), writes the rows, and for new documents assigns a VB6 running number. The phone deletes its local copy **only after success**; on any failure the work stays for a retry. Most API uploads are not transactional (see [[warehouse-api - Architecture#Transactions]]), so a failed upload can leave part of it on the server.

## Authentication around every workflow

The phone sends `AccessToken` and `RefreshToken` headers. When the access token expires, the API's middleware refreshes it through Cloud Verification and answers `409` with new-token headers. The phone saves the pair and retries once. A `409` without those headers is a business conflict. A `401` with a session-expired message clears the session and shows one re-login prompt. See [[warehouse-api - Authentication and Tenant Sessions]] and [[warehouse-mobile Feature - Authentication]].

## What survives a failure

| Interruption | State afterwards | Recovery |
| --- | --- | --- |
| Network drops before a claim | Nothing is the phone's | Claim again |
| Claim succeeded, app killed before saving | API shows the job as mine; phone has nothing | Picking: automatic reconcile from `fetch-by-user`. Packing check: `my-jobs`. Returns and checks: none |
| Network drops while working | Downloaded header and lines stay in SQLite | Keep working; claims, lookups and uploads wait for the network |
| Upload fails | Local work kept | Retry; check server history first if the failure came after a timeout, because part may already be stored |
| Upload succeeds | API holds the record; phone deletes its copy | Read history |
| App restarts with stock movements queued | Queue lost | Re-enter |
| API restarts | API sessions gone; phones get `401` | Log in again |
| Stage held by a worker who left | Stage locked | Stale take-over after 12 h, or a database edit |

## Terms

- **Available:** a server document not yet claimed.
- **Taken:** claimed on the server; the phone may hold an editable copy.
- **Pending:** local rows waiting for upload. Pending is not proof of anything on the server.
- **Uploaded:** the API accepted an update or created a numbered document.
- **History:** a server query over stored data, never the phone's queue.
- **Stage:** one of PICK, CHECK, PACK, DESPATCH on the tracker row, with its own claim lock.

---
created: 2026-11-11
updated: 2026-11-16
status: active
tags: [project, warehouse]
---

# Warehouse app

The warehouse system joins a Flutter operator app to an ASP.NET Core API over company-specific SQL Server databases. Operators find or claim work, edit downloaded lines locally, then upload the result. Stock movement and stock take begin as locally captured entries. Cloud Verification owns login and token rotation; the warehouse API owns warehouse records.

## Repositories

| Repository | Responsibility |
| --- | --- |
| [Warehouse-Application-Backend](https://github.com/LaiGreenstem/Warehouse-Application-Backend) | Authentication proxy, tenant sessions, document APIs and persistence. See [[Warehouse-Application-Backend]]. |
| [warehouse_application](https://github.com/WeiYuanGreenStem/warehouse_application) | Flutter workflows, scanning, local working sets, uploads and history. See [[warehouse_application]]. |

Checked against backend commit `5a2600d` and mobile commit `c26b8a5` on 2026-11-16. The project changes often; these notes prioritize data ownership, task lifecycle and API boundaries over screen copy and short-lived controls.

## Stable flow

1. Mobile logs in through the warehouse API. It forwards authentication to Cloud Verification, receives tenant database credentials and module access, and starts an in-memory tenant session.
2. The app reads documents, stock, locations and bins from that tenant's warehouse database through the API.
3. Picking, return and check tasks are claimed on the server. The claimed header and details become a local SQLite working set for scans and quantity edits.
4. Upload submits the document or queued entries. The API validates and writes SQL Server records. The app removes accepted local work after confirmation.
5. History and search read committed data from the server. Pending local records are not authoritative history.

See [[Warehouse app - Core Workflows]] for the cross-repo contract and [[Warehouse app - Integration Gaps]] for mismatches found in the checked source. [[Cloud Verification Ecosystem]] compares this app's authentication path with Despatch, including architecture and flow diagrams.

## Notes by workflow

| Workflow | Backend | Mobile |
| --- | --- | --- |
| Architecture and login | [[Warehouse-Application-Backend - Architecture]], [[Warehouse-Application-Backend - Authentication and Tenant Sessions]] | [[warehouse_application - Architecture]] |
| Picking and returns | [[Warehouse-Application-Backend Module - Picking]], [[Warehouse-Application-Backend Module - Picking Return]] | [[warehouse_application Feature - Picking and Returns]] |
| Stock check | [[Warehouse-Application-Backend Module - Stock Check]] | [[warehouse_application Feature - Stock Check]] |
| Verification | [[Warehouse-Application-Backend Module - Stock Verification]] | [[warehouse_application Feature - Stock Verification]] |
| Movement | [[Warehouse-Application-Backend Module - Stock Movement]] | [[warehouse_application Feature - Stock Movement]] |
| Stock take | [[Warehouse-Application-Backend Module - Stock Take]] | [[warehouse_application Feature - Stock Take]] |
| Lookups | [[Warehouse-Application-Backend Module - Utility Lookups]] | [[warehouse_application Feature - Information and Scanning]] |
| Progress Tracker | [[Warehouse app - Integration Gaps]] | [[warehouse_application Feature - Progress Tracker]] |

## Important boundaries

- Cloud Verification authenticates users and supplies a tenant database credential; the warehouse API opens the tenant database per request.
- A server claim prevents concurrent operators taking the same task. SQLite supports work on a previously claimed document during intermittent connectivity.
- Stock movement's pending list is currently in provider memory; Stock Take's pending rows live in SQLite. Their restart behavior differs.
- The mobile Progress Tracker expects routes absent from the checked backend repository. It is an integration gap, not a completed cross-repo workflow.

## Progress Log

### 2026-11-16 - Shared authentication handoffs mapped

- Linked [[Cloud Verification Ecosystem]] to compare Warehouse's access-token-keyed tenant session with Despatch's separate session ID and to trace the shared Cloud Verification login stages.

### 2026-11-16 - Source-backed workflow map

Documented both repositories around the stable task lifecycle because the implementation changes frequently. Recorded source-level mismatches separately to make later rechecks straightforward.

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

## Source

[Backend controllers](https://github.com/LaiGreenstem/Warehouse-Application-Backend/tree/5a2600d/Controllers) · [Mobile features](https://github.com/WeiYuanGreenStem/warehouse_application/tree/c26b8a5/lib/features) · [Mobile database](https://github.com/WeiYuanGreenStem/warehouse_application/blob/c26b8a5/lib/core/database/database_helper.dart)

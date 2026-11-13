---
created: 2026-11-11
status: active
tags: [project, greenstem, cloud-verification, dotnet]
---

# Cloud Verification

Greenstem's central licensing and login service for its mobile apps. It decides whether a user, on a device, under a customer company, may use an app, and hands the app the connection details of that customer's own database. It has a .NET backend API, an admin web app for Greenstem staff and a web portal for customers.

Related: [[Work]] · [[Backend]]

## Project Overview

**Added to vault**: 2026-11-11
**Started**: 2025-10-03 (first commit in `cloudverification-api`)
**Target Completion**:
**Status**: Active. Last commit on the API's `main` is 2026-10-09
**Repositories**:

- `cloudverification-admin` - https://github.com/greenstem-web/cloudverification-admin
- `cloudverification-api` - https://github.com/greenstem-web/cloudverification-api
- `cloudverification-web` - https://github.com/greenstem-web/cloudverification-web

**Local folder**: `../Cloud Verification`, relative to the vault (not in git)
**Scope of the notes**: `cloudverification-api` only. The admin app and the web portal are not covered yet.

## Notes in this project

Notes are split by repository. Each repo folder holds notes about that repo only. Anything that spans repos stays in this folder; there is nothing shared yet.

| Repo | Start here | What is there |
| --- | --- | --- |
| `cloudverification-api` | [[cloudverification-api]] | Overview and possible issues, architecture, data model, auth and access control, mobile login flow, supporting services, API reference, configuration |
| `cloudverification-admin` | [[cloudverification-admin]] | Not documented yet |
| `cloudverification-web` | [[cloudverification-web]] | Not documented yet |

## Objectives

<!-- Yours to fill in: what does done look like for this project? -->

- [ ]

## Context

Read from the API's code on 2026-11-13, not from a requirements document.

- **Problem it solves**: each customer runs its own on-premise database. The mobile apps need one place that knows which customer a user belongs to, whether that customer has paid for the app, whether this phone is approved, and where the customer's database is.
- **Licensing model**: a company buys subscriptions to applications. Users are assigned subscriptions. Devices are registered per subscription and approved by Greenstem staff.
- **Callers**: the mobile apps (warehouse modules and others), Greenstem staff through the admin app, customers through the web portal.
- **Other backends**: the warehouse and spare-parts backends appear in the API's configuration as sources of request logs, which the admin app browses as an audit trail.

## Success Criteria

<!-- How will we know this is complete? -->

## Key Resources

- [[cloudverification-api]] - start here
- [[cloudverification-api - Mobile Login Flow]] - the flow most support questions are about
- [[cloudverification-api#Possible issues]] - findings from reading the code, none verified by running it

## Progress Log

### 2026-11-13 - Salesman app removed from the notes

- The salesman app no longer exists, so its login, endpoints, token details and the two issues about it were removed from the `cloudverification-api` notes.
- The source at commit `57e3864` still contains `SalesmanAppAuthenticationController` (2 endpoints). The counts in the notes (186 endpoints, 22 controllers, 3 login surfaces, 19 issues) leave it out.

### 2026-11-13 - cloudverification-api documented

- Created per-repo folders `cloudverification-api/`, `cloudverification-admin/` and `cloudverification-web/`, following the vault rule for multi-repo apps.
- Wrote eight notes for `cloudverification-api` from its source at commit `57e3864`. Nothing was built or run.
- Added stub notes for the admin app and the web portal.
- Recorded 19 possible issues in [[cloudverification-api#Possible issues]]. The most serious: live secrets committed to the repository and almost no role checks on the API.

### 2026-11-11 - Added to vault

- Project note created by the setup wizard

## Open Questions

- The questions about the API are listed in [[cloudverification-api#Open questions]].
- Which mobile apps use this service today, beyond the warehouse app named in the code?

## Next Actions

- [ ] Decide what to do about the committed secrets in `cloudverification-api`
- [ ] Write the [[cloudverification-admin]] notes
- [ ] Write the [[cloudverification-web]] notes

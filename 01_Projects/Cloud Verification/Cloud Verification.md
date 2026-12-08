---
created: 2026-11-11
status: active
tags: [project, greenstem, cloud-verification, dotnet, react]
---

# Cloud Verification

Greenstem's central licensing and sign-in service. It decides whether a user, on a device, under a customer company, may use a Greenstem app, and hands the app what it needs to reach that company's own database. It has two parts: a .NET API ([[cloudverification-api]]) and one web portal for Greenstem staff and customer companies ([[cloudverification-web]]).

Related: [[Work]] · [[Backend]] · [[Despatch Management]] · [[Warehouse Management]] · [[Cloud Verification Ecosystem]]

## Project Overview

**Added to vault**: 2026-11-11
**Started**: 2025-10-03 (first commit in `cloudverification-api`)
**Target Completion**:
**Status**: Active
**Repositories**:

- `cloudverification-api` - https://github.com/greenstem-web/cloudverification-api
- `cloudverification-web` - https://github.com/greenstem-web/cloudverification-web

## Notes in this project

Each repo folder holds that repo's notes: a hand-written main note, plus its docs mirrored word for word from the repo by `.scripts/sync_cloudverification_docs.py`. Edit the repo docs, then re-run the sync; never edit a mirrored note (`status: mirror`). Design specs and implementation plans are not mirrored; notes link to them on GitHub.

| Note | What is there |
| --- | --- |
| [[cloudverification-api]] | What the API does, stack, callers, how to run it, the index of its 16 mirrored notes, possible issues |
| [[cloudverification-web]] | The two portals and their screens, stack, how to run it, the index of its 27 mirrored notes, links to the design specs |
| [[Cloud Verification - Decisions]] | Every design decision since the rebuild, with the reason and a GitHub link to the spec it came from |

To refresh the mirrors, pass your two checkouts (paths are never stored):

```bash
python3 .scripts/sync_cloudverification_docs.py --api <path to cloudverification-api> --web <path to cloudverification-web>
```

## Objectives

<!-- Yours to fill in: what does done look like for this project? -->

- [ ]

## Context

- **Problem it solves**: each customer runs its own on-premise database. Greenstem's apps need one place that knows which customer a user belongs to, whether that customer has paid for the app, whether this phone is approved, and where the customer's database is.
- **Licensing model**: a company buys subscriptions to applications. Users are assigned subscriptions. Devices are registered per subscription and approved by Greenstem staff. Every request is re-checked against live status, so suspending anything cuts access at once.
- **Callers**:
  - the warehouse mobile apps and [[despatch-mobile]], through the mobile sign-in;
  - the salesman app, through its own sign-in;
  - [[cloudverification-web]]: Greenstem staff in the admin portal, customer companies in the company portal;
  - [[despatch-api]], as a trusted key caller that signs companies in for the Despatch web app;
  - the Despatch and Warehouse backends, to send push notifications.
- **Despatch integration**: [[Despatch Management - Cloud Verification Integration]] traces how the Despatch clients use the API.
- **Cross-product view**: [[Cloud Verification Ecosystem]] explains how the Despatch and Warehouse backends sign in through this API and keep their own tenant sessions.

## Success Criteria

<!-- How will we know this is complete? -->

## Key Resources

- [[cloudverification-api]] and [[cloudverification-web]] - start here
- [[Cloud Verification - Decisions]] - why things are the way they are
- [[cloudverification-api - Authentication]] - every sign-in, the per-request access check, web sessions; most support questions land here
- [[cloudverification-web - Workspace]] - how the portal's tab workspace behaves
- [[cloudverification-api - Deployment]] and [[cloudverification-web - IIS Deployment]] - how both reach the servers
- [[Cloud Verification Ecosystem]] - request flows across Cloud Verification, Despatch and Warehouse

## Progress Log

### 2026-12-08 - Design specs no longer mirrored

- **Decision:** the 15 design specs (14 web, 1 API) are no longer mirrored; the 3 roadmaps still are. Links to the specs now go to GitHub, pinned to each spec's last commit. **Why:** a spec records a decision already made. [[Cloud Verification - Decisions]] keeps the decision and its reason, and the specs' build logs and commit lists were noise in the vault.
- The web roadmap moved from `Specs/` to the repo folder, and `Specs/` is gone (one note is under the 7-note subfolder rule).

### 2026-12-08 - Rebuilt project re-documented

- The project is two repos now. The staff portal (`cloudverification-admin`) and the company portal were merged into one app in `cloudverification-web`, built fresh on [[react-bedrock]]; the admin repo is archived. The API was reworked alongside: separate staff and company sign-ins, web refresh tokens, staff invitations, key callers, migrations, tests and GitHub deploys. See [[Cloud Verification - Decisions]].
- Both repos now carry full developer docs. The vault mirrors them word for word through `.scripts/sync_cloudverification_docs.py`, with hand-written notes on top. Why: the vault is the one place all project knowledge lives, and a mirror refreshed by script cannot drift the way hand-copied notes did.
- Removed the old hand-written API notes and the admin stub; links from Despatch, Warehouse and the Ecosystem notes now point at the new notes.
- Re-checked the 19 possible issues recorded on 2026-11-13 against the rebuilt API; the result is in [[cloudverification-api#Possible issues]].

### 2026-11-16 - Cross-product authentication architecture

- Linked [[Cloud Verification Ecosystem]] to explain how Despatch and Warehouse backends use this API, why each creates its own tenant session, and how mobile/web login and refresh differ. The shared diagrams live in Full Stack resources because they span project folders.

### 2026-11-14 - Despatch consumer confirmed

- Traced the Despatch backend's direct calls to Cloud Verification and linked the three Despatch repositories through [[Despatch Management - Cloud Verification Integration]].

### 2026-11-13 - cloudverification-api documented

- Created per-repo folders `cloudverification-api/`, `cloudverification-admin/` and `cloudverification-web/`, following the vault rule for multi-repo apps.
- Wrote eight notes for `cloudverification-api` from its source at commit `57e3864`. Nothing was built or run.
- Added stub notes for the admin app and the web portal.
- Recorded 19 possible issues. The most serious: live secrets committed to the repository and almost no role checks on the API.

### 2026-11-11 - Added to vault

- Project note created by the setup wizard

## Open Questions

- The API's open questions are in [[cloudverification-api#Open questions]].
- Which other mobile apps use this service today, beyond the warehouse apps, [[despatch-mobile]] and the salesman app?

## Next Actions

- [ ] Re-run the docs sync after the repos' docs change
- [ ] Rotate the secrets still in the API's git history, or record that it was done ([[cloudverification-api#Possible issues]])

Notes elsewhere that described the old API (found and updated 2026-12-08):

- [x] Update [[Despatch Management - Cloud Verification Integration]]: says operations login forwards to `website/auth/login`; the rebuilt API removed that login, and Despatch signs companies in through `POST /api/web/auth/company/login` as a key caller (see [[Cloud Verification - Decisions]])
- [x] Update [[despatch-api - Auth and Sessions]]: says `website-login` forwards to `website/auth/login` and website tokens have no refresh path; key callers now get a refresh token in the body, which the backend keeps in its session
- [x] Update [[despatch-web - Auth and Customer Access]] and [[despatch-web]]: describe company login through Despatch's `api/auth/website-login`, which the Despatch key-caller change replaces
- [x] Update [[Cloud Verification Ecosystem - Login Handoffs]]: the website-login diagram forwards `website/auth/login` and describes a company-role token without refresh; now the web sign-in family `api/web/auth` with key callers (see [[cloudverification-api - Authentication#Key callers (X-Client-Key)]])
- [x] Update [[Cloud Verification Ecosystem - Sessions and Refresh]]: cites the old `Mobile_Cloud_Verification` code at `57e3864` and a fixed one-day refresh expiry; the lifetime is now a setting (1 day default, 30 days for SMA), see [[cloudverification-api - Configuration]]

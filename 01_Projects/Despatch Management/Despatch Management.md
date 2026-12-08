---
created: 2026-11-11
updated: 2026-11-17
status: active
tags: [project, despatch, greenstem]
---

# Despatch Management

Greenstem's delivery system for customers who run the desktop system: consignments go from the warehouse to the customer's door with a driver app, an operations website and an API working on each customer's own database. Drivers ([[despatch-mobile]]) reserve, collect, route, deliver and photograph proof. Staff ([[despatch-web]]) watch drivers live on a map, follow consignments and returns, and read performance reports. The API ([[despatch-api]]) runs the delivery rules and plans routes with Google Maps. Login, company choice and device approval come from [[Cloud Verification]].

Related: [[Work]] · [[Cloud Verification]] · [[Cloud Verification Ecosystem]] · [[Backend]] · [[Flutter]] · [[React]]

## Project Overview

**Added to vault**: 2026-11-11
**Status**: Active
**Repositories**:

| Vault name | GitHub repository | Checked at |
| --- | --- | --- |
| [[despatch-api]] | [greenstem-web/Despatch_Backend](https://github.com/greenstem-web/Despatch_Backend) | `ef73391` (2026-06-20); auth, settings and MQTT at `aee87f9` (2026-12-08) |
| [[despatch-web]] | [greenstem-web/Despatch_Frontend](https://github.com/greenstem-web/Despatch_Frontend) | `92225eb` (2026-06-20); sign-in and API host at `2fd06bf` (2026-12-08) |
| [[despatch-mobile]] | [greenstem-web/Despatch_Mobile](https://github.com/greenstem-web/Despatch_Mobile) (`master`) | `503b7f7`; local unpushed `5bff3be` |

The vault uses short names; the GitHub names are unchanged.

## Objectives

- Let drivers run a delivery day from one app: pick up, plan, navigate, prove delivery.
- Give staff a live picture of every driver and consignment.
- Give customers a link to follow their delivery (built, not yet usable; see below).

## Context

Shared notes:

- [[Despatch Management - End-to-End Delivery]]: one consignment across all three repos, with a troubleshooting table.
- [[Despatch Management - Maps and Route Planning]]: Google Distance Matrix, Routes, map keys, polylines and live positions.
- [[Despatch Management - Cloud Verification Integration]]: login bridge, sessions, notifications and the shared signing key.

| Stage | Driver app | API | Website |
| --- | --- | --- | --- |
| Login | [[despatch-mobile Feature - Auth]] | [[despatch-api - Auth and Sessions]] | [[despatch-web - Auth and Customer Access]] |
| Pick up | [[despatch-mobile Feature - Dashboard]], [[despatch-mobile Feature - Collect]] | [[despatch-api Module - Consignment]] | [[despatch-web - Operations Screens]] |
| Plan and deliver | [[despatch-mobile Feature - Dispatch]] | [[despatch-api Module - Route]], [[despatch-api Module - Consignment]] | — |
| Track | [[despatch-mobile - Tracking and Sync]] | [[despatch-api Module - Tracking]] | [[despatch-web - Live Tracking]] |
| Report | [[despatch-mobile Feature - Dashboard]] | [[despatch-api Module - Report]] | [[despatch-web - Operations Screens]] |

## Cross-repo findings

Found by reading the code on 2026-11-17; items 1 to 3 rechecked on 2026-12-08. None was confirmed against a running system.

1. **Cloud Verification's preprod signing key and client key are committed in the API repo**, and the key committed before 2026-11-27 is in git history: anyone with read access can mint tokens the matching Cloud Verification accepts. See [[despatch-api - Auth and Sessions#Security findings]].
2. **The MQTT broker account is public**: in the API's git history, bundled in the app, and written into the website's browser code. Anyone can watch or fake every company's driver positions.
3. **The customer tracking link does not work for customers**: the API needs a staff session (a customer is now sent to the staff sign-in page), and the page's live dot needs a signed-in company.
4. **No role checks in the API**: a driver's token can edit consignments and dispatchers.
5. **Push is half-built**: the API sends return-assignment notifications through Cloud Verification, but the app has no handlers, so nothing in the app reacts.
6. **Sign-out does not end server sessions** (app never calls logout).
7. **Release blockers in the app**: missing `.env.prod` on CI, blocked iOS signing, `targetSdk` fix unpushed.
8. **128 real delivery photos are committed** in the API repo.

## Success Criteria

Not written down. Suggested: customers can open their link without signing in; broker and signing secrets rotated and out of source; the app can be released from a tag.

## Key Resources

- Start with the three repo hubs: [[despatch-api]], [[despatch-mobile]], [[despatch-web]].
- Store release steps: [[Mobile Release]].

## Progress Log

### 2026-12-08 - Website sign-in notes updated for the key-caller login

- The website now signs companies in through Cloud Verification's web sign-in as a key caller (backend `5654eb5`, web `2fd06bf`, built 2026-11-27). The backend keeps and refreshes the tokens; the browser holds only the session id. **Why:** the rebuilt Cloud Verification API removed `website/auth/login`, and its 15-minute web tokens need a refresh path. See [[Cloud Verification - Decisions]].
- Rewrote [[despatch-api - Auth and Sessions]], [[despatch-web - Auth and Customer Access]] and [[Despatch Management - Cloud Verification Integration]]; marked [[despatch-api Module - MQTT]] removed; updated hosts to `despatch-api` and `despatch-web` on `greenstem.com.my`.

### 2026-11-17 - Notes rebuilt from the code; names changed

- **Decision:** at the owner's request, the project is called **Despatch Management** (was Despatch), and the repos are `despatch-api`, `despatch-mobile` and `despatch-web` in the vault.
- Rewrote every repo note from the source. Added per-module API notes and per-feature app notes; merged overlapping Codex notes and redirected their links.
- Repinned all app links from the unpushed local commit `5bff3be` to `503b7f7`, because GitHub returned 404 for the old ones.
- Patched the shared notes (logout never called, nearest-first ordering, customer page live dot, shared signing key).

### 2026-11-14 - First notes from all three repositories

- Documented the delivery lifecycle, maps and the Cloud Verification bridge.

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

## Open Questions

- Should the customer link get a truly public API endpoint that finds the company from the link token?
- Should live positions move behind the API, with per-user broker credentials or none at all?
- Where is the DDL for the Despatch tables in customer databases?
- Are push handlers planned in the app?

## Next Actions

- [ ] Rotate the shared JWT key and the MQTT password; remove both from source.
- [ ] Push `5bff3be` (targetSdk 36) in the app repo.
- [ ] Add a step to `release.yml` that writes `.env.prod` from secrets.

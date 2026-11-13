---
created: 2026-11-13
status: active
tags: [cloud-verification, cloudverification-api, dotnet, backend]
---

# cloudverification-api

The backend API of [[Cloud Verification]]: an ASP.NET Core Web API that decides whether a user, on a device, under a company, may use a Greenstem mobile app, and hands the app the connection details of that company's own database. Notes in this folder are about this repo only.

Related: [[Cloud Verification]] · [[cloudverification-admin]] · [[cloudverification-web]] · [[Backend]]

**Repository**: https://github.com/greenstem-web/cloudverification-api
**Local folder**: `../Cloud Verification/cloudverification-api`, relative to the vault (not in git)

Last checked against source: 2026-11-13, at commit `57e3864` on `main` (2026-10-09). Written from the code. Nothing was built or run.

## Notes

- [[cloudverification-api - Architecture]] - layers, request pipeline, response envelope, paging and filtering, conventions
- [[cloudverification-api - Data Model]] - entities, codes and sequences, the three DbContexts, the tenant database tables
- [[cloudverification-api - Auth and Access Control]] - four login surfaces, tokens and claims, per-request access checks, sessions, force logout, passwords, encryption
- [[cloudverification-api - Mobile Login Flow]] - the mobile login step by step, device approval, company switching, refresh, the salesman variant
- [[cloudverification-api - Supporting Services]] - push notifications, email, image upload, audit log viewer, dashboard report, Bluetooth printer templates
- [[cloudverification-api - API Reference]] - every route by controller, with who can call it
- [[cloudverification-api - Configuration and Running]] - commands, config keys, CORS, what is missing for deployment

## Overview

**What it does**: one central service that every Greenstem mobile app calls before it talks to a customer's database.

- A customer **company** buys **subscriptions** to **applications** (for example the warehouse app and its modules).
- **Users** belong to companies and are assigned subscriptions.
- **Devices** are registered against a company subscription and must be approved by Greenstem staff.
- On login the API checks all of that, then validates the user against the company's own on-premise database, and returns a token plus that database's connection details.
- On every later request the token is re-checked against live status, so suspending a user, company, subscription or device cuts access at once.

**Stack**

| Area | Choice |
| --- | --- |
| Runtime | ASP.NET Core on .NET 8 (`net8.0`), controllers, Swagger |
| Data | EF Core 9.0.9 on SQL Server, database-first, no migrations |
| Auth | JWT bearer (HS256), Argon2 password hashing, AES-256-GCM for stored tenant credentials |
| Mapping | AutoMapper 12 |
| Push | Firebase Admin SDK (FCM) |
| Email | SMTP through `System.Net.Mail` |

**Shape**: a single project, `Mobile_Cloud_Verification/`, in a classic layered layout: Controller, then Service or Repository, then `DbContext`. 223 tracked files, about 17,700 lines of C#, 188 endpoints across 23 controllers.

**Who calls it**

| Caller | Login route | Role in the token |
| --- | --- | --- |
| Mobile apps (warehouse modules and others) | `/api/mobile/auth/login` | `User` |
| Salesman app | `/api/salesmanApp/auth/Salesman-login` | none |
| Greenstem staff, through [[cloudverification-admin]] | `/api/staff/auth/login` | `Admin` |
| Customer companies, through [[cloudverification-web]] | `/api/website/auth/login` | `Company` |

**History**: first commit 2025-10-03, 272 commits on `main`, last one 2026-10-09. The solution and namespace are still called `Mobile_Cloud_Verification`, the name of the original repository.

## Status and gaps

- **Tests**: none. There is no test project in the solution.
- **CI and deployment**: `.github/workflows/` is empty. No Dockerfile, no publish profile, no deployment document. How the API reaches production is not recorded in the repo.
- **Schema**: managed outside the code. The only SQL in the repo is `Scripts/Sql/001_CreateCodeSequences.sql`.
- **Unmerged remote branches** that carry work not on `main`:

| Branch | Commits ahead | Last commit |
| --- | --- | --- |
| `feature/login-stress-test-suite` | 45 | 2026-09-23 |
| `claude/agile-greeting-nova-ljl-4016c6` | 8 | 2026-09-17 |
| `perf/reduce-login-cost` | 5 | 2026-09-28 |
| `main-backup` | 4 | 2026-05-08 |
| `fix/login-resilience-phase1` | 3 | 2026-09-28 |
| `feature/login-timing-instrumentation` | 2 | 2026-09-22 |
| `chowxs-salesmanlogin` | 1 | 2026-08-18 |

## Possible issues

Found by reading the code on 2026-11-13. None was confirmed by running the API. Detail is in the linked notes.

**Secrets**

1. `appsettings.json` is committed with live values: the main connection string, the JWT signing key, the SMTP password, `SecureKey` (the key that encrypts every tenant's database credentials) and the reviewer account's database credentials. A commented-out line holds a second connection string with its password.
2. The Firebase service-account key file under `Config/` is tracked in git. `.gitignore` lists it, but it was committed before the rule was added, so the rule has no effect.
3. Both stay in git history after removal. All of these need rotating, not only deleting. See [[cloudverification-api - Configuration and Running#Secrets]].

**Authorization**

4. Only one endpoint checks a role (`GET /api/Application/paged`, `Admin`). Every other `[Authorize]` endpoint accepts any valid token, so a mobile `User` token or a `Company` token can call the company, user, staff, device and subscription CRUD routes, for any company.
5. Seven controllers have no `[Authorize]` at all: the six Bluetooth printer controllers (71 endpoints) and `POST /api/Notification/send`, which pushes a notification with caller-chosen title and body to any user's devices.
6. The salesman login does not check the password. Outside the reviewer account, `Password` is never read. It issues a 360-day token with no role claim, which the per-request access check then skips.
7. The salesman login also continues when tenant database validation cannot run.

**Sessions and tokens**

8. Refresh does not rotate the refresh token and does not extend the session, so a mobile session lasts at most one day from login. The controller comment says the token is rotated.
9. Expired sessions are never revoked unless a refresh is attempted, and "active" means "not revoked". A stale session on another device can trigger `RequiresForceLogin`.
10. Re-login on the same device does not revoke the previous session; the revoke call is commented out.
11. `PUT /api/Device/{code}` can change a device's status without triggering force logout. Only `PUT /api/Device/{code}/status` does.

**Passwords and OTP**

12. The Argon2 config is commented as Argon2id but uses the library's data-independent type, which is Argon2i.
13. Password salts and hashes are written to the console on every hash, and FCM tokens are logged.
14. The OTP is 6 digits from a non-cryptographic generator, valid 10 minutes, with no attempt limit, held in a static in-process dictionary. It is lost on restart and not shared between instances.
15. The onboarding email contains the user's password in plain text.

**Data returned to clients**

16. Mobile and website login return the tenant database server, name, username and password in plain text. This is by design, but it means every logged-in device holds database credentials.
17. In the mobile login response, `ConnectionString` is built from the still-encrypted column values, so it is not a usable connection string. `DatabaseCredential` holds the decrypted values.

**Drift and leftovers**

18. The repo's own `CLAUDE.md` says BCrypt, MailKit, an `IMemoryCache` OTP store and PDF reports. The code uses Argon2 only, `System.Net.Mail`, a static dictionary, and has no PDF generation.
19. Packages referenced but not used: `BCrypt.Net-Core`, `Flurl.Http`, `JWT`, `MailKit`, `MimeKit`, `Newtonsoft.Json`, `itext.pdfhtml`. SignalR is registered with no hub.
20. `CompanySubscription.AccessibleStartTime`, `AccessibleEndTime` and `NumberOfEmailAccounts` are stored but never enforced.
21. Swagger UI is served in every environment, and JWT issuer and audience are not validated.

## Open questions

- How is the API deployed, and where? Nothing in the repo says.
- Is the salesman login meant to skip the password, with the device approval as the only gate?
- Is the one-day session lifetime intended, or was the refresh meant to slide it?
- Should company tokens be limited to their own company's data? Today nothing enforces it.
- Are the Bluetooth printer endpoints anonymous on purpose, because the mobile app calls them without a token?
- Which of the unmerged login branches are still wanted? Three of them touch login cost and resilience.
- Have the committed secrets been rotated since they were first pushed?

## Next Actions

- [ ] Decide on the secrets: rotate, move to environment or user-secrets, purge from history
- [ ] Confirm the answers to the open questions above
- [ ] Write the [[cloudverification-admin]] and [[cloudverification-web]] notes

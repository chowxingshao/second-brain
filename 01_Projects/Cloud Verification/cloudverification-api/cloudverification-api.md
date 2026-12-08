---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, dotnet, backend]
status: active
---

# cloudverification-api

The backend of [[Cloud Verification]]: an ASP.NET Core 8 Web API that signs in Greenstem's mobile apps and the web portal, and on every request checks that the caller's user, company, subscription and device are still allowed in. Notes in this folder are about this repo only.

Related: [[Cloud Verification]] · [[cloudverification-web]] · [[Cloud Verification - Decisions]] · [[Backend]]

**Repository**: https://github.com/greenstem-web/cloudverification-api

Last checked against source: 2026-12-08, commit `031578a` (2026-12-03).

## What it does

- A customer **company** buys **subscriptions** to **applications** (the warehouse app and its modules, Despatch, the salesman app).
- **Users** belong to companies and are assigned subscriptions. **Devices** are registered per subscription and approved by Greenstem staff.
- It is multi-tenant: each company's own SQL Server database is registered here, with credentials stored encrypted. A mobile login is checked against that company's legacy VB6 tables.
- Every request with a token is re-checked against live status, so suspending a user, company, subscription or device cuts access at once.

## Stack

| Area | Choice |
| --- | --- |
| Runtime | ASP.NET Core on .NET 8, controllers, Swagger (outside Production) |
| Data | EF Core 9 on SQL Server, code-first migrations under `Migrations/`, plus hand-written SQL in `Scripts/Sql/` |
| Auth | JWT bearer, Argon2 password hashing (VB6 hashes for tenant users), AES-GCM for stored tenant credentials, web refresh-token rotation |
| Logging | Serilog with correlation ids |
| Push | Firebase Admin SDK, a background push queue, web push for the portal inbox |
| Tests | Integration tests in `tests/CloudVerification.Api.Tests`, each run on a throwaway LocalDB database |
| Deploy | GitHub Actions to IIS, settings from GitHub environment secrets |

## Who calls it

| Caller | Through |
| --- | --- |
| Warehouse mobile apps and [[despatch-mobile]] | `/api/mobile/auth` and the resource endpoints |
| The salesman app | `/api/salesmanApp/auth` |
| [[cloudverification-web]], staff and company accounts | `/api/web/auth` |
| [[despatch-api]], as a trusted key caller | `/api/web/auth` |
| Despatch and Warehouse backends, to send pushes | `POST /api/Notification/send` |

## Run it

1. Copy `appsettings.Development.example.json` to `appsettings.Development.json` and fill in `ConnectionStrings:DefaultConnection`, `Jwt:Key` and `SecureKey`. The API does not start without them.
2. `dotnet run`, then Swagger at `https://localhost:7287/swagger`; `GET /health` answers `Healthy` when the database is reachable.
3. Tests: `dotnet test tests/CloudVerification.Api.Tests`.

`DefaultConnection` may point at a shared, live database: never run `dotnet ef database update` against it; generate the SQL with `dotnet ef migrations script --idempotent` instead. Every change goes into `CHANGELOG.md` in the same commit. How a push turns into a deploy is in [[cloudverification-api - Deployment]].

## Notes

Mirrored word for word from the repo's `Docs/` by `.scripts/sync_cloudverification_docs.py`. Edit the repo, then re-run the sync.

**Start here**
- [[cloudverification-api - Getting Started]] - prerequisites, settings, first run, Swagger, tests, EF tools
- [[cloudverification-api - Repo Layout]] - every folder and what lives in it; files that never reach git
- [[cloudverification-api - Contributing]] - workflow, the changelog rule, checklists for endpoints, tables, settings and push events

**How it works**
- [[cloudverification-api - Architecture]] - layers, DI, start-up, middleware pipeline, response envelope, paging, company scope
- [[cloudverification-api - Data Model]] - every table, key, status enum and index; the two DbContexts; migrations
- [[cloudverification-api - Authentication]] - mobile, salesman and web sign-ins, JWT claims, per-request access checks, web sessions, force logout, password reset
- [[cloudverification-api - Services]] - encryption, password hashing, login protection, email and OTP, staff invitations, the application hierarchy, devices, images, audit trail
- [[cloudverification-api - Notifications]] - Firebase push, notification history, the portal inbox and web push, the push queue, retention
- [[cloudverification-api - Error Handling and Logging]] - error flow, every error code, Serilog sinks, correlation ids

**Reference**
- [[cloudverification-api - API Reference]] - every endpoint, who may call it, request and response DTOs
- [[cloudverification-api - Configuration]] - where settings come from, the secrets, every setting with its default

**Running it**
- [[cloudverification-api - Testing]] - the integration test harness and how to write a test
- [[cloudverification-api - Deployment]] - environments, what a deploy does, migrations and settings

**History and plans**
- [[cloudverification-api - Changelog]] - what changed and when
- [2026-12-02 Server Settings from GitHub spec](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md) - servers read settings from one GitHub secret per environment
- [[cloudverification-api Roadmap - Login Load]] - what is left after the login load protection work
- [[cloudverification-api Roadmap - Server Setup Check]] - the read-only server check and app pool CPU limits

## Possible issues

The 19 issues recorded on 2026-11-13 (old code, commit `57e3864`), re-checked against commit `031578a` on 2026-12-08 by reading the code. Numbers are kept from the original list. The repo's own "Known quirks" sections ([[cloudverification-api - API Reference]], [[cloudverification-api - Authentication#Known quirks]], [[cloudverification-api - Notifications#Known quirks]]) list most of the open ones too.

### Still open

**Secrets**

3. **Old secrets are still in git history.** The live values were removed from the tree (see fixed, below), but earlier commits of `appsettings.json` and the Firebase key under `Config/` still hold them. `CHANGELOG.md` lists rotating them as "Action required" (Firebase key, database password, `Jwt:Key`, SMTP; `SecureKey` only together with re-encrypting every tenant credential). Nothing records that the rotation happened.

**Authorization**

4. **Two gaps left in role checks.** Admin routes now carry `[Authorize(Roles = "Admin")]` and the rest go through `ICompanyScope`, which limits a company token to its own company. Still open: `UserActivityController` has a bare `[Authorize]`, and tokens with no role (salesman app tokens) skip `AccessValidationService`.
5. **`POST /api/Notification/send` is anonymous**, with no company check. Kept open on purpose for Despatch, per [[cloudverification-api - Notifications#Known quirks]]: anyone who knows a company code, an application code and user emails can push to those users' phones.

**Sessions and tokens**

6. **Mobile refresh does not rotate the token or extend the session** (`MobileAuthenticationService`). The controller comment still says "token rotation". The lifetime is now a setting: 1 day by default, 30 days for SMA.
7. **"Active" still means "not revoked".** An expired session on another device still triggers `RequiresForceLogin` (`UserSessionRepository`, `MobileAuthHelperService`).
8. **Re-login on the same device does not revoke the old session**: the revoke call is still commented out in `MobileAuthHelperService`.
9. **`PUT /api/Device/{code}` can change a device's status without a force logout.** It is now Admin-only, but only `PUT /api/Device/{code}/status` logs the device out.

**Passwords and OTP**

10. **Argon2i, not Argon2id.** `Argon2Service` still uses `DataIndependentAddressing` with an "Argon2id" comment. The repo's `CLAUDE.md` now says so openly and warns that the settings must not change, because stored hashes depend on them.
12. **OTP is weak.** 6 digits from `Random.Shared` in a static in-process dictionary, no attempt limit, lost on restart. The per-IP rate limit on password endpoints is off by default.
13. **The onboarding email still contains the user's password in plain text** (`UserService` passes it to `EmailTemplateService`).

**Data returned to clients**

14. **Mobile login and switch-company still return decrypted tenant database credentials.** The web company login now returns them only to key callers (`X-Client-Key`), and the old website login is gone.
15. **The mobile `ConnectionString` is built from the still-encrypted columns**, so it is not a usable connection string; `DatabaseCredential` holds the real values.

**Leftovers**

17. **Unused packages**: `BCrypt.Net-Core`, `Flurl.Http`, `JWT`, `MailKit`, `MimeKit`, `Newtonsoft.Json` and `itext.pdfhtml` are all still referenced and unused. The only trace of iText in the code is a stray `using iText.Commons.Bouncycastle.Crypto;` at the top of `MobileAuthenticationService.cs`, which nothing uses. SignalR is registered with its hub mapping commented out.
19. **Swagger and JWT validation.** Swagger is now off in Production only, so preprod still serves it. JWT issuer and audience are still not validated.

### Fixed in the code

1. Live values removed from `appsettings.json`: every secret is an empty string, and start-up refuses to run without them. Servers get them from GitHub secrets ([[cloudverification-api - Configuration]]).
2. The Firebase key file is out of the tree and `Config/*.json` is ignored. Servers get the key from the `CV_API_FIREBASE_KEY` secret.
11. No more console writes of salts or hashes; logs record only whether a push token exists, not the token (Serilog replaced them).
16. The repo's `CLAUDE.md` was rewritten and matches the code.
18. `AccessibleStartTime` and `AccessibleEndTime` were dropped; `NumberOfEmailAccounts` is now enforced as a seat limit for company callers.
- The Bluetooth printer controllers (part of issue 5) were removed with the feature.

## Open questions

- **Have the secrets committed before December 2026 been rotated?** `CHANGELOG.md` asks for it; nothing records that it was done.
- **Is the fixed mobile session lifetime intended?** It is now a setting (1 day, 30 days for SMA), but refresh still does not slide it.
- **Should `UserActivity` and salesman tokens get role and access checks?** See issue 4.
- **Which unmerged login branches are still wanted?** `fix/login-resilience-phase1`, `perf/reduce-login-cost`, `feature/login-timing-instrumentation` and `feature/login-stress-test-suite` are still unmerged; login load protection landed separately ([[cloudverification-api Roadmap - Login Load]]).

Answered since 2026-11-13: how the API is deployed ([[cloudverification-api - Deployment]]: IIS on Windows through GitHub Actions); whether company tokens are limited to their own company (yes, `ICompanyScope`); whether the Bluetooth printer endpoints are anonymous on purpose (the feature is gone).

## History

- First commit 2025-10-03. 405 commits by 2026-12-03.
- Started as `Mobile_Cloud_Verification`; the project and namespace are now `CloudVerification.Api`, flattened to the repo root.
- Until late 2026 it served three clients: the mobile apps, a separate staff portal (`cloudverification-admin`) and a company portal. The portals were merged into [[cloudverification-web]], and the API's sign-ins were reworked to match. See [[Cloud Verification - Decisions]].

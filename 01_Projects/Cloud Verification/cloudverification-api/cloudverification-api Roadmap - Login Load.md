---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/login-load-roadmap.md
---

> [!info] Mirrored from [Docs/superpowers/login-load-roadmap.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/login-load-roadmap.md) at `764bd00`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Login load protection: roadmap

Written 2026-12-02. Also kept as a shared doc: "Cloud Verification API: Login Load Roadmap".
Update both, or say here which one is current. This file is current: the shared doc was last
synced on 2026-12-02 and has neither the server-settings gate items nor the Part 4 skip.

## Where we are

Parts 1 and 2 are merged into `development`. On 2026-12-02 that branch was 7 commits ahead of
`origin/development` and not pushed. Nothing has reached preprod or production, and migration
`AddUserSessionRefreshTokenHashIndex` has not been applied anywhere.

Pushing `development` is itself a deploy. Until `development` reaches `main`,
`deploy-preprod.yml` also triggers on `development`. A push therefore deploys preprod and applies
the migration to the preprod database.

- **Part 1, login load protection:**
  - an Argon2 hash gate (503 `SERVICE_BUSY`), with one thread per hash;
  - a wrong-password limit per email (429 `TOO_MANY_ATTEMPTS`);
  - 503 `DATABASE_UNAVAILABLE` instead of a false 401 or 400 when the database is overloaded;
  - a cached VB6 key match, so a login runs one hash instead of two;
  - a 5 s async connect to company databases;
  - an index on `UserSession.RefreshTokenHash`.
- **Part 2, decisions:**
  - an unreachable company database now refuses login with 503 `COMPANY_DATABASE_UNAVAILABLE`, except for SMA;
  - Argon2 cost kept as is;
  - per-IP login limit built but off;
  - the client apps were audited.
- Full detail: `CHANGELOG.md`, entry for 2026-12-02.

## Roadmap

Two gates stand between `development` and production. No dates are agreed yet. Items marked
**(now)** can start before anything is merged.

| | Now (before main) | Preprod (after main merge) | Production (after go-live check) | Later |
|---|---|---|---|---|
| **Part 3: servers and measuring** | **(now)** Find unreachable company databases; check server setup; IIS CPU limit | Migration applied; time one hash; load test logins and refresh | Tune the limits; watch refusal logs | Retest after the app fixes |
| **Part 4: apps and follow-ups** | **Skipped for now** (2026-12-03, see [[#Part 4 client apps and API follow-ups\|Part 4]]) | | | All of Part 4, when picked up again |

- **Gate 1, merge to main:** needs the API owner's go-ahead. A push to `main` deploys preprod.
- **Gate 2, go-live check:** see [[#Release gates|Release gates]].

## Part 3: servers and measuring

| # | Step | When | Why | Done when |
|---|---|---|---|---|
| 1 | Find unreachable or misconfigured company databases | Before main | Their users can't log in once deployed, except on SMA. | Each affected company is fixed or knowingly accepted. |
| 2 | Check server setup ([[cloudverification-api Roadmap - Server Setup Check]]) | Before main | Whether SQL Server shares the IIS machine decides how risky a spike and a load test are. Preprod and production already share it. | The script's answers are written in Open questions below. |
| 3 | Set an IIS CPU limit on the API app pools ([[cloudverification-api Roadmap - Server Setup Check]]) | Before main | Stops one site starving the others on the machine. | Production at 80% `ThrottleUnderLoad` (70% if SQL Server is on the machine), preprod at 25% `Throttle`, and `GET /health` Healthy on both. |
| 4 | Merge `development` into `main` | Gate 1 | A push to `main` deploys preprod and applies the migration. | Preprod `GET /health` is Healthy, and the migration is in `__EFMigrationsHistory`. |
| 5 | Time one hash on preprod | Preprod | Real numbers for sizing the gate. | Elapsed time of the admin `POST /api/DatabaseValidation/vb6-hashing` recorded from the request log. |
| 6 | Load test logins and refresh on preprod | Preprod | Shows the gate, the 503s and the 429s under a burst. | Throughput, error mix and slowest responses recorded, with no false logouts. |
| 7 | Tune the limits | Before production | `PasswordHashing:MaxConcurrentHashes`, `PasswordHashing:QueueTimeoutSeconds` and `LoginProtection:MaxFailedAttempts` set from the measurements. | Values set on the app pool, or the defaults kept on purpose. |
| 8 | Watch the logs after go-live | Production | Catch lockouts and overload early. | First week reviewed for `Login refused for company`, `Access check failed: the database could not be reached` and `SERVICE_BUSY`. |
| 9 | Retest after the app fixes | Later | Confirm that apps retry instead of signing users out. | A repeat of step 6 with the fixed apps. Not scheduled while Part 4 is skipped. |

## Part 4: client apps and API follow-ups

**Skipped for now (decided 2026-12-03).** Nothing below is scheduled. Release does not wait on
it. The API's protection works whatever the apps do. Without these fixes, though, an overloaded
database or a busy hash gate still signs users out, as it does today:

- Warehouse users are logged out by a failed refresh.
- The Warehouse app forgets the stored login.
- The web portal signs people out while the page is loading.
- Every app shows generic error text with no retry countdown.

The per-IP login limit stays off, and `UserSession` keeps growing. The lists below stay as the
starting point when Part 4 is picked up again. The Warehouse backend refresh fix is the one to do
first.

### Client apps

Found by the 2026-12-02 audit. Most of these are not new: a database failure used to return 400,
and these apps already logged users out on it. The Salesman app (`spareparts-mobile`) doesn't call
this API, so it needs nothing.

| Priority | App and place | Problem | Fix |
|---|---|---|---|
| High | Warehouse backend, `Middleware.cs:85-91` | Any non-2xx from `refresh-token` ends the session and forces a re-login. | Only 401/403 end the session. 429 and 5xx return 503 with `Retry-After` and keep the session. |
| Medium | Warehouse app, `startup_gate_page.dart:52-70` | Clears the stored login on any auto-login failure. | Keep the stored token on 429, 503 or a network error, and show a retry. |
| Medium | Despatch backend, `UserMiddleware.cs:129`, `AuthController.cs:113` | A 429 on refresh counts as refused and removes the session. | Treat 429 like 5xx and keep the session. Refresh isn't rate-limited today, so the risk is low. |
| Medium | Web portal, `interceptors.ts:26,116`, `auth-provider.tsx:29,122` | A refresh 429, or a 503 while the page starts up, clears the session. | Treat 429 and 503 as temporary, and show the retry screen. |
| Low | Despatch backend, `ApiClient.cs`, `AuthController.cs:85,192` | `code` and `Retry-After` are dropped, and login errors arrive as HTTP 200. | Pass `code` and `Retry-After` through, and return the real status. |
| Low | All apps | No countdown, and `SERVICE_BUSY` shows generic text. | Read `code` and `Retry-After`, show "try again in N s", and disable submit until then. |

### API follow-ups

| When | Item | Why | Approach |
|---|---|---|---|
| After the proxies change | Turn the per-IP login limit back on | It is off because the Despatch and Warehouse backends sign everyone in from one IP. | Exempt callers with a valid `X-Client-Key` (Warehouse needs a key), or trust a forwarded IP from known proxies. Then set `LoginProtection:PerIpPermitLimit`, for example 300. |
| Later | Purge old `UserSession` rows | The table only grows. It references itself, and other tables use the session code. | A retention job like `NotificationRetentionService`, designed around those references. |
| Later | The two-device login race | Two logins from different phones at the same moment both get a session. | Needs a design that keeps same-device re-login working, so not a plain unique index. |

## Release gates

### Gate 1: merge `development` into `main` (deploys preprod)

- [ ] Explicit go-ahead from the API owner. `main` only takes `development` on approval.
- [ ] The affected companies are known (Part 3, step 1).
- [ ] `dotnet test tests/CloudVerification.Api.Tests` passes (414 tests on 2026-12-02).
- [x] Preprod's `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY` exist (server settings cut-over, steps 0–1: [server-settings-from-github.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md)). Done on 2026-12-03; preprod's cut-over is finished.

### Gate 2: go-live check (fast-forward `production`)

- [ ] Load test done and limits tuned (Part 3, steps 5–7).
- [ ] Every `Login refused for company` seen on preprod is explained.
- [x] The Warehouse refresh fix is live, or it is accepted that a database outage still logs Warehouse users out, as it did before. Accepted on 2026-12-03, when Part 4 was skipped.
- [ ] Production's `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY` exist before `production` moves, checked against `appsettings.Server.example.json`. Both were added on 2026-12-03; the master copy still needs checking (cut-over step 4).

A rollback restores files, not the schema. The index migration is safe to leave in place after a rollback.

## Decisions and open questions

### Decided on 2026-12-02

- When a company's database can't be reached, login is refused with 503, except for the applications in `DatabaseValidation:SkipWhenUnreachableApplications` (SMA).
- Argon2 cost stays at 64 MB and 4 passes.
- The per-IP login limit is off by default until the proxies are handled.
- The client apps were audited; the findings are in Part 4.

### Decided on 2026-12-03

- Part 4 is skipped for now, client-app fixes and API follow-ups alike. Release goes ahead without them. It is accepted
  that an overloaded database still signs app users out, as it did before Part 1.

### Open

- Push `development` to origin? On hold for now. A push deploys preprod (see Where we are).
- When Part 4 resumes: who owns each fix in the Warehouse, Despatch and web portal repos?
- Does SQL Server run on the IIS machine? How many cores and how much RAM does that machine have, what
  are the two API app pools called, and what other sites share it? Preprod and production share the
  machine: one runner deploys both. The rest is for the script in
  [[cloudverification-api Roadmap - Server Setup Check]].
- Which load test tool to use, and what throughput counts as good enough?

---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-27-api-cleanup-web-auth-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-27-api-cleanup-web-auth-design.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-27-api-cleanup-web-auth-design.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# F. API cleanup: one web sign-in, old logins removed (design)

Roadmap item F (`docs/superpowers/polish-roadmap.md`). Repository: `cloudverification-api`. The
Despatch adaptation that depends on it is planned afterwards, against the result of phase 1.

## Goal

The API keeps one web sign-in, `api/web/auth`, named like the mobile one, and loses the logins and
the report endpoint that only the old admin app and Despatch call. Despatch moves to the web sign-in
first, so nothing it needs is lost.

## Decisions

1. **Two phases.** Phase 1 adds and renames, and changes nothing for browsers: it is built on
   `development` and may deploy to preprod, so Despatch can be built and tested against it. Phase 2
   only removes: it is built on its own API branch and held until Despatch production has moved and
   the old admin app is retired at the production cutover.
2. **Despatch signs in companies only**, through `POST /api/web/auth/company/login`. Staff can no
   longer sign in to Despatch (today they can only because the old website login checks staff
   first).
3. **Key callers.** A request whose `X-Client-Key` matches a configured server key is a key caller
   (the Despatch backend). Only key callers receive the tenant database credentials, and they get
   the refresh token in the body instead of a cookie. With no key configured, nobody is a key caller.
4. **The route stays `/api/web/auth`**, like `/api/mobile/auth`; the names follow the mobile family.
5. **`UserActivity` stays** (not part of F).

## Phase 1: renames and key callers (`development`)

### Renames (no route, cookie or JSON change)

| Now | Becomes |
| --- | --- |
| `Controllers/AuthenticationController/WebAuthController.cs` (`WebAuthController`) | `WebAuthenticationController.cs` (`WebAuthenticationController`) |
| `Services/AuthenticationService/WebAuthService/` (`IWebAuthService`, `WebAuthService`, `WebAuthResult`) | `WebAuthenticationService/` (`IWebAuthenticationService`, `WebAuthenticationService`, `WebAuthenticationResult`) |
| `Dtos/AuthenticationDtos/WebAuthDtos/` (namespace `…WebAuthDtos`) | `WebAuthenticationDtos/` (namespace `…WebAuthenticationDtos`) |

DTO class names (`WebLoginRequestDto`, `WebAuthResponseDto`, …) already follow the mobile pattern
(`MobileLoginRequestDto`) and stay, so Swagger's schema names do not change. Test classes named
`WebAuth…Tests` keep their names.

### Claims helpers move

`StaffAuthenticationService.CreateAdminClaims` and `WebsiteAuthenticationService.CreateClaimsForCompany`
are static and used by the web sign-in and by `tests/…/Infrastructure/Tokens.cs`. They move,
unchanged, to a static class `WebAuthenticationClaims` in
`Services/AuthenticationService/WebAuthenticationService/WebAuthenticationClaims.cs`. The old
services call the moved helpers until phase 2 deletes them.

### Server keys setting

- New: `WebSession:ServerClientKeys` (string array) on `WebSessionSettings`; on IIS
  `WebSession__ServerClientKeys__0`, `__1`, …
- The key-caller check reads only `WebSession:ServerClientKeys`: a constant-time comparison of the
  header against each configured key, blank keys ignored. **Fail closed:** no keys means no key
  callers.
- The old website login is left exactly as it is until phase 2 deletes it: it reads only
  `WebsiteLogin:ServerClientKeys`, and with none configured every caller still gets the credentials.
  Keeping the two settings apart means setting the new key cannot cut off a Despatch build that
  still calls the old login without a key.

### `POST /api/web/auth/company/login`

- Browsers (no valid key): unchanged.
- Key callers: the same body, plus `databaseCredential` (the existing `DatabaseCredentialDto`,
  built like the mobile login's `DatabaseCredentialDto.FromCompanyEntity`) and `refreshToken`. No
  cookie is set. Both new fields are nullable on `WebAuthResponseDto`; the API leaves nulls out of
  the JSON, so browsers never see them. Update the DTO's summary, which says the refresh token never
  appears in the body.
- Company selection is unchanged: `requiresCompanySelection` with `availableCompanies`, then a
  second call with `companyCode`. Neither new field is set on the selection answer.
- `rememberMe` works as for browsers: it decides the server-side session length (`SessionHours` or
  `RememberMeDays`).
- A company whose database credential cannot be decrypted fails the key caller's login with the
  API's usual error; a browser login does not read the credential.

### `POST /api/web/auth/refresh` and `POST /api/web/auth/logout`

- Request body (new, optional): `{ "refreshToken": "…" }` (`WebRefreshRequestDto`). A key caller's
  body token is used; otherwise, and for every browser, the cookie is used as today. A body token
  from a caller without a valid key is ignored.
- `X-Requested-With: cv-web` stays required for everyone.
- Refresh for a key caller answers with the new `refreshToken` in the body and sets no cookie. When a
  simultaneous refresh already rotated the token (the existing grace path), the answer carries no
  `refreshToken`: the caller keeps the one it has. A replaced token reused after
  `ReuseGraceSeconds` revokes the session, as for browsers.
- Logout for a key caller ends that session and clears no cookie.
- The database credential is never sent on refresh.

### What does not change

Routes, the cookie (`cv_web_rt`, path `/api/web/auth`), the browser contract, `staff/login`,
`me`, `switch-company` and `exit-company` (no key-caller behaviour: Despatch is companies only).
Despatch sign-ins are ordinary `WebSession` rows, listed and revoked like portal sign-ins.

### Phase 1 tests

- Company login with a valid key: `databaseCredential` and `refreshToken` in the body, no
  `Set-Cookie`.
- Without a key, with a wrong key, and with no keys configured: neither field, and the cookie as
  today.
- Company selection with a valid key: the list, no credential.
- Refresh and logout with a valid key and a body token: rotation returns the new token, no cookie;
  logout ends the session. A body token without a valid key is ignored (no cookie: 401 as today).
- A key listed only in the old `WebsiteLogin:ServerClientKeys` does not make a key caller, and the
  old website login still behaves as today.
- The existing `WebAuth…Tests`, the web sign-in tests and the full suite still pass; Swagger's
  contract tests show the two new response fields and the optional refresh body.

### Phase 1 docs

`CLAUDE.md` (the web sign-in paragraph gains the key-caller rule; the website login paragraph says it
is going), `CHANGELOG.md` (Added: key callers; Changed: the renames; Deprecated: `api/website/auth`,
`api/staff/auth`, `api/Report`, `WebsiteLogin:ServerClientKeys`), and the key setting in
`docs/deployment-iis.md` of the web repository (it holds the IIS settings table).

## Phase 2: removals (held branch, merged at the cutover)

Deleted:

- Website login: `Controllers/AuthenticationController/WebsiteAuthenticaionController.cs`,
  `Services/AuthenticationService/WebsiteAuthenticationService/`,
  `Dtos/AuthenticationDtos/WebsiteAuthenticationDtos/`, its registration in `Program.cs`, the
  `WebsiteLogin` section of `appsettings.json` (and `WebsiteLogin__ServerClientKeys__*` on any app
  pool).
- Staff login (old admin app): `StaffAuthenticationController.cs`,
  `Services/AuthenticationService/StaffAuthenticationService/`,
  `Dtos/AuthenticationDtos/StaffAuthenticationDtos/`, its registration.
- Report: `Controllers/ReportController.cs`, `Repositories/ReportRepository/`, `Dtos/ReportDtos/`,
  its registration.

Tests: cases in `HarnessTests` and `InvitedStaffGapTests` that call the removed endpoints move to
`api/web/auth`, or go when they only covered the old login. A new test checks that
`POST /api/website/auth/login`, `POST /api/staff/auth/login` and `GET /api/Report/stats` answer 404.

Docs: `CLAUDE.md` loses the website login paragraph and the login-surface list drops Staff and
Website; `CHANGELOG.md` gets the Removed entry. The web repository's `openapi/` snapshot is refreshed
afterwards in its own commit (the removed endpoints are outside the generated tags, so the client
does not change).

## Rollout

1. Phase 1 on `development`, pushed on the user's word (deploys preprod). Set
   `WebSession__ServerClientKeys__0` on the preprod app pool for Despatch preprod.
2. Despatch adapts against preprod (its own plan, with its other cleanups).
3. At the production cutover: Despatch production moves first (with the production key set), then
   the API with phase 2, together with the new web.

## Out of scope

`UserActivity`, the mobile and salesman sign-ins, `api/auth` (the web's password endpoints),
unused endpoints inside the controllers that stay, and Despatch itself.

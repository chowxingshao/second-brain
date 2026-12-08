---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/a0cab3e7d819a18dc7a7cea869ca5156cb0be820/docs/superpowers/specs/2026-11-27-despatch-key-caller-login-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-27-despatch-key-caller-login-design.md](https://github.com/greenstem-web/cloudverification-web/blob/a0cab3e7d819a18dc7a7cea869ca5156cb0be820/docs/superpowers/specs/2026-11-27-despatch-key-caller-login-design.md) at `a0cab3e`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Despatch: company sign-in through the key-caller web login (design)

Follows roadmap item F (`docs/superpowers/specs/2026-11-27-api-cleanup-web-auth-design.md`).
Repositories: `cloudverification-api` (one small addition to phase 1), `Despatch_Backend` and
`Despatch_Frontend` (under `C:\Users\user\Desktop\JackyProject\Despatch\`). `Despatch_Mobile` does
not change.

## Goal

Despatch's web app signs companies in through `POST /api/web/auth/company/login` as a key caller,
instead of the old `website/auth/login`, so API phase 2 can remove the old login. The sign-in survives
the new 15-minute access tokens without the browser ever holding a Cloud Verification token. The same
change carries the Despatch cleanups: MQTT on the backend, the unused JWT settings, the stored
password and the sidebar name.

## Decisions

1. **The backend keeps the tokens.** The Despatch backend stores the Cloud Verification access token,
   its expiry and the refresh token in its server-side session, next to the tenant database credential
   it already keeps there. The browser holds only the session id. The refresh token never reaches the
   browser. (Rejected: a 409 retry like the phone app, which needs new frontend retry logic and an
   extra round trip per expiry; and giving the browser the refresh token, which puts it in
   `localStorage`.)
2. **The API returns the company's Google Maps key and map ID** to key callers on company login, like
   the database credential. No endpoint lets a company read its own record, and the frontend's maps
   need both values. The Maps key is a browser key, so the frontend may hold it.
3. **`Jwt:Key` stays.** Despatch checks every Cloud Verification token's signature with it
   (`AuthenticationMiddleware`, `UserMiddleware`, `CompanyMiddleware`, `[Authorize]` through
   `AddJwtBearer`) and signs the customer-page link tokens with it. It must equal the Cloud
   Verification signing key of the same environment. `Jwt:Issuer` and `Jwt:Audience` go.
4. **No "remember me" on the API call.** Despatch sessions live in memory with an 8-hour idle timeout,
   so a sign-in cannot outlive them anyway. "Remember me" on the sign-in page remembers the email only.
5. **Backend and frontend deploy together.** The new backend has no `website-login`.

## 1. Cloud Verification API (phase 1, `development`)

- `WebAuthResponseDto` gets `GoogleMapsApiKey` and `GoogleMapsMapId` (both `string?`). They are set
  only for key callers on company login, in `CompanyLoginAsync` next to `DatabaseCredential`
  (from `Company.GoogleMapsApiKey` and `Company.GoogleMapsMapID`). Browsers never get them; refresh,
  switch-company and exit-company never set them.
- Tests in `WebAuthKeyCallerTests`: a key caller's company login gets both values; a browser's gets
  neither; a key caller's refresh gets neither.
- One `CHANGELOG.md` bullet. The same commit is cherry-picked onto `cleanup/remove-old-logins`, whose
  tests must still pass.
- The web's Swagger snapshot is refreshed later, with plan Task 9 of F, at the cutover.

## 2. Despatch backend

### Settings and calls to Cloud Verification

- New setting `CloudVerification:ClientKey`, empty in `appsettings.json`. The real value is set on the
  app pool as `CloudVerification__ClientKey`; it equals `WebSession__ServerClientKeys__0` on the Cloud
  Verification pool of the same environment.
- `ApiClient` can send extra headers. Calls to `web/auth/company/login`, `web/auth/refresh` and
  `web/auth/logout` send `X-Client-Key`; refresh and logout also send `X-Requested-With: cv-web`.
  If the client key is empty, company sign-in fails with a clear error instead of calling the API.

### Session

`ConnectionSession` gains, for web company sessions only: `AccessToken`, `AccessTokenExpiresAt` (UTC)
and `RefreshToken`, and a per-session `SemaphoreSlim` for refresh. Phone sessions leave them empty. The
Maps values are not kept: they go to the browser once, at sign-in. `IConnectionSessionService` gains a way to create a session with these
values and to read the session itself.

### Endpoints (`AuthController`, under `api/auth`, outside the auth middleware)

- `POST api/auth/company-login` with `{ email, password, companyCode? }` replaces `website-login`. It
  calls `web/auth/company/login` as a key caller.
  - `requiresCompanySelection`: the picker response passes through unchanged (`availableCompanies`
    items are `{ companyCode, companyName, companyLogo }`).
  - Success: it creates the session with the credential, tokens and Maps values, and returns
    `{ sessionId, company: { companyCode, companyName, email, googleMapsApiKey, googleMapsMapID } }`.
    The `company` field names match what the frontend reads today.
  - An error from Cloud Verification passes through as its `ApiResponseDto`, as today.
- `POST api/auth/company-logout`, with `X-Session-Id`: calls `web/auth/logout` with the session's
  refresh token, then removes the session. The session is removed even if Cloud Verification cannot
  be reached; the response is a success either way.
- Removed: `website-login`, `WebsiteLoginResponseDto`, `CloudVerificationWebsiteLoginResponseDto` and
  the request DTO only it uses.

### Token refresh (`AuthenticationMiddleware`)

For a session that holds web tokens:

1. If the access token expires within 60 seconds, take the session's lock; check again (another request
   may have refreshed it); call `web/auth/refresh` with `{ refreshToken }`.
   - Success: store the new access token and expiry; store the new refresh token, or keep the current
     one when the response has none (another request already rotated it).
   - Refused (401 or an unsuccessful response): remove the session and answer 401
     "Session expired. Please log in again."
   - Cloud Verification unreachable: answer 502 and keep the session.
2. Put the stored access token in the request's `Authorization` header, ignoring any token the browser
   sent, then continue as today.

`CompanyMiddleware`, `[Authorize]` and the controllers do not change: they still see a valid Cloud
Verification token. Requests whose session has no web tokens (phones) go through exactly as today.
The refresh logic lives in its own class (for example `CompanySessionTokens`) so it can be tested
without the middleware.

### Cleanups

- **MQTT:** delete `Controllers/MqttController.cs` (its DTOs are in the same file),
  `Services/MqttService/` (`IMqttService.cs`, `MqttService.cs`, `MqttBackgroundService.cs`), the two
  commented-out registrations in `Program.cs`, the `MQTTnet` and `MQTTnet.Extensions.ManagedClient`
  packages, and the `Mqtt` section of `appsettings.json`. The frontend's and the mobile app's own
  connections to the MQTT broker stay.
- **JWT settings:** `Jwt` keeps only `Key`; `Program.cs` no longer reads `Jwt:Issuer`. (Already made in
  the working copy, not committed.)
- **`ApiClient` logging:** it prints every request and response body to the console, which now
  includes passwords, refresh tokens and the decrypted tenant credential. It keeps printing the status
  line only.
- **`TokenService`:** replace the wrong "Not using after cloud verification" comment with what it does
  (checks Cloud Verification tokens with the shared `Jwt:Key`; signs customer-page link tokens), and
  drop its unused `HttpClient` and `IPrincipalClaimsService` dependencies.

## 3. Despatch frontend

- `hooks/useAuth.js`: `login` calls `api/auth/company-login`. The company picker works as before (checked
  against the new item names). Success stores `sessionId` and `loggedInUser` (the `company` object, so
  `utils/mapUtils.js` keeps finding `googleMapsApiKey` and `googleMapsMapID`); no token is stored.
  `logout` calls `api/auth/company-logout`, then clears storage even if the call fails.
- `services/baseapi.js`: requests send only `X-Session-Id`. `setAuthorization` and `getToken` go.
  `clearSession` still removes `Authorization`, so a token left by the old sign-in is cleared. A 401
  clears the session and `loggedInUser` and goes to `/signin` after the warning.
- `App.js`: `ProtectedRoute` treats a stored `sessionId` as signed in.
- `utils/tokenUtils.js` decodes the stored token for `getCompanyCode` (used by
  `services/useMqttService.js`). With no token in the browser it becomes `utils/userUtils.js`, reading
  `companyCode` from `loggedInUser`.
- `pages/SignInPage.js`: no longer saves `rememberedPassword`, and removes one saved earlier when the
  page loads. "Remember me" keeps the email only.
- `components/layouts/Sidebar.js`: shows `companyName` (falling back to "Guest" only with no signed-in
  company) instead of the `userName` the company data never had.

## Rollout

1. API: commit the Maps fields on `development` (and onto `cleanup/remove-old-logins`). Push only on
   the user's word; the push deploys Cloud Verification preprod. Phase 1 still has
   `website/auth/login`, so the current Despatch keeps working.
2. Preprod pools: `WebSession__ServerClientKeys__0` (a long random value) on Cloud Verification;
   `CloudVerification__ClientKey` (the same value) and `Jwt__Key` (the preprod signing key, unless it is
   committed in `appsettings.json`) on Despatch.
3. Deploy the Despatch backend and frontend together. Signed-in users sign in again once (the restart
   clears the in-memory sessions).
4. Despatch mobile: no change.
5. Production follows the same order.

Changed after the build: the user brought API phase 2 forward onto `development` (`beb0b46`,
`46cbd9d`), so `website/auth/login` is gone wherever that deploys. From then on, Despatch on that
environment signs in only once the new backend and frontend are deployed and the client keys are set.

## Testing

- API: the new `WebAuthKeyCallerTests` cases; the full suite (364 plus the new ones) and
  `dotnet ef migrations has-pending-model-changes` pass on `development`; the suite passes on
  `cleanup/remove-old-logins`.
- Despatch backend: a new xUnit project, `DespatchAPI.Tests`, added to `Despatch_Backend.sln`, with a
  fake `ApiClient`. Cases: a token not near expiry is used as is; one within 60 seconds is refreshed;
  a refresh without a refresh token keeps the old one; a refused refresh removes the session (401);
  an unreachable API answers 502 and keeps the session; two simultaneous requests refresh once; a
  session without web tokens passes through untouched. `dotnet build` of the solution succeeds.
- Despatch frontend: `npm run build` succeeds. No new tests (the only one is the template's
  `App.test.js`).
- Preprod, after rollout step 3 (the user's checklist): sign in with a single-company account; sign in
  through the company picker; keep working past 15 minutes without being signed out; maps load; sign
  out; after a pool recycle, the next request goes to sign-in.

## Already done (not part of the plan)

- `Despatch_Backend` `4e6ecdf`: `Data/Scripts/AddCustomerLatLng.sql`.
- `Despatch_Backend` `1092e4a` and `Despatch_Frontend` `64d813d`: the `despatch-api` and `despatch-web`
  hosts. `Despatch_Mobile` `.env.prod` and `.env.example` were edited in place (not a git repo).
- `Despatch_Backend` working copy: the new `Jwt:Key`, and `Issuer`/`Audience` removed (not committed).

## Built (plan `docs/superpowers/plans/2026-11-27-despatch-key-caller-login.md`, not pushed)

- API `development` `5e69c78` (and `cleanup/remove-old-logins` `1a7b66f`): the Maps fields for key
  callers. 364 tests pass on both branches; no pending model changes.
- `Despatch_Backend` `main`: `8cc1eaf` (MQTT, `TokenService`, JWT settings), `a61e010` (web-auth client,
  session tokens, `ApiClient` logging, `DespatchAPI.Tests`), `4c11514` (token refresh in
  `AuthenticationMiddleware`), `5654eb5` (`company-login`, `company-logout`, `website-login` removed).
  28 tests pass; the solution builds.
- `Despatch_Frontend` `main`: `2fd06bf` (sign-in, sign-out, 401, stored password, sidebar name). The
  build compiles with the same warnings as before.
- `Despatch_Backend` `d7b87be`: `appsettings.json` with the preprod `Jwt:Key` (the user chose to commit
  it), the `Mqtt` section removed and an empty `CloudVerification:ClientKey`.

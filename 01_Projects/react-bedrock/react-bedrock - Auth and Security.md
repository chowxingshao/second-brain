---
created: 2026-11-13
tags: [react-bedrock, frontend, react, security]
---

# react-bedrock - Auth and Security

Cookie-session authentication, permissions, and the security decisions
behind the template: storage, CSRF, XSS, the Content Security Policy, the
container, and the dependency supply chain. The HTTP side of the 401 flow is
in [[react-bedrock - Data Fetching and API Codegen]]; guards are in
[[react-bedrock - State and Routing]].

Related: [[react-bedrock]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - State and Routing]] · [[react-bedrock - Docker and Deployment]] · [[react-bedrock - Errors and Logging]] · [[react-bedrock - Decisions]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## Decisions at a glance

| Topic | Decision |
| --- | --- |
| Auth token storage | An httpOnly session cookie set by the server. No tokens in JavaScript or browser storage |
| CSRF | `SameSite=Lax` cookie, plus a custom header on every request that the backend can require |
| XSS | React escaping, no raw HTML, a strict script CSP in the Docker image |
| Secrets | None in the frontend. `VITE_*` values are public |
| Logging | User ids only, with automatic redaction |
| Dependencies | Committed lockfile, reviewed install scripts |

## The session flow

1. **App start**: `AuthProvider` calls `GET /auth/me` and shows a full-page
   loader until it answers. 200 fills the session store. 401 means signed
   out.
2. **Login**: `POST /auth/login`. The server sets an httpOnly cookie. The
   frontend never sees a token. The user returns to `returnTo`.
3. **Every request**: the browser attaches the cookie. The strategy sets
   `withCredentials`.
4. **401**: the HTTP layer calls `POST /auth/refresh` once, even for many
   concurrent requests, then retries each request once. A refused refresh
   clears the session and `<RequireAuth>` redirects to login. A transient
   failure (offline, timeout, 5xx) keeps the session.
5. **Logout**: `POST /auth/logout`, then the session store, the whole query
   cache and the app's sessionStorage keys are cleared.

Side effects worth knowing:

- An anonymous visitor costs one extra request: the 401 from `/auth/me`
  triggers one refresh attempt, which is refused too. Two `warn` log
  entries.
- In development, StrictMode runs the start-up effect twice, so there are
  two `/auth/me` requests.
- If the logout request fails, the app still forgets the user and shows a
  warning toast that stays until closed. The server session may still be
  valid, so a reload can sign the user back in. There is no retry.

## What the backend must provide

| Endpoint | Success | Failure |
| --- | --- | --- |
| `POST /auth/login {email, password}` | 200 with the user | 401 `{code: 'INVALID_CREDENTIALS'}` |
| `POST /auth/logout` | 204 | |
| `GET /auth/me` | 200 with the user | 401 |
| `POST /auth/refresh` | 204 | 401 |

A user is `{ id, name, email, permissions: string[] }`.

**Reserve 401 for "not signed in".** The HTTP layer treats every 401 from an
ordinary endpoint as an expired session: refresh, retry once, sign out if
the retry is 401 too. An endpoint that answers 401 for another reason, such
as a wrong current password on a change-password form, would end the
session. Answer 403 or 422 there, or send that request with
`{ skipAuthRefresh: true }`.

The cookie must be `HttpOnly; Secure; SameSite=Lax` (or `Strict`).

## Using auth in components

```tsx
const { user, isAuthenticated, hasPermission, login, logout } = useAuth();

<Can permission="items.create">
  <Button>{t('items:actions.create')}</Button>
</Can>;
```

| Tool | Use |
| --- | --- |
| `useAuth()` | The user, `hasPermission()`, `login`, `logout` |
| `<Can permission>` | Show or hide a piece of UI |
| `<RequirePermission permission>` | Guard a page; renders the 403 state |
| `permission` on a sidebar entry | Hides the entry |

- Permissions are listed in `src/config/permissions.ts` as
  `<resource>.<action>`. `SessionUser.permissions` is typed with the list,
  so a typo fails typecheck.
- Permissions the server sends that the frontend does not know are ignored.
- **The UI checks are cosmetic.** They decide what is shown. The API must
  enforce every permission.

## Files in `src/core/auth`

| File | Job |
| --- | --- |
| `auth-provider.tsx` | Bootstraps the session, registers the HTTP auth adapter, exposes login and logout |
| `strategy.ts` | The one export that selects the strategy |
| `cookie-strategy.ts` | The shipped strategy: login, logout, `fetchCurrentUser`, refresh, `prepareRequest` |
| `types.ts` | The `AuthStrategy` interface |
| `guards.tsx` | `RequireAuth`, `RequireGuest`, `RequirePermission` |
| `can.tsx` | `<Can>` |
| `return-to.ts` | `safeReturnTo`, which accepts same-origin relative paths only |
| `use-auth.ts`, `auth-context.ts` | The hook and its context |

## Switching to bearer tokens

Everything strategy-specific sits behind `AuthStrategy`.

1. Write `src/core/auth/token-strategy.ts` implementing `login`, `logout`,
   `fetchCurrentUser`, `refresh` and `prepareRequest`. `prepareRequest` sets
   `Authorization: Bearer <token>` from an in-memory variable, never from
   localStorage.
2. Change the one export in `src/core/auth/strategy.ts`.

Guards, `useAuth` and the interceptors use only the interface and do not
change. The tests do: `src/test/render.tsx` and the mock handlers sign
users in through the cookie and `mockDb`.

Keep secrets out of the errors a strategy throws. When `refresh()` fails,
the HTTP layer logs that error's message.

## Demo accounts

The mock API ships two accounts, an admin with every item permission and a
viewer with `items.read` only. Their credentials are in the repo README and
in `src/mocks/fixtures/users.ts`. They exist only while the mock API is on.

## Browser storage and cookies

- Never store auth tokens or personal data in localStorage or
  sessionStorage. Any script on the page can read them, so one XSS bug
  would leak every token.
- Only non-sensitive UI preferences are stored: theme, language, sidebar
  state.
- The wrappers and their behaviour are in
  [[react-bedrock - Errors and Logging]].

## CSRF and redirects

- `SameSite=Lax` stops cross-site form posts from carrying the cookie.
- Defence in depth: the backend can require a custom header on
  state-changing requests. Every request from the shared client carries
  `X-Request-Id`, which a cross-site form cannot send.
- For a double-submit token instead, Axios's `xsrfCookieName` and
  `xsrfHeaderName` work with the shared instance.
- A cross-site API needs `SameSite=None; Secure` and credentialed CORS with
  an explicit origin. `SameSite` then no longer protects, so the CSRF
  measures become required.
- `returnTo` is honoured only for same-origin relative paths.

## XSS

- React escapes every value. The template renders no raw HTML. Never use
  `dangerouslySetInnerHTML` with data you do not control.
- i18next runs with `escapeValue: false` because React already escapes.
  Never pass a translated string to `dangerouslySetInnerHTML`.
- Check the scheme before building an `href` or `src` from user input:
  `javascript:` URLs execute.

## Content Security Policy

The nginx image sends these on every response:

| Header | Value |
| --- | --- |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `X-Frame-Options` | `SAMEORIGIN` |
| `Content-Security-Policy` | Built at container start |

The default policy:

| Directive | Value |
| --- | --- |
| `script-src` | `'self'` plus the SHA-256 of each inline script in `index.html` (the theme bootstrap). No `unsafe-inline`, no `unsafe-eval` |
| `connect-src` | `'self'` plus the origins of `VITE_API_BASE_URL` and `VITE_SENTRY_DSN` when absolute |
| `style-src` | `'self' 'unsafe-inline'`, because toast styles are injected at runtime |
| `img-src`, `font-src` | `'self' data: blob:` and `'self' data:` |
| `worker-src` | `'self'`, for the mock service worker |
| Others | `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'self'` |

How it is built:

- The script hashes are computed during the image build by
  `scripts/csp-script-hashes.mjs`, because they depend on the built
  `index.html`.
- The rest is assembled when the container starts, because `connect-src`
  depends on runtime variables.
- `CONTENT_SECURITY_POLICY` replaces the whole policy. Start from the
  effective policy in `docker compose logs web` and keep the `'sha256-…'`
  source, or the theme script is blocked and the page flashes light.

A fragile detail: Zod's JIT compiler needs `unsafe-eval`, so it is switched
off at the top of `src/config/env.ts` with `z.config({ jitless: true })`.
That line must run before the first schema is built. A module that builds a
schema at import time ahead of `@/config/env` brings back a CSP report on
every page load, and the unit test checks the flag, not the order.

`pnpm dev` and `pnpm preview` send no CSP. Test policy changes in the
Docker image.

## Logging and privacy

- Log user ids only. Never names, emails or other personal data.
- Sentry does not collect cookies, headers, request bodies or IP addresses.
- **Server error bodies reach Sentry.** An HTTP failure carries the
  server's `message`, `details` and `userMessage`. The backend must not put
  personal data or secrets in error bodies.
- URL paths are sent to Sentry. Keep secrets and personal data out of them.

## Secrets

- The frontend holds none. Every `VITE_*` value is downloaded by every
  visitor.
- Third-party API keys belong on the backend.
- `.env` and `.env.*` are git-ignored and kept out of the Docker build
  context. `.env.example` is the exception and holds no secrets.
- CI and deploy credentials live in GitHub secrets.

## Dependencies and supply chain

| Measure | Where |
| --- | --- |
| Lockfile committed; CI and Docker install with `--frozen-lockfile` | `pnpm-lock.yaml` |
| Install scripts run only when allow-listed | `allowBuilds` in `pnpm-workspace.yaml`: `esbuild`, `unrs-resolver` |
| Forced patched versions of two transitive dev dependencies | `overrides`: `seroval`, `source-map-js` |
| One advisory ignored on purpose | `auditConfig.ignoreGhsas`: `GHSA-vfj7-8cjw-p6xm` in `braces`, reached only by the Plop CLI, with no patched release |
| Weekly grouped updates | Dependabot: npm, GitHub Actions, Docker |

CI does not run `pnpm audit`. Run `pnpm audit --audit-level high` before a
release and after every major update.

## Open questions

- `docs/security.md` says pnpm waits a day before installing a new release
  (`minimumReleaseAge`). `pnpm-workspace.yaml` does not set it. Either it is
  a pnpm 12 default or the setting was lost. Confirm with
  `pnpm config get minimumReleaseAge`.
- No automatic retry of a failed logout. On a shared computer the previous
  user can come back after a reload until the server session expires.
- The Zod `jitless` ordering is guarded by convention only.
- `style-src` allows `unsafe-inline` because of Sonner. A nonce-based
  approach would tighten it.
- `pnpm audit` is manual. A scheduled workflow would make it routine.

## Source docs

- `react-bedrock/docs/auth.md` — the flow, backend contract, strategies
- `react-bedrock/docs/security.md` — every decision above in detail
- `react-bedrock/src/core/auth/`, `src/config/permissions.ts`
- `react-bedrock/docker/docker-entrypoint.sh`,
  `docker/nginx.conf.template`, `scripts/csp-script-hashes.mjs`
- `react-bedrock/pnpm-workspace.yaml`, `.github/dependabot.yml`
- `react-bedrock/e2e/auth.spec.ts`

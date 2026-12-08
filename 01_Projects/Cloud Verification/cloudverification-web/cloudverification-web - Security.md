---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/a5720e695775860869f63afe6c10d9500a7dc99d/docs/security.md
---

> [!info] Mirrored from [docs/security.md](https://github.com/greenstem-web/cloudverification-web/blob/a5720e695775860869f63afe6c10d9500a7dc99d/docs/security.md) at `a5720e6`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Security

| Concern           | How it is handled                                                                               | Where                                                                         |
| ----------------- | ----------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Sessions and CSRF | A short access token in memory; the refresh token in an `HttpOnly; Secure; SameSite=Lax` cookie | [[#Sessions and CSRF\|Sessions and CSRF]]                                       |
| XSS               | React escaping, no raw HTML, and an enforced script CSP on IIS                                  | [[#XSS\|XSS]], [[#HTTP headers and the Content Security Policy\|Headers and CSP]] |
| Transport         | https only: a 301 from http, and HSTS on the portal and the API                                 | [[#HTTP headers and the Content Security Policy\|Headers and CSP]]              |
| Secrets           | None in the web app (`config.js` is public); the API's are outside git                          | [[#Runtime configuration is public\|Runtime configuration is public]]           |
| Logging           | User ids only, with automatic redaction                                                         | [[#Logging and privacy\|Logging and privacy]]                                   |
| Dependencies      | A committed lockfile and reviewed install scripts                                               | [[#Dependencies and supply chain\|Dependencies and supply chain]]               |

## Browser storage

- Use `localStore` / `sessionStore` from `@/core/storage`, never `localStorage` or `sessionStorage` directly. ESLint enforces this.
- Every key is declared in `src/core/storage/storage-keys.ts` and namespaced with a prefix derived from `VITE_APP_NAME`.
- Values are JSON, optionally with a TTL (`{ ttlMs }`) and optionally validated on read (`{ schema }`). Corrupt, expired or mismatched values read as `null`. An unavailable storage (private mode, quota) never throws.
- **Never store tokens or personal data in localStorage or sessionStorage.** Any script on the page can read them. The access token lives in memory only, and the refresh token in an httpOnly cookie that JavaScript cannot read (docs/auth.md). Only UI state is stored: theme, tabs, view modes.

## Cookies

- `cookies` from `@/core/storage` wraps js-cookie with secure defaults: `SameSite=Lax`, `Path=/`, and `Secure` whenever the page is served over HTTPS.
- The refresh cookie `cv_web_rt` is set by the API as `HttpOnly; Secure; SameSite=Lax`, path `/api/web/auth`. The frontend never reads or writes it.

## Logging and privacy

- Log user **ids** only, never names, emails or other personal data. `logger.setUser()` accepts an id.
- The logger redacts sensitive keys automatically (docs/error-handling-and-logging.md), but don't log secrets on purpose.
- The Sentry transport is off unless `VITE_SENTRY_DSN` is set (and its origin is added to the CSP). When on, it turns off Sentry's collection of cookies, headers, request bodies and IP addresses, and it strips the query string and fragment from the page and request URLs in events and breadcrumbs. It drops console breadcrumbs, which carry raw arguments the redactor never sees. Nothing else is collected automatically beyond a normal crash report (the error, its stack trace, browser and OS, and the URL path), plus the log context you pass, with sensitive keys redacted. URL paths are sent, so keep secrets and personal data out of them.
- **Server error bodies reach Sentry.** An HTTP failure carries the server's own error `message` as its message, and `details` and `userMessage` travel in the log context, so Sentry receives them in the exception message and in the extras (and as breadcrumb data for warnings), next to the URL path and the rest of the redacted context. The API must not put personal data or secrets in error bodies.
- The only user info Sentry receives is the id passed to `logger.setUser()`.

## Sessions and CSRF

- The access token lives in memory only (`src/core/auth/token-strategy.ts`), so a reload refreshes it through the cookie.
- The portal (`cloudverification-web.greenstem.com.my`) and the API (`cloudverification-api.greenstem.com.my`) are the same site, so `SameSite=Lax` keeps the cookie off cross-site requests. The API's CORS allows the portal's origin with credentials (plus the old admin host and `localhost:3000` until the legacy clean-up after sign-off).
- Refresh and logout also require the `X-Requested-With: cv-web` header, which a cross-site form cannot send.
- **Open redirects:** `returnTo` is honoured only for same-origin relative paths (`safeReturnTo`).
- **Permissions in the UI are cosmetic.** The API enforces them.
- **After sign-out,** the query cache and sessionStorage are cleared, so the next user of a shared computer sees nothing of the previous one.

## HTTP headers and the Content Security Policy

`public/web.config` sends these on every response from IIS:

- `Strict-Transport-Security: max-age=31536000` (this host only, no preload), after the http → https redirect rule.
- `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY`, `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()`.
- `Content-Security-Policy`, enforced:
  - `script-src 'self' 'sha256-…' https://static.cloudflareinsights.com`: the app's own files, the inline theme script in `index.html` by hash, and Cloudflare's analytics beacon (below). Other injected scripts and inline event handlers don't run.
  - `style-src 'self' 'unsafe-inline'`: Radix and sonner inject `<style>` elements.
  - `img-src 'self' data: blob: https://cloudverification-api.greenstem.com.my`: uploaded images live on the API; upload previews are `blob:` URLs.
  - `connect-src 'self' https://cloudverification-api.greenstem.com.my https://firebaseinstallations.googleapis.com https://fcmregistrations.googleapis.com https://cloudflareinsights.com`: the API, Firebase's push registration, and where the analytics beacon reports.
  - `worker-src 'self'`, `manifest-src 'self'`, `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'none'`.

**Cloudflare Web Analytics.** The sites sit behind Cloudflare, whose zone (`greenstem.com.my`, not managed by this project) has Web Analytics on. Cloudflare then adds its beacon, `<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js/…">`, before `</body>` of every HTML page a browser loads. It counts page views and measures load times for the Cloudflare dashboard, without cookies. The two `cloudflareinsights` origins above let it run instead of logging a CSP violation on every page. The script itself is not in the repository and never runs locally or in the E2E suite. If the zone turns Web Analytics off, remove both origins here, in `web.config` and in the guard test.

**The app runs under this policy without a violation.** Zod's JIT compiler needs `'unsafe-eval'`, so it is switched off at the top of `src/config/env.ts` (`z.config({ jitless: true })`). It must run before the first `z.object` is built: `main.tsx` imports `@/core/i18n`, which loads `@/config/env` first. Keep it that way: the unit test checks the flag, not the order, so a module that builds a schema at import time ahead of `@/config/env` brings back one CSP report per page load. A Content Security Policy report in the browser console therefore means a real blocked request.

Changing the policy:

- **Editing the theme script** in `index.html` changes its hash. `src/test/iis-config.guard.test.ts` fails and prints the new value for `web.config`; `node scripts/csp-script-hashes.mjs dist/index.html` prints it from a build. Without a matching hash the theme script is blocked: the app still works, but flashes the light theme while loading.
- **A new external origin** (another API host, Sentry's DSN host, a CDN) goes into the matching directive in `web.config` and the guard test together. If the API host changes, `config.js` changes with it (docs/deployment-iis.md).
- `vite preview` sends `web.config`'s headers (`vite.config.ts`), and every E2E test fails on a CSP violation in the console (`e2e/fixtures.ts`). `pnpm dev` sends no CSP.

## Runtime configuration is public

- `config.js` and everything built into the bundle can be read by anyone. Never put secrets there.
- `API_PROXY_TARGET` is used by the dev and preview servers only and never reaches the browser.
- **`VITE_ENABLE_MOCKS` must be `false` on a real site.** `.env.production` sets it, so a `pnpm build` has the mock API off; the only visible sign of a mocked build is the login page, which lists the demo accounts.

## XSS

- React escapes every value it renders. There is no `dangerouslySetInnerHTML` and no `eval`. If user-supplied HTML ever has to be rendered, sanitise it first; a sanitiser such as DOMPurify is a new dependency, so add it deliberately (see [[#Dependencies and supply chain|Dependencies and supply chain]]).
- i18next runs with `escapeValue: false` because React already escapes. Translations are rendered as text, never as HTML: don't pass a translated string to `dangerouslySetInnerHTML`, because its interpolated values are not escaped.
- Check the scheme before building an `href` or `src` from user input, because `javascript:` URLs execute. Internal links use `paths.*`, and a `returnTo` redirect goes through `safeReturnTo`.
- The CSP above stops injected scripts even if markup gets in.

## Secrets and configuration

- `.env` and `.env.*` files are git-ignored. The exceptions are `.env.example` and `.env.production`, which hold no secrets.
- API keys for third-party services belong on the API: the portal calls the API, and the API calls the service.
- The API's secrets live outside its repository (its `CLAUDE.md` → Configuration; the cutover steps are in docs/deployment-iis.md).

## Dependencies and supply chain

- `pnpm-lock.yaml` is committed, and CI installs with `--frozen-lockfile`, so builds use exactly the reviewed versions.
- Dependency install scripts run only when allowed in `pnpm-workspace.yaml` (`allowBuilds`). pnpm fails the install on any new one, so each is reviewed before it runs.
- Dependabot proposes updates weekly. Read the changelog before merging a major update.
- Add dependencies deliberately: prefer the existing wrappers, and check a package's maintenance and its size (`pnpm analyze`) first.
- **Audit.** CI does not run `pnpm audit`: run `pnpm audit --audit-level high` before a release and after every major update. One advisory is ignored on purpose, `GHSA-vfj7-8cjw-p6xm` (`auditConfig.ignoreGhsas` in `pnpm-workspace.yaml`): it is in `braces`, which only the `plop` generator CLI reaches, and no patched release exists. Remove the entry when one does (see [[cloudverification-web - Contributing#Dependency updates|Dependency updates]]).
- **Overrides.** The `overrides` block in `pnpm-workspace.yaml` forces patched releases of two transitive dependencies of development and build tooling: `seroval` (through the Query devtools) and `source-map-js` (through PostCSS). Each stays within its patched major (`^`), so a future major is never forced onto the packages that use it. Remove an override when the package that pulls it in ships a fixed range.

---
created: 2026-11-13
tags: [react-bedrock, frontend, react, logging]
---

# react-bedrock - Errors and Logging

How errors are caught and what the user sees, the redacting logger and its
transports, toasts and confirmations, and the browser-storage wrappers. API
errors and `AppError` are in
[[react-bedrock - Data Fetching and API Codegen]]; route-level loading and
error states are in [[react-bedrock - State and Routing]].

Related: [[react-bedrock]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - State and Routing]] · [[react-bedrock - Auth and Security]] · [[react-bedrock - Architecture]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## The principle

Fail loudly in development, gracefully in production.

- Development: `ErrorState` shows the stack and the error's properties under
  **Technical details**.
- Production: only a translated, friendly message. The error goes to the
  logger.

## Who catches what

| Where it happens | Caught by | User sees | Logged by |
| --- | --- | --- | --- |
| Rendering a page or a suspense subtree | `AsyncBoundary` (`PageBoundary` in the shell) | `ErrorState` with **Try again**, plus **Reload page** in the shell | Root `onCaughtError` |
| Loading or routing a page | The page group's `errorElement`, `RouteError` | Route error page with **Reload page**, shell still usable | `RouteError` |
| Rendering anywhere else | `AppErrorBoundary`, outermost, in `App.tsx` | Full-page `ErrorState` | Root `onCaughtError` |
| Event handlers, timers, promises | `installGlobalErrorHandlers()` in `main.tsx` | Nothing; the flow continues | `window` `error` and `unhandledrejection` listeners |
| API calls | The HTTP interceptors, as `AppError` | `QueryState` for queries; toasts for 403, offline, timeout and failed mutations | The interceptor, with the request id |

Details worth remembering:

- Page errors and router errors go to different boundaries. A page that
  throws can be retried in place. A chunk that failed to load cannot, so
  `RouteError` offers **Reload page** only.
- The root callbacks (`reactRootErrorHandlers`, passed to `createRoot`) log
  what React reports: caught by a boundary, uncaught, or recovered.
- A render error is logged once. The logger drops a repeat report of the
  same error object, so adding an `onError` that also logs is safe. Thrown
  primitives are not de-duplicated.
- An API error is logged where it is normalised: a warning for 4xx, an error
  for network errors, timeouts and 5xx. A cancelled request is not logged.

## ErrorBoundary

From `@/core/errors`.

```tsx
<ErrorBoundary
  fallback={({ error, reset }) => <ErrorState error={error} onRetry={reset} />}
  resetKeys={[pathname]}
>
  {children}
</ErrorBoundary>
```

- `reset()` clears the error and renders the children again.
- `resetKeys` resets automatically when a key changes, for example on
  navigation.
- `AppErrorBoundary` already wraps the whole app. Do not add another.
- For suspense data use `AsyncBoundary`, which also resets failed queries.

`describeError(error)` builds the development-only technical text. An
error's `cause` is always a one-line summary, because a cause such as an
Axios error carries the request body and URL query. `describeError` and
`toAppError` never throw, whatever was thrown.

## The logger

```ts
import { logger } from '@/core/logger';

logger.debug('Cache warmed', { entries: 12 });
logger.info('Item saved', { itemId });
logger.warn('Slow response', { durationMs, requestId });
logger.error('Payment failed', { error, requestId });
```

`console` is banned by lint everywhere outside `src/core/logger/`.

| Aspect | Behaviour |
| --- | --- |
| Levels | `debug < info < warn < error`. Threshold is `VITE_LOG_LEVEL`: `debug` in development, `warn` in a production build |
| Automatic context | App version, git SHA, environment, current route, the current user **id**, and `requestId` when passed |
| User identity | `logger.setUser(id)` on sign-in, `setUser(null)` on sign-out. `AuthProvider` does both. Never names or emails |
| Redaction | Keys containing `password`, `token`, `authorization`, `cookie`, `secret` or `apiKey` become `[REDACTED]`, at any depth, in any case |
| De-duplication | Per error object and severity. A later report at a higher severity still goes through |
| Bad context | A context that cannot be read is replaced with a marker; logging never throws |

Changing the redaction list: pass `redactKeys` in
`src/core/logger/index.ts`. A list replaces the defaults, so extend them:
`[...DEFAULT_REDACT_KEYS, 'ssn']`.

Two limits of key-based redaction:

- It cannot see inside strings. That is why an error's `cause` is logged as
  a summary only.
- A custom transport must serialise `entry.context`, which is redacted,
  never `entry.error`, which is the raw thrown value.

### Transports

| Transport | When | What |
| --- | --- | --- |
| Console | Development: all levels. Production: errors only | Coloured output |
| Sentry | Only when `VITE_SENTRY_DSN` is set | Errors captured, warnings become breadcrumbs |

Sentry specifics:

- It is switched on by the DSN, not by production mode.
- The SDK loads in its own chunk at startup without blocking it.
- Cookies, headers, request bodies and IP addresses are not collected.
- `beforeSend` and `beforeBreadcrumb` strip the query string and fragment
  from URLs and drop console breadcrumbs.
- The only user information sent is the id given to `logger.setUser`.

In tests the exported logger has no transports. Attach one with
`logger.addTransport`. The same call adds a custom transport in the app,
for example one that posts errors to a backend endpoint with
`navigator.sendBeacon`.

### Web Vitals

Optional and not wired. Reporting them needs the `web-vitals` package, a
custom transport with `minLevel: 'info'` and `VITE_LOG_LEVEL=info`, because
no shipped transport accepts `info` in production.

## Toasts and confirmations

From `@/core/notify`. Importing `sonner` anywhere else fails lint.

```ts
notify.success(t('items:toast.created', { name }));
notify.error(getErrorMessage(error));
await notify.promise(save(), { loading, success, error });

const confirm = useConfirm();
if (await confirm({ title: t('items:delete.title'), destructive: true })) remove(id);
```

- `<Toaster />` is mounted once in `src/app/providers.tsx`. Do not mount
  another.
- An identical toast fired again within 2 s is dropped, so 20 parallel
  requests failing offline produce one toast.
- `useConfirm()` returns a promise of `true` or `false`. Escape and Cancel
  resolve `false`. Only one confirmation is open at a time.
- When a confirmation closes, focus returns to the element that opened it,
  unless something else has taken focus meanwhile.
- If confirming removes that element, such as a deleted table row, the code
  must move focus itself. The Items list does it with `useRowFocus` and
  `focusIfLost()` from `@/lib/focus`: next row, else previous row, else the
  page title.

## Browser storage

From `@/core/storage`. `localStorage`, `sessionStorage` and
`document.cookie` are banned by lint everywhere else.

| Export | What it is |
| --- | --- |
| `localStore`, `sessionStore` | Typed wrappers over the two web storages |
| `cookies` | Wrapper over `js-cookie`. Defaults: `path: '/'`, `sameSite: 'Lax'`, `secure` on HTTPS |
| `STORAGE_KEYS` | The only keys the app may use |
| `createZustandStorage` | Adapter for persisted Zustand stores |
| `storagePrefix` | Namespace for every key, derived from `VITE_APP_NAME` |

How the wrapper behaves:

- Every key is prefixed: `React Bedrock` gives `react-bedrock:`. Two apps
  on one origin do not collide.
- `get(key, { schema })` validates what it reads with Zod and returns
  `null` for a value that fails.
- `set(key, value, { ttlMs })` stores an expiry. An expired value is
  removed on read.
- Reads and writes never throw. A blocked or full storage returns `null` or
  `false`.

The shipped keys are `theme`, `locale` and `ui`. The comment in
`storage-keys.ts` states the rule: never add auth tokens or personal data.

One duplication to know about: the theme bootstrap script in `index.html`
repeats the prefix logic so the theme applies before first paint.
`theme-bootstrap.test.ts` keeps the two in step.

## Open questions

- No transport ships for production other than Sentry. A project without
  Sentry sees production errors only in the user's own console.
- Web Vitals are documented but not wired.
- Thrown primitives are logged twice when a boundary also logs. Minor, and
  throwing primitives is already bad practice.

## Source docs

- `react-bedrock/docs/error-handling-and-logging.md` — error flow,
  boundaries, logger, transports, notify
- `react-bedrock/src/core/errors/`, `src/core/logger/`, `src/core/notify/`,
  `src/core/storage/`
- `react-bedrock/src/lib/describe-error.ts`, `src/lib/focus.ts`

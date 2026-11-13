---
created: 2026-11-13
tags: [react-bedrock, frontend, react, api]
---

# react-bedrock - Data Fetching and API Codegen

The one HTTP client, how errors become `AppError`, the TanStack Query
defaults, query keys, the async-state components, Orval code generation and
the MSW mock API. Where state lives in general is in
[[react-bedrock - State and Routing]]; logging and toasts are in
[[react-bedrock - Errors and Logging]].

Related: [[react-bedrock]] · [[react-bedrock - Architecture]] · [[react-bedrock - State and Routing]] · [[react-bedrock - Errors and Logging]] · [[react-bedrock - Auth and Security]] · [[react-bedrock - Example Feature]] · [[react-bedrock - Testing]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## The HTTP client

There is one Axios instance, `http`, exported from `@/core/api`. Hand-written
services and Orval-generated hooks both use it, so every call behaves the
same. Importing `axios` anywhere else fails lint.

```ts
import { http } from '@/core/api';

export async function getItem(id: string, signal?: AbortSignal) {
  const { data } = await http.get<Item>(`/items/${id}`, { signal });
  return data;
}
```

- Paths are relative to the API base (`/items/1`).
- `allowAbsoluteUrls` is `false`. An absolute or `//host` URL is appended to
  the base instead of being called, so this client's headers and credentials
  never reach another origin.
- TanStack Query passes `signal`, which cancels the request when the query is
  no longer needed.

### What the interceptors do

| Stage | Behaviour |
| --- | --- |
| Request | Sets `Accept-Language` (current locale) and `X-Request-Id` (a UUID), logs at debug level, lets the auth layer add credentials |
| 401 | Calls the auth adapter's `refresh()` once, even for concurrent requests, then retries each request once |
| 401, refresh refused (4xx) | `onSessionExpired` runs: the session is cleared and the guards redirect to login |
| 401, refresh failed for a transient reason (offline, timeout, 5xx) | The session is kept and the request fails with that error |
| 403 with code `FORBIDDEN` | A "no permission" toast |
| Offline or timeout | A connectivity toast, de-duplicated |
| Every failure | Rejects with an `AppError` and logs it with the request id |

The auth adapter is registered by `AuthProvider` when it mounts. Without one,
a 401 is logged and rejected like any other error.

### Per-request options

| Option | Effect |
| --- | --- |
| `{ skipAuthRefresh: true }` | No refresh on 401. Used by login, logout and the refresh call itself |
| `{ silent: true }` | No global toast. Logging still happens |
| `{ timeout }` | Overrides the 30 s default (`HTTP_TIMEOUT_MS`) |

A timeout rejects with code `TIMEOUT`. A cancelled request rejects with code
`CANCELLED` and is not logged.

### Logging and URLs

Logged URLs carry no query string and no fragment, because queries often
hold tokens or personal data. Request params, headers and bodies are not
logged either. Secrets still do not belong in URLs: browsers, proxies and
servers record them.

### Cross-origin APIs

`X-Request-Id` is a custom header, so a cross-origin API gets a CORS
preflight and must allow
`X-Request-Id, Accept-Language, Content-Type`. The same-origin `/api` proxy
(`API_PROXY_TARGET`) avoids the whole problem. See
[[react-bedrock - Docker and Deployment]].

## AppError

Every failure is normalised to one shape:

```ts
{ code, message, status, details?, requestId?, userMessage? }
```

- `userMessage` is the server's own message, set for 4xx responses only. A
  5xx body is technical text and stays in `message`, for logs.
- `getErrorMessage(error)` returns a translated message. It tries
  `errors:codes.<CODE>`, then the server's 4xx message, then a generic text.
- Server codes must be `UPPER_SNAKE_CASE`. Any other code is never used as a
  translation key, because the code comes from the server.
- A 4xx with no `code` in the body gets one from its status
  (`VALIDATION_ERROR` for 400 and 422, `NOT_FOUND` for 404).
- In a `queryFn` that does not use `http`, throw `toAppError(error)` so
  `onError` handlers match the declared error type.

## TanStack Query defaults

Set in `src/core/api/query-client.ts`.

| Setting | Value |
| --- | --- |
| `staleTime` | 30 s (`QUERY_STALE_TIME_MS`) |
| Query retries | 1. None for 4xx, none for a cancelled request |
| Mutation retries | 0 |
| `refetchOnWindowFocus` | Off |
| Failed query | Logged |
| Failed mutation | Logged and toasted |
| Error type | `AppError` everywhere (`Register.defaultError`) |

`meta: { silent: true }` on a query skips the query-cache log. On a mutation
it skips the toast only, for when the caller handles the error itself, for
example by mapping field errors in a form. The interceptor still toasts a
403, an offline or a timeout error unless the request itself is `silent`.

React Query Devtools appear in development only.

## Query keys

One key factory per feature.

```ts
export const itemKeys = {
  all: ['items'] as const,
  lists: () => [...itemKeys.all, 'list'] as const,
  list: (params: ItemListParams) => [...itemKeys.lists(), params] as const,
  details: () => [...itemKeys.all, 'detail'] as const,
  detail: (id: string) => [...itemKeys.details(), id] as const,
};
```

After a mutation, invalidate broadly with `itemKeys.lists()`. The full
pattern, including the optimistic delete and its two known limits, is in
[[react-bedrock - Example Feature]].

## Rendering async state

Rule 4 of the template: every async view handles loading, empty, error and
success.

### QueryState

```tsx
<QueryState
  query={itemsQuery}
  loading={<TableSkeleton rows={10} />}
  empty={<EmptyState title={t('items:list.emptyTitle')} />}
  isEmpty={(data) => data.items.length === 0}
>
  {(data) => <ItemsTable data={data.items} />}
</QueryState>
```

| Slot | Default |
| --- | --- |
| loading | `PageLoader` |
| empty | `EmptyState`, used for `null` and `[]` |
| error | `ErrorState` with **Try again**, which calls `query.refetch()` |

- Loading UI appears only after 200 ms (`SKELETON_DELAY_MS`), so a fast
  response never flashes a skeleton.
- If a background refetch fails while data is cached, the cached data stays
  on screen and the failure is logged.
- A disabled query stays `pending`, so `QueryState` shows its loader until
  the query can run. Render something else until it is enabled.
- A custom `PageLoader` needs `delayMs={0}`, or its own delay adds another
  200 ms.

### AsyncBoundary

For `useSuspenseQuery` and lazy components. It combines `Suspense`, an error
boundary and `QueryErrorResetBoundary`, so **Try again** also refetches the
failed queries. `resetKeys={[id]}` clears the error when the input changes.

The Suspense fallback waits 350 ms (`SUSPENSE_FALLBACK_DELAY_MS`). That is
longer than `QueryState`'s 200 ms because React holds a Suspense reveal for
about 300 ms after the fallback mounts.

## CSV export

`toCsv(rows)` from `@/lib/csv` writes RFC 4180 text with CRLF line endings.

- Values with a comma, quote or line break are quoted.
- A value starting with `=`, `+`, `-`, `@`, a tab or a carriage return gets a
  leading quote, so a spreadsheet does not run it as a formula. A negative
  number is therefore written as `'-5`.
- The reference list uses it behind the `itemsExport` feature flag.

## Orval code generation

`pnpm codegen:api` reads `openapi/openapi.yaml` and writes to
`src/api/generated/`.

| Output | Contents |
| --- | --- |
| `endpoints/<tag>/<tag>.ts` | Request functions, query hooks (with Suspense variants and key helpers), mutation hooks |
| `model/` | TypeScript types for every schema |
| `zod/` | Zod schemas for requests and 2xx responses. Not applied automatically |

Rules:

- Generated files are committed and never edited by hand. They are excluded
  from ESLint, Prettier, the design-token guard and coverage.
- CI regenerates and fails the pull request if
  `git status --porcelain -- src/api/generated` is not clean. An Orval
  version bump therefore fails until the output is regenerated and committed.
- Only features and `src/app` may import the generated client.
- The shipped spec is a local fixture that mirrors the MSW mocks. For a real
  backend, point both `input.target` entries (`api` and `apiZod`) at its
  spec.

Three settings in `orval.config.ts` matter:

| Setting | Why |
| --- | --- |
| `urlEncodeParameters: true` | Encodes path parameters like the hand-written client |
| `override.query.useQuery` left unset | With it on, Orval turns every POST, PATCH and DELETE into a query hook that sends the write on mount |
| `override.operations` for the auth endpoints | Gives `login`, `logout` and `refreshSession` the `skipAuthRefresh` and `silent` options |

### The custom mutator

`src/core/api/mutator.ts` sends every generated call through `http`.
Generated calls therefore get the 401 refresh, the tracing headers,
`AppError` normalisation, the toasts and the logging.

The auth endpoints are the exception. A 401 from login means "wrong
password", not "expired session". Without the `override.operations` entries,
a refused password sent while signed in would refresh the session, retry,
and then sign the user out. A real spec needs the same entries under its own
operation ids. Sign in and out through `useAuth()`, not the generated hooks.

### Generated hooks are not drop-in replacements

- They return the raw response: no Zod check, no `keepPreviousData`.
- Mutation variables are `{ data }` or `{ itemId }`.
- Their keys differ: `['/items', params]` for lists and `['/items/<id>']`
  for a detail, which is not under the list prefix.
- They do not touch the cache. Invalidate in `onSuccess`, and after an
  update or delete invalidate both `getListItemsQueryKey()` and
  `getGetItemQueryKey(itemId)`.

To move a feature to codegen, wrap the generated functions in the feature's
`hooks/` and keep the hook names, so components do not change.

`src/api/generated-client.test.tsx` proves the headers, the error
normalisation, the path encoding, that a mutation sends nothing until
called, and that a refused login keeps the session.

## The mock API (MSW)

| File | Job |
| --- | --- |
| `src/mocks/handlers.ts` | The list of every handler, shared by browser and tests. Has `// plop:handlers` anchors |
| `src/mocks/handlers/auth.ts`, `items.ts` | One handlers file per feature |
| `src/mocks/fixtures/` | Demo users and items |
| `src/mocks/db.ts` | In-memory state: the session user and the items. Resets on reload and after every test |
| `src/mocks/browser.ts` | The service worker for `pnpm dev` and the demo image |
| `src/mocks/server.ts` | The Node server for Vitest |
| `src/mocks/api-url.ts` | `apiUrl(path)` builds the absolute URL the client calls, whatever the base URL is |

How the switch works:

- `src/main.tsx` starts the worker before any request when
  `env.VITE_ENABLE_MOCKS` is true.
- The default is `true`. An unset variable means the mock API is on in
  `pnpm dev`, in the production build and in the Docker image.
- With mocks on in a production build, the app logs a warning telling you to
  set `VITE_ENABLE_MOCKS=false`.
- If the worker fails to start, an error is logged and calls go to the
  network.
- Requests with no handler pass through to the network.

Every real deployment must set `VITE_ENABLE_MOCKS=false`.

Mock handlers read a feature's contract from its `schemas/` and `types/`
files, not from its index. The reason is in
[[react-bedrock - Example Feature]].

## Open questions

- The shipped OpenAPI spec is a fixture that mirrors the mocks. Nothing
  checks that the mock handlers and the spec stay in step when one changes.
- The generated Zod schemas are never applied. Should the mutator validate
  responses in development, so contract drift shows up early?
- `refetchOnWindowFocus` is off for the whole app. Fine for forms-heavy
  admin apps, wrong for dashboards that should stay fresh.

## Source docs

- `react-bedrock/docs/data-fetching.md` — client, interceptors, query
  defaults, keys, `QueryState`, `AsyncBoundary`, CSV
- `react-bedrock/docs/api-codegen.md` — Orval output, settings, the mutator,
  the auth exception
- `react-bedrock/orval.config.ts`, `openapi/openapi.yaml`
- `react-bedrock/src/core/api/` — `http.ts`, `interceptors.ts`, `errors.ts`,
  `query-client.ts`, `mutator.ts`
- `react-bedrock/src/mocks/`, `src/main.tsx`

---
created: 2026-11-13
tags: [react-bedrock, frontend, react, architecture]
---

# react-bedrock - Architecture

How the template is laid out: the layers, which layer may import which, the
wrapper rule, configuration, the composition root, the shape of a feature and
the bundle. State and routing are in [[react-bedrock - State and Routing]];
the reference feature is walked through in [[react-bedrock - Example Feature]].

Related: [[react-bedrock]] · [[react-bedrock - State and Routing]] · [[react-bedrock - Example Feature]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - Tooling and Generators]] · [[react-bedrock - Decisions]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## Layers

Code is organised by layer; business code by feature.

```
config  →  lib  →  core  →  components / hooks / stores  →  features  →  app
(leaf)                                                                (root)
```

An arrow means "may be imported by everything to its right".

| Folder                    | Purpose                                                           | May import                                                                           |
| ------------------------- | ----------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `src/config`              | Validated env, constants, typed paths, permissions, feature flags | `config`, `lib`                                                                      |
| `src/lib`                 | Pure utilities: `cn`, formatters, ids, CSV, focus helpers         | `config`, `lib`                                                                      |
| `src/core`                | Infrastructure: api, auth, errors, i18n, logger, notify, storage  | `config`, `lib`, `core`, `stores`, `components/ui`, `components/feedback`, `locales` |
| `src/components`          | `ui` design system, `feedback` async states, `layout` app shell   | Anything except `features` and `app`                                                 |
| `src/hooks`, `src/stores` | Shared hooks, Zustand stores                                      | Anything except `features` and `app`                                                 |
| `src/features/<name>`     | Business features                                                 | Anything except `app` and other features' internals                                  |
| `src/api`                 | Orval-generated client and its test                               | Generated code imports `core/api` only                                               |
| `src/mocks`               | MSW handlers, server and worker                                   | Anything except `app`                                                                |
| `src/app`                 | Providers, router, route pages                                    | Everything                                                                           |

Why `core` is strict: it never imports `features`, `components/layout` or
`app`, so it can be lifted into a package later.

Two cycle guards inside the rules:

- `core/api` may not import `components` or `core/errors`, because both import
  it.
- `config`, `lib`, `core`, `components`, `hooks` and `stores` may not import
  `src/api`. The generated client imports `core/api`, so an import back would
  be a cycle. Only features and `app` use the generated client.

## How the rules are enforced

All in `eslint.config.js`, so a violation fails `pnpm lint`.

| Rule | Mechanism |
| --- | --- |
| Layer directions | `import-x/no-restricted-paths` zones |
| Feature only through its index | `no-restricted-imports` pattern `@/features/*/*` |
| Core module only through its index | `no-restricted-imports` pattern `@/core/*/*` |
| Wrapped libraries | `no-restricted-imports`, lifted only inside the wrapper's own folder |
| Browser globals | `no-restricted-globals` and `no-restricted-properties` |
| No JSX text literals | `react/jsx-no-literals` |
| Only `src/main.tsx` and `src/test` import `src/app` | A restricted-paths zone |

Lint checks only the `@/` alias form of an import, so cross-folder imports
must use the alias. A relative path would slip past the feature and core
rules.

One exception is built in: files under `src/mocks/**` may read a feature's
`schemas/` and `types/` folders directly. Its `api/`, `hooks/` and
`components/` stay refused there too. The reason is in
[[react-bedrock - Example Feature]].

## The wrapper rule

Third-party libraries with app-wide behaviour are imported in one place only.

| Library or global | Use instead | Only allowed in |
| --- | --- | --- |
| `axios` | `http` from `@/core/api` | `src/core/api/` |
| `sonner` | `notify` from `@/core/notify` | `src/core/notify/` |
| `js-cookie` | `cookies` from `@/core/storage` | `src/core/storage/` |
| `@sentry/*` | `logger` from `@/core/logger` | `src/core/logger/` |
| `date-fns` | the formatters in `@/lib/format` | `src/lib/format` |
| `lucide-react` | aliases from `@/components/ui/icons` | `src/components/ui/icons.ts` |
| `gsap`, `@gsap/react` | `useGsap` from `@/hooks/use-gsap` | `src/hooks/use-gsap.ts` |
| `localStorage`, `sessionStorage` | `localStore`, `sessionStore` | `src/core/storage/` |
| `document.cookie` | `cookies` | `src/core/storage/` |
| `console` | `logger` | `src/core/logger/` |
| `import.meta.env`, `window.__APP_CONFIG__` | `env` from `@/config/env` | `src/config/env.ts` |

What the rule buys: one place to change a library, one place for redaction,
error handling and defaults, and nothing that bypasses them.

One convention is not linted: components never import `@/mocks`. MSW is for
`main.tsx` (which loads the worker lazily) and tests. A component importing it
would pull MSW into the main bundle.

## Configuration

`src/config/env.ts` is the only reader of the environment.

- Every variable is declared once in a Zod schema with a safe default. The app
  starts with no `.env` at all: mocks on, API at `/api`.
- Two sources, merged in this order, later wins:
  1. Build-time `import.meta.env`, from `.env*` files during `pnpm dev` and
     `pnpm build`.
  2. Runtime `window.__APP_CONFIG__`, from `/config.js`, which the Docker
     entrypoint regenerates at container start.
- The same names work in both, so one built image can point at any API. See
  [[react-bedrock - Docker and Deployment]].
- A validation failure renders a full-screen config error in development and
  throws at startup in production.
- `VITE_*` values end up in the browser. Never put a secret in one.

| Variable | Default | Meaning |
| --- | --- | --- |
| `VITE_APP_NAME` | `React Bedrock` | App name, used in the tab title |
| `VITE_API_BASE_URL` | `/api` | Base URL of the API |
| `VITE_APP_ENV` | `production` in a prod build, else `development` | Environment label |
| `VITE_DEFAULT_LOCALE` | `en` | One of the supported locales (`en`, `es`) |
| `VITE_DEFAULT_CURRENCY` | `USD` | Currency for the money formatter |
| `VITE_ENABLE_MOCKS` | `true` | Mock API switch. Unset means on |
| `VITE_SENTRY_DSN` | unset | Turns Sentry reporting on when set |
| `VITE_LOG_LEVEL` | `warn` in a prod build, else `debug` | Logger threshold |
| `VITE_FEATURE_FLAGS` | empty | Comma-separated flags to turn on |
| `API_PROXY_TARGET` | unset | Server-side only. Forwards `/api/*` to a backend |

`API_PROXY_TARGET` keeps API calls same-origin in `pnpm dev`, `pnpm preview`
and the nginx container: no CORS setup, and httpOnly cookies work.

Adding a variable touches several files. The list and its guard tests are in
[[react-bedrock - Docker and Deployment]].

### The rest of `src/config`

| File | Holds |
| --- | --- |
| `constants.ts` | App version and git SHA, supported locales, page sizes (10, 20, 50), timings: skeleton delay 200 ms, HTTP timeout 30 s, query stale time 30 s, search debounce 300 ms, toast dedupe 2 s |
| `paths.ts` | Every route as a typed builder with its pattern. See [[react-bedrock - State and Routing]] |
| `permissions.ts` | Every permission the UI checks, named `<resource>.<action>`. Ships with `items.read`, `items.create`, `items.update`, `items.delete` |
| `features.ts` | Feature flags and their defaults. Ships with `itemsExport: false` |

Feature flags can only be turned on through `VITE_FEATURE_FLAGS`. A flag that
defaults to `true` cannot be turned off that way, and an unknown name is
ignored. A remote flag service plugs in through `setFeatureFlagSource()`,
called in `main.tsx` before the app renders.

## Composition root

`src/app` wires everything together and is the only layer that may import all
the others.

| File | Job |
| --- | --- |
| `src/main.tsx` | Loads the validated env, installs global error handlers, starts the mock worker if enabled, renders `App` or the config error screen |
| `App.tsx` | `AppErrorBoundary` → `AppProviders` → `RouterProvider` |
| `providers.tsx` | `QueryClientProvider` → `ConfirmProvider` → `ThemeSync` → `AuthProvider` → `Toaster`, plus devtools in development |
| `router.tsx` | The route tree. Every page is a lazy route |
| `routes/` | Thin page modules that export `Component` |
| `navigation.ts` | The sidebar config: label key, icon, path, required permission |
| `route-handle.ts` | The `titled()` helper for translated tab titles |

Three route files load with the entry chunk because the router imports them
directly: `root-layout.tsx`, `route-error.tsx` and `page-boundary.tsx`.

## Shape of a feature

```
src/features/<name>/
  api/         service (http + Zod-validated responses), query keys, queryOptions
  hooks/       queries and mutations
  schemas/     Zod schemas for responses and forms
  types/       domain types and enums
  components/  pages and UI
  index.ts     the public API, the only entry point for other code
```

Rules:

- Pages in `src/app/routes/` are thin: a permission guard plus the feature's
  page component.
- Features never import another feature's internals. Shared code moves to
  `src/components`, `src/hooks` or `src/lib`.
- A feature owns one i18n namespace and one mock handlers file, both named
  after its data in kebab-case: `purchase-orders.json` and
  `handlers/purchase-orders.ts`. The namespace is the camelCase form,
  `purchaseOrders`.

## Build and TypeScript

- Vite 8 with `@vitejs/plugin-react` and `@tailwindcss/vite`.
- The `@/` alias maps to `src/`, declared in `tsconfig.json`.
- Three TypeScript projects, checked together by `pnpm typecheck` (`tsc -b`):
  `tsconfig.app.json` (the app), `tsconfig.node.json` (tooling) and
  `tsconfig.e2e.json` (Playwright).
- `pnpm build` type-checks first, then builds to `dist/`.

## Bundle

- Every page is a lazy route, so users download only what they open.
- The Sentry SDK and the mock API are separate chunks, loaded only when
  enabled.
- No vendor chunk splitting is configured. The docs give the numbers: entry
  chunk about 213 kB, the mock API chunk about 396 kB, first load of `/login`
  about 814 kB of JavaScript (262 kB gzip).
- `pnpm analyze` writes `stats.html`, a treemap with gzip and brotli sizes.
- In the Docker image, hashed files under `/assets/` are cached for a year;
  `index.html` and `config.js` are never cached, so a deploy is live on the
  next page load.

One deliberate oddity: `src/app/routes/login.tsx` imports the demo-account
fixtures, so they are in every build even with mocks off. The login page only
shows them when mocks are on.

## Open questions

- The bundle sizes come from `docs/architecture.md`, written for `v0.1.0`. I
  did not rebuild to confirm them after the Design System v2 work and the
  Dependabot bump of 29 packages.
- The "components never import `@/mocks`" rule is a convention. A lint zone
  would make it enforceable.
- Should demo fixtures stay in production bundles? The docs call it
  deliberate, but a project with a real backend ships dead code.

## Source docs

- `react-bedrock/docs/architecture.md` — layers, wrappers, configuration,
  composition root, features, performance
- `react-bedrock/eslint.config.js` — the zones and restricted imports
- `react-bedrock/src/config/` — `env.ts`, `constants.ts`, `paths.ts`,
  `permissions.ts`, `features.ts`
- `react-bedrock/src/app/` — `router.tsx`, `navigation.ts`, the route files
- `react-bedrock/.env.example` — every variable with its comment

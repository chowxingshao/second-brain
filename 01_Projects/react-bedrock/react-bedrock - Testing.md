---
created: 2026-11-13
tags: [react-bedrock, frontend, react, testing]
---

# react-bedrock - Testing

What is tested where, the Vitest setup, the provider-aware `render`, MSW in
tests, the guard tests that turn conventions into failures, Playwright with
axe, and coverage. The mock API itself is described in
[[react-bedrock - Data Fetching and API Codegen]].

Related: [[react-bedrock]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - UI Rulebook]] · [[react-bedrock - Tooling and Generators]] · [[react-bedrock - Docker and Deployment]] · [[react-bedrock - Example Feature]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## What to test where

| Change | Test it with |
| --- | --- |
| Pure function, schema, store | A Vitest unit test next to the file |
| Component or hook | Vitest and Testing Library through `@/test/render`, with MSW for data |
| A flow across pages | An integration test on the real route tree (`src/app/router.test.tsx`), or E2E |
| Critical journeys, visual states, accessibility | Playwright in `e2e/` |

Before finishing any change:

```bash
pnpm lint && pnpm typecheck && pnpm test
```

Also `pnpm build` after dependency or config changes, and `pnpm test:e2e`
after changing a user flow.

## Commands

| Command | Does |
| --- | --- |
| `pnpm test` | All unit and component tests once |
| `pnpm test:watch` | Re-runs affected tests on save |
| `pnpm test:coverage` | Runs once, writes `coverage/`, enforces thresholds |
| `pnpm test:e2e` | Builds, then runs Playwright against the preview |
| `pnpm test:e2e:ui` | The same in the interactive runner |

## Vitest conventions

- Tests sit next to the code: `*.test.ts(x)`.
- Globals are off. Import `describe`, `it`, `expect` and `vi` from
  `vitest`.
- Query the DOM as a user would: `getByRole`, `getByLabelText`,
  `getByText`. `data-testid` is a last resort.
- Tests run in UTC with `VITE_API_BASE_URL=/api` and
  `VITE_LOG_LEVEL=debug`, whatever `.env.local` says.
- Mocks are cleared and restored after every test.
- A test may run for 15 s. Async Testing Library helpers wait up to 3 s,
  because the first import of a lazy route chunk can be slow.

### What `src/test/setup.ts` does

Before each test file:

- Registers the jest-dom matchers.
- Stubs the browser APIs jsdom lacks: `ResizeObserver`, `matchMedia`,
  `scrollTo`, pointer capture, `scrollIntoView`.
- Starts the MSW server.

Before each test: resets the language to `en`.

After each test:

- Resets the session, theme and UI stores. A new store must be added to
  this list by hand.
- Unmounts rendered trees.
- Resets the mock API state (`resetMockDb`) and any handler a test added.
- Clears cookies, `localStorage` and `sessionStorage`.

## The provider-aware render

```tsx
import { render, screen } from '@/test/render';

const { queryClient, router } = render(<ItemsPage />, {
  route: '/items?page=2',
  path: '/items',
});
```

It wraps the UI in `QueryClientProvider` (retries off), `ConfirmProvider`
and a memory data router, so `Link`, `useParams`, `useBlocker` and
`useConfirm()` work. `renderHook` from the same module does the same for
hooks.

| Option | Meaning |
| --- | --- |
| `route` | Initial URL, default `/` |
| `path` | Route pattern the UI is mounted at, default `*` |
| `routes` | Extra routes, for example a `/login` page to assert a redirect |
| `auth` | `'admin'`, `'viewer'` or `'anonymous'`. Wraps in `AuthProvider` |
| `queryClient` | Use your own client |

With `auth`, the first frame is the bootstrap loader, so use `findBy…`
queries.

Traps:

- Finish a test with its requests done. An answer that arrives after the
  test ended is handled during the next one. Wait for something the data
  produces, not for an element that was already on screen.
- `createTestQueryClient()` keeps `staleTime` at 30 s. A test that remounts
  and expects a refetch must set `staleTime: 0`.
- Never fake `queueMicrotask`. `useUrlState` clears its same-tick snapshot
  in a microtask.
- Compare prices with `formatCurrency()`, not a literal `$9.50`.
- A test that needs a feature flag off sets an explicit source:
  `setFeatureFlagSource(createEnvFlagSource([]))`.

## MSW in tests

The same handlers serve `pnpm dev`, Vitest and Playwright.

| Where | How |
| --- | --- |
| `pnpm dev` and the demo image | `src/mocks/browser.ts`, a service worker |
| Vitest | `src/mocks/server.ts`, started in `setup.ts`. An unmocked request is rejected and its URL logged |
| Playwright | The preview build runs with mocks on |

Override a handler for one test:

```ts
server.use(
  http.get(apiUrl('/items'), () => HttpResponse.json({ code: 'SERVER_ERROR' }, { status: 500 })),
);
```

- Always build handler URLs with `apiUrl()`, which resolves paths the way
  the HTTP client does.
- To observe an optimistic update, hold the request with a handler that
  awaits a promise and returns nothing. It falls through to the real
  handler once released.
- Attach `.rejects` to a mutation you expect to fail before waiting, so the
  rejection is never unhandled.
- After upgrading `msw`, run `pnpm exec msw init public`.

## Guard tests

Tests that fail when a convention is broken. They are what makes the rules
in the repo's `CLAUDE.md` enforceable.

| Guard | Protects |
| --- | --- |
| `src/test/design-tokens.guard.test.ts` | No hex colours, palette classes, arbitrary pixel values, raw z-index or duration numbers, or ad-hoc `@keyframes` in components |
| `src/test/docs-rulebook.guard.test.ts` | The rulebook and customization pages exist and are linked |
| `src/test/docker-config.guard.test.ts` | Every env variable is in the entrypoint's `CONFIG_KEYS` and both Compose services |
| `src/test/plop-anchors.guard.test.ts` | The `// plop:…` anchors the generators insert at still exist |
| `src/test/e2e-fixtures.guard.test.ts` | The demo accounts copied into `e2e/fixtures.ts` match `src/mocks/fixtures/users.ts` |
| `src/components/ui/icons.guard.test.ts` | `lucide-react` is imported only in the icon barrel |
| `src/hooks/use-gsap.guard.test.ts` | GSAP is imported only in `use-gsap.ts` |
| `src/stores/theme-bootstrap.test.ts` | The inline theme script in `index.html` matches the storage prefix logic |
| `src/config/env.test.ts` | Every variable is documented in `.env.example` |
| `src/core/i18n/resources.test.ts` | Locales have the same keys and no empty values |
| `src/config/paths.test.ts` | Every path builder matches its pattern |

`src/test/hostile-values.ts` supplies awkward thrown values (objects
without a prototype, throwing getters) for the tests that prove
`describeError` and `toAppError` never throw.

## Playwright

- First time, and after upgrading `@playwright/test`:
  `pnpm exec playwright install chromium`.
- `pnpm test:e2e` runs `pnpm build`, then `vite preview` on port 4173 with
  the mock API on. Port 4173 must be free: Playwright never reuses a
  running preview.
- The build is pinned. `BUILD_ENV` in `playwright.config.ts` sets every
  `VITE_*` variable to its default, so a local `.env.local` cannot change
  what the tests see.
- One project, Chromium. Two retries on CI, none locally. Tests run with
  reduced motion.
- Failures leave a report in `playwright-report/` with traces on retry. CI
  uploads it.

| Spec | Covers |
| --- | --- |
| `auth.spec.ts` | Sign-in and redirects, sign-out, session persistence |
| `navigation.spec.ts` | Sidebar, titles, 404, skip link and focus |
| `items.spec.ts` | Search, filter and URL state; create, edit, delete; optimistic rollback; focus after delete; read-only users |
| `i18n.spec.ts` | The language switch |
| `theme.spec.ts` | Dark theme without a flash |
| `a11y.spec.ts` | axe, WCAG 2.1 A and AA |

`e2e/fixtures.ts` provides `signIn(page, 'admin' | 'viewer')` and the
`makeAxeBuilder` fixture.

A waiting rule: a test that signs out and in again waits for `/login` in
between. Navigating earlier can load `/login` before the sign-out has
finished, and the old session sends the page back to the dashboard.

### Accessibility checks

`a11y.spec.ts` scans the login page in light and dark, the app pages in
light, the Items list in Spanish and dark, and three open overlays: the
user menu, the page-size select and the delete dialog.

What the checks leave out on purpose:

- Only WCAG 2.1 A and AA rules. Best-practice rules are not gated.
- `aria-hidden-focus` is switched off for the open user menu and select,
  because Radix hides the page behind them. The delete dialog is scanned
  with every rule.
- Neither axe nor Playwright can tell whether a screen reader announces a
  live region. Loaders and skeletons still need a manual pass.
- Right-to-left layouts are not checked.

Storybook's a11y panel covers individual components.

## Coverage

`pnpm test:coverage` fails when coverage of `src/core/**` or `src/lib/**`
drops below 70% for lines, functions, branches or statements. Each folder
is measured as a whole.

Left out of the report: tests, stories, `.d.ts` files, `src/test`,
`src/mocks`, `src/api/generated`, `src/main.tsx`.

Raise the thresholds as coverage grows. Never lower them to make a change
pass.

## Open questions

- Coverage is gated for `core` and `lib` only. Features and components have
  no threshold.
- E2E runs in Chromium only. No Firefox or WebKit project.
- The store reset list in `setup.ts` is manual. A guard test over
  `src/stores/` would close the gap.
- The local checkout has an untracked scratch file,
  `playwright.local.config.mjs`, that runs the suite through Microsoft Edge
  on another port. It is not part of the template.

## Source docs

- `react-bedrock/docs/testing.md` — conventions, render helper, MSW, E2E,
  coverage
- `react-bedrock/vite.config.ts` — the Vitest block: env pins, timeouts,
  thresholds
- `react-bedrock/playwright.config.ts`, `e2e/`
- `react-bedrock/src/test/` — setup, render and the guard tests

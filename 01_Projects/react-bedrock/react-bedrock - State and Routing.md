---
created: 2026-11-13
tags: [react-bedrock, frontend, react, routing, state]
---

# react-bedrock - State and Routing

Where each kind of state lives, the three Zustand stores, the route tree,
guards, typed paths, URL state, the unsaved-changes guard and the shared
hooks. Server data is covered in
[[react-bedrock - Data Fetching and API Codegen]]; the layer rules are in
[[react-bedrock - Architecture]].

Related: [[react-bedrock]] · [[react-bedrock - Architecture]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - Auth and Security]] · [[react-bedrock - Forms and Validation]] · [[react-bedrock - Example Feature]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## Where state lives

| Kind of state | Home | Examples |
| --- | --- | --- |
| Server data | TanStack Query | Lists, details, anything from the API |
| View state someone might bookmark or share | The URL, through `useUrlState` and `usePagination` | Filters, search, page, sort, active tab |
| App-wide UI and session state | Zustand, in `src/stores/` | Theme, sidebar collapsed, the signed-in user |
| Form state | React Hook Form | Field values, dirty and touched, errors |
| Everything else | `useState` or `useReducer` in the component | Open or closed, hover, a local draft |

## Store rules

- Never copy query data into a store. The query cache is the store.
- Subscribe through selector hooks (`useThemeMode()`,
  `useSidebarCollapsed()`), never to a whole store. Each store file exports
  its selectors.
- Persist only what must survive a reload, through the storage wrapper:
  `persist(..., { storage: createZustandStorage(localStore), partialize })`.
- Never persist tokens or personal data.
- Validate what is read back. Browser storage is user-editable and outlives
  releases, so a persisted store has a `merge` function that accepts each
  stored field only if it has the right type.
- Stores use the Redux DevTools middleware in development.
- `src/test/setup.ts` resets every store after each test. A new store must be
  added to that list by hand.

## The stores

| Store | Holds | Persisted |
| --- | --- | --- |
| `theme-store` | light, dark or system | Yes, key `theme` |
| `ui-store` | Sidebar collapsed, mobile nav open | Only `sidebarCollapsed`, key `ui` |
| `session-store` | Status (`unknown`, `authenticated`, `anonymous`) and the signed-in user with permissions | No |

Why the user is in a store and not in the query cache: it is the identity of
the current session, not cached server data. `AuthProvider` sets it after
`/auth/me` or login and clears it on logout or expiry. Guards and
`hasPermission()` read it synchronously. On reload the httpOnly cookie plus
`/auth/me` rebuild it, so it never touches browser storage. See
[[react-bedrock - Auth and Security]].

New store: `pnpm gen store <name>` creates `src/stores/<name>-store.ts` with
selector hooks and a test. To persist it, copy `ui-store.ts`.

## Route tree

React Router v8 in data mode (`createBrowserRouter`), defined in
`src/app/router.tsx`.

```
/  RootLayout: tab title, scroll restoration, progress bar, focus; errorElement
├── index → redirect to /dashboard
├── guest layout (RequireGuest + AuthLayout)
│   └── /login
└── app layout (RequireAuth + AppShell)
    └── page group (PageBoundary; errorElement RouteError, inside the shell)
        ├── /dashboard
        ├── /items, /items/new, /items/:itemId, /items/:itemId/edit
        ├── /403
        └── * → 404
```

Every page is loaded with `lazy: () => import('./routes/<name>')`. A route
file exports `function Component()`, which is the lazy-route convention.

## Paths

`src/config/paths.ts` holds every route as a typed builder. Links never
contain a raw URL string.

```tsx
import { paths } from '@/config/paths';

<Link to={paths.items.detail(item.id)} />;
navigate(paths.login(location.pathname));
```

- Each builder carries a `.pattern` (`/items/:itemId`) that only the router
  uses.
- Path segments are URL-encoded by the builder.
- `paths.login(returnTo)` adds `?returnTo=` when given a path.
- `paths.test.ts` checks that every builder matches its pattern.

## Do not fetch in loaders

Fetch in components through TanStack Query, never in a route `loader`.

Reason: `createBrowserRouter` runs when `router.tsx` is imported. That is
before the mock worker starts and before `AuthProvider` registers the HTTP
auth adapter, so a loader's request would skip the mocks, `withCredentials`
and the session-refresh flow.

## Guards

| Guard | Effect |
| --- | --- |
| `<RequireAuth>` | Signed-out users go to `/login?returnTo=<where they were>` and come back after signing in |
| `<RequireGuest>` | Signed-in users are sent from login to `returnTo` (same-origin paths only) or the dashboard |
| `<RequirePermission permission="items.create">` | Renders the 403 state without the permission |

- A guard wraps an `<Outlet />` by default, or takes children.
- `returnTo` always passes through `safeReturnTo` before navigation.
- The login page does not navigate by itself. `<RequireGuest>` does it once
  the session is set.

## Adding a page

`pnpm gen page <name> "<Title>"` does steps 1 to 3 and writes the title into
every locale's `common.json`. By hand:

1. Add a builder to `src/config/paths.ts`.
2. Create `src/app/routes/<name>.tsx` exporting `Component`. Keep it thin.
3. Add the route under `// plop:routes` in `router.tsx`, with
   `handle: titled((i18n) => i18n.t('…'))` for the tab title.
4. Optional: add a sidebar entry to `src/app/navigation.ts`.

## What RootLayout does for every page

- **Title**: the deepest route with a `handle.title` sets the tab title to
  `<title> · <app name>`. The title is a function of the i18next instance, so
  it follows the language.
- **Scroll**: top on a new page, restored on back and forward.
- **Focus**: after a navigation to a different path, focus moves to
  `<main id="main-content">`. The first load and `replace` redirects leave
  focus alone, so "Skip to main content" stays the first Tab stop. A
  query-string-only change does not move focus.

## Loading and errors

| Situation | What the user sees |
| --- | --- |
| First page load, chunk downloading | `PageLoader` |
| Later navigation, chunk downloading | A thin progress bar |
| A page suspends (`useSuspenseQuery`) | The `AsyncBoundary` fallback from `PageBoundary` |
| A page throws while rendering, or a suspense query fails | `ErrorState` inside the shell, with **Try again** and **Reload page** |
| A page chunk fails to load, a thrown `Response`, a loader or action error | `RouteError`, with **Reload page**. A 404 renders "not found" |

`PageBoundary` sits below the router's `errorElement` on purpose. The router
wraps any route that has an `errorElement` in its own boundary, which would
catch page errors before `PageBoundary` could offer **Try again**.

"Reload page" on a chunk error also fixes chunks that went stale after a
deploy.

## URL state

Filters, search, sort, page and tab go in the URL, not in component state.

- `useUrlState(shape)`: typed search params. `shape` is defined at module
  level with one Zod schema per parameter (`z.coerce.number()` for numbers).
  An invalid value falls back to its default. `setState(update, { replace })`
  replaces the history entry by default.
- `usePagination()`: maps `?page=&pageSize=` to DataTable pagination.
  `resetPage()` is called when filters or search change.

Rules that prevent subtle bugs:

- A search box keeps its own text and writes `q` to the URL once typing
  pauses (`useDebouncedCallback` with `SEARCH_DEBOUNCE_MS`). Typing adds no
  history entries.
- That one write also resets the page, in the same `setState` call, so `q`
  and the page cannot drift apart.
- When the URL changes by other means (Back, a link), the box shows the URL's
  value.
- A list copes with a page past the end by moving to the last page that
  exists. `ItemsListPage` shows how.
- Writes in the same tick build on each other, even from different hook
  instances. A write after an `await` starts from the last rendered URL and
  can drop an earlier write. Compute the whole update and call `setState`
  once.

## Unsaved changes

`useUnsavedChangesWarning(when)` asks before the user leaves a dirty page.

- In-app navigation to another path shows a Leave / Stay dialog.
- Closing or reloading the tab shows the browser's own prompt.
- Changes that keep the same path pass.
- Signing out does not ask: it unmounts the page before any navigation.

The trap: the guard blocks for as long as `when` is `true`, so a save that
ends in a navigation must turn it off first. The reference form passes
`isDirty && !isSubmitting` and navigates from inside its submit handler,
because `isSubmitting` has rendered by then. With a plain `isDirty`,
navigating in the same handler that clears it still sees the old value and
opens the dialog.

## Shared hooks

All in `src/hooks/`, one per file, imported by file
(`@/hooks/use-debounce`).

| Hook | Returns | Use |
| --- | --- | --- |
| `useDebounce(value, delayMs = 300)` | The value once it stops changing | Search-as-you-type on a value |
| `useDebouncedCallback(callback, delayMs = 300)` | `{ run, cancel }` | Committing a search box to the URL |
| `useDisclosure(initial = false)` | `{ isOpen, open, close, toggle, setOpen }` | Dialogs, sheets, popovers, menus |
| `useMediaQuery(query)` | `boolean` | Responsive behaviour in code |
| `useCopyToClipboard(resetMs = 2000)` | `{ copied, copy }` | `copy()` resolves `false` instead of throwing |
| `useOnlineStatus()` | `boolean` | `navigator.onLine`, live |
| `useDocumentTitle(title)` | nothing | Sets `<title> · <app name>`. `RootLayout` calls it |
| `useFeature(flag)` | `boolean` | Feature flags from `src/config/features.ts` |
| `useUrlState(shape)` | `[state, setState]` | Typed search params |
| `usePagination()` | Pagination state plus `resetPage()` | Lists |
| `useUnsavedChangesWarning(when)` | nothing | Dirty forms |
| `useGsap(factory, options?)` | nothing | Optional GSAP orchestration |

`useGsap` runs its factory only under
`(prefers-reduced-motion: no-preference)`, inside a `gsap.context` that
reverts on unmount. Under reduced motion it does nothing, so the un-animated
DOM must be the final state. It is the only file allowed to import GSAP,
which keeps GSAP out of the bundle until a project uses the hook. See
[[react-bedrock - Design System]].

Outside React, `isFeatureEnabled(flag)` from `@/config/features` reads a
flag.

## Open questions

- `src/test/setup.ts` needs a manual edit for every new store, and the store
  generator does not touch it. A guard test could catch a forgotten store.
- Loaders are ruled out for data fetching. Is that still right if a project
  later wants route-level prefetching? It would need the auth adapter and
  the mock worker to be ready before the router is created.

## Source docs

- `react-bedrock/docs/state-management.md` — the state table, store rules,
  the three stores
- `react-bedrock/docs/routing.md` — route tree, paths, guards, loading and
  errors, URL state, unsaved changes
- `react-bedrock/docs/hooks.md` — the shared hooks and feature flags
- `react-bedrock/src/app/router.tsx`, `src/config/paths.ts`,
  `src/stores/`, `src/hooks/`

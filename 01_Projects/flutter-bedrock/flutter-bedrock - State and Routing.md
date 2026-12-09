---
created: 2026-11-16
tags: [flutter-bedrock, flutter, riverpod, routing]
---

# flutter-bedrock - State and Routing

I separate app state, service ownership and navigation. GetIt holds long-lived infrastructure; Riverpod exposes it and owns reactive UI state; GoRouter owns addresses and navigation stacks. This keeps widgets overridable in tests without turning the service locator into a widget dependency. [Provider bridge](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/di/providers.dart) · [Router](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/app_router.dart) · [State and navigation guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/state-and-navigation.md)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Deep Links and Notifications]] · [[flutter-bedrock - Offline and Local Database]] · [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - Localization and Formatting]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Where state lives

| State | Owner | Lifetime/behavior |
| --- | --- | --- |
| Config and service instances | `Env` + GetIt | Built once in bootstrap; the provider bridge exposes services |
| Current session token/status | `SessionManager` | In memory plus token in secure storage; GoRouter listens to it (`refreshListenable`) and re-runs its redirect on a change |
| A server list (Items) | A `PagedListController` family keyed by the query | One instance per filter; auto-disposed, kept 30 seconds after the last listener |
| Filters of a list | The route's query string | Survive Back, a deep link and a restart; see [[#Filters in the URL]] |
| App theme mode | `ThemeModeController` | Persists system/light/dark choice in preferences |
| App locale | generated `LocaleController` | Persists explicit language or `null` to follow device |
| Selected shell tab/history | GoRouter `StatefulShellRoute` | Each branch retains its own navigator state |
| Catalog appearance controls | `CatalogApp` widget state | Separate from application preferences and services |

## Lists: PagedListController

Any list that comes from a server extends `PagedListController<T, Q>`. A small fixed list can be a plain `AsyncNotifier`. I declare one auto-dispose provider family keyed by the query type `Q`, so a response for an old filter cannot reach the new one. `Q` implements `==` and `hashCode`. A subclass supplies `fetchPage(query, page, pageSize)`, which returns a `PageSlice` (`items` and `total`), and `idOf`, which drops rows that shift between pages. The state is a `PagedList<T>`: `items`, `total`, `page`, `isLoadingMore`, `loadMoreError`, `hasMore`, plus `cachedAt` and `revalidateError` for cached lists. Page size is 20.

- `loadMore()` appends the next page. A failure keeps the rows and sets `loadMoreError`; calling it again retries the same page.
- `refresh()` reloads page 1 from the network and never the cache. A failure shows as the provider's error state, so pull-to-refresh does not throw. A list that was showing cached rows keeps them and sets `revalidateError`.
- When the connection returns after a failed load, the controller refreshes itself ([[flutter-bedrock - Resilience and Connectivity#When the connection returns]]).
- After a write I invalidate the whole family (`ref.invalidate(itemsListProvider)`), and after editing one item also `itemProvider(id)`.
- The provider's own retry is switched off (`retry: (_, _) => null`). `RetryInterceptor` already retries requests, and a second layer would hide the error behind a loading state.

A list with a local cache overrides `readCachedFirstPage` and `freshnessOf`. A cached first page that is not expired shows at once; unless it is fresh, the controller refetches behind it. Items does this when the database flag is on, with a one-minute fresh window and a seven-day stale limit ([[flutter-bedrock - Offline and Local Database]]). The screen renders loading, error with retry, empty, rows and the "More" footer separately. [Controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/state/paged_list_controller.dart) · [Items controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/controllers/items_controller.dart) · [Items screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/items_screen.dart) · [Controller test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/core/state/paged_list_controller_test.dart)

## Filters in the URL

A filter lives in the route's query string, not in provider state. A `UrlQueryCodec<Q>` converts between the query object and the parameters. `encode` leaves out defaults, and `decode` falls back to defaults for a missing or invalid value, so a hand-edited link never breaks the screen. For Items, `/home?q=lamp&status=active` maps to `ItemQuery(search: 'lamp', status: 'active')`, and an unknown `status` reads as all. The router decodes `state.uri.queryParameters` and passes the query to `ItemsScreen`; the screen writes a change with `locationWith(path, params)`.

Which call writes the URL depends on the route:

- A shell tab (Items on `/home`) uses `go`. It keeps the tab's page and the search field's focus and adds no history entry, so Back does not step through keystrokes.
- A pushed route uses `replace`, because `go` would replace the whole stack and drop Home from beneath it.

The screen skips the write when the new query equals the current one. `AppSearchBar` reports its initial value once on mount, and without the check that would rewrite the URL to itself. [URL query codec](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/navigation/url_query.dart) · [Item query](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/domain/item.dart) · [Codec test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/core/navigation/url_query_test.dart)

## Route tree

| Route | Screen | Access |
| --- | --- | --- |
| `/home` | Items list in the first shell branch; query filters from the URL | Public |
| `/settings` | Theme, language and optional sign-in/out in the second branch; the dev switches in mock mode | Public |
| `/login` | Demo sign-in | Redirects home when auth capability is off |
| `/items/new` | Item form over the shell | `items.write` |
| `/items/:id` | Item detail, a routed page over the shell | Public |
| `/items/:id/edit` | Loads the item, then the edit form | `items.write` |
| `/forbidden` | Permission denial | Target of the policy redirect |
| `/` | Redirect | Goes to `/home` |
| anything else | The not-found page | See [[flutter-bedrock - Deep Links and Notifications#Not found]] |

`/items/new` sits above `/items/:id` in both the router and the policy table, because the first match wins. Generated features add their GoRoutes and policy entries above the `bedrock:anchor` lines. The initial location is `/home`; this explains why enabling auth does not make the whole app private. [Routes](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/routes.dart) · [Router](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/app_router.dart)

## Route policy

`route_policy.dart` holds one table of every route a user can be sent to. The first matching entry wins; a pattern matches one non-empty segment per `:name`.

| Field | Meaning |
| --- | --- |
| `permission` | Permission required to open the route; implies sign-in. Without it the user goes to `/forbidden` |
| `signedIn` | Requires sign-in, no specific permission |
| `returnable` | May be the `from` target that sign-in returns to (default true) |
| `shellTab` | A bottom-nav tab, opened with `go`. Other routes are pushed over Home |

The shipped entries are `/home` and `/settings` (tabs), `/items/new` and `/items/:id/edit` (permission `items.write`) and `/items/:id` (public). One table serves four readers: the redirect, `safeReturnPath`, the login return and the notification-tap router, which accepts only a path that has an entry.

`bedrockRedirect({location, authEnabled, signedIn, permissions, sessionExpired})` takes a `Uri` and decides:

- Nothing is checked when auth is off, or when no entry matches the path.
- When `sessionExpired` is true and the path is not `/login`, every page, public ones included, goes to `/login?from=<location>` until the login screen acknowledges the notice. The reason and its handling are in [[flutter-bedrock - Auth and Security#Session expired and the return path]].
- A signed-out user opening a route that requires auth goes to `/login?from=<location>`; a signed-in user missing the permission goes to `/forbidden`.

`safeReturnPath` accepts a return target only if it is an internal path (no scheme, no host, not starting with `//`) whose entry is `returnable`; the query is kept. Anything else goes Home. After sign-in the login screen `go`es to a tab target. For any other route it `go`es Home first and pushes the target, so Back has somewhere to land. The mock backend still enforces writes, so hiding and route checks are not authorization. [Policy](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/route_policy.dart) · [Login screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/auth/presentation/screens/login_screen.dart) · [Mock backend](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart) · [Policy tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/app/router/route_policy_test.dart) · [Session expiry test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/app/router/session_expiry_test.dart)

## Shell and back navigation

The two `StatefulShellBranch` navigators keep Home and Settings alive across tab switches. `MainShell` uses the shared bottom navigation control, bumps a per-branch re-entry tick (`tabReentryProvider`) and calls `goBranch`; tapping the current branch returns to its initial location. Forms and detail pages pushed above the shell cover its bar. `AppDoubleBackToExit` and `PushBackRouteObserver` supply the mobile back behavior, while `ShellBranchContainer` handles branch presentation. [Main shell](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/shell/main_shell.dart) · [Branch container](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/shell/shell_branch_container.dart) · [Back controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/navigation/push_back_controller.dart)

## Routed detail and leaving a page

Item detail is its own route (`/items/:id`), pushed from a list row and reachable by link. Because a link can open it with nothing beneath it, every page that can be linked to follows two rules:

- `AppScaffold(onBack: () => context.go(Routes.home))` adds an app-bar back button only when the route cannot pop.
- It leaves with `context.popOrGoHome()`, which pops when a page is beneath and goes Home otherwise. Delete, save and Discard all use it.

The mechanics and the platform back caveats are in [[flutter-bedrock - Deep Links and Notifications#Deep-linked pages and popOrGoHome]]. [Navigation extension](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/navigation.dart) · [Item detail](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_detail_screen.dart)

## Unsaved changes

A form wraps itself in `AppUnsavedChangesGuard(dirty:, busy:)`, which covers the app-bar back button, Android back and the iOS swipe-back. The Items form computes `dirty` by comparing the current values with the initial ones, so editing and then undoing is clean. While `busy` (saving), leaving is blocked without a prompt. When `dirty`, a leave attempt shows a confirm dialog with a destructive Discard; Discard calls `onDiscard` (`popOrGoHome` in Items), and the close button keeps editing.

Limit: a `context.go()` that replaces the whole stack (an incoming deep link, a sign-out redirect) is not intercepted. A product that needs that guards with `GoRoute.onExit`. [Guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/forms/app_unsaved_changes_guard.dart) · [Item form](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_form_screen.dart)

For a real product, I replace routes and policy entries with its features, then decide which screens are public and which backend permissions each action needs. The server stays the authority. I test the router with signed-out, allowed and denied sessions.

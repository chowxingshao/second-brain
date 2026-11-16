---
created: 2026-11-16
tags: [flutter-bedrock, flutter, riverpod, routing]
---

# flutter-bedrock - State and Routing

I separate app state, service ownership and navigation. GetIt holds long-lived infrastructure; Riverpod exposes it and owns reactive UI state; GoRouter owns addresses and navigation stacks. This keeps widgets overridable in tests without turning the service locator into a widget dependency. [Provider bridge](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/providers.dart) · [Router](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/app_router.dart)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - Localization and Formatting]].

## Where state lives

| State | Owner | Lifetime/behavior |
| --- | --- | --- |
| Config and service instances | `Env` + GetIt | Built once in bootstrap; provider bridge exposes services |
| Current session token/status | `SessionManager` | In memory plus token in secure storage; notifies GoRouter on status change |
| Items query, page, list, loading/error | `ItemsController` Riverpod notifier | Refreshes and rejects stale async responses with a generation counter |
| App theme mode | `ThemeModeController` | Persists system/light/dark choice in preferences |
| App locale | generated `LocaleController` | Persists explicit language or `null` to follow device |
| Selected shell tab/history | GoRouter `StatefulShellRoute` | Each branch retains its own navigator state |
| Catalog appearance controls | Catalog widget local state | Separate from application preferences and services |

The Items controller initializes in loading state and schedules its first fetch. Search/status replace the query at page 1; `loadNextPage` appends and deduplicates by ID; refresh repeats current filters at page 1. A generation counter prevents an older search response overwriting a newer one, and dispose invalidates an in-flight result. The screen separately renders loading, retry/error, empty, item list and More states. [Controller](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/controllers/items_controller.dart) · [Screen](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/items_screen.dart)

## Route tree

| Route | Current screen | Access |
| --- | --- | --- |
| `/home` | Items list in first shell branch | Public even with demo auth |
| `/settings` | Theme, language and optional sign-in/out in second branch | Public |
| `/login` | Demo sign-in | Redirects home when auth capability is off |
| `/items/new` | Item form over the shell | Login and `items.write` required when auth is on |
| `/items/:id/edit` | Loads item, then edit form | Same write guard |
| `/forbidden` | Permission denial | Used by guard |
| `/` | Redirect | Goes to `/home` |

`routes.dart` also declares forgot-password, OTP, reset-password and example constants, but `app_router.dart` does not register those screens. Treat them as future placeholders, not working flows. The initial destination is `/home`; this explains why enabling auth does not make the whole app private. [Routes](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/routes.dart) · [Router](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/app_router.dart)

## Shell and back navigation

The two `StatefulShellBranch` navigators keep Home and Settings alive across tab switches. `MainShell` uses the shared bottom navigation control, records branch re-entry and calls `goBranch`; tapping the current branch returns to its initial location. Forms pushed above the shell cover its bar. `AppDoubleBackToExit` and `PushBackRouteObserver` supply the mobile back behavior, while `ShellBranchContainer` handles branch presentation. [Main shell](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/shell/main_shell.dart) · [Branch container](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/shell/shell_branch_container.dart) · [Back controller](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/navigation/push_back_controller.dart)

## Auth guard and return path

`bedrockRedirect` guards only create/edit routes when auth is enabled. Anonymous writers go to `/login?from=...`; signed-in users without `items.write` go to `/forbidden`. `safeReturnPath` allows only known internal destinations, so the query parameter cannot redirect to an arbitrary external address. After successful login, the login screen navigates to that safe destination; for an Items edit route it establishes `/home` first and pushes the edit screen above the shell. The mock backend still enforces writes, so UI hiding and route checks are not authorization. [Guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/route_guards.dart) · [Login screen](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/auth/presentation/screens/login_screen.dart) · [Mock backend](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_backend.dart)

For a real product, I replace routes and navigation registration with its features, then decide which screens are public and which backend permissions each action needs. Keep the server as authority and test the router with signed-out, allowed and denied sessions. [Route guard tests](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/app/router/route_guards_test.dart)

---
created: 2026-11-16
tags: [flutter-bedrock, flutter, example-feature, mocks]
---

# flutter-bedrock - Example Feature and Mocks

Items is the removable reference feature. It is a complete vertical slice rather than a static sample screen: a domain contract, a `BaseApi` adapter, an optional local cache, a paged list controller with URL filters, shared controls, a form, routed detail and edit pages, a delete action, a mock backend and tests. I use its boundaries as the pattern for a first real feature, then remove its product-specific names and fixtures. [Items domain](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/domain/item.dart) · [Items screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/items_screen.dart) · [Mock backend](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Offline and Local Database]] · [[flutter-bedrock - Resilience and Connectivity]] · [[flutter-bedrock - App Gates and Product Services]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Testing]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## What the feature models

`Item` has a string ID, name, description, an `active` or `archived` status and UTC created/updated timestamps. `ItemDraft` holds the editable fields. `ItemQuery` carries a search term and an optional status; page and page size are arguments to `list`, not part of the query. `ItemRepository` defines list, get, create, update and delete, each as a `FutureResult`. These are feature domain types, not generated API models. [Domain source](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/domain/item.dart)

`ItemQuery` also owns its URL form: `?q=lamp&status=active` on `/home`, through a `UrlQueryCodec`. The list screen reads the query from the URL and a filter change rewrites the URL. The mechanism is in [[flutter-bedrock - State and Routing#Filters in the URL]].

| User action | Path through the template | Result shown |
| --- | --- | --- |
| Open Home | `ItemsController` (a `PagedListController`) loads page 1 for the URL's query | Loading, list, empty state or error with retry |
| Search or filter | The screen sets the URL; the provider family builds a controller for the new query | The old query's response can never reach the new list |
| Pull to refresh, Retry | `refresh()` goes to the network | New rows; if saved rows were showing and the refresh fails, they stay with the saved-data banner |
| More | `loadMore()` appends the next page and drops duplicate IDs | Appended rows, or the rows plus an inline error with retry |
| New item | Button shown while the remote-config key `items_create_enabled` is true; pushes `/items/new` | The form; on success the route closes and the list refetches |
| Open, Edit | Row pushes `/items/:id`; Edit pushes `/items/:id/edit` | Detail from `itemProvider`; edit form after the item loads |
| Delete | Detail asks for confirmation, the repository deletes | Back to the list on success; a snackbar on failure |

[Controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/controllers/items_controller.dart) · [List screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/items_screen.dart) · [Form](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_form_screen.dart) · [Detail](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_detail_screen.dart) · [Config key](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/config/items_config.dart)

Two small service hooks sit in the feature. A successful create logs the `item_created` analytics event (with the status) and records a significant event for the review prompt; both are no-ops while their flags are off. The New item button follows the remote-config key. The services are in [[flutter-bedrock - App Gates and Product Services]]; the Settings switch that flips the key is described under [[#Dev switches in mock mode]].

## Paging, search and stale requests

`ItemsController` supplies `fetchPage` and `idOf`; the base class does the rest. One controller exists per `ItemQuery`, in an auto-dispose provider family, so a slow response for an old filter lands on a controller nobody watches. `retry` is turned off on the provider because `RetryInterceptor` already retries the request and the screen offers a Retry button. [[flutter-bedrock - State and Routing#Lists: PagedListController]] has the full list behaviour.

`AppSearchBar` debounces: it calls `onChanged` with the trimmed term 300 ms after the user stops typing, so the controller sees one request per pause. The screen then uses `context.go`, which keeps the tab and the field's focus and adds no history entry, so Back does not step through keystrokes. A product with a remote search API should still decide on request cancellation and test it.

## Cached reads

With `ENABLE_DATABASE` on, `itemsRepositoryProvider` wraps the API in `CachedItemRepository`; with it off the plain `ItemRepositoryImpl` is used. The flag defaults are in [[flutter-bedrock - Optional Capabilities#Flags]]; the cache itself is in [[flutter-bedrock - Offline and Local Database]]. What the screens do with it:

- **List.** A cached page 1 that is not expired shows at once. If it is stale, a refresh runs behind it, and its result replaces the page only if nothing else (load more, refresh, rebuild) changed the list in the meantime. Items are fresh for 1 minute and usable for 7 days.
- **Failed refresh.** A failed pull-to-refresh, Retry or background refresh keeps the saved rows and shows `AppSavedDataBanner` ("Showing saved data from {time}" with Retry) instead of replacing them with an error screen. The banner appears only while the data cannot be refreshed: the refresh failed or the device is offline.
- **Detail.** `itemProvider` is a stream that follows the stored row, so the screen updates when the fetch writes it. The detail screen uses the same banner.
- **Writes** stay online. A successful create, update or delete updates the rows and forgets cached pages, and the screen invalidates `itemsListProvider`.

[Cached repository](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/data/cached_item_repository.dart) · [Banner](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/feedback/app_saved_data_banner.dart)

## Request and mapping details

The data adapter calls `/items` for list and create and `/items/{encodedId}` for get, update and delete. List sends `search`, `status` (only when set), `page` and `pageSize`. It maps JSON into domain dates and refuses an unknown status rather than mislabelling it. Delete expects an empty body and uses a void parser. Presentation never imports Dio or a generated transport model. [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/data/item_repository_impl.dart) · [BaseApi](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/network/base_api.dart)

## In-process backend

`bootstrap` builds `MockBackend(requireAuth: env.capabilities.auth)` and a `MockDioAdapter` around it only when `API_MODE=mock`, and registers both in GetIt so Settings can reach them. The adapter implements Dio's `HttpClientAdapter`, so the real `BaseApi` and interceptor stack still run but no socket opens. Production rejects mock mode. The backend keeps three fixtures in memory (Desk lamp, Notebook, Travel mug) and starts again from them on restart. This is a sample contract, not a pagination or account convention to copy. [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/bootstrap.dart) · [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_dio_adapter.dart) · [Backend](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart) · [API and mocks guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/api-and-mocks.md)

### Routes

These are all the routes `MockBackend.handle` answers. Checks run in this order: the two public routes, login, refresh, then the session routes, then the Items routes.

| Method and path | Auth | Answer |
| --- | --- | --- |
| `GET /app/config` | Public, answered before any token check | 200 with the remote-config map (default `items_create_enabled: true`) |
| `GET /app/version-policy` | Public, same | 200 with `minimumVersion`, `recommendedVersion`, `maintenance`; chosen by `GateScenario` |
| `POST /auth/login` | None | 200 `{token, refreshToken, user}` for one of two demo accounts (admin with `items.read` and `items.write`, viewer with `items.read`) and the demo password; otherwise 401 `INVALID_CREDENTIALS` |
| `POST /auth/refresh` | None (the refresh token is in the body) | 200 with a new token pair; 401 `REFRESH_INVALID` if the token is malformed, already used, older than its lifetime or revoked |
| `GET /auth/me` | Live access token | 200 with the user; 401 `SESSION_EXPIRED` |
| `POST /auth/logout` | Live access token | 204; 401 `SESSION_EXPIRED` |
| `GET /items` | Public (see below) | 200 `{items, total, page, pageSize}` |
| `GET /items/{id}` | Public | 200 the item; 404 `NOT_FOUND` |
| `POST /items` | Writer when auth is on | 201 the created item |
| `PUT /items/{id}` | Writer when auth is on | 200 the updated item; 404 `NOT_FOUND` |
| `DELETE /items/{id}` | Writer when auth is on | 204; 404 `NOT_FOUND` |

Everything else is 404 `NOT_FOUND`: other paths, an Items path with more than one id segment, or a known route with the wrong method on a non-Items path. An Items path with a known id and an unsupported method gets 405 `METHOD_NOT_ALLOWED`. The two public routes answer before the token is read, so a dead token never blocks the gate check or the config fetch.

| Mock rule | Behaviour |
| --- | --- |
| List | Case-insensitive trimmed name search, `status` filter, stable sort by created date then ID, 1-based page, default size 20, maximum 100 |
| Bad list input | 422 `INVALID_PAGE` (page below 1, size below 1 or above 100, not a number) or `INVALID_STATUS` |
| Draft validation | Trimmed name 1–120 characters; description at most 2000; status active or archived. A failure is 422 `VALIDATION_ERROR` with `details.fields` (`INVALID_NAME`, `INVALID_DESCRIPTION`, `INVALID_STATUS`) |
| Duplicate name | Case-insensitive, 409 `ITEM_EXISTS` (an update ignores the item's own name) |
| Auth on | Reads stay public, except that a request carrying a dead bearer token gets 401 `SESSION_EXPIRED` even on a read, so the app refreshes. A write with no live session is 401 `UNAUTHORIZED`; a viewer's write is 403 `FORBIDDEN`. These checks run before routing, so they also apply to unknown write paths |
| Auth off | `requireAuth` is false: no token is checked on Items routes |

### Demo tokens

Tokens are self-describing strings (`<account>.<a or r>.<issued millis>.<serial>`), so a session stored on the device still works after an app restart even though the backend lives in memory. The access token lives 2 minutes and the refresh token 7 days (`MockBackend` constructor defaults; bootstrap does not override them), measured with an injectable clock. A refresh token works once: the backend remembers used ones. Used-token tracking and revocation are per process and reset on restart. Never copy this into a real backend. The 2 minute access lifetime is what makes the 401, refresh and retry path easy to see; it is described in [[flutter-bedrock - Auth and Security]].

### Transport scenarios

`MockScenario` is `normal`, `unauthorized`, `forbidden`, `serverError` or `offline`, set on the adapter together with a latency.

- `unauthorized`, `forbidden` and `serverError` answer 401, 403 and 500 with the body `DEMO_FAILURE`, before the backend sees the request.
- `offline` throws a connection error, as if the host were unreachable.
- The adapter checks cancellation before and during the delay, so cancelling a delayed write does not mutate the fixtures.

The catalog's "API scenarios" page builds its own adapter and backend, lists every `MockScenario` value in a dropdown and has a latency slider, so it never alters the app's store. The main app flips `offline` from Settings (next section). [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_dio_adapter.dart) · [Catalog scenario](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/api_scenario_example.dart) · [Transport tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/demo/mock_dio_adapter_test.dart) · [Backend tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/demo/mock_backend_test.dart)

### Dev switches in mock mode

Settings shows "Dev:" controls only when the mock backend is registered. Each exercises a mock behaviour above:

- **Expire access token** and **expire whole session** (signed in, auth on) call `expireAccessTokens` and `expireAllSessions`, which revoke every token issued so far by serial; the first leaves refresh tokens valid.
- **Simulate app gate** sets `GateScenario` (`normal`, `updateAvailable`, `forceUpdate`, `maintenance`), which `/app/version-policy` answers.
- **Simulate unreachable backend** flips the adapter to `MockScenario.offline`.
- **Remote config hides New item** edits the map `/app/config` returns and forces a refresh.

Which of them appear depends on the flags; the gates, config and reachability details are in [[flutter-bedrock - App Gates and Product Services#Settings dev switches in mock mode]] and [[flutter-bedrock - Resilience and Connectivity]]. `MockBackend.reset()` restores the fixtures, the gate scenario and the remote config. [Settings](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/screens/settings_screen.dart) · [Mock providers](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend_provider.dart) · [Remote-config source](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_remote_config_source.dart)

## How I replace it

Generate the first real feature, define its domain contract, wire a real repository to the shared transport, add routes, navigation, localized labels and tests, then remove Items: `lib/features/items`, `test/features/items`, its route and shell entry, the demo handlers and fixtures, and the OpenAPI sample paths and models. Replace the shell's initial destination and the demo permissions as needed. Do not delete infrastructure tests merely because they use Item-like sample names. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md)

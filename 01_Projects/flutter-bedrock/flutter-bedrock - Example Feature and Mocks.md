---
created: 2026-11-16
tags: [flutter-bedrock, flutter, example-feature, mocks]
---

# flutter-bedrock - Example Feature and Mocks

Items is the removable reference feature. It is important because it demonstrates a complete vertical slice rather than a static sample screen: a domain contract, a `BaseApi` adapter, Riverpod query state, shared controls, forms, detail/delete actions, mock HTTP behavior and transport/widget tests. I use its boundaries as the pattern for a first real feature, then remove its product-specific names and fixtures. [Items domain](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/domain/item.dart) · [Items screen](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/items_screen.dart) · [Mock backend](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_backend.dart)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - State and Routing]].

## What the feature models

`Item` has string ID, name, description, active/archived status and UTC created/updated timestamps. `ItemDraft` holds editable fields. `ItemQuery` carries search, optional status, 1-based page and page size; `ItemPage` carries rows plus total/page/pageSize. `ItemRepository` defines list/get/create/update/delete, each as `FutureResult`. These are feature domain types, not generated API models. [Domain source](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/domain/item.dart)

| User action | Path through the template | Result shown |
| --- | --- | --- |
| Open Home | `ItemsController` asks repository for page 1 | Loading, list, empty or retry/error |
| Search/filter | Controller replaces query and starts page 1 | New result supersedes stale requests |
| More | Controller loads next page and deduplicates IDs | Appended list or retained list plus error |
| Create/edit | Form validates, repository posts/puts, controller refreshes | Route closes on success; inline/server error on failure |
| Delete | Detail asks confirmation, repository deletes | Returns to list on success; snackbar on failure |

[Controller](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/controllers/items_controller.dart) · [Form](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/item_form_screen.dart) · [Detail](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/item_detail_screen.dart)

## Request and mapping details

The data adapter calls `/items` for list/create, `/items/{encodedId}` for get/update/delete, sends query parameters from `ItemQuery`, and maps JSON into domain dates/status. It refuses an unknown item status rather than silently mislabeling it. A delete expects a 204/empty response and uses a void parser. Presentation never imports Dio or a generated transport model. [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/data/item_repository_impl.dart) · [BaseApi](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/network/base_api.dart)

The controller uses a generation number so a slow old search cannot replace a newer query. It does not debounce search in `ItemsScreen`: every `AppSearchBar` change asks the controller for a new list. That is acceptable for the in-process demo, but a product with a remote API should choose a debounce/cancellation policy and test it. [Items screen](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/screens/items_screen.dart) · [Controller](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/presentation/controllers/items_controller.dart)

## In-process backend contract

`bootstrap` injects `MockDioAdapter(MockBackend(...))` only when `API_MODE=mock`. The adapter implements Dio's `HttpClientAdapter`, so the real BaseApi/interceptor stack still runs but no network socket opens. The backend holds three starting fixtures in memory and resets on restart. It offers list/search/status/page, get, create, update, delete and optional demo auth. This is a sample contract, not a universal pagination or account convention. [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart) · [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_dio_adapter.dart) · [Backend](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_backend.dart)

| Mock rule | Behavior |
| --- | --- |
| List | Case-insensitive trimmed name search, status filter, stable date/ID sort, 1-based page, default size 20, max size 100 |
| Draft validation | Trimmed name 1–120 characters; description at most 2000; status active or archived |
| Duplicate name | Case-insensitive conflict, HTTP 409 `ITEM_EXISTS` |
| Invalid input/page | HTTP 422 with code and `details.fields` when applicable |
| Missing record | HTTP 404; delete returns 204 |
| Optional auth | Reads stay public; writes require a mock writer token when auth is enabled |

The mock adapter has configurable latency and 401/403/500 scenarios for the catalog API page. It checks cancellation before a delayed request reaches `MockBackend`, so canceling a write does not mutate fixtures. The catalog uses an independent adapter; it does not alter the main demo store. [Adapter](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/demo/mock_dio_adapter.dart) · [Catalog scenario](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/api_scenario_example.dart) · [Transport tests](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/demo/mock_dio_adapter_test.dart)

## How I replace it

Generate the first real feature, define its domain contract, wire a real repository to the shared transport, add route/navigation/localized labels and tests, then remove Items, its tests, demo handlers/fixtures and OpenAPI sample paths/models. Replace the shell's initial destination and demo permissions as needed. Do not delete infrastructure tests merely because they use Item-like sample names. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

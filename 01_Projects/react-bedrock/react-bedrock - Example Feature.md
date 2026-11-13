---
created: 2026-11-13
tags: [react-bedrock, frontend, react, feature]
---

# react-bedrock - Example Feature

A walkthrough of "Items", the reference feature in `src/features/example`.
It shows every pattern of the template end to end: list, detail, create,
edit and delete. Copy it, or generate the same shape with
`pnpm gen feature`. The general feature rules are in
[[react-bedrock - Architecture]].

Related: [[react-bedrock]] · [[react-bedrock - Architecture]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - Forms and Validation]] · [[react-bedrock - State and Routing]] · [[react-bedrock - Tooling and Generators]] · [[react-bedrock - Starting a New Project]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## What it is

A small catalogue of items with a name, description, status, price and
quantity. It exists to be read and then deleted. Its folder is named
`example`; its data, routes, namespace and permissions are named `items`.

## The path of a request

```
/items  (router.tsx, lazy)
  → app/routes/items/list.tsx        RequirePermission + <ItemsListPage />
    → components/items-list-page.tsx  URL state, toolbar, table
      → hooks/use-items.ts            useQuery(itemListQuery(params))
        → api/item-queries.ts         queryOptions: key + queryFn + signal
          → api/items-api.ts          http.get + itemListSchema.parse
            → core/api http          interceptors, AppError
              → mocks/handlers/items.ts   MSW (when mocks are on)
```

The response comes back through the same chain: validated by Zod, cached
under its query key, rendered through `QueryState`.

## Files

### `api/`

| File | Job |
| --- | --- |
| `items-api.ts` | `itemsApi`: functions that call `http` and validate each response with a Zod schema |
| `item-keys.ts` | `itemKeys`: the query key factory (`all`, `lists()`, `list(params)`, `details()`, `detail(id)`) |
| `item-queries.ts` | `itemListQuery(params)` and `itemDetailQuery(id)` as `queryOptions`. The list keeps the previous page on screen while the next loads |

### `hooks/`

| File | Job |
| --- | --- |
| `use-items.ts` | `useItems(params)`, the list query |
| `use-item.ts` | `useItem(id)`, the detail query |
| `use-item-mutations.ts` | `useCreateItem`, `useUpdateItem(id)`, `useDeleteItem` |
| `use-row-focus.ts` | Moves focus to a sensible place after a row is deleted |

### `schemas/` and `types/`

| File | Job |
| --- | --- |
| `schemas/item.ts` | `itemSchema` and `itemListSchema` for responses; `itemFormSchema` and `ITEM_FORM_DEFAULTS` for the form |
| `types/item.ts` | `Item`, `ItemList`, `ItemListParams`, `ItemStatus`, `ITEM_STATUSES`, `ITEM_SORT_FIELDS` |

Form limits: name 2 to 80 characters, description up to 500, price and
quantity from 0 to 1,000,000, quantity an integer.

### `components/`

| File | Job |
| --- | --- |
| `items-list-page.tsx` | The list page: URL state, search, filter, pagination |
| `items-toolbar.tsx` | Search box and status filter |
| `items-table.tsx` | `DataTable` columns |
| `item-detail-page.tsx`, `item-details.tsx` | The detail page and its body |
| `item-create-page.tsx`, `item-edit-page.tsx` | Pages around the shared form |
| `item-form.tsx` | The reference form |
| `delete-item-button.tsx` | Confirm, optimistic delete, spinner |
| `export-items-button.tsx` | CSV export behind the `itemsExport` flag |
| `item-status-badge.tsx` | Status as a `Badge` |
| `item-not-found.tsx` | The 404 state for a missing item |

### `index.ts`

The public API. It exports the schemas, types, keys, queries, `itemsApi`,
the hooks and the four page components. Nothing else in the app may import
from inside the folder.

## Outside the feature folder

| Place | What |
| --- | --- |
| `src/app/routes/items/` | `list.tsx`, `detail.tsx`, `create.tsx`, `edit.tsx`: thin route modules |
| `src/app/router.tsx` | Four lazy routes with translated titles |
| `src/app/navigation.ts` | The sidebar entry, requiring `items.read` |
| `src/config/paths.ts` | `paths.items.list`, `.create`, `.detail(id)`, `.edit(id)` |
| `src/config/permissions.ts` | `items.read`, `items.create`, `items.update`, `items.delete` |
| `src/config/features.ts` | The `itemsExport` flag |
| `src/locales/<locale>/items.json` | The `items` namespace |
| `src/mocks/handlers/items.ts`, `src/mocks/fixtures/items.ts` | The mock API and its data |
| `openapi/openapi.yaml` | The `items` tag, paths and schemas |
| `e2e/items.spec.ts` | The end-to-end flows |

A route module is three lines of substance:

```tsx
export function Component() {
  return (
    <RequirePermission permission="items.create">
      <ItemCreatePage />
    </RequirePermission>
  );
}
```

## Patterns it demonstrates

### List with URL state

- Search, status filter, sort, page and page size live in the URL through
  `useUrlState` and `usePagination`.
- The search box writes to the URL once typing pauses, and resets the page
  in the same write.
- A page past the end moves to the last page that exists.

### Mutations

- Create and update seed the detail cache with the returned item and
  invalidate `itemKeys.lists()`.
- Delete is optimistic. It cancels list fetches, removes the item from
  every cached list, puts the lists back if the server refuses, and
  refetches when settled.
- An open detail page is only marked stale after its item is deleted, not
  refetched, because a refetch would be a 404.

Two known limits of the optimistic delete, documented in the repo:

- With two deletes in flight, a refused earlier delete restores lists that
  still hold the row deleted later. That row reappears briefly until the
  later delete settles.
- After a delete from the detail page, Browser Back can show the deleted
  item for one round trip, until the refetch returns 404.

### Focus after delete

`useRowFocus` puts focus on the next row's link, else the previous row's,
else the page title, or back on the delete button if the server refused.
It uses `focusIfLost()`, which moves focus only when nothing has it.

### The form

Covered in [[react-bedrock - Forms and Validation]]: Zod schema, server
field errors, the silent mutation, the unsaved-changes guard.

### Permissions

- Each route is wrapped in `<RequirePermission>`.
- Buttons are wrapped in `<Can>`.
- The mock handlers check the same permissions with `forbiddenUnless`, so
  the viewer account gets a real 403 from the mock API.

## The mock API

`src/mocks/handlers/items.ts` implements five endpoints with a small
artificial delay:

| Method and path | Permission |
| --- | --- |
| `GET /items` | `items.read` |
| `GET /items/:itemId` | `items.read` |
| `POST /items` | `items.create` |
| `PATCH /items/:itemId` | `items.update` |
| `DELETE /items/:itemId` | `items.delete` |

Delete can answer 409 with code `ITEM_LOCKED`, which exercises the
optimistic rollback and the `errors:codes.ITEM_LOCKED` translation.

### Why handlers deep-import `schemas/` and `types/`

The test setup loads every mock handler. The feature's index also exports
its pages, so importing the index from a handler would load the whole UI
into every test file, and a test could no longer `vi.mock` a module the UI
uses. ESLint allows the deep import under `src/mocks` only, and only for
those two folders.

## Tests

Tests sit beside the code: the API service, the schema, the mutations, the
form, the table, each page, the delete and export buttons, and the mock
handlers. `src/app/router.test.tsx` covers the flow from the sidebar to an
item on the real route tree. `e2e/items.spec.ts` covers search, filter,
create, edit, delete, rollback, focus and read-only users.

## What the generator reproduces

`pnpm gen feature <plural> <singular> y` creates the same layout as a
read-only list: types, a Zod schema, an API service, query keys, a hook, a
list page with a test, an index, a locale file per language and a mock
handlers file. With `y` it adds a route, a path and a sidebar link.

It does not generate detail, create, edit or delete. Copy those from
Items. See [[react-bedrock - Tooling and Generators]].

## Removing it

Generate your own first feature before deleting Items, so a working
example remains. The full list of files, registrations and tests to change
is step 6 of [[react-bedrock - Starting a New Project]].

## Open questions

- The folder is `example` while everything else is `items`. Generated
  features use one name throughout, so the reference is the odd one out.
- The generator stops at a read-only list. A second template for the write
  pages would remove most of the copying.
- The two optimistic-delete limits are accepted in the reference. A real
  feature with frequent deletes should serialise them.

## Source docs

- `react-bedrock/docs/architecture.md` — "Features"
- `react-bedrock/docs/data-fetching.md` — keys, mutations, the delete
  limits
- `react-bedrock/src/features/example/`, `src/app/routes/items/`
- `react-bedrock/src/mocks/handlers/items.ts`
- `react-bedrock/e2e/items.spec.ts`

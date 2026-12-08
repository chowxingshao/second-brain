---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/bd9892527ac34fec2ee73624d955c3e005bcbc51/docs/list-screens.md
---

> [!info] Mirrored from [docs/list-screens.md](https://github.com/greenstem-web/cloudverification-web/blob/bd9892527ac34fec2ee73624d955c3e005bcbc51/docs/list-screens.md) at `bd98925`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# List screens

Every list screen has the same parts: a search box, a Cards/Table switch, server-side paging and (in the table) server-side sorting. Applications (`src/features/applications`) is the reference.

## State

| What                          | Where                                               | How                                                         |
| ----------------------------- | --------------------------------------------------- | ----------------------------------------------------------- |
| Search, sort, page, page size | The tab's URL: `?q=&sort=&dir=desc&page=&pageSize=` | `useListParams()` (`src/hooks/use-list-params.ts`)          |
| The screen's filters          | The tab's URL, e.g. `?status=Active&expiring=true`  | `useListFilters(SHAPE)` (`src/hooks/use-list-filters.ts`)   |
| Cards or table                | Local storage, per user and screen                  | `useViewMode('<portal>.<screen>', 'cards' \| 'table')`      |
| The records                   | TanStack Query                                      | the feature's `useXxx(list.query)`, with `keepPreviousData` |

`list.query` is the API's `PagedQueryDto` (`Page`, `PageSize`, `Search`, `SortBy`, `SortAscending`): pass it straight to the generated `…GetPaged` function. A new search or sort goes back to page 1.

Records default to cards and logs to the table (spec §2). Phones always get cards, and the switch is hidden there.

## Parts

- `PageHeader`'s `toolbar`, filled with `ListToolbar` (`src/components/layout/list-toolbar.tsx`): `search`, `filters`, `chips` (filters set only from links, such as Devices' "Used by") and `view` (the `ViewToggle`), plus `activeCount` and `onClearAll`. From `lg` they sit in one row; below it the filters fold into a bottom sheet behind a Filters button that shows how many are active, with Clear all and Done (changes apply live). Search is not a filter: it isn't counted and Clear all leaves it; a date range counts as one. Give `SearchInput` `className="w-full"` and filter controls `w-full lg:w-*`. Pass `inline` to `PageHeader` when the list has search and at most one filter (in that portal): from `lg` the toolbar then sits on the title row. The toolbar stays in view while the list scrolls (docs/workspace.md, "The page header"). A record's section `TabsList` goes in `toolbar` too, with the `Tabs` root wrapping the page.
- `SearchInput`: debounced (`SEARCH_DEBOUNCE_MS`), Enter searches at once, × clears.
- `ViewToggle`: the Cards/Table radio group.
- `DataTable` with `sorting` and `pagination`: column ids are the API's property names (`applicationName`), which the API sorts on.
- Cards: a `<ul aria-label>` of `Card`s, followed by `PaginationBar` (the same pager the table uses).
- `QueryState`: loading (a table or card skeleton), empty (say whether a search found nothing or there is nothing yet), error, data.

## Filters

A screen declares its filters as a module-level Zod shape and reads them with `useListFilters(SHAPE)`; setting one goes back to page 1. `useListFilters` also returns `clearFilters()`, which puts every field of the shape back to its default (the Filters sheet's Clear all); the page counts its active filters for `ListToolbar`'s `activeCount`. It turns them into `Filters` on the query:

```ts
const query = useMemo(
  () => ({ ...list.query, Filters: [{ field: 'Status', value: filters.status ?? '' }] }),
  [list.query, filters.status],
);
```

The API applies only the fields its repository whitelists (`ApplyDynamicFilters(...Allow(x => x.Status))`) and skips the rest without an error, so check the repository before filtering on a new field. The mock pager mirrors this through `pageOf(..., { filterIn })`. An empty value is skipped too, so "All" is just `''`. Dates go as `yyyy-MM-dd`.

A filter the API applies through a join (a device's or a user's `CompanyCode`) is read by the repository itself (`FilterEntryExtensions.EqValue`); the mock pager mirrors it with `filterValue(url, field)` in `src/mocks/handlers/envelope.ts`.

### Date ranges

Logs filter on a date column through the API's `FromDate` and `ToDate` (inclusive). The screen keeps the days in the URL as `from` and `to` (`yyyy-MM-dd`, in its `useListFilters` shape), shows them with `DateRangeFilter` (`src/components/ui/date-range-filter.tsx`) and sends `dateRangeQuery(from, to)` (`src/lib/date-range.ts`), which makes `ToDate` the last second of its day. The mocks apply the range with `inDateRange(url, records, field)` before `pageOf`, and log handlers sort newest first by default with `newestFirst(url, field)`, as the API's log repositories do.

## Selection and bulk actions

A list whose records take actions in bulk (Devices) adds a selection:

- `useRowSelection(visibleIds)` (`src/hooks/use-row-selection.ts`) holds the selected ids of the page on screen. Another page, filter or search drops the rest, so an action never touches what the user cannot see.
- The table gets `DataTable`'s `selection` (`state`, `onChange`, `rowLabel`, `allLabel`): a checkbox column comes first, and the header checkbox selects the page. Keep `rowLabel` stable (module level or `useCallback`): a new function each render rebuilds the checkbox column. Cards put a labelled `Checkbox` in each card, and toggle on a click anywhere (`onItemClick`); so do the rows ("Clickable items").
- `SelectionBar` (`role="toolbar"`) shows "N selected", the bulk actions and Clear. It is hidden at 0.
- An action on one record and on a selection is the same call (the API's bulk endpoint), with the same confirmation and a summary toast: what was done, and how many were refused with the first reason.

## Clickable items

A click anywhere on a card or a table row does what its main control does:

| A click                                      | Lists                                                | Same as            |
| -------------------------------------------- | ---------------------------------------------------- | ------------------ |
| Opens the record's tab (`navigate(paths.*)`) | Companies, Subscriptions, Users, Applications, Staff | the name link      |
| Opens the details sheet                      | Audit log, Notifications, Deliveries                 | the details button |
| Toggles selection                            | Devices                                              | the checkbox       |

Mobile sessions has nothing to open, so its cards and rows are not clickable (and get no hover cue).

- Cards: `<Card onItemClick={…}>`. Tables: `DataTable`'s `onRowClick`; with `selection`, a row click toggles the row instead (selection wins).
- `ignoresItemClick` (`src/lib/item-click.ts`) leaves alone a click on a link, button, input, label, checkbox, menu or option inside the item, or on anything marked `data-item-click-ignore`; a click from a portal (a menu, dialog or sheet opened from the item: React bubbles it through the component tree); a click that ends a text selection inside the item; and a click whose default was prevented.
- The item gets no role and no tab stop: its own link, button or checkbox is the keyboard and screen-reader path. Keyboard focus inside the item shows the same cue as hover (docs/design-system.md, "Motion").
- A layout that moves under the pointer moves the target too: Devices' selection bar appears above the list on the first selection, so the rows shift down by its height.

## Pickers

`Combobox` (`src/components/ui/combobox.tsx`) is the searchable single-select. It knows nothing about data: a feature wraps it (e.g. `ApplicationPicker`) with a debounced search query of the first 20 matches, and loads the selected record by code to show its name. Inside a form, put it in `FormControl` like any input.

`ApplicationPicker` takes a `purpose`, because an application with modules (`isParent`) is only a sign-in context: companies subscribe to its modules, and modules are one level deep. `any` (the default, for list filters) offers every application. `parent` (the application form's parent field) leaves out modules. `subscription` (the new-subscription form) leaves out applications with modules. The API enforces the same rules, so the filter only spares the user a refusal. When the chosen parent still holds company subscriptions, the API answers `PARENT_HAS_SUBSCRIPTIONS`, and the application form asks before sending the save again with `moveParentSubscriptions`, which moves them to the new module.

## Images

`ImageUpload` previews and checks a file (`IMAGE_UPLOAD`: the types and the 5 MB limit of the API's `ImageUploadSettings`). The form keeps the file outside React Hook Form. The mutation saves the record first and uploads the image after it, and reports a failed upload separately, so the record is never lost.

## Pages in both portals

The admin features serve the company portal too (Subscriptions, Devices, Users and Notification history). Don't copy a page for the company portal: register the same route module in `src/app/workspace/company-routes.ts` and let the page adapt.

- `usePortal()` (`@/hooks/use-portal`) is the portal the user is in. Company accounts and staff viewing a company are both in `company`.
- Links go through a helper in the feature's `lib/links.ts` that picks `paths.admin.*` or `paths.company.*` (`subscriptionPath(portal, code)`). Add the company path to `src/config/paths.ts` and the company registry.
- In the company portal, hide what belongs to staff: the company picker and the company column (`SubscriptionsTable`'s `showCompany`), pickers of admin-only lists (applications), create actions, edit forms that the API refuses to company tokens, and History (the audit log is admin only). Ignore those filters if they appear in a company-portal URL.
- Remember the view per portal: ``useViewMode(`${portal}.subscriptions`, …)``.
- Never filter by company in the page: the API limits a company token to its company (another company's record is a 404), and the mock does the same through `companyScope(request)` (`src/mocks/handlers/web-auth.ts`).
- Cards titled by the company in admin are titled by the application in the company portal (`lead`).
- Where the API trims a company token's data to its own company (a user's companies in `User/full-paged`), the company portal reads the company's entry as `companies[0]` (`MembershipStatus`). A status filter that means something else there uses the API's field for it (`UserCompanyStatus`, not `Status`).
- Edit forms the API refuses become read-only views (`UserProfileView`). Choices the API refuses are disabled before the request: `SubscriptionChoices`' `lockFull` locks a full subscription the user does not hold (the API refuses company tokens past a subscription's seats).
- Record sections that are admin only are left out per portal (`sectionsFor(portal)` in users); a URL asking for one opens the first section.
- A section another feature depends on comes in through the route, as on the company record: the subscription record's devices are `renderDevices` from `src/app/routes/subscription-record-page.tsx`.

## Detail sheets

A log's rows have nothing to edit, so a row's details open in a side `Sheet` (right side) instead of a tab: the audit entry (`AuditEntrySheet`) and the notification (`NotificationSheet`). The list keeps the open row in component state, not in the URL; the filters stay in the URL. The row's button is labelled with what it opens ("View COMP-0001"), and the sheet's `SheetTitle` names the dialog.

## Record and create tabs

- A record is its own tab, `paths.admin.<thing>(code)`. It titles itself with `useTabTitle(name)` and marks unsaved edits with `useTabDirty`.
- "New" opens a draft tab, `paths.admin.<thing>New(createRequestId())`. On success it closes itself and opens the record in its place: `closeTab(key, { force: true, next: <record URL> })`.
- Delete asks through `useConfirm`, then closes the tab with `{ force: true }`.
- **Sections.** A record with several parts (a company: profile, subscriptions, users, devices, DB connection, Maps keys) shows them as `Tabs` inside the page, with the section in the URL (`?section=database`, default left out). The tab key stays the pathname, so a section never opens another workspace tab. Sections with a form use `forceMount` and `data-[state=inactive]:hidden`, so switching section keeps typed input; the page ORs the sections' dirty flags into `useTabDirty`.
- **A section from another feature.** When feature A imports feature B (subscriptions uses the company picker), B's page cannot import A's section back. B's page takes a render prop (`renderSubscriptions(companyCode)`), and the route in `src/app/routes/` passes A's component. The company record takes `renderSubscriptions`, `renderUsers` and `renderDevices`; a user's record imports `DevicesSection` directly (devices never imports users). A section keeps its own page and status in local state, since the record tab's URL holds `?section=`.
- **Create several at once.** A create form for several records (subscriptions for several applications) uses `useFieldArray`, one `fieldset` per row with a numbered `legend`, a new row copying the terms of the one above, and one request (`POST …/multiple`, all or nothing). One record created opens its tab; several open the list, filtered to what was created.
- A record whose table is audited shows its history with `RecordHistory` (or `RecordHistorySection`, with its own h2) from `@/features/audit-log`: a `history` section on sectioned records, a block below the form on the others. It refetches after every save in the app (`useRefetchAfterMutations`), so it shows the edit just made. The audit feature imports no other feature, so any record can use it.

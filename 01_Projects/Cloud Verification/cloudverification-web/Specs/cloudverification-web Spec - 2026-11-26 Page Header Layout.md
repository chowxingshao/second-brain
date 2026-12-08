---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-26-page-header-layout-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-26-page-header-layout-design.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-26-page-header-layout-design.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Page header layout: inline filters, folded filters: design

Sub-project D of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). A (colour
tokens), B (form fields) and C (app shell) are done; E-J get their own specs. D builds on C's
sticky `PageHeader` and its `toolbar` slot.

## Goal

The user asked:

1. On phones, many filters take so much height that no content shows. Fold them into one "Filters"
   button that opens a sheet and shows how many are active.
2. When search and filters are few, put them on the title row, on the right of the title and
   subtitle.

## Decisions

- **Build refinements (2026-11-26, plan `plans/2026-11-26-page-header-layout.md`).** `ListToolbar`'s
  `activeCount` and `onClearAll` are optional (Applications has no filters). Pages keep their own
  `narrowed` expressions (Devices' ignores status on purpose); only Notification history's hooks
  compute it from `activeCount`. Company-portal Subscriptions (status plus the "Expiring soon"
  toggle) stays inline as approved. On the title row the title block gives way first
  (`basis-48`). Notification history's view switch goes full width on phones, so the search gets
  its own row. In tests, the folded sheet is reached through `openFilters` / `closeFilters`
  (`src/test/filters.ts`); the default test screen is a phone, so filter tests open the sheet.
- **Below `lg` (1024px), filters fold into a Filters button.** Phones and tablets both fold; on a
  tablet, Mobile sessions' four filters wrapped onto two or three rows. From `lg` the filters show
  in the header as today.
- **Search stays out of the sheet.** The folded bar is search (full width) plus the Filters
  button; search is the most used control and stays one tap away.
- **Every page with a filter folds**, even with only one (a status select), so the pattern is the
  same everywhere. Applications has no filters, so it has no button.
- **The Filters button is icon-only below `md`** (the icon and the count badge), and shows the word
  "Filters" from `md` to `lg`. Its accessible name always says "Filters", with the count when
  some are active ("Filters, 2 active").
- **Changes in the sheet apply live**, as on desktop: each change updates the URL and the list.
  The sheet's footer has **Clear all** (disabled when nothing is active) and **Done** (closes it).
  No draft state.
- **Link-set filters stay visible as chips.** Devices' "Used by" and "Subscription" buttons
  (set only from links) show on a row under the folded bar when set, and count in the badge.
- **Search is not a filter**: it doesn't count in the badge and Clear all leaves it.
- **The title row holds the toolbar on pages with search plus at most one filter** (`inline`), from
  `lg`: Applications, Staff and Companies always; Users, Devices and Subscriptions in the company
  portal. Audit log, Mobile sessions, Notification history and the admin Users, Devices and
  Subscriptions keep the toolbar on its own row under the title. The order on the title row is
  title and subtitle, then the toolbar, then `actions`.
- **Notification history's search and filters move into the page header** (left over from C), after
  the Notifications/Deliveries switch, and fold like every other list.
- **Built as a shared `ListToolbar` plus an `inline` flag on `PageHeader`** (approach 1). Rejected:
  a `FilterSheet` wrapper wired by each page (nine copies of the same wiring that would drift), and
  config-driven filters (the controls vary too much: pickers, an admin-only list, date ranges,
  link chips).

## Design

### 1. `ListToolbar`

New: `src/components/layout/list-toolbar.tsx`, exported from `@/components/layout`.

```ts
interface ListToolbarProps {
  /** The list's `SearchInput`. Always visible. */
  search: ReactNode;
  /** The filter controls: inline from `lg`, in the Filters sheet below it. */
  filters?: ReactNode;
  /** Filters set only from links (Devices' "Used by"); always visible when given. */
  chips?: ReactNode;
  /** The table/card `ViewToggle`, pushed to the right. */
  view?: ReactNode;
  /** Active filters (not search): the badge. A date range counts as 1, each chip as 1. */
  activeCount: number;
  /** Resets every filter (not search): the sheet's Clear all. */
  onClearAll: () => void;
}
```

- It renders a fragment, not a box: its pieces drop into `PageHeader`'s toolbar row (a wrapping
  flex row), so they stick exactly as C's toolbar does.
- **From `lg`** (`useMediaQuery(WIDE_QUERY)`; new `WIDE_QUERY = '(min-width: 64rem)'` in
  `src/config/constants.ts`): `search`, `filters`, `chips`, then `view` with `ml-auto`. The same
  row as today.
- **Below `lg`:** `search` grows to fill the row (`flex-1`, `min-w-0`); beside it the Filters
  button (outline, a new `Filter` icon in the icon barrel, the count in a `Badge` when
  `activeCount > 0`), then `view` (which itself hides below `md`, through `useViewMode`). When
  `chips` is given, it takes its own full-width row underneath. No `filters` → no button.
- **The sheet:** the existing `Sheet` with `side="bottom"`, titled "Filters" (`SheetTitle`; a
  visually hidden description). The body stacks the filter controls at full width and scrolls when
  tall. The footer holds Clear all (`variant="ghost"`, disabled at 0) and Done (`SheetClose`).
- The filter controls render in **one place only**, inline or in the sheet, so labels, ids and
  focus targets never exist twice.
- If the window grows past `lg` while the sheet is open, the sheet closes (its open state resets)
  and the controls render inline.
- Translations, in `common.json`: `filters.button` ("Filters"), `filters.buttonCount`
  ("Filters, {{count}} active"), `filters.title`, `filters.description`, `filters.clearAll`,
  `filters.done`.

### 2. `useListFilters` gains `clearFilters`

`useListFilters(shape)` returns `[filters, setFilters, clearFilters]`. `clearFilters()` sets every
field in `shape` to its default (which `useUrlState` removes from the URL) and resets to page 1.
Search, sort and page size belong to `useListParams` and are untouched. Callers that destructure
two values keep working.

Each page computes `activeCount` from its filters (a small sum of booleans next to the filter
shape), and its `narrowed` (which picks the "no match" empty state) becomes
`list.search !== '' || activeCount > 0`.

### 3. `PageHeader`'s `inline` flag

- New prop `inline?: boolean`; it matters only with a `toolbar`, and only from `lg`.
- From `lg`, with `inline`: the title row holds the title block on the left, then the toolbar,
  then `actions`, in one wrapping row (`flex-wrap`). When the header is too narrow for all of it,
  the toolbar and actions wrap under the title, left aligned; nothing is clipped.
- Below `lg`, `inline` does nothing: the toolbar sits under the title as today. Below `md` the
  toolbar is still the only part that sticks (C's `display: contents` rule), and the toolbar
  element is the same one `useStuckHeight` measures, so `--page-header-h` and
  `--page-sticky-top` (and the devices `SelectionBar` under them) keep working.
- Record pages don't pass `inline`; their section tabs stay under the title.

### 4. The pages

The 8 list pages (Applications, Staff, Companies, Users, Devices, Subscriptions, Audit log,
Mobile sessions):

- The toolbar becomes `<ListToolbar search={…} filters={…} chips={…} view={…} activeCount={…}
  onClearAll={clearFilters} />`.
- `inline` per the rule above: `inline` on Applications, Staff and Companies; `inline={!admin}` on
  Users, Devices and Subscriptions; none on Audit log and Mobile sessions.
- The filter controls' widths move from `sm:w-*` to `lg:w-*` (status selects, the company and
  application pickers, `DateRangeFilter`'s trigger where set), so they fill the sheet below `lg`
  and keep today's widths from `lg`.

Notification history:

- Each view gets a hook, `useNotificationsList()` / `useDeliveriesList()`, owning its
  `useListParams`, `useListFilters`, `useViewMode` and `activeCount`, and a toolbar component,
  `NotificationsToolbar` / `DeliveriesToolbar`, rendering its `ListToolbar` from the hook.
- The page renders the active view's toolbar in `PageHeader`'s `toolbar`, after the
  Notifications/Deliveries `TabsList`. The view bodies drop their filter row and call the same hook
  for the query. The state lives in the URL and the view-mode store, so the two calls agree;
  nothing is copied.
- Switching view still starts from a clean URL.
- On phones the view switch and the search + Filters row wrap onto two rows.

### 5. Docs

- `docs/list-screens.md`: the `ListToolbar` pattern, the `inline` count rule, `activeCount` and
  `clearFilters`.
- `docs/workspace.md`, "The page header": the `inline` flag.
- `docs/superpowers/polish-roadmap.md`: D ticked off; C's Notification history leftover removed.

## Testing

Unit (Vitest, next to the code):

- `ListToolbar`: inline from `lg` with no Filters button; below `lg`, the button's name ("Filters",
  "Filters, 2 active") and badge, the sheet opening with the controls inside and not rendered
  twice, Clear all calling `onClearAll` and disabled at 0, Done closing the sheet, chips visible
  outside the sheet, no button without `filters`.
- `useListFilters`: `clearFilters` resets to defaults, leaves search, returns to page 1.
- `PageHeader`: with `inline`, the toolbar renders in the title row before `actions`.
- The existing list page tests, updated; Notification history: the active view's search and
  filters render in the page header.

E2E (Playwright, axe):

- Phone, Audit log: no badge at first; open Filters, pick an action, the badge shows 1 and the
  list narrows; Clear all returns to no badge; axe passes with the sheet open.
- 1280px, Staff: the search box sits on the `h1`'s row.
- Notification history: after scrolling, its search is still in view (C's sticky check).

Checked during the build: select, combobox and date popovers open above the sheet (`--z-dropdown`
equals `--z-modal`, so a popover portalled after the sheet stacks above it, as in dialogs); focus returns to the Filters button when the sheet closes.

## Out of scope

- Record pages' section tabs (unchanged).
- A results count in the sheet ("Show 24 results").
- Saved filter sets.

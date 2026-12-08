---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/workspace.md
---

> [!info] Mirrored from [docs/workspace.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/workspace.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# The tab workspace

Every screen of a portal opens as an in-app **tab**. Tabs stay alive while hidden, come back after a reload, and the browser's Back button returns to the previous tab. The code lives in `src/components/workspace/` (UI) and `src/stores/workspace-store.ts` (state). The portals register their screens in `src/app/workspace/admin-routes.ts` and `company-routes.ts`.

## What a tab is

A tab is a URL under a portal (`/admin/...` or `/company/...`), identified by its **key**:

- The key comes from the route's `tab.key(match)`. By default it is the pathname, so a list's filters (`/admin/devices?status=Pending`) change the tab's URL instead of opening a second Devices tab.
- Every navigation that lands on a workspace route opens the tab for that key, or focuses it when it is already open. A new tab opens right after the active one.
- A path under the portal that matches no route shows the 404 page and opens no tab.
- **Notifications.** Bell items and push clicks navigate to their link (an app path), so they open or focus that tab too. `resolveAppLink` (`src/lib/app-link.ts`) refuses other origins and the other portal's paths, which show a notice instead. See docs/pwa-and-push.md.

The tab strip (`TabBar`) is the row above the page, on the app canvas and outside the body card (the sidebar holds the bell and the account rows). The selected tab is joined to the body card (spec 2026-11-30): the `tab-joined` utility in `globals.css` gives it the card's colour and border on its top and sides, and two concave feet curve its side borders into the card's top edge. The card sits one border width up under the row (`md:-mt-(--border-width)`, with `isolate` so its sticky headers stay below the tab), the tab covers that border, and its icon is `primary`. The other tabs are folder tabs on the card's edge too, behind it: rounded top corners, a see-through body colour (`bg-background/50`, `/80` on hover), and the card's top border showing under them; the selected tab's feet curve over their corners. The selected tab's title and icon are primary, and its icon is drawn with a bolder stroke (`SELECTED_ICON_STROKE`); its close button stays muted. The strip is padded (1.5rem at the start, 0.75rem at the end) so the feet clear the card's rounded corner and the strip's clipping; `useTabCapacity` takes that padding off the width it measures. Nothing may sit between the row and the card, so the offline banner goes above the row. On phones (below `md`) it becomes one chip that shows the current tab and opens a dropdown menu of all of them (`TabSwitcher`), beside the button that opens the navigation; on desktop the same menu hangs off the count button at the end of the strip. Choosing a tab opens it; Delete, or the close mark a mouse sees in the item, closes one and leaves the menu open.

## Too many tabs

Tabs share the strip, between 6rem and 14rem each. A 0.25rem gap separates them, and the capacity counts it (`TAB_GAP_REM`). Pinned tabs show their icon alone, at the front. When the unpinned tabs no longer fit at 6rem, the ones that don't fit are listed in a "+N" menu after the strip (`fitTabs` in `fit-tabs.ts`, fed by `useTabCapacity`, which measures the strip). The tab on screen is always in the strip: opening a tab from "+N" brings it into the last slot. The strip never scrolls. A tab's full title shows in a tooltip after `TAB_TOOLTIP_DELAY_MS`.

## The page header

Inside a tab, `PageHeader` sticks to the top of the panel: the whole header from `md` up, only its `toolbar` on phones. The workspace marks each panel with `data-scroll-panel` and provides `ScrollPanelContext`; outside one (privacy, forbidden) the header doesn't stick. The header publishes two variables on the panel: `--page-header-h` (its height, the panel's `scroll-padding-top`, so a focused field scrolls into view clear of it) and `--page-sticky-top` (its height less the panel's top padding: the `top` for anything else that pins under it, as the devices selection bar does with `top-(--page-sticky-top)`). With `inline`, from `lg` the toolbar sits on the title row, between the title and the actions, and wraps under the title when the row is too narrow (lists with search and at most one filter; docs/list-screens.md).

## Adding a screen

Run `pnpm gen feature <plural> <singular> y <portal>` (docs/generators.md). It registers the screen in the portal's registry and sidebar. By hand, add an entry to the registry:

```ts
{
  path: 'companies/:companyCode',            // relative to the portal; also the tab's routeId
  Component: lazy(() => import('../routes/company-detail')),
  permission: 'portal.admin',
  tab: {
    icon: Building2,
    title: (i18n, params) => String(params.companyCode),  // the first title
    // key: omitted → the pathname
  },
}
```

The page module has a **default export**. It is rendered inside the tab with its own location, so `useLocation`, `useParams`, `useSearchParams` and `useUrlState` all see the tab's URL, not the browser's.

## Hooks for pages

From `@/components/workspace`:

- `useTab()` gives `{ scopeId, key, title, isActive }`. `isActive` is false while the tab is hidden.
- `useTabTitle(title)` replaces the tab's title once data loads, e.g. the company name instead of its code. It persists with the tab.
- `useTabDirty(isDirty)` marks unsaved changes. Closing the tab then asks first, leaving the site warns, and the tab is never unmounted to make room for others. Pass `false` once the changes are saved. The hook has no cleanup on purpose: a hidden tab's `<Activity>` runs effect cleanups while its changes are still there. Closing the tab clears the flag.
- `useCloseTab()` returns `closeTab(key, { force, next })`. `force` skips the unsaved-changes question; `next` opens that URL in place of the closed tab. A page closes its own tab with `closeTab(useTab().key, { force: true })` after deleting its record. A draft tab that created a record uses `closeTab(key, { force: true, next: <record URL> })`. Don't `navigate()` to the record and then close the draft: the tab store learns about a navigation only when the workspace renders it, so the draft would still count as the active tab and its neighbour would open instead.

## Create forms: draft keys

Two "New company" forms must not share a tab. Give the route a key that includes a draft id, and link to it with a fresh id each time:

```ts
tab: {
  key: ({ pathname, search }) =>
    `${pathname}?draft=${new URLSearchParams(search).get('draft') ?? ''}`;
}
```

## Mounting

- At most **15** tabs stay mounted (`MAX_MOUNTED_TABS`): the active tab, visited tabs that are pinned or have unsaved changes, then the most recently used. The other tabs stay listed and mount again when opened, starting fresh.
- Hidden tabs are rendered inside `<Activity mode="hidden">`: their DOM and state stay, their effects are paused. Each panel scrolls on its own, and its scroll position is kept.
- After a reload the tabs are listed again, but only the active one mounts. The others mount the first time they are opened.
- **Screen enter.** Each page fades and rises in once, when it mounts (`ScreenEnter`, inside the route's `Suspense`, so a slow chunk doesn't spend the entrance on an empty panel). Switching back to a mounted tab plays nothing: `usePlayOnce` drops the class once the entrance has run, because a hidden `<Activity>` is `display: none` and showing it would restart the animation. A tab hidden within those 200 ms replays it once.
- **Cascade (detail pages).** A route with `enter: 'cascade'` (the company, subscription, user, application and staff records, and the company portal's Company profile) enters piece by piece instead: the header's breadcrumbs, picture, title, status, description, each action and the toolbar, then each section heading, form field, form hint and Save button, each one `--duration-stagger` after the one before (`useCascade`, the `cascade` rule in `globals.css`). Pieces that mount later, such as the form once its data is in, carry on the count when they come within 500 ms, and start a new one after that. After the twelfth step the rest come in together. A piece is marked `data-entered` once it has risen in, so showing the tab again replays nothing. A section kept mounted but hidden is skipped, so it appears without the entrance when opened. Under reduced motion everything is in place at once.

## Back and forward

Opening a tab is an ordinary navigation, so Back goes to the previous tab, and Forward again. Closing the active tab replaces the history entry with the next tab (the right neighbour, otherwise the left one), or with the portal's start tab when none is left.

Navigations started by the tab UI pass `state: { tabNav: true }` (`TAB_NAV_STATE`). The root layout then leaves focus where it is, on the tab strip, instead of moving it to the page.

## Pinning and closing

- A tab's context menu (right-click, Shift+F10 or the Menu key) pins or unpins it, closes it, closes the other tabs or closes the tabs to its right. "Other" and "to the right" never close pinned tabs, and ask once if any tab they close has unsaved changes.
- Pinned tabs move to the front and have no close button: unpin a tab to close it.
- Tabs are reordered by dragging, but never across the pinned/unpinned boundary.
- The middle mouse button closes a tab. From the keyboard: Left/Right/Home/End move between tabs, Enter opens one, Delete closes it. The × on each tab is a mouse shortcut only, because a `tablist` may contain only tabs.

## Persistence

Tabs are saved in local storage per scope, `workspaceScopeId(user)` (`src/stores/workspace-store.ts`): `${user.id}:${portal}`, e.g. `staff:<staffId>:admin`, or, for staff viewing a company, `${user.id}:company:${companyCode}`. Each company a staff member views keeps its own tabs, and their admin tabs are still there when they come back. Only the tab list is saved (URL, title, pin, order), never form drafts or unsaved input.

## Switching portal

Staff switch with `useSwitchPortal()` (`switchTo(company)`, `backToAdmin()`): from the Companies cards, rows and record tab, and from the "Viewing as" strip (`ActingBanner`, passed to `AppShell` as `banner` by `src/app/routes/app-layout.tsx`). When a tab of the current portal has unsaved changes it asks first, naming those tabs, since the other portal's tabs replace them. The hook does not navigate: `RequirePortal` opens the new portal, and its workspace restores that portal's tabs or opens the start tab.

## Don't

- Don't read `window.location` in a page: inside a tab it is the browser's URL, which may belong to another tab. Use the router hooks.
- Don't use `useBlocker` or `useUnsavedChangesWarning` in a workspace page: opening another tab does not leave the page, it only hides it. Use `useTabDirty`.
- Don't `window.open` an in-app screen: navigate to its `paths.*` URL, which opens or focuses its tab.

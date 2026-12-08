---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/f4cca90dbf953116f19c7bbb84bc17292d65c51c/docs/superpowers/specs/2026-11-25-app-shell-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-25-app-shell-design.md](https://github.com/greenstem-web/cloudverification-web/blob/f4cca90dbf953116f19c7bbb84bc17292d65c51c/docs/superpowers/specs/2026-11-25-app-shell-design.md) at `f4cca90`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# App shell: sidebar header, top tab bar, sticky page header, shrinking tabs: design

Sub-project C of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). A (colour
tokens) and B (form fields) are done; D-J get their own specs.

## Goal

The user asked (reference: an "Untitled UI" style sidebar, icons beside the logo and an account
card at the bottom):

1. Move the top header's notification bell, theme toggle and account menu into the sidebar.
2. Give collapsing the sidebar its own button.
3. The tab bar becomes the top bar, with the page header below it.
4. The page header (title, subtitle, search, filters, table/card switch) stays put and doesn't
   scroll with the content, so search and filters stay in reach on a long list.
5. Too many tabs: no horizontal scrollbar; tabs shrink as more open, the way Chrome's do.

## Decisions

- **Planning and build refinements (2026-11-25, plan `plans/2026-11-25-app-shell.md`).** The tab
  panel keeps its padding: the sticky header pulls itself into it with negative margins and sits at
  `md:-top-6` (`max-md:-top-4` for the phone toolbar), since sticky offsets count from the padding
  edge. It sticks only inside a workspace scroll panel (`ScrollPanelContext`). It publishes
  `--page-header-h` (scroll padding) and `--page-sticky-top` (height less the panel padding);
  `SelectionBar` pins under it with `top-(--page-sticky-top)`. Tab tooltips wait
  `TAB_TOOLTIP_DELAY_MS`. The "+N" button is named "+N more tabs". Notification history's search
  stays in its views.
- **Sidebar layout A.** The bell and the collapse button sit beside the logo. The theme choice,
  Account, Install app, Sign out and the build version move into the account card's menu at the
  bottom of the sidebar. The top `Header` and the `AppFooter` are removed.
- **Tabs shrink to a floor, then overflow into "+N".** Tabs share the row equally down to a
  `6rem` floor; the tabs that still don't fit are listed in a "+N" menu. The active tab is always
  in the strip. There is never a horizontal scroll.
- **Pinned tabs are icon-only**, at a fixed width, like Chrome's.
- **The page header is sticky on every page** (lists, records, forms), from `md` up.
- **Phones (below `md`) pin only the toolbar** (search, filters, view switch; a record's section
  tabs). The title and description scroll away. A page without a toolbar pins nothing on phones.
- **Built with `position: sticky` inside the tab panel** (approach 1), not a split header/body
  layout: the tab panel stays the scroller, so the workspace's per-tab scroll restore is untouched,
  and the phone rule is one CSS rule rather than a second layout.

## 1. Shell frame (`src/components/layout/app-shell.tsx`)

From `md` up:

```
┌──────────┬──────────────────────────────────────────┐
│ sidebar  │ ActingBanner (staff viewing a company)   │
│ (full    ├──────────────────────────────────────────┤
│  height) │ TabBar                          (h-12)   │
│          ├──────────────────────────────────────────┤
│          │ OfflineBanner (when offline)             │
│          ├──────────────────────────────────────────┤
│          │ <main>: the workspace tab panels         │
│          │   PageHeader (sticky)                    │
│          │   content (scrolls)                      │
└──────────┴──────────────────────────────────────────┘
```

- `Header` (`header.tsx`) and `AppFooter` (`app-footer.tsx`) are deleted, with their exports and
  tests. The version line moves into the account menu (section 2).
- `AppShell` props: `headerActions` becomes `sidebarActions` (the bell), `userMenuItems` stays
  (Install app). Both go to `Sidebar`, in the fixed column and in the mobile sheet.
- The skip link, the mobile sheet's focus handling and the close-on-navigate/resize effects are
  unchanged. The "Open navigation" button moves from `Header` into the tab bar row (section 3), and
  the shell still passes its ref so focus returns there when the sheet closes.
- `src/app/routes/app-layout.tsx` passes `sidebarActions={<InboxBell footer={<PushOptIn />} />}`.

## 2. Sidebar (`src/components/layout/sidebar.tsx`)

### Expanded (`w-64`)

- **Top row** (`h-12`, bottom border, lines up with the tab bar's bottom border): logo, app name,
  then two icon buttons:
  - the bell (`sidebarActions`), whose popover opens to the right of the sidebar
    (`NotificationBell` gains `side`/`align` props; the sidebar passes `side="right"`,
    `align="start"`);
  - the collapse button (`SidebarCollapse` icon, `aria-label` "Collapse sidebar", with a tooltip).
- **Nav**: unchanged.
- **Bottom**: the account card (below). The old bottom "Collapse" button is removed.

### Collapsed (`w-16`)

- Stacked at the top: the logo, the expand button (`SidebarExpand`, "Expand sidebar"), the bell
  (its unread dot stays). Then the nav icons (unchanged). At the bottom, the account card shows
  the avatar alone, with the same menu.

### Account card (`user-menu.tsx`, `UserMenu`)

- Trigger, expanded: a bordered full-width button: avatar, name and email (both truncated), and a
  chevron (`ChevronsUpDown` or the barrel's equivalent). Collapsed: the avatar alone. `aria-label`
  stays `userMenu.open`.
- Menu, opening to the right of the sidebar and aligned to its bottom (`side="right"`,
  `align="end"`; in the mobile sheet `side="top"`):
  1. Label: name and email (as today).
  2. Account.
  3. Theme ▸ submenu: Light, Dark, System as radio items, with their icons.
  4. `extraItems` (Install app, when offered).
  5. Sign out.
  6. A muted, non-interactive footer line: the version (`about.version`, as `AppFooter` showed it).
- New `ThemeMenuSub` in `src/components/ui/theme-toggle.tsx` (the theme store's radio group as a
  `DropdownMenuSub`). `ThemeToggle` stays for the auth pages.

### Mobile sheet

The same `Sidebar` with `collapsed={false}` and no collapse button: top row with logo, name and
bell; nav; account card at the bottom.

## 3. Tab bar (`src/components/workspace/tab-bar.tsx`)

### Row

- `h-12`, bottom border. Below `md`: the "Open navigation" menu button on the left, then the
  `TabSwitcher` (unchanged). From `md`: the tablist, then the "+N" button.

### Sizing

- Unpinned tabs: `flex: 1 1 14rem`, `max-width: 14rem`, `min-width: 6rem`. The title truncates;
  a truncated title shows in full in a tooltip.
- Pinned tabs: icon only, fixed width (a `size-*` token width), title in a tooltip and in the
  tab's accessible name (the `, pinned` suffix stays).
- The × shows on the active tab always and on other tabs on hover (still `tabIndex={-1}`,
  `aria-hidden`, a mouse shortcut only, as today).
- `overflow: hidden` on the strip; no scroll at all.

### Overflow: `fitTabs`

A pure function in `src/components/workspace/fit-tabs.ts`:

```ts
fitTabs(tabs: readonly WorkspaceTab[], activeKey: string | null, capacity: number)
  => { visible: WorkspaceTab[]; hidden: WorkspaceTab[] }
```

- Pinned tabs are always visible and don't count against `capacity` (which counts unpinned slots).
- Unpinned tabs fill the slots in order.
- If the active tab is unpinned and past the cut, it takes the last visible slot and the tab it
  displaced goes to `hidden`. Order within `visible` and `hidden` follows the store's order.
- `capacity` below 1 still shows the active tab (one slot minimum).

`capacity` comes from a ResizeObserver on the strip: `floor((stripWidth - pinnedWidth -
moreButtonWidth) / floorWidth)`, with the floor width read from the rendered CSS (a
`getComputedStyle` of a tab's `min-width`) rather than a duplicated number. When everything fits
at full size the "+N" button isn't rendered and its width isn't reserved.

### "+N" menu

- A `DropdownMenu` trigger right after the tablist, outside `role="tablist"` (a tablist may hold
  only tabs). Label: "+N" visibly, `aria-label` "N more tabs" (`workspace.moreTabs`).
- Items: each hidden tab's icon, title and unsaved dot. Selecting one navigates to it with
  `TAB_NAV_STATE`; it then shows in the strip through the active-tab rule.

### Unchanged

Context menu (pin, close, close others, close to the right), drag-reordering (among visible tabs),
middle-click close, keyboard (roving focus over the visible tabs; "+N" is the next Tab stop),
persistence, mounting, the phone `TabSwitcher`.

## 4. Page header (`src/components/layout/page-header.tsx`)

### API

- New prop `toolbar?: ReactNode`, rendered under the title row in its own element
  (`data-slot="page-toolbar"`).
- Lists put their search / filters / view-switch row there (today a sibling
  `div.flex.flex-wrap.items-center.gap-2.pb-4`).
- `SelectionBar` stays where it is (inside `DeviceResults`, which the company and user record
  sections reuse, with the selection state it owns) and becomes `sticky top-(--page-sticky-top)`,
  pinning just under the page header, so bulk actions stay in reach on a long list without
  lifting the selection state into every page that shows devices.
- Records with sections put their `TabsList` there; the `Tabs` root moves up to wrap the
  `PageHeader` and the section contents.

### Sticky, from `md` up

- Root: `md:sticky md:top-0 md:z-sticky bg-background border-b`, with negative inline margins and
  matching padding equal to the tab panel's (`-mx-4 px-4 md:-mx-6 md:px-6`) so it spans the panel
  edge to edge. It pulls itself into the panel's top padding (`md:-mt-6`, `md:-top-6`) and pads
  itself back (`md:pt-6`), so no content shows above it.
- The bottom margin (`mb-6`) becomes padding inside the header plus a gap before the content, so
  the stuck header has breathing room and the border sits at its bottom edge.

### Phones (below `md`)

- Root: `max-md:contents`, so its children sit directly in the panel's flow and the title,
  breadcrumbs and description scroll away.
- The toolbar element: `max-md:sticky max-md:top-0 max-md:z-sticky bg-background border-b`, with
  the same edge-to-edge margins. It is the only thing pinned. No toolbar: nothing is pinned.

### Scroll padding

- `PageHeader` observes the height of whatever is stuck (the root from `md`, the toolbar below it)
  with a ResizeObserver and writes it to `--page-header-h` on the nearest scroll panel
  (`[data-scroll-panel]`, set on the workspace `TabPanel` and on the 404 container).
- That panel has `scroll-padding-top: var(--page-header-h, 0)`, so a focused field (React Hook
  Form focuses the first error), or one reached by Tab, scrolls into view below the header.
- Outside a scroll panel (privacy, forbidden), nothing is written.

### Pages

27 pages render `PageHeader`. The list pages (applications, audit log, companies, devices, mobile
sessions, notification history, staff, subscriptions, users) move their toolbar row into
`toolbar`; the record pages with sections (company, user) move their
`TabsList` (notification history's Notifications / Deliveries switch counts as its toolbar). Forms,
Dashboard, Account and the rest need no change: their header just sticks.

## 5. Text

New keys in `src/locales/en/common.json`: `workspace.moreTabs` ("{{count}} more tabs") and
`theme.label` ("Theme") for the submenu. `nav.collapse` ("Collapse sidebar"), `nav.expand`
("Expand sidebar") and `about.version` exist and are reused. Keys that only `Header` or
`AppFooter` used are removed if nothing else uses them.

## 6. Testing

- `fit-tabs.test.ts`: all fit; pinned always visible and not counted; active past the cut takes the
  last slot; capacity 0 shows the active tab; order preserved.
- `tab-bar.test.tsx`: with a stubbed capacity (jsdom has no layout), hidden tabs appear in the "+N"
  menu and selecting one navigates; pinned tabs are icon-only with their title as accessible name.
- `sidebar.test.tsx` / `user-menu.test.tsx`: the collapse button toggles; the bell and the account
  card render expanded and collapsed; the theme submenu sets the mode; the version line shows.
- `app-shell.test.tsx`: no `banner` landmark from a header; the menu button sits in the tab bar row
  on phones and gets focus back when the sheet closes.
- `page-header.test.tsx`: the toolbar slot renders; the scroll panel gets `--page-header-h`.
- E2E (`e2e/`): with about 12 tabs open, the strip has no horizontal scroll and "+N" opens a hidden
  tab; at desktop size, scrolling a long list keeps the search box in view; at phone size, the title
  scrolls out and the toolbar stays. axe in light and dark on the key pages as today.

## 7. Docs

- `docs/workspace.md`: the shell order (tab bar on top), shrinking tabs and the "+N" menu, icon-only
  pinned tabs.
- `docs/list-screens.md`: the toolbar goes in `PageHeader`'s `toolbar`.
- `docs/design-system.md`: the sidebar's account menu (theme, version) and the sticky page header.
- The roadmap: tick off C, note anything left over.

## Out of scope

- Putting the search and filters on the title row, and the mobile "Filters" sheet: sub-project D.
- Motion on the header or tabs: H.
- Hover states on sidebar items and tabs beyond what exists: I.

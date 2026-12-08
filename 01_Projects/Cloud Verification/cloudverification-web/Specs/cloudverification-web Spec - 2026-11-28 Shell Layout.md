---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/619a6eccc462ed127fd034d9bf32d793c88ee28a/docs/superpowers/specs/2026-11-28-shell-layout-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-28-shell-layout-design.md](https://github.com/greenstem-web/cloudverification-web/blob/619a6eccc462ed127fd034d9bf32d793c88ee28a/docs/superpowers/specs/2026-11-28-shell-layout-design.md) at `619a6ec`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Shell layout: canvas, body card, pill sidebar and chip tabs: design

Web only (`cloudverification-web`, branch `rebuild`). It restyles the app shell of both portals
after a reference the user shared (a tinted canvas with a rounded white body, a rail sidebar on the
canvas, and a strip of chip tabs). It also replaces the app logo. No API change, no route change, no
workspace-store change.

## Goal

The user asked:

1. The body (the sticky page header and the content) sits inside a container with a background.
2. The workspace tab strip sits outside that container.
3. The account menu's items move into the sidebar: there is room for Sign out and the theme.
4. The selected sidebar item uses the primary colour (not the subtle one, which becomes the hover),
   on a pill-shaped background.
5. The sidebar has no groups and no group headings.
6. The tab strip looks like the reference's tab row: chips, the selected one filled.
7. The app logo becomes the green 3D shield with a check mark, everywhere it appears.

## Decisions (brainstorm, 2026-11-28)

- **Restyle in place.** `AppShell`, `Sidebar` and `TabBar` stay; `UserMenu` is replaced by sidebar
  rows. The group data goes too (not just the headings), so no dead configuration is left.
- **The selected tab is primary (teal)**, like the selected sidebar item, not near-black as in the
  reference: "selected" looks the same everywhere.
- **The canvas is a soft gradient**, from new tokens with their own dark-mode values.
- **The account card stays and is the Account link.** Theme, Install app and Sign out sit above it.
- **The theme control is a three-icon segmented radio group** (light, dark, system).
- **Tabs are rounded chips (`rounded-lg`), sidebar items are full pills (`rounded-full`).**
- **The body card is `bg-background`.** Pages already lay `Card`s (`bg-card`) on `bg-background`;
  a `bg-card` body would flatten them, and the sticky page header (which paints `bg-background`)
  keeps working unchanged. (The brainstorm first said `bg-card`; this was changed while writing the
  spec, for that reason.)
- **The logo is its own commit**, so either change can be reverted alone.

## 1. The frame (`AppShell`)

```
┌ canvas (gradient) ─────────────────────────────────────────────┐
│ logo  name  🔔 │ [ActingBanner]                                 │
│                │ ☰ [Tab][Tab][Tab] +N                (tab row)  │
│ ● Companies    │ [OfflineBanner]                                │
│ ○ Subscriptions│ ┌ body card (bg-background, rounded) ────────┐ │
│ ○ …            │ │ sticky PageHeader                          │ │
│                │ │ content (each tab panel scrolls on its own)│ │
│ [☀ ☾ 🖥]        │ │                                            │ │
│ ⤓ Install app  │ │                                            │ │
│ ⏻ Sign out     │ │                                            │ │
│ [avatar name]  │ │                                            │ │
│ v1.2.3 · abc   │ └────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────┘
```

- The root (`h-svh`) paints the canvas with a `bg-canvas` utility: a linear gradient between two new
  tokens, `--canvas-from` and `--canvas-to`, defined for light and dark in `src/styles/tokens.css`
  and exposed in the `@theme` block like the other colours. No raw colour appears outside
  `tokens.css` (the design-token guard test enforces this).
- The desktop `<aside>` loses `border-e` and any background: the sidebar sits on the canvas. Its
  widths are unchanged: a sheet below `md`, the icon rail (`w-16`) from `md`, the full sidebar
  (`w-64`) from `lg` (`DESKTOP_QUERY`, `WIDE_QUERY`).
- The mobile `Sheet` keeps its solid background: it slides over the content.
- The right column, top to bottom: `banner` (the "Viewing as" strip), the tab row
  (`data-slot="app-top-bar"`, `h-12`, no `border-b`, no background, the mobile menu button at its
  start), `OfflineBanner`, then the body card.
- The body card is `<main id="main-content">`: `bg-background`, `border`, `shadow-sm`,
  `rounded-xl` (from the radius token), `overflow-hidden`, `relative`. From `md` it has a gap on
  its end and bottom edges (`md:me-3 md:mb-3`); below `md` it is edge to edge, with no radius, border
  or shadow.
- Inside it nothing changes: each tab panel is `absolute inset-0` and scrolls on its own, and the
  sticky `PageHeader` pins to the card's top edge. The card's `overflow-hidden` clips the header to
  the rounded corners.

## 2. The sidebar

### Navigation data

- `NavGroup` is removed from `src/components/layout/nav-types.ts`. `src/app/navigation.ts` exports
  `ADMIN_NAVIGATION: NavItem[]` and `COMPANY_NAVIGATION: NavItem[]`, flat, in today's order (the
  admin list: the six main items, then Audit log, Mobile sessions, Notification history).
- The `// plop:nav-imports`, `// plop:nav-admin` and `// plop:nav-company` anchors stay, at the end of
  each list. `plopfile.js`'s `// plop:nav-${portal}` template drops from a 6-space to a 2-space
  indent, so a generated entry is a formatted top-level list item.
- `AppShell`'s `navGroups` prop becomes `navItems`; `Sidebar`'s `groups` becomes `items`.
- The `nav.groups.monitoring` locale key is removed (and `nav.groups` if it is then empty).

### Links

- Each link is a pill, `rounded-full`, in the existing `sidebar-*` tokens (which match `primary`):
  - selected: `bg-sidebar-primary text-sidebar-primary-foreground`;
  - not selected: `text-muted-foreground`, and on hover `bg-sidebar-accent
    text-sidebar-accent-foreground` (the subtle colour);
  - focus: the existing `focus-visible:ring-3 ring-ring`.
- A count badge on the selected link uses inverse colours (a light pill with primary text) so it
  reads on teal. On the rail the pill becomes a circle (`size-10`, centred) and the badge stays a dot.

### Top

- Logo, app name and the bell, as today, without the `border-b`. On the rail the bell stays under
  the logo, without the `border-b`.

### Footer (`SidebarFooter`, new, `src/components/layout/sidebar-footer.tsx`)

Pinned to the bottom (`mt-auto`), in this order:

1. **Theme** (`ThemeSwitch`, new, in `src/components/ui/theme-toggle.tsx` beside `ThemeToggle`):
   a pill group of three icon buttons (sun, moon, monitor; the existing `ThemeLight`, `ThemeDark`,
   `ThemeSystem` icons) as a radio group (`role="radiogroup"`, labelled `theme.label`; each item
   `role="radio"`, labelled `theme.light` / `theme.dark` / `theme.system`, roving tabindex, arrow
   keys move and select). The current mode is filled. It reads and writes the theme store, like
   `ThemeMenuSub`. On the rail it is the existing `ThemeToggle` (one icon button opening the three
   choices).
2. **Install app**: a pill row like a nav link, shown only when the browser offers installation,
   with the same rule and the same iOS steps dialog as today's `InstallAppMenuItem`. That component
   gains a sidebar-row form (or is replaced by one); `AppShell`'s `userMenuItems` prop becomes
   `sidebarFooterItems`. On the rail it is an icon button with a tooltip.
3. **Sign out**: a pill row like a nav link, never selected. It runs today's logic: `logout()`, then
   `navigate(paths.signIn(user.kind === 'Staff' ? 'admin' : 'company'), { replace: true })`. On the
   rail it is an icon button with a tooltip.
4. **Account card**: a `NavLink` to `paths.account(user.portal)`, showing the avatar (initials), the
   name and the email; labelled `nav.account` plus the name for screen readers. It takes the
   selected pill style while the Account tab is on screen. On the rail it shows the avatar alone,
   with a tooltip (name, email and the version).
5. **Version**: `about.version` as a small muted caption under the card; hidden on the rail (it is
   in the card's tooltip there).

- `src/components/layout/user-menu.tsx` and its test are deleted; `index.ts` stops exporting
  `UserMenu`. The `userMenu.*` locale keys that nothing uses any more are removed.
- `ThemeMenuSub` is removed: `UserMenu` was its only user. Its case in `theme-toggle.test.tsx` goes
  with it; `ThemeRadioItems` stays, since `ThemeToggle` (the rail's theme button) still uses it.

## 3. The tab strip

- The row sits on the canvas, `h-12`, no borders. The strip lays its tabs out with a small gap
  (`gap-1`), vertically centred.
- **Tab** (`TabItem`): a chip, `rounded-lg`, about 36 px tall (`h-9`), icon and title as today.
  - selected: `bg-primary text-primary-foreground shadow-sm`;
  - not selected: `text-muted-foreground`, hover `bg-accent text-accent-foreground`;
  - no underline (`border-b-2`) and no divider (`border-e`).
- **Close button**: visible on the selected tab, on hover on the others, as today. On the selected
  tab its hover is a light tint of the text colour (e.g. `hover:bg-primary-foreground/15`), not
  `bg-accent`.
- **Unsaved dot**: stays `bg-warning`. **Pinned tabs**: icon-only chips.
- **Unchanged**: drag to reorder, the context menu, the keyboard model (roving tabindex,
  Left/Right/Home/End, Delete, Shift+F10), the tooltips, `fitTabs` and the "+N" menu.
- **"+N"** (`MoreTabs`): a ghost chip of the same shape, no `border-e`, no `rounded-none`.
- **Capacity**: `use-tab-capacity` accounts for the gap between chips (its per-tab width), so tabs
  still shrink to their floor and then fold into "+N" at the same moments.
- **Phone switcher** (`TabSwitcher`, below `md`): its button is a chip of the same shape (no
  `rounded-none`, no `border-s`); in its bottom sheet the current tab uses the primary fill instead of
  `variant="secondary"`.

## 4. The logo

- The user's image (1024 × 1024 WebP, transparent background) is converted to a 512 × 512 PNG and
  written over `public/brand/logo.png` (with `sharp`, which `@vite-pwa/assets-generator` already
  brings in; nothing is added to `package.json`).
- `pnpm pwa:icons` regenerates `pwa-64x64.png`, `pwa-192x192.png`, `pwa-512x512.png`,
  `maskable-icon-512x512.png` and `apple-touch-icon-180x180.png` in `public/brand/` (the maskable
  and Apple icons keep their white background, from `pwa-assets.config.ts`). If the generator writes
  a `favicon.ico` again, it is deleted, as before.
- Every use already points at `/brand/logo.png`: the sidebar, `auth-layout.tsx`, `auth-preview.tsx`,
  the privacy page and the `index.html` favicon. No code changes.
- Commit: `feat(brand): replace the logo with the green check shield`.

## Testing

- **Unit:**
  - `sidebar.test.tsx`: a flat list with no headings; the selected link has the primary pill; the
    footer rows are present; the Account card is a link to the Account page and is selected there.
  - `app-shell.test.tsx`: the body card wraps `main`; the tab row is outside it; the props are
    renamed.
  - `sidebar-footer.test.tsx` (new): Sign out signs out and sends staff to the admin sign-in and
    company users to the company sign-in; Install app shows only when offered; the version caption.
  - `theme-toggle.test.tsx` (new or extended): `ThemeSwitch` is a labelled radio group, arrow keys
    move and select, the choice reaches the theme store.
  - `tab-bar.test.tsx`: behaviour checks stay; nothing asserts the removed classes.
  - `navigation` and the plop anchor guard test still pass.
- **E2E:** `a11y.spec.ts`, `auth.spec.ts` and `workspace.spec.ts` stop opening "Open user menu" and
  use the sidebar rows. The whole suite runs, including axe (contrast of muted text on the canvas
  gradient, and of white on teal) and "many tabs shrink instead of scrolling".
- **Checks:** `pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build`, `pnpm test:e2e`.
- **Browser** (`web-mocks`): full width, the rail width (about 900 px), a phone, and dark mode; the
  new logo on the sidebar, the sign-in page and the tab icon.

## Docs and stories

- `docs/design-system.md`: the canvas tokens, the body card, sidebar pills, tab chips, the theme
  switch.
- `docs/workspace.md`: the tab strip's look and where it sits.
- `docs/pwa-and-push.md`: the icon source is the new logo (the regeneration steps are unchanged).
- `app-shell.stories.tsx` and any sidebar or user-menu stories follow the new props.

## Commits

1. `feat(brand): replace the logo with the green check shield`
2. `feat(layout): put the body in a card on a gradient canvas` (section 1)
3. `feat(layout): flatten the sidebar into pills` (section 2, navigation and links)
4. `feat(ui): add a three-icon theme switch` (section 2, theme)
5. `feat(layout): move the account menu into the sidebar` (section 2, footer)
6. `feat(workspace): show the tabs as chips` (section 3)

Each carries its own tests, stories and docs.

Nothing is pushed: pushing `rebuild` deploys preprod and waits for the user's word.

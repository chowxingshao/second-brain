---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-26-hover-and-clickable-items-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-26-hover-and-clickable-items-design.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-26-hover-and-clickable-items-design.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Hover states and clickable cards and rows: design

Sub-projects I and J of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`), done
together: the hover is the "this is clickable" cue for the click. A-E and H are done on `rebuild`.

## Goal

The user asked:

1. **I.** More hover effects; today hovering a card does nothing.
2. **J.** Clicking a card or a table row opens the item, instead of `⋯` then Edit. In selectable
   lists, clicking anywhere on the card or row selects it, not only the small checkbox.

## Decisions

- **Build refinements (2026-11-26).**
  - The hover audit found one uneven surface: an inactive workspace tab hovered `bg-muted`, the
    active tab's own fill, so a hovered tab looked selected. It now hovers `accent` (with
    `transition-colors`). Sidebar items, menu items and ghost/outline buttons already used `accent`.
  - `TableRow` needs no jsx-a11y disable: a `<tr>` with `onClick` reports nothing. `Card`'s `<div>`
    does, so it carries one, with the reason.
  - Mobile sessions opens as a table on a wide screen, so its guard test checks the table first.

Settled in the roadmap (2026-11-25):

- Cards lift (`hover-lift`, `--move-sm`), the shadow deepens and the border takes a faint emerald
  tint. Table rows get an emerald wash; selected rows a slightly stronger one. Tokens only; under
  reduced motion the lift drops to zero.
- In selectable lists a click anywhere toggles selection; the item's name stays a link that opens
  it, and the `⋯` menu still works. In other lists a click opens the item. Buttons, links, menus and
  inputs inside a card or row never trigger the card or row click.

Settled in the brainstorm (2026-11-26):

- **"Open" means the record's tab or the details sheet.** No list has an edit dialog: every `⋯` →
  Edit already opens the record's tab. Lists without a record open their details sheet.
- **Only clickable items get the hover cue.** Mobile sessions has no record and no sheet: its cards
  and rows stay unclickable, with no lift and no emerald wash (its rows keep today's grey hover).
  The company link inside stays.
- **Hover scope:** cards and rows are built; sidebar items, workspace tabs and menu items are
  audited, and only what is missing or uneven is fixed, with the same `accent` wash where it fits.
- **Approach: a guarded click handler** on the card or row (not a stretched link, not a focusable
  row). Text stays selectable, selection works the same way, and nothing interactive is nested in
  an interactive role. The control already inside (name link, details button, checkbox) stays the
  keyboard and screen-reader path.
- **The row wash reuses `--accent`** (already an emerald-tinted wash: light
  `oklch(0.946 0.012 170)`, dark `oklch(0.323 0.038 176)`); no new `primary-subtle` token.

## Design

### 1. Hover look (I)

Applies only to items that have an item click (section 2).

- **Cards:** `interactive hover-lift cursor-pointer`, plus `hover:shadow-md` and
  `hover:border-primary/30`. The transition is `interactive`'s (`--duration-fast`,
  `--ease-standard`). Under reduced motion `--move-sm` is `0px`, so the lift drops; the shadow and
  border still change (they are not motion).
- **Table rows:** `cursor-pointer hover:bg-accent`. Selected rows: `bg-primary/10`, and
  `bg-primary/15` while hovered, so a selected row still answers the pointer. Rows without an item
  click keep today's `hover:bg-muted/50` and `data-[state=selected]:bg-muted`.
- **Keyboard parity:** an item with keyboard focus inside (`has-focus-visible`) takes the same
  tint, border and shadow as on hover (cards don't lift on focus, so the layout never jumps under
  the keyboard). Tabbing to a card's name link looks like hovering the card.
- **Stagger stays clean:** `CardGrid` puts `enter` on the `<li>`, never on the card, so the card's
  own `transform` is free for the lift (already the case since H).
- **Other surfaces (audit):** sidebar items, workspace tabs, the tab overflow menu and dropdown
  menu items are checked in light and dark. Fix only what is missing or uneven, using `accent`
  where it fits; record what changed in this spec's Decisions as a build refinement.

### 2. Click behaviour (J)

**The rule.** `src/lib/item-click.ts` exports `ignoresItemClick(event)`, a pure function of the
click event. A click on an item is ignored when:

1. its target, or an ancestor up to the item, is interactive: `a`, `button`, `input`, `select`,
   `textarea`, `label`, `[role="checkbox"]`, `[role="menuitem"]`, `[role="menu"]`,
   `[role="option"]`, or anything marked `data-item-click-ignore`;
2. its target is not inside the item's own DOM (`currentTarget.contains(target)` is false). React
   bubbles events from portals through the component tree, so without this a `⋯` menu item, a
   dialog or a sheet opened from the item would also trigger the item;
3. the user has a non-empty text selection inside the item (`window.getSelection()`), so dragging
   to copy text (a device ID, an email) never opens or toggles anything;
4. `event.defaultPrevented` is set.

`onClick` fires for the primary button only, so right-click is already excluded. A modifier click
on an item's blank area does what a plain click does (the workspace has no "open in background").

**The primitives.**

- `Card` gains `onItemClick?: () => void`. When set, it applies section 1's card classes and an
  `onClick` that calls `onItemClick` unless `ignoresItemClick(event)`; it sets `data-clickable`.
- `TableRow` gains the same `onItemClick`, with section 1's row classes.
- `DataTable` gains `onRowClick?: (row: TData) => void`. With `selection` set, a row click toggles
  that row (`row.toggleSelected()`) and `onRowClick` is not used: selection wins, as decided.
  Without either, rows are as today.

No role, `tabIndex` or key handler is added to cards or rows. The inner control is the accessible
path; the item click is a pointer convenience with the same result.

**Per list** (both views; both portals; the same components inside a company's record):

| A click on the item | Lists | Same as |
| --- | --- | --- |
| Opens the record's tab (`navigate(paths.*)`) | Companies, Subscriptions, Users, Applications, Staff | the name link |
| Opens the details sheet | Audit log, Notifications, Deliveries | the existing details button |
| Toggles selection | Devices | the card's or row's checkbox |
| Nothing | Mobile sessions | — |

On Devices the `⋯` menu, the company and user links, and the Approve and Deny buttons act on their
own (rule 1). On touch, a tap is a click; a scroll never fires one.

### 3. Docs

- `docs/design-system.md`: under Motion, the clickable-item hover and focus cue; under DataTable,
  `onRowClick` and the row toggle under `selection`; `Card`'s `onItemClick` under UI primitives.
- `docs/list-screens.md`: a "Clickable items" section (what a click does per kind of list, the
  ignore rule, `onRowClick`, selection wins), and a line in "Selection and bulk actions".
- `docs/superpowers/polish-roadmap.md`: I and J ticked.

## Testing

- **Unit:**
  - `ignoresItemClick`: each interactive kind, `data-item-click-ignore`, a target outside the item
    (portal), a text selection inside the item, `defaultPrevented`, and a plain click on text.
  - `Card` and `TableRow` with and without `onItemClick` (classes, `data-clickable`, the click).
  - `DataTable`: `onRowClick` fires for a cell click but not for a click on the sort button, a
    link or a menu in a cell; under `selection` a row click toggles the row.
  - Per list: one test for its item action (opens the tab, opens the sheet, toggles, or nothing on
    Mobile sessions), plus "a `⋯` menu item doesn't also open the item" on Companies.
- **E2E** (`e2e/clickable-items.spec.ts`): a company card's blank area opens its tab; a company
  table row opens it; a device row and a device card toggle selection; choosing a `⋯` menu item
  doesn't open the card; a drag across a card's text opens nothing. Axe on Companies and Devices.
- **Browser:** the hover and focus cues on the `web-mocks` preview, in light and dark, and with
  reduced motion emulated.
- `pnpm lint && pnpm typecheck && pnpm test`, then `pnpm test:e2e`.

## Out of scope

- A device record page (Devices has none; its click toggles selection).
- Making Mobile sessions clickable.
- Opening an item in a background workspace tab on a modifier click.
- Restyling hover states that are already consistent (ghost buttons, inputs).

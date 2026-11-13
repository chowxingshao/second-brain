---
created: 2026-11-13
tags: [react-bedrock, frontend, react, design-system]
---

# react-bedrock - Design System

The token file, theming, the component library, variant axes, icons,
motion, the async-state components, `DataTable`, Storybook and the
three-file customization checklist. The rules for using all of it are in
[[react-bedrock - UI Rulebook]].

Related: [[react-bedrock]] · [[react-bedrock - UI Rulebook]] · [[react-bedrock - Starting a New Project]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - Tooling and Generators]] · [[react-bedrock - Decisions]] · [[React]] · [[Design]]

Last checked against source: 2026-11-13

## The idea

Three files carry the look of the whole app. A project edits them once and
no component changes.

| Change | File | Scope |
| --- | --- | --- |
| Colours, shape, density, motion | `src/styles/tokens.css` | Every component |
| The icon set | `src/components/ui/icons.ts` | Every icon |
| Per-component defaults | `defaultVariants` in `src/components/ui` | One component, app-wide |

Work top to bottom: a token first, then the icon barrel, then a default
variant only when no global knob does the job.

## Tokens

Everything is defined once in `src/styles/tokens.css`. Tailwind v4 reads
the tokens through `@theme inline` in `src/styles/globals.css`, so a token
change restyles every component.

| Group | Tokens | Utilities |
| --- | --- | --- |
| Colour roles | `--background`, `--foreground`, `--card`, `--popover`, `--primary`, `--secondary`, `--muted`, `--accent`, `--destructive`, `--success`, `--warning`, `--info`, each with a `-foreground`; `--border`, `--input`, `--ring`, `--overlay` | `bg-primary`, `text-primary-foreground`, `border-border`, `bg-overlay` |
| Charts | `--chart-1` to `--chart-5` | `bg-chart-1` |
| Sidebar | `--sidebar`, `--sidebar-foreground`, `--sidebar-primary`, `--sidebar-accent`, `--sidebar-border`, `--sidebar-ring` | `bg-sidebar` |
| Shape | `--radius` | `rounded-xs` to `rounded-2xl`, all derived from it |
| Lines | `--border-width`, `--border-width-strong` | `border`, `divide-x` follow `--border-width` |
| Density | `--density` (default `1`), `--control-h-sm`, `--control-h-md`, `--control-h-lg` | Used by the `size` variants of Input and SelectTrigger |
| Type | `--font-sans`, `--font-mono`, `--text-display` to `--text-caption` | `font-sans`, `text-display` to `text-caption` |
| Focus | `--ring-width` (3px), `--ring-offset` (0px) | |
| Elevation | `--shadow-color`, `--shadow-xs` to `--shadow-lg` | `shadow-xs` to `shadow-lg` |
| Layers | `--z-sticky`, `--z-dropdown`, `--z-modal`, `--z-toast` | `z-sticky`, `z-dropdown`, `z-modal`, `z-toast` |
| Motion | `--duration-fast`, `-normal`, `-slow`; `--ease-standard`, `-emphasized`, `-entrance`, `-exit`; `--move-sm`, `-md`, `-lg` | `duration-fast`, `ease-standard` |

Notes:

- Colours are OKLCH, so shades with the same lightness look equally bright.
- Every shadow is built from `--shadow-color`. Change it once to retint all
  elevation.
- Under `prefers-reduced-motion`, the duration and move tokens drop to
  zero.
- Tailwind's default transition duration is set to `--duration-normal`, so
  a plain `transition` utility follows the token.
- Enter and exit fades on Popover, DropdownMenu, Select and Tooltip use
  tw-animate-css's own 150 ms, which is not a token.

### Type scale

| Utility | Size / line height | Weight | Use |
| --- | --- | --- | --- |
| `text-display` | 2.25rem / 2.5rem | 600 | Hero headline, rarely used |
| `text-title` | 1.5rem / 2rem | 600 | Page title (`h1`), dialog titles |
| `text-heading` | 1.25rem / 1.75rem | 600 | Section and card headings |
| `text-body` | 0.875rem / 1.25rem | inherit | Running text, same as `text-sm` |
| `text-label` | 0.8125rem / 1rem | 500 | Form labels, table headers |
| `text-caption` | 0.75rem / 1rem | inherit | Helper text, timestamps, same as `text-xs` |

## Rebranding

1. Edit `src/styles/tokens.css` only.
2. Change `--primary` and `--primary-foreground` in three blocks: `:root`
   (light), `.dark`, and the `@media (prefers-color-scheme: dark)`
   fallback. The fallback must equal `.dark`; `src/styles/tokens.test.ts`
   checks it.
3. Change `--radius` for rounder or sharper corners, `--density` for
   taller or shorter controls.
4. Brand font: self-host the files in `public/fonts/`, add `@font-face` to
   `tokens.css`, put the family first in `--font-sans`. The template makes
   no external font requests.
5. Check contrast: 4.5:1 for text on each `*-foreground` pair, 3:1 for
   `--ring` against the background. The Storybook Foundations page shows
   the live ratios.

```css
:root {
  --radius: 1rem;                    /* was 0.625rem */
  --density: 0.9;                    /* every control 10% shorter */
  --primary: oklch(0.55 0.2 260);    /* was oklch(0.205 0 0) */
}
```

## Dark mode

- Class-based: `<html class="dark">` or `<html class="light">`. The `dark:`
  variant is available.
- `ThemeToggle` offers Light, Dark and System. The choice is stored under
  the `theme` key.
- Read or set it with `useThemeMode()` and `useSetThemeMode()`.
- No flash: `<script id="theme-bootstrap">` in `index.html` sets the class
  before first paint. It duplicates the storage prefix logic, and
  `src/stores/theme-bootstrap.test.ts` runs the real script against the
  real store so drift fails the suite.

## Components

`src/components/ui/` holds shadcn/ui components (Radix primitives,
`new-york` style) that the repo owns. Edit them freely. All merge classes
with `cn()` from `src/lib/cn.ts`.

| Kind | Components |
| --- | --- |
| Actions | Button, DropdownMenu |
| Form controls | Input, Textarea, Label, Select, Checkbox, RadioGroup, Switch, Form, DatePicker, Calendar |
| Display | Card, Badge, Avatar, Separator, Table, Tabs, Breadcrumb, Pagination |
| Overlays | Dialog, AlertDialog, Sheet, Popover, Tooltip |
| Loading | Skeleton, Spinner |
| Composites | DataTable, DatePicker |
| Other | ThemeToggle, Icon and the icon barrel |

`src/components/layout/` is the app shell: AppShell, Sidebar, Header,
UserMenu, PageHeader, AuthLayout, AppFooter, LanguageSwitcher,
RouteProgress.

### Variants

- Button variants: `default`, `secondary`, `outline`, `ghost`,
  `destructive`, `link`. Sizes: `sm`, `md`, `lg`, `icon`.
- Badge adds `success`, `warning`, `info`.
- A new variant is one entry in the component's `cva()` call, built only
  from token utilities, plus a story.

### Variant axes

Independent of `variant`. Every axis defaults to the previous appearance
and is emitted as a data attribute (`data-shape`, `data-tone`, `data-size`,
`data-elevation`).

| Component | Axis | Values | Default |
| --- | --- | --- | --- |
| Button, Badge, Input | `shape` | `default`, `rounded`, `pill`, `square` | `default` |
| Button, Badge | `tone` | `solid`, `soft`, `outline` | `solid` |
| Input, SelectTrigger | `size` | `sm`, `md`, `lg` | `md` |
| Card | `elevation` | `default`, `flat`, `outline`, `raised` | `default` |

- `tone` is defined only for `variant="default"` and
  `variant="destructive"`. On other variants it is a no-op. Widening it
  needs a contrast check per colour.
- `Input`'s `size` is the variant, not the native HTML attribute. Use a
  width class for width.
- To change a default app-wide, edit `defaultVariants`. Button and Badge
  repeat their defaults in the function signature, so change both places.

### DatePicker

- Composes Popover and Calendar (react-day-picker), formats with
  `formatDate`, follows the UI language.
- In a form, wrap it in `<FormControl>` and spread the whole field:
  `<DatePicker {...field} />`. Passing only `value` and `onChange` loses
  focus-on-error and touched tracking.
- The value is a `Date` at local midnight. Send it with `formatISODate`.
- The bare `Calendar` has English labels unless `labels` is passed, and its
  dropdown caption layout is not localised.

## Adding a shadcn component

```bash
pnpm ui:add accordion
pnpm lint:fix && pnpm test
```

- If the CLI offers to overwrite an existing file, answer **n**. Without a
  terminal: `printf 'n\n' | pnpm ui:add calendar`. If nobody answers, the
  CLI writes nothing and still exits 0.
- Never run `--overwrite` on an existing component. It discards the repo's
  hand fixes: translated labels, token utilities, Button's `md` size,
  Badge's extra variants, the self-providing Tooltip.

`scripts/ui-add.mjs` rewrites the fetched file automatically:

| shadcn output | Becomes |
| --- | --- |
| `import { cn } from "cn"` | `@/lib/cn` |
| `@/components/ui/button` | `./button` |
| `ring-[3px]`, `ring-ring/50` | `ring-3`, `ring-ring` |
| `bg-black/50` | `bg-overlay` |
| `text-white` on destructive | `text-destructive-foreground` |
| `z-50` | `z-modal` or `z-dropdown` |
| `duration-150`, `-200`, `-300`, `-500` | `duration-fast`, `-normal`, `-slow`, `-slow` |
| `rounded-[4px]`, `rounded-[2px]` | `rounded-sm`, `rounded-xs` |

Still by hand: translate English strings, route `lucide-react` imports
through the icon barrel, replace pixel offsets and raw layers, and fix
whatever the token guard reports.

## Icons

`src/components/ui/icons.ts` is the only file that imports `lucide-react`.
It re-exports each icon under a semantic name.

- Name by role: `Delete`, `Edit`, `Add`, `Export`, `Retry`, `Warning`,
  `Success`, `Dashboard`, `ThemeDark`. Geometric icons keep geometric
  names: `ChevronDown`, `ArrowUp`, `More`.
- Swapping one icon is a one-line edit. Swapping the set means changing
  the import source and keeping the exported names.
- A custom SVG goes in the same file as a plain component.
- An alias that collides with a name in the importing file gets a `Glyph`
  suffix (`Spinner as SpinnerGlyph`).
- The `Error` alias shadows the global `Error` where imported. Do not
  import it in a file that also needs `new Error()`.

`<Icon icon={Warning} size="lg" label={…} />` is for a standalone icon.

| Prop | Meaning |
| --- | --- |
| `size` | `sm`, `md`, `lg`, `xl` map to `size-3`, `size-4`, `size-5`, `size-6` |
| `label` | Makes the icon meaningful: `role="img"` and `aria-label`. Without it the icon is `aria-hidden` |
| `icon` | A component object, never a string |

`IconComponent` is the prop type for "an icon", so a swapped set never
leaks into component signatures. The `UI/Icons` story shows every icon in
the barrel.

## Motion

CSS utilities in `src/styles/globals.css`, built on the motion tokens.
Opt-in: nothing moves until a class is added.

| Utility | Effect |
| --- | --- |
| `interactive` | Smooth transition of transform, colour and shadow |
| `press` | `scale(0.97)` while `:active` |
| `hover-lift` | Rises by `--move-sm` on hover |
| `enter`, `exit` | One-shot fade and rise, fade and drop |
| `stagger` | On a parent, delays each `enter` child by `--stagger` (50 ms), up to 8 children |
| `shimmer` | Looping sheen for skeletons; runs once under reduced motion |
| `scroll-fade` | Fades in on scroll where `animation-timeline: view()` is supported |

```tsx
<Card className="interactive press hover-lift">…</Card>
```

Rules:

- Write every effect so the un-animated DOM is the final, visible state.
- Never hand-roll a `transition` with a literal duration or a `@keyframes`
  block in a component. The token guard fails on ad-hoc keyframes.
- `useGsap` is for orchestration CSS cannot express. It is guarded by
  reduced motion and stays out of the bundle unless used.

## Async state components

From `@/components/feedback`.

| Component | Use |
| --- | --- |
| `Spinner` | Inline loading |
| `PageLoader` | Full-page or section loading; the lazy-route fallback |
| `Skeleton` | A base shimmer block |
| `Delayed` | Renders children only after 200 ms |
| `TableSkeleton`, `CardSkeleton`, `ListSkeleton`, `FormSkeleton`, `DetailSkeleton` | Ready-made skeletons |
| `EmptyState` | Icon, title, description, optional action |
| `ErrorState` | Friendly message and **Try again**; technical details in development only |
| `QueryState`, `AsyncBoundary` | Pick the right state automatically |
| `ForbiddenState`, `NotFoundState` | The 403 and 404 views |
| `OfflineBanner` | A banner while offline, in an always-present `role="status"` region |

One `h1` per page: `PageHeader` renders it and the state components use an
`h2`. A view that replaces the whole page takes the `h1` itself with
`headingLevel={1}`.

## DataTable

`@/components/ui/data-table` wraps TanStack Table v9. It is server-driven:
the caller owns `sorting` and `pagination` state, usually synced to the
URL, and fetches the matching page.

- Use `placeholderData: keepPreviousData` so the table and pager stay
  mounted across page and sort changes. Without it focus falls back to the
  page.
- Render it inside `QueryState`, which supplies loading, empty and error.
  A failed query must never fall through to "Nothing here yet".
- Omit `sorting` to disable sorting, `pagination` to hide the pager.
- Define columns outside render or in `useMemo`.
- Unusable pager buttons are `aria-disabled`, not disabled, so a keyboard
  user keeps focus on the last page. The cost is four inert tab stops on a
  single-page list.

## Storybook

- `pnpm storybook` at `http://localhost:6006`; `pnpm storybook:build`
  writes `storybook-static/`.
- Storybook 10 on `@storybook/react-vite`, with the docs and a11y addons.
- Every primitive has `src/components/ui/<name>.stories.tsx` showing all
  variants. Stories are CSF3, titled `UI/<Name>`, `Feedback/<Name>` or
  `Layout/<Name>`.
- Toolbars switch Theme and Locale. The Accessibility panel runs axe on
  the current story.
- Demo copy in stories may be plain English.

### The showcase

MDX pages in `src/stories/`, helpers in `src/components/showcase/`
(`ColorPair`, `StateMatrix`, `previewState`, a dependency-free WCAG
contrast function).

| Section | Shows |
| --- | --- |
| `Design System/Overview` | What the showcase covers |
| `Design System/Foundations` | Colour roles with live contrast ratios, chart and sidebar palettes, type, spacing, density, radius, elevation, motion, icons |
| `Foundations/Tokens` | The token reference |
| `Design System/Components` | Every primitive as a variant-by-state matrix, then composed components, overlays, async states |
| `Design System/Do and Don't` | Side-by-side pairs for the most-breakable rules |
| `Design System/Recipes` | Short patterns built from tokens and components |
| `Design System/Example Screen` | One full screen with no one-off styling |

After rebranding, open the showcase to check the new look in one place.

## Design System v2

Built 2026-10-15 to 2026-10-16, merged, not yet tagged.

| Phase | Added |
| --- | --- |
| 1 Tokens | Border width, motion easing and distance, the type scale, density, focus ring, `--shadow-color`, chart and sidebar roles |
| 2 Variants | `shape`, `tone`, `size`, `elevation` axes |
| 3 Icons | The barrel, `<Icon>`, `IconComponent`, the lucide import ban |
| 4 Motion | The CSS utilities and `useGsap` |
| 5 Rulebook | `docs/rules/` and `docs/customization.md` |
| 6 Showcase | The Storybook pages and helpers |

Breaking changes for projects on `v0.1.0` are listed in [[react-bedrock]].

## Open questions

- `docs/design-system.md` still says the density and focus tokens have no
  utilities "yet" and that "no component uses" the type scale. Phase 2
  shipped the Input and SelectTrigger sizes on the density tokens, so the
  table is behind. I did not check whether the focus-ring tokens are used
  by any component.
- Are `text-title` and the other semantic sizes adopted by `PageHeader`
  and the dialogs, or still only defined?
- The 150 ms overlay fades from tw-animate-css sit outside the token
  system.
- No Figma library mirrors the tokens. A rebrand is checked in Storybook
  only. See [[Figma]].

## Source docs

- `react-bedrock/docs/design-system.md` — tokens, components, variants,
  icons, motion, showcase, async states, DataTable
- `react-bedrock/docs/customization.md` — the three-file checklist
- `react-bedrock/docs/superpowers/specs/2026-10-15-design-system-v2-design.md`
  — the v2 design
- `react-bedrock/src/styles/tokens.css`, `globals.css`
- `react-bedrock/src/components/`, `src/stories/`, `.storybook/`
- `react-bedrock/scripts/ui-add.mjs`

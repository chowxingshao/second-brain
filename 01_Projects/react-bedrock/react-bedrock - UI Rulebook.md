---
created: 2026-11-13
tags: [react-bedrock, frontend, react, design-system, rules]
---

# react-bedrock - UI Rulebook

The rules for building UI on the template: styling, composition, forms and
icons. Each rule has its reason and what enforces it. What the tokens and
components are is in [[react-bedrock - Design System]].

Related: [[react-bedrock]] · [[react-bedrock - Design System]] · [[react-bedrock - Forms and Validation]] · [[react-bedrock - Testing]] · [[react-bedrock - Translations and Formatting]] · [[React]] · [[Design]]

Last checked against source: 2026-11-13

## How to read this

The repo's rulebook lives in `docs/rules/`, one page each for styling,
composition, forms and icons. Every rule there has an Incorrect and a
Correct example.

Two kinds of rule:

- **Enforced**: breaking it fails `pnpm lint`, `pnpm typecheck` or
  `pnpm test`.
- **Convention**: nothing checks it. Reviewers do.

Most styling and icon rules are enforced. Every composition rule and most
form rules are conventions.

## Styling

| Rule | Why | Enforced by |
| --- | --- | --- |
| Semantic colours only (`bg-card`, `text-muted-foreground`). No hex, no palette classes (`bg-white`, `text-red-500`) | A rebrand or dark mode needs no component change | Token guard: `hex colour`, `raw palette colour` |
| No arbitrary pixel values (`w-[13px]`) | Spacing and radius come from the scale | Token guard: `arbitrary pixel value` |
| Borders through the bare `border` utility; `border-2` for a heavier line | One edit to `--border-width` thickens every border | Token guard, plus the wiring check in `src/styles/globals.test.ts` |
| No raw z-index (`z-50`). Use `z-sticky`, `z-dropdown`, `z-modal`, `z-toast` | Named layers always stack in the right order | Token guard: `raw z-index` |
| Durations from the scale (`duration-fast`, `-normal`, `-slow`) | They drop to zero under reduced motion; a literal does not | Token guard: `raw duration` |
| Motion through the utilities or `useGsap`. No ad-hoc `@keyframes` | Both honour reduced motion | Token guard: `ad-hoc @keyframes`; ESLint GSAP ban; `use-gsap.guard.test.ts` |
| `cn()` for conditional classes | It resolves conflicting Tailwind classes; string concatenation does not | Convention |
| Use a built-in variant before a `className` override | An override duplicates the variant and breaks when it changes | Convention |
| Shape through the `shape` prop, not a `rounded-*` class | The corner style stays one prop | Convention |
| `size-*` over separate `w-` and `h-`; `gap` over `space-*` | One utility for a square; `gap` survives wrapping and reordering | Convention |

The token guard is `src/test/design-tokens.guard.test.ts`. For a justified
one-off, put the comment `design-tokens-guard-ignore` on the line and say
why.

Pixel offsets that the scale does not cover use the spacing scale
(`translate-y-0.5`) or `--spacing(n)` inside `calc()`, never `[2px]`.

## Composition

All conventions.

| Rule | Why |
| --- | --- |
| Use the primitives (`Separator`, `Skeleton`, `Badge`), not custom markup | Hand-rolled markup drifts from the tokens and misses accessibility defaults |
| `Button` has no `isLoading`. Disable it and render a `Spinner` beside the label | Disabling also blocks a second click. The spinner is `aria-hidden` because the label names the action |
| Pick the overlay by what the user is doing | See the table below |
| Confirm a destructive action with `useConfirm`, not a hand-built `AlertDialog` | One confirmation at a time, focus handled |
| `Dialog` and `Sheet` always have a title | A screen reader announces a modal by its title. Hide it with `sr-only` if the design shows none |
| Lay a card out with its parts | Spacing, title style and the action slot come from the component |
| Empty, error and loading go through `EmptyState`, `ErrorState`, `QueryState`, `AsyncBoundary` and the skeleton presets | No bespoke "no data" markup; delay, cached-data and retry behaviour come for free |

### Overlay choice

| Component | Use it for |
| --- | --- |
| `Dialog` | A focused task in a modal that traps focus: an edit form, a picker |
| `AlertDialog` | A destructive or irreversible confirmation |
| `Sheet` | A panel anchored to a screen edge: filters, a secondary detail view |
| `Popover` | Transient UI anchored to a trigger: a date picker, a small form |
| `Tooltip` | A short hint on hover or focus. Never the only home of essential text |
| `DropdownMenu` | A list of actions or a selection menu |

### Card anatomy

`CardHeader`, `CardTitle`, `CardDescription`, `CardAction`, `CardContent`,
`CardFooter`. `Card` takes `elevation`.

`CardTitle` renders a `div`, not a heading. A page has exactly one `h1`,
from `PageHeader`. Give a card its own heading element only when the
document outline needs one.

## Forms

| Rule | Why | Enforced by |
| --- | --- | --- |
| Build fields with `Form`, `FormField`, `FormItem`, `FormLabel`, `FormControl`, `FormMessage`, `FormDescription` | The parts wire up `htmlFor`, `id`, `aria-invalid` and `aria-describedby` | Convention |
| Use the repo's controls: `Input`, `Textarea`, `Select`, `Checkbox`, `RadioGroup`, `Switch`, `DatePicker` | Shared tokens, focus ring and invalid styling. A native `<select>` has none | Convention |
| One Zod schema in the feature's `schemas/` folder is the source of validation | No hand-rolled error strings, no duplicated rules in `register` options | Convention |
| Disable submit while `isSubmitting` and show a `Spinner` | Blocks a double submit and shows progress | Convention |
| User-facing text goes through `t()` | A literal breaks the second language | ESLint `react/jsx-no-literals`, for JSX text only |

Details:

- With `Select`, `FormControl` wraps the `SelectTrigger`, not the whole
  `Select`.
- Number fields bind with `valueAsNumber`.
- `FormDescription` goes between `FormControl` and `FormMessage`.
- Attribute strings (`placeholder`, `aria-label`) follow the translation
  rule but nothing lints them.

The mechanics behind these rules are in
[[react-bedrock - Forms and Validation]].

## Icons

| Rule | Why | Enforced by |
| --- | --- | --- |
| Import icons from `@/components/ui/icons`, never from `lucide-react` | Swapping the set is a one-file change | ESLint `no-restricted-imports`; `icons.guard.test.ts` |
| Pass component objects, not string keys | Type-safe, tree-shakeable | The `IconComponent` type: a string fails typecheck |
| No sizing class on an icon inside a component that sizes its SVG | `Button` already sizes a child SVG to `size-4` | Convention |
| Use `<Icon>` for a standalone icon | Uniform size and the right accessibility default | Convention |

To use a glyph the barrel lacks, add a semantic alias to `icons.ts` first.

## Do and don't

The pairs that are easiest to get wrong.

| Don't | Do |
| --- | --- |
| `className="bg-white text-gray-900"` | `className="bg-card text-card-foreground"` |
| `className="w-[13px]"` | A step on the spacing scale |
| `className="z-50"` | `className="z-modal"` |
| `className="duration-300"` | `className="duration-slow"` |
| A `@keyframes` block in a component | `className="enter"` or `useGsap` |
| `` className={`btn ${active ? 'on' : ''}`} `` | `className={cn('btn', active && 'on')}` |
| `<Button className="rounded-full">` | `<Button shape="pill">` |
| `import { X } from 'lucide-react'` | `import { Delete } from '@/components/ui/icons'` |
| `<Button isLoading>` | `<Button disabled={pending}>` with a `<Spinner />` |
| A hand-built confirm modal | `await confirm({ title, destructive: true })` |
| `<p>No items</p>` | `<EmptyState title={t('…')} />` |
| `<p>Save</p>` | `<p>{t('actions.save')}</p>` |
| A `Dialog` with no title | `<DialogTitle className="sr-only">` |

The same pairs render live in Storybook under `Design System/Do and
Don't`.

## What guards the rulebook itself

`src/test/docs-rulebook.guard.test.ts` checks that the four rule pages and
`docs/customization.md` exist and are linked from `CLAUDE.md`, `README.md`,
`docs/design-system.md` and the new-project guide.

## Open questions

- Every composition rule is a convention. Some could be linted: a `Dialog`
  without a `DialogTitle`, a native `<select>`, a `className` containing
  `rounded-` on a component that has `shape`.
- The `design-tokens-guard-ignore` escape hatch has no review step. A count
  of ignores in CI output would show drift.
- Untranslated attribute strings are the largest unenforced gap, shared
  with [[react-bedrock - Translations and Formatting]].

## Source docs

- `react-bedrock/docs/rules/styling.md` — 10 styling rules
- `react-bedrock/docs/rules/composition.md` — 6 composition rules
- `react-bedrock/docs/rules/forms.md` — 5 form rules
- `react-bedrock/docs/rules/icons.md` — 4 icon rules
- `react-bedrock/src/test/design-tokens.guard.test.ts`,
  `src/test/docs-rulebook.guard.test.ts`
- `react-bedrock/eslint.config.js`

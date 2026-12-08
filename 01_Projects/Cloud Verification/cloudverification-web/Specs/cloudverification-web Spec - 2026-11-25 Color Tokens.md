---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-25-color-tokens-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-25-color-tokens-design.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-25-color-tokens-design.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Colour tokens and attention states: design

Sub-project A of the November 2026 polish round. Later sub-projects (B form fields, C app shell,
D page header, E sign-in page, F API cleanup, G staff rules and invitations) get their own specs.

## Goal

The app is black, white and grey today. Give it an emerald brand colour, make greys a little
warmer to the brand, and make everything that should catch the eye (status chips, errors,
warnings, destructive actions) use the right colour. The work is done in the design tokens,
with the few component changes the tokens can't do alone.

## Decisions

- **Green reach: accent + tinted neutrals.** Emerald goes on buttons, links, focus rings, the
  active sidebar item and the active tab. Greys carry a faint hint of the same hue. The sidebar
  stays light (mist grey), not a solid green block.
- **Status chips are soft by default:** a pale tint with dark text of the same hue and a thin
  border. Solid chips stay available.
- **Approach: tokens + attention audit.** Not tokens only (errors and destructive menu items
  would barely change), and no full 50-950 shade ramps (about 40 tokens nothing needs yet).
- The taste skill was consulted for colour calibration only (one accent, desaturated status
  colours, no pure black or white, hierarchy that works in both modes, WCAG AA). Its layout
  rules target landing pages and do not apply to this admin app.

## 1. Palette

Values are written in OKLCH in `src/styles/tokens.css`. The hex values below are the targets
approved in brainstorming. A value may move slightly if the contrast tests (section 4) need it;
the hue and role must not change.

### Light (`:root`)

| Token | Target | Notes |
| --- | --- | --- |
| `--primary` | `#1F6F5F` | The user's reference colour, about `oklch(0.49 0.08 176)` |
| `--primary-foreground` | `#FFFFFF`-ish off-white | About 6:1 on primary |
| `--background` | `#F7F9F8` | Faint green-cool tint |
| `--card`, `--popover` | `#FFFFFF`-ish | Cards lift off the page without shadows |
| `--foreground`, `--card-foreground`, `--popover-foreground` | `#17201E` | Green-tinted near-black ink |
| `--muted`, `--secondary` | about `#EEF1F0` | Mist grey |
| `--muted-foreground` | about `#5E6B68` | At least 4.5:1 on background, card and muted |
| `--accent` | about `#E6F0EC` | Faint green wash: hover and selected rows, menus |
| `--accent-foreground` | about `#17574A` | Dark emerald |
| `--border`, `--input` | `#DDE3E1` | |
| `--ring` | emerald, at least 3:1 on background | |
| `--success` | `#2F7D45` | Leaf green, clearly a different hue from primary |
| `--warning` | `#E0A419` | Amber; `--warning-foreground` stays dark |
| `--destructive` | `#C7352D` | |
| `--info` | `#2563B8` | |
| `--sidebar` | `#F0F3F2` | Mist grey |
| `--sidebar-accent` | `#DDEBE6` | Active item pill |
| `--sidebar-accent-foreground` | `#17574A` | |
| `--sidebar-primary` | `--primary`'s value | |
| `--sidebar-border` | `#DDE3E1` | |
| `--sidebar-ring` | emerald | |
| `--chart-1` … `--chart-5` | emerald, blue, amber, plum, coral | Harmonised with the palette |

### Dark (`.dark`, and the identical `prefers-color-scheme` fallback)

| Token | Target |
| --- | --- |
| `--background` | `#111917` |
| `--card`, `--popover` | `#18211F` |
| `--foreground` | `#E7EEEC` |
| `--muted-foreground` | about `#9AA8A4` |
| `--border` | `#2A3532` |
| `--primary` | `#5CC0A4`, with dark `--primary-foreground` `#0E1F1A` |
| `--sidebar` | `#141C1A` |
| `--sidebar-accent` / `-foreground` | `#1D3A33` / `#8FDCC4` |
| `--success` | `#4CC17A` |
| `--warning` | `#F0B93A` |
| `--destructive` | `#E5534B`, with dark `--destructive-foreground` |
| `--info` | `#6FA3F0` |

Every existing token name is kept. Only values change, so every existing `bg-primary`,
`text-destructive`, `bg-accent` … picks up the new palette without code changes.

## 2. New tokens: subtle pairs

Eight new colour tokens, defined in `:root`, `.dark` and the fallback block, and exposed through
the `@theme inline` block in `globals.css`:

| Token pair | Light (bg / text) | Dark (bg / text) |
| --- | --- | --- |
| `--success-subtle` / `--success-subtle-foreground` | `#E3F3E6` / `#1E5C30` | `#173A24` / `#8FD9A5` |
| `--warning-subtle` / `--warning-subtle-foreground` | `#FBF1D9` / `#7A4E08` | `#3D2E0C` / `#F2C45E` |
| `--destructive-subtle` / `--destructive-subtle-foreground` | `#FCE7E5` / `#9A2620` | `#45191A` / `#F5A09A` |
| `--info-subtle` / `--info-subtle-foreground` | `#E3EDFA` / `#1C4E91` | `#16294A` / `#9CC1F5` |

Utilities: `bg-success-subtle`, `text-success-subtle-foreground`, and so on. Borders on soft
chips and alerts use the base colour at reduced alpha (`border-success/30`), so no border tokens
are added.

## 3. Components

### Badge (`src/components/ui/badge.tsx`)

- `defaultVariants.tone` changes from `solid` to `soft`.
- Add `soft` compound variants for `success`, `warning`, `info` and `secondary` (only `default`
  and `destructive` have one today). Soft = `bg-{x}-subtle text-{x}-subtle-foreground
  border-{x}/30`; `secondary` soft = `bg-muted text-muted-foreground border-border`; `default`
  soft keeps `bg-primary/10 text-primary`.
- `StatusBadge` and the other mapped badges become soft through the default. Call sites that
  must stay loud pass `tone="solid"`. Update badge tests and stories.

### Alert (new, `src/components/ui/alert.tsx`)

- Written by hand after shadcn's `alert` structure, styled only through tokens.
- Variants: `destructive` (default for form errors), `warning`, `info`, `success`. Each is
  `bg-{x}-subtle text-{x}-subtle-foreground border-{x}/30`, an icon from the icon barrel
  (`@/components/ui/icons`), an optional `AlertTitle` and an `AlertDescription`.
- The root keeps `role="alert"` for `destructive` and `warning`, `role="status"` for `info` and
  `success`, so screen readers and existing `getByRole('alert')` tests keep working.
- Stories for every variant; a unit test for roles and variants.

Replace the bare form-level error line (`<p role="alert" className="text-sm text-destructive">`)
with `<Alert variant="destructive">` in:

- `src/app/routes/login.tsx`
- `src/features/account/components/change-password-form.tsx`, `forgot-password-page.tsx`
- `src/features/applications/components/application-form.tsx`
- `src/features/companies/components/company-create-form.tsx`, `company-database-section.tsx`
  (both places), `company-maps-form.tsx`, `company-profile-form.tsx`
- `src/features/staff/components/new-staff-form.tsx`, `staff-password-form.tsx`,
  `staff-profile-form.tsx`
- `src/features/subscriptions/components/new-subscriptions-form.tsx`,
  `subscription-terms-form.tsx`
- `src/features/users/components/new-user-form.tsx`, `user-profile-form.tsx`

Left as they are: `config-error-screen.tsx` (a full-page heading, shown before the app can
render), `error-state.tsx` (already an icon treatment, picks up new values),
`image-upload.tsx` (a field-level message, which belongs to sub-project B), and field-level
`FormMessage` text.

The login page's "password changed" status line becomes `<Alert variant="success">`.

### Destructive actions

- Row action menus: items that deactivate, suspend, delete, remove, revoke or block a record get
  `variant="destructive"` on `DropdownMenuItem` (the variant already exists). Today that is the
  Deactivate item in `company-actions.tsx` (only when it deactivates) and the matching items in
  `device-actions.tsx`; the implementation checks every `DropdownMenuItem` in `src/features`.
- Record pages (`application-record-page.tsx`, `staff-record-page.tsx`) keep their destructive
  button. Destructive buttons placed among ordinary actions use the existing soft destructive
  tone so they don't outweigh the primary action.
- `useConfirm` already styles the confirm button destructive when asked; check every
  destructive call site passes `destructive: true`.

### Unchanged, picks up new values

The offline banner (`bg-warning`), the tab's unsaved-changes dot (`bg-warning`), toasts' icons,
`error-state`'s icon circle.

## 4. Contrast is tested

- Add `src/lib/color.ts`: `parseOklch(value)`, `oklchToRgb({ l, c, h, alpha })` (OKLab to linear
  sRGB to gamma sRGB, clamped) and the WCAG `relativeLuminance` / `contrastRatio`. Move the WCAG
  maths out of `src/components/showcase/contrast.ts`, which then imports it.
- Unit tests for `color.ts` against known values (`#1F6F5F`, white, black).
- `src/styles/tokens.test.ts` adds, for light and dark:
  - each `X` / `X-foreground` pair (primary, secondary, muted, accent, destructive, success,
    warning, info, card, popover, sidebar, sidebar-accent, sidebar-primary) is at least 4.5:1;
  - each `X-subtle` / `X-subtle-foreground` pair is at least 4.5:1;
  - `--muted-foreground` is at least 4.5:1 on `--background`, `--card` and `--muted`;
  - `--ring` is at least 3:1 on `--background`;
  - the eight subtle tokens exist in light, dark and the fallback (the existing fallback test
    already covers equality).
- Alpha values (`--border` in dark, `--overlay`) are skipped by the contrast checks.

## 5. Docs and Storybook

- `docs/design-system.md`: the palette, the subtle pairs and when to use subtle vs solid, the
  Alert component, destructive menu items.
- `docs/customization.md`: the new tokens in the rebrand checklist.
- `src/styles/foundations.stories.tsx`: swatches for the subtle pairs; the showcase uses the
  shared `color.ts`.

## Testing

- `pnpm lint && pnpm typecheck && pnpm test` (the design-token guard test must keep passing: no
  raw colours outside `tokens.css`).
- `pnpm test:e2e`: the axe checks catch colour-contrast regressions on the key pages in the
  default theme.
- Look at the app in light and dark in the browser preview: sign-in, a list page with status
  chips, a form with an error, a row action menu.

## Out of scope

Fonts, radius and shadows; the sidebar and tab layout (C); form field spacing and required
markers (B); the sign-in page layout (E).

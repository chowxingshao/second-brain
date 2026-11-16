---
created: 2026-11-16
tags: [gma, gma-web, design, tailwind, react]
---

# gma-web - UI and Theme

How `gma-web` looks and how its screens are built: the "Aurora Glass" design system, the token set in `globals.css`, light and dark mode, the glass material and its limits, typography, the motion kit and route transitions, the 39-component UI kit, per-user appearance preferences, and the rules the repo's `DESIGN.md` enforces. Architecture underneath is in [[gma-web - Architecture]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-web - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Profile]] · [[gma-web Feature - Dashboard]] · [[Design]] · [[Frontend]]

Last checked against source: 2026-11-16 (gma-web `22dbccf`)

## The idea

- **"The Company Home"**: GMA should feel like a well-kept home for company life, not enterprise software (`DESIGN.md` §1, `PRODUCT.md`).
- **Atmosphere is violet, action is green.** Since the Aurora Glass redesign the environment is a deep violet room lit by slow magenta, violet and blush glows. **Greenstem Green carries only action, selection and success**, so "approved" still reads green.
- **Atmosphere never touches data.** Tables, chat threads and form bodies sit on opaque surfaces; glass is for chrome and containers.
- **One product, two hats.** Both portals share one shell and one vocabulary. Portal identity is the chrome accent only: green for the employee workspace, amber for the admin console.
- Rejected looks, by name: dated enterprise HR (SAP, Workday), the generic SaaS-cream template, consumer social apps, the sterile dashboard.

`DESIGN.md` and `PRODUCT.md` sit at the repo root because the `impeccable` design tooling (`.impeccable/`, `.claude/skills/impeccable`) reads them there.

## Tokens

`src/app/globals.css` is the single source of visual truth. Every colour is a CSS variable, mapped into Tailwind with `@theme inline` so utilities like `bg-card` or `text-muted-foreground` resolve to the variable and switch live with the theme. There is no Tailwind colour config.

| Group | Tokens |
| --- | --- |
| Surfaces and text | `background`, `foreground`, `card`, `popover`, `muted`, `muted-foreground`, `accent`, `border`, `input`, `ring` (each with `-foreground` where relevant) |
| Action | `primary`, `primary-foreground`, `primary-hover`, `brand-soft`, `brand-soft-foreground` |
| Page accent (violet) | `page-accent`, `page-accent-hover` |
| Status | `success`, `warning`, `danger`, `info`, `neutral`, each with `-foreground`, `-subtle` and `-subtle-foreground` |
| Chrome | `sidebar`, `sidebar-foreground`, `sidebar-primary`, `sidebar-accent`, `sidebar-border`, `sidebar-muted` |
| Glass | `glass-bg`, `glass-border`, `glass-blur`, `glass-shadow`, `glass-highlight`, `glass-sheen`, `glass-glow`, `glass-underglow` |
| Light sources | `glow-violet`, `glow-magenta`, `glow-blush`, `glow-strength` |
| Route transitions | `gma-vt-*` (blur, offset, drift, easing, exit) |
| Shape and type | `radius` (`1rem`) with `sm` to `2xl` steps, `font-sans`, `font-mono`, `text-headline`, `text-micro` |

Reference values at HEAD:

| Token | Light | Dark |
| --- | --- | --- |
| `--background` | `#f4effd` (violet-tinted near-white) | `#0b0616` |
| `--primary` | `#147a3a` | `#2ee06a` |
| `--page-accent` | `#6d4bd8` | `#bda8ff` |
| `--sidebar` | `#0a0518` | `#080312` |

Why `--primary` is `#147a3a` and not Tailwind green-600: white text on `#16a34a` measured 3.30:1, an AA failure on every primary button and about 98 link labels. Muted text and the focus ring were retuned the same way against the violet canvas (`DESIGN.md` "High-Luminance-Hue Rule").

### Light and dark

- Class-based: `.dark` on `<html>` swaps every variable (`@custom-variant dark`).
- A pre-paint inline script in `src/app/layout.tsx` reads `localStorage['gma-theme']` (`light`, `dark` or `system`) and the OS preference, so there is no light-to-dark flash.
- The light theme is the daylight version of the dark benchmark: same violet hue family, lifted. Glows need different lightness per theme (the "Inverted-Glow-Lightness Rule").
- The user's theme mode is also a synced preference (`themeMode`: `system` by default); see [[#Per-user appearance]].

### Glass

- Utilities: `glass`, `glass-interactive`, `glass-rail`, `glass-overlay`, `glass-divider` (`-t`, `-b`).
- Glass blurs only the ambient wash: a single fixed, GPU-composited gradient on `body::before`, not `background-attachment: fixed` (a measured performance hazard).
- Fallbacks are built into the tokens: `@supports not (backdrop-filter)` and `prefers-reduced-transparency` both degrade glass to an opaque `--card` surface with no call-site work.
- Used by the shell, `PageHeader`, dialogs, menus, popovers, `StatCard`, `EmptyState`, both dashboards' hero panels and a few detail pages.

## Typography and layout

- Geist (sans) and Geist Mono via `next/font`, one family for everything ("One-Voice Rule").
- A fixed rem scale; no `clamp()` fluid headings.
- `PageHeader` is the only page header in both portals. It has no subtitle prop on purpose; back link, count chip, primary action and filter row all go through its `back`, `meta`, `actions` and `children` slots.
- Radius `1rem` base; pill-shaped buttons are the redesign's signature.

## Motion

| Tool | Use |
| --- | --- |
| `src/components/ui/motion.tsx` | `Reveal` (fade and rise once in view), `Stagger` / `StaggerItem`, `AnimatedNumber` (count-up) |
| Motion components in the kit | `Button` hover and tap spring, `Dialog` backdrop and panel spring, `StatCard` lift and count-up, `Tabs` sliding indicator, table `TBody` auto-animate |
| `@formkit/auto-animate` | List add, remove and reorder |
| `PageTransition` (`src/components/ui/page-transition.tsx`) | Route changes animate both the leaving and the arriving page through React `<ViewTransition>` (`experimental.viewTransition` in `next.config.ts`) and the `gma-vt-*` keyframes; a hard cut where the browser lacks the View Transitions API |

Reduced motion: `<MotionConfig reducedMotion="user">` in `src/app/providers.tsx` covers every Framer animation; CSS animations carry their own `prefers-reduced-motion` guards.

Performance rules learned the hard way: no `backdrop-filter` on a sticky or fixed element over scrolling content; do not auto-animate a `<tbody>` whose rows expand; no `background-attachment: fixed`.

## UI kit (`src/components/ui/`)

Business-free primitives, styled only from tokens and merged with `cn()` (`src/lib/utils/cn.ts`).

| Kind | Components |
| --- | --- |
| Actions and navigation | `Button` (no `asChild`; wrap in `<Link>`), `BackLink` (a real link, not `router.back()`), `StretchedLink` (whole-card click without nesting an `<a>`), `DropdownMenu`, `Tabs`, `SegmentedTabs` (tabs accept a walkthrough anchor) |
| Forms | `Field`, `Input`, `Textarea`, `Select`, `MultiSelect`, `DatePicker`, `DateTimePicker`, `TimePicker` (themed replacements for native pickers), `FileInput`, `PendingFile` / `PendingFileTray`, `ImageCropper`, `EmojiPicker` |
| Display | `Card` family, `Badge`, `Avatar` (stable hue per name), `StatCard`, `Table` family, `Timeline`, `Stepper`, `Collapsible`, `ExpandableText`, `RichText` (plain text with link chips), `AttachmentGallery`, `ImageLightbox` (zoom, pinch, pan) |
| Feedback | `Alert`, `EmptyState`, `Skeleton`, `Spinner` |
| Overlays | `Dialog` (closes on X, its buttons or Escape, **not** on backdrop click unless `dismissOnBackdrop`; changed 2026-10-20 so a stray click cannot discard work), `Popover` |
| Page | `PageHeader`, `PageTransition`, `motion.tsx`, `ThemeToggle` |

Domain-level visual kits live in features: the SVG chart kit `RadialGauge`, `Donut`, `ActivityStrip`, `ChartLegend` in `src/features/dashboard/charts.tsx` ([[gma-web Feature - Dashboard]]) and the XSS-safe Markdown renderer in `src/features/handbook/markdown.tsx` ([[gma-web Feature - Handbook]]).

`/dev/components` is a live showcase of the kit that needs no login or backend.

## Per-user appearance

Stored server-side through `GET`/`PUT /auth/me/preferences` and cached in `localStorage` per user id (`gma-preferences:{userId}`), so one account's look never leaks into the next. Managed by `PreferencesProvider`; edited on `/settings`. Details in [[gma-web Feature - Profile]].

| Preference | Default | Effect |
| --- | --- | --- |
| `themeMode` | `system` | Light, dark or follow the OS |
| `appBackground`, `appBackgroundColor` | `default` | Background behind the app |
| `bubbleColor`, `bubbleCustomColor` | `green` | Own chat bubble colour (text colour picked for contrast by `readableTextColor`) |
| `wallpaper`, `wallpaperColor`, `wallpaperImageUrl` | `dots` | Chat wallpaper (preset, colour or uploaded image) |
| `messageTextSize` | `base` | Chat text size |
| `enterToSend` | `true` | Enter sends a chat message (Shift+Enter for a newline); false reverses it |
| `sidebarCollapsed` | `false` | Icon-only sidebar rail on desktop |
| `sidebarOrder` | `[]` | Order of the employee sidebar |

`resetAppearance()` drops the applied look and theme hint on login and sign-out.

## Named rules from `DESIGN.md`

| Rule | Meaning |
| --- | --- |
| One Green | Green only for action, selection and success; never to brighten a passive element |
| Portal-Tint | Portal identity only through the chrome accent and portal label |
| Subtle-Pair | Status is a `*-subtle` background with its `*-subtle-foreground` text, plus an icon or label, never colour alone |
| Text-Belongs-On-A-Panel | Muted text never sits directly on the lit canvas; it cannot reach 4.5:1 there |
| Glass-Over-Wash / Glass-Stops-At-Data | Glass blurs the ambient layer, never scrolling content, and never sits under data |
| Reduced-Transparency | Glass always honours `prefers-reduced-transparency` and has a no-backdrop-filter fallback |
| Ambient-Depth | Soft wide shadows; lift on interaction, not with darker resting shadows |
| Fixed-Scale, One-Voice, No-Subtitle, Header-Owns-Its-Chrome | See Typography and layout |

`CLAUDE.md` adds: never hardcode slate or green shades or raw hex; compose from `components/ui`; add a new shared primitive to the kit instead of restyling per screen.

## Differences from mobile

| Area | Web | Mobile ([[gma-mobile - UI and Theme]]) |
| --- | --- | --- |
| Token source | CSS variables in `globals.css`, Tailwind utilities | Dart `AppColors` / `AppTextStyles` theme extensions |
| Look | Aurora Glass: violet environment, frosted chrome, green actions | Material 3 themed from GMA tokens |
| Font | Geist | See mobile note |
| Primary actions | In `PageHeader` actions | In the app bar, no FAB |
| Route motion | View Transitions for enter and exit | Platform page transitions, swipe back |

## Gotchas and known issues

- **Docs describe the previous design.** `docs/02-architecture.md` §6 still describes "Greenstem Forest": an evergreen sidebar, `0.75rem` radius, and a scoped `.ops` "Ops Cockpit" glass theme on the admin dashboard. At HEAD the sidebar is violet-black (`#0a0518`), the radius is `1rem`, and `src/app/admin/dashboard/page.tsx` uses the shared `glass` utility; the `.ops` theme and `dev/admin-dashboard-preview` are gone.
- **Two theme stores.** `gma-theme` in `localStorage` drives the pre-paint script, while `themeMode` lives in synced preferences. `PreferencesProvider` writes `themeMode` back to `gma-theme`, but the standalone `ThemeToggle` (used on the login page and the dev harnesses) writes only `gma-theme`, so a toggle on the login page is not saved to the account and is overwritten once the user's preferences load.
- **Hardcoded amber.** The admin portal accent in `app-shell.tsx` uses Tailwind `amber-300` / `amber-400` classes directly rather than a token, against the repo's own no-hardcoded-colour rule.

## Source

- [DESIGN.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/DESIGN.md) - design system and named rules
- [PRODUCT.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/PRODUCT.md) - product register, users, principles
- [src/app/globals.css](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/globals.css) - tokens, themes, glass utilities, view-transition keyframes
- [src/app/layout.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/layout.tsx) - fonts and pre-paint theme script
- [src/components/ui/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/components/ui) - the UI kit
- [src/components/ui/page-transition.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/ui/page-transition.tsx) - route enter and exit animation
- [src/features/preferences/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/preferences/api.ts) - appearance preferences

---
created: 2026-11-14
status: active
tags: [project, one23balloon, architecture, astro]
---

# one23balloon - Site Architecture

How [[one23balloon]] is built: a fully static Astro site generated from typed YAML content, with one client-side enhancement layer (GSAP motion and a lazily loaded Three.js stage) that never owns content. The repo is a copy of the author's `canvas-base` starter; the "fixed layer" (config schema, routing manifest, SEO, discovery, build artifacts) is template code, the "variable layer" (landing collection, chapters, scenes, styles) is client code.

Related: [[one23balloon - Pages and Routes]] · [[one23balloon - Components]] · [[one23balloon - Motion and 3D Stage]] · [[one23balloon - Deployment]] · [[Frontend]]

Last checked against source: 2026-11-16 (commit `3bb1034`)

## Stack

| Concern | Choice | Pinned version |
| --- | --- | --- |
| Framework | Astro, `output: 'static'` | `astro` 7.3.7 |
| Content | Astro content collections (glob loaders), YAML + Markdown | `@astrojs/mdx` 8.0.3 (installed, no MDX in use) |
| Images | `astro:assets` with Sharp | `sharp` 0.35.5 (direct dep, see decision 0005) |
| Motion | GSAP with ScrollTrigger, ScrollSmoother, SplitText | `gsap` 3.15.0 |
| 3D | Three.js, dynamically imported | `three` 0.186.1 |
| Discovery | Sitemap integration | `@astrojs/sitemap` 3.7.4, `@astrojs/rss` 4.0.19 (feed off) |
| Styling | Plain CSS with tokens, no Tailwind (decision 0002) | |
| Tooling | TypeScript 6, ESLint 10 + astro + jsx-a11y, Prettier, Vitest 5 + jsdom | |
| Runtime | Node `>=24.16 <25` (`.nvmrc` 24.21.0), pnpm 12.8.1 via Corepack | |

No React, no UI framework, no CSS framework, no runtime environment variables. Source: [package.json](https://github.com/chowxingshao/one23balloon/blob/3bb1034/package.json).

## Configuration

[site.config.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/site.config.ts) is the only project config. It is validated by a strict Zod schema in [schema.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/config/schema.ts) at import time, so a bad value fails the build.

| Key | Value | Effect |
| --- | --- | --- |
| `url` | `https://chowxingshao.github.io` | Origin for canonicals, sitemap, OG URLs. Must be an origin without a path. |
| `base` | `/one23balloon/` | GitHub Pages project path; prefixed to every route and asset |
| `i18n` | default `en`, locales `en`, `zh` | `zh` lives under `/zh/`; `en` is unprefixed (`prefixDefaultLocale: false`) |
| `social.instagram` | profile URL | Closing chapter button, JSON-LD `sameAs` |
| `social.xiaohongshu` | `xhslink.com` short link | Closing chapter button; brief asks for the permanent URL |
| `formEndpoint`, `email`, `analyticsId` | empty | No form, no mailto, no analytics |
| `defaultOgImage` | `/og-one23balloon.jpg` | Share image for every page |
| `features` | blog, projects, rss off; motion, i18n on; deploy `github-pages` | Disabled collections produce no routes |

The WhatsApp number is **not** in site config. It is the `whatsapp` field of each landing YAML, and the parity check forces both languages to carry the same digits.

## Content collections

Defined in [content.config.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/content.config.ts).

| Collection | Files | Schema | Used for |
| --- | --- | --- | --- |
| `landing` | `src/content/landing/en.yaml`, `zh.yaml` | [landing schema](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/schema.ts) | All visible landing copy, photos, service messages, number |
| `pages` | `pages/en/home.md`, `pages/zh/home.md`, `pages/en/not-found.md` | page schema (title, description, slug, draft, optional `structuredData`) | Route identity, `<title>`, meta description, JSON-LD |
| `posts`, `projects` | only `.gitkeep` | publication schema | Nothing (features off) |

Pages use a custom `localizedGlob` loader: each entry must sit directly under a locale folder, its id is `<locale>/<slug>`, duplicates fail the build, and a missing cover file fails even for unused entries.

### Landing schema rules

The landing schema is strict (unknown keys fail) and encodes the design rules:

- `whatsapp`: digits only, 10-15, country code first.
- All visible text: trimmed, non-empty, and **no en or em dashes** (design rule: hyphens only).
- `header.whatsapp` label at most 12 characters (keeps the header on one line at 360px).
- `hero.title` is exactly two lines; `hero.lede` at most 20 words.
- `statement.parts`: at least five parts, **exactly four** with a photo pill.
- `services.items`: exactly six, ids `weddings`, `openings`, `birthdays`, `baby`, `cars`, `bouquets`; colours unique from the six block ids.
- `signature.marquee`: exactly five words; `signature.pieces`: `lion-dance` and `rose`.
- `celebrations.items`: 30 to 50 items, ids `c00`-style, unique ids and unique photo sources.
- Every photo: `image` (resolved by Astro), `alt`, and `source`, which must be an Instagram post, reel or single-story permalink. Highlight album URLs are rejected because they name no single photo.

### Locale parity

[parity.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/parity.ts) fingerprints each non-default locale against English: the number, the statement photos, service ids/colours/photos, marquee length, piece ids/photos and celebration ids/photos must match exactly. Words may differ; structure may not. [content.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/content.ts) throws at build time when they drift. A missing locale file falls back to English with a warning.

## Request-free data flow

1. `site.config.ts` is parsed and frozen.
2. `getRouteManifest()` reads published `pages` entries and builds one route record per locale (path, canonical, alternates, fallback flag). See [[one23balloon - Pages and Routes]].
3. `index.astro` and `[locale]/[...index].astro` pick the home record and render `PageView`.
4. `PageView` sees `slug === 'home'`, loads the locale's landing YAML, builds the header WhatsApp CTA from the closing message, and renders `LandingStage`, `LandingView` and `LandingFooter` inside `BaseLayout`.
5. `BaseLayout` emits SEO head, self-hosted font faces and preloads, skip link, header, smooth-scroll wrapper and footer.
6. Two client scripts hydrate behaviour only: `landing.ts` (stage and chapter motion) and `page-motion.ts` (generic reveals; no `[data-reveal]` elements exist on the landing, so it does nothing there).

## i18n

- UI chrome strings come from [ui.json](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/content/ui.json) (English, the complete default) merged with [zh.json](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/i18n/zh.json). Unknown keys fail; missing keys fall back to English with a warning. The landing uses only `accessibility.*`, `nav.*` and `notFound.*` from these.
- `src/i18n/en.json` exists but is never loaded: the default locale always uses `ui.json`.
- Landing copy is per-locale YAML (see above). Chinese has no spaces between statement parts; `StatementChapter` joins with `''` for `zh*`.
- Language names in the switcher come from `Intl.DisplayNames`, so they render as "English" and "中文".
- Chinese fonts are subsets: [charset.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/fonts/charset.ts) lists the files whose characters must be covered (`landing/zh.yaml`, `pages/zh/home.md`, `i18n/zh.json`). `tests/unit/fonts.test.ts` fails when Chinese copy uses a glyph the subset lacks; rerun `pnpm fonts:subset` after any Chinese edit.

## SEO plumbing

- [SeoHead](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/SeoHead.astro) and [metadata.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/seo/metadata.ts) emit title (`<title> | one23balloon`), description, canonical, `hreflang` alternates, Open Graph (type, title, description, url, image, site name, locale and alternate locale), Twitter `summary_large_image`, and one JSON-LD block.
- JSON-LD on both home pages is `LocalBusiness` with name, url, telephone, an address string ("Kuala Lumpur and Selangor, Malaysia") and `sameAs` (Instagram, Xiaohongshu). It is hand-written in each `home.md` front matter, so the `url` there must be edited by hand if the domain changes.
- JSON-LD is serialised with `<` and line separators escaped before inlining.
- Per-route details: [[one23balloon - Pages and Routes]].

## Analytics, forms, cookies

None. No analytics script, no tracking, no cookies, no `localStorage`. The template's `ContactForm` and `contact-form.ts` are in the repo but render only on a `contact` page, which does not exist. The single conversion path is outbound `wa.me` links.

## Tests

30 Vitest files (23 unit, 7 integration); the 2026-11-02 run recorded 436 passing. Notable client tests: `landing-schema`, `landing` (stage lifecycle, poster fallback), `landing-motion`, `blocks` (token parity and WCAG contrast), `formations` / `formation-layout` / `formation-anchor` (collision-free balloon layouts), `fonts`, `whatsapp`, and `integration/landing-build` ("renders every chapter and photo in static HTML"). Template tests use a demo fixture preset so client config does not affect them.

## Changes that cross files

| Change | Touch together |
| --- | --- |
| Add or remove a service | Both YAMLs, `serviceIds` in the schema, block colours, service photo and ledger row |
| Replace a celebration photo | Both YAMLs (same id and file), alt, occasion label, [photo ledger](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md), permission |
| Change the WhatsApp number | `whatsapp` in both YAMLs, `telephone` in both `home.md` front matters |
| Edit Chinese copy | `zh.yaml`, then `pnpm fonts:subset`, then tests |
| Change a block colour | [blocks.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/blocks.ts) and [tokens.css](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/styles/tokens.css); `blocks.test.ts` checks parity and contrast |
| Move to a custom domain | `url` and `base` in site config, both `home.md` JSON-LD urls, Pages settings |

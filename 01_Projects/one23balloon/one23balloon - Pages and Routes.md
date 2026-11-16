---
created: 2026-11-16
status: active
tags: [project, one23balloon, routes, seo, astro]
---

# one23balloon - Pages and Routes

Every URL the [[one23balloon]] build produces, what is on it, and the metadata it carries. Routes come from one shared route manifest, so pages, the language switcher, canonicals, `hreflang` and the sitemap always agree.

Related: [[one23balloon - Site Architecture]] · [[one23balloon - Components]] · [[one23balloon - Deployment]]

Last checked against source: 2026-11-16 (commit `3bb1034`)

## Built output

All paths are under the GitHub Pages base `/one23balloon/` on `https://chowxingshao.github.io`.

| URL | Source file | Renders | Indexed |
| --- | --- | --- | --- |
| `/one23balloon/` | [index.astro](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/pages/index.astro) + `pages/en/home.md` + `landing/en.yaml` | English landing (six chapters) | Yes |
| `/one23balloon/zh/` | [\[locale\]/\[...index\].astro](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/pages/%5Blocale%5D/%5B...index%5D.astro) + `pages/zh/home.md` + `landing/zh.yaml` | Simplified Chinese landing | Yes |
| `/one23balloon/404.html` | [404.astro](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/pages/404.astro) + `pages/en/not-found.md` | "Page not found", short text, link home | No (`noindex, follow`) |
| `/one23balloon/robots.txt` | [robots.txt.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/pages/robots.txt.ts) | `User-agent: *`, `Allow: /`, absolute sitemap URL | n/a |
| `/one23balloon/sitemap-index.xml`, `sitemap-0.xml`, `sitemap.xml` | `@astrojs/sitemap` + [discovery.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/build/discovery.ts); `sitemap.xml` is a copy made by [artifacts.ts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/build/artifacts.ts) | Both home pages, each with `en`/`zh` alternates | n/a |

Removed after build: `rss.xml` (feed disabled, the placeholder file is deleted) and `__build/routes.json` (a private build-time route dump the sitemap integration reads).

## Template routes that produce nothing

These page files exist in the starter and stay in the repo, but their `getStaticPaths` return no entries with the current config and content:

- `[slug].astro`, `[locale]/[slug].astro`: standalone pages such as about or contact. There are no such page entries.
- `blog/[...index].astro`, `blog/[slug].astro`, `[locale]/blog/*`: blog off.
- `projects/[...index].astro`, `projects/[slug].astro`, `[locale]/projects/*`: projects off.

Adding `src/content/pages/en/about.md` would create `/one23balloon/about/` and a header nav (the header shows nav only when a page other than home exists).

## Landing page anatomy (`/` and `/zh/`)

| Order | Element | Content | Interactive |
| --- | --- | --- | --- |
| 0 | Skip link | "Skip to content" / "跳到主要内容", targets `#main-content` | Visible on focus |
| 1 | Header | Wordmark (link home), language switcher (English / 中文), WhatsApp pill | Pill opens WhatsApp with the closing message |
| 2 | Stage | Two decorative canvases, `aria-hidden` | None |
| 3 | Hero (`h1`) | Two-line headline ("Every party, / bigger."), lede, poster still | None |
| 4 | Statement | One sentence with four inline photo pills | None |
| 5 | Services (`h2` "What we do") | Six colour cards: `h3`, body, photo, WhatsApp link | Six links, each with its own prefilled message |
| 6 | Signature | Visually hidden `h2` (the five marquee words), marquee, two captioned sculpture photos | None |
| 7 | Celebrations (`h2` "Recent celebrations") | 40 captioned photos in four columns | None |
| 8 | Closing (`h2` "Let's make yours.") | Pink flood | WhatsApp (primary), Instagram, Xiaohongshu |
| 9 | Footer | Site name, giant wordmark (`aria-hidden`), SSM number, © year | None |

Social links appear only in the closing chapter. The footer has no social or nav links, although the brief lists Instagram and Xiaohongshu there.

## Metadata per route

| Field | `/` | `/zh/` | 404 |
| --- | --- | --- | --- |
| `<title>` | "Balloon installations in Kuala Lumpur and Selangor \| one23balloon" | "吉隆坡与雪兰莪气球布置 \| one23balloon" | "Page not found \| one23balloon" |
| Description | From `pages/en/home.md` | From `pages/zh/home.md` | "This page has floated away." |
| `<html lang>` | `en` | `zh` | `en` |
| Canonical | `https://chowxingshao.github.io/one23balloon/` | `.../one23balloon/zh/` | `.../one23balloon/404.html` |
| `hreflang` | `en`, `zh` | `en`, `zh` | none |
| OG image | `og-one23balloon.jpg` (a celebration photo) | same | same |
| JSON-LD | `LocalBusiness` | `LocalBusiness` (zh url) | `WebPage` |

No `x-default` hreflang is emitted. Titles and descriptions live in the page Markdown front matter, not in the landing YAML.

## Gotchas

- **robots.txt is not at the domain root.** On a GitHub Pages project site it is served at `/one23balloon/robots.txt`, which crawlers do not read. The sitemap is still discoverable through Search Console. It starts working only with a custom domain.
- **404 is English only.** There is no `pages/zh/not-found.md`; GitHub Pages serves the one `404.html` for every missing path, including under `/zh/`.
- The 404 page has no language switcher and no WhatsApp pill (no route record and no landing data reach the header there).
- Locale and route checks fail the build rather than warn: unknown content locale, duplicate `locale/slug`, a page slug equal to `blog`, `projects`, `__build` or a locale code.

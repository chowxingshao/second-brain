---
created: 2026-11-14
status: active
tags: [project, one23balloon, architecture, astro]
---

# one23balloon - Site Architecture

Technical map of [[one23balloon]], checked against [repository commit `3bb1034`](https://github.com/chowxingshao/one23balloon/tree/3bb1034).

## Page and content flow

The [landing view](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/LandingView.astro) composes six chapters in order: hero, statement, services, signature pieces, celebrations and closing. Header and footer wrap the page. English content is at `/`; Simplified Chinese is at `/zh/`.

The [English landing content](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/content/landing/en.yaml) and [Chinese landing content](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/content/landing/zh.yaml) hold the copy, service messages, photo references and captions. Change these together when an approved service or photo changes. The [photo source ledger](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md) connects displayed photos to source posts and approval concerns.

## Configuration and delivery

- [Site configuration](https://github.com/chowxingshao/one23balloon/blob/3bb1034/site.config.ts) sets the public origin, `/one23balloon/` base path, EN/ZH locales, social links and feature switches.
- The [CI workflow](https://github.com/chowxingshao/one23balloon/blob/3bb1034/.github/workflows/ci.yml) verifies the static build; the [Pages workflow](https://github.com/chowxingshao/one23balloon/blob/3bb1034/.github/workflows/deploy.yml) consumes its artifact and deploys after a push to `main`.
- The site has no form endpoint or analytics ID. WhatsApp links are the conversion path.
- Three.js renders the balloon stage lazily. Poster stills and server-rendered content remain when the scene does not run. The [motion design record](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/decisions/0007-three-for-3d-balloons.md) explains that choice.

## Maintenance checks

When approved copy, photos or contact details change, check both locales, source attribution, photo permissions, prefilling of each WhatsApp message and the GitHub Pages base path. The repository's [package scripts](https://github.com/chowxingshao/one23balloon/blob/3bb1034/package.json) provide lint, type/Astro checks, unit tests and build. These checks were not run while writing this note.

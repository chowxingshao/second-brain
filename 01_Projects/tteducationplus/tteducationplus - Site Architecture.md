---
created: 2026-11-14
status: active
tags: [project, tteducationplus, architecture, astro]
---

# tteducationplus - Site Architecture

Technical map of [[tteducationplus]], checked against [repository commit `f273365`](https://github.com/chowxingshao/tteducationplus/tree/f273365).

## Page and content flow

The [home page component](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/HomePage.astro) composes hero, ways to learn, subjects, gallery, testimonials, schedule, trial, FAQ, about and contact sections. It reads copy through the locale UI dictionaries, starting with [English](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/content/ui.json). The [Malay](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/i18n/ms.json) and [Chinese](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/i18n/zh-Hant.json) translations are draft content pending fluent-speaker review.

The client-brief [decision record](https://github.com/chowxingshao/tteducationplus/blob/f273365/docs/decisions/0007-tteducationplus-client-refresh.md) explains the three teaching formats, programme tiers, trial CTA and placeholder testimonials. It also records the responsive header, language menu, theme toggle and scroll reveals. Motion is gated by reduced-motion preferences; page content remains present without JavaScript.

## Configuration and delivery

- [Site configuration](https://github.com/chowxingshao/tteducationplus/blob/f273365/site.config.ts) sets the public identity, locales, feature switches and GitHub Pages base path. Its `social.whatsapp` value is a placeholder and must change before launch.
- The [CI workflow](https://github.com/chowxingshao/tteducationplus/blob/f273365/.github/workflows/ci.yml) verifies the static build; the [Pages workflow](https://github.com/chowxingshao/tteducationplus/blob/f273365/.github/workflows/deploy.yml) deploys the verified artifact after pushes to `main`.
- Blog, project portfolio, RSS and contact form are disabled. The contact flow is WhatsApp and Instagram.

## Maintenance checks

When programme or trial details change, update the locale dictionaries together, then check the public routes, WhatsApp deep link, mobile header, language menu and theme persistence. The repository's [package scripts](https://github.com/chowxingshao/tteducationplus/blob/f273365/package.json) provide lint, type/Astro checks, unit tests and build. These checks were not run while writing this note.

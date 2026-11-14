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

## Route and data path

The [site configuration](https://github.com/chowxingshao/tteducationplus/blob/f273365/site.config.ts) selects Astro static output, the `/tteducationplus/` Pages base, English default locale, Malay and Traditional Chinese routes, and disables blog, projects, RSS and form handling. [Route manifest](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/lib/routing/manifest.ts) discovers published pages; [path helpers](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/lib/routing/paths.ts) apply locale and base path. The disabled template page components remain in source but are not product features.

[HomePage](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/HomePage.astro) receives a route record, loads the locale dictionary with `getUi`, and composes ten home sections. [BaseLayout](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/layouts/BaseLayout.astro) owns the shared document shell and SEO metadata. The actual landing copy lives in [English UI data](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/content/ui.json), [Malay](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/i18n/ms.json) and [Traditional Chinese](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/i18n/zh-Hant.json), while Astro page entries make routes discoverable. A content change should be made in all dictionaries and checked against the current client brief.

## Conversion and component ownership

The [header](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/SiteHeader.astro) anchors Subjects, Approach, Testimonials, Schedule and FAQ, and builds a WhatsApp URL from the configured social link plus the locale's prefilled message. The [Trial](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Trial.astro) band does the same. The [Contact](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Contact.astro) section carries WhatsApp and Instagram. There is no form endpoint. Because the current social number is `wa.me/60000000000`, these rendered actions are placeholders until the real number is supplied.

The ten home components are small Astro sections. [Ways](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Ways.astro) explains three formats; [Subjects](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Subjects.astro) groups subjects by programme tier; [Gallery](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Gallery.astro) draws six placeholder tiles; [Testimonials](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Testimonials.astro) renders three explicitly marked sample quotes. Schedule, FAQ and About finish the trust path before contact. Their content is data-driven even though the section layout lives in components.

## Interaction and accessibility

The sticky header hides on downward scroll and returns on upward scroll, but remains available while its controls have focus. [LanguageSwitcher](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/LanguageSwitcher.astro) maps to the same route in another locale and supports Escape/click-outside. [ThemeToggle](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/ThemeToggle.astro) persists the viewer's preference; an inline head script applies it before paint. [Page motion](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/scripts/page-motion.ts) reveals sections on scroll only when motion is allowed. The content stays visible without JavaScript, and reduced-motion visitors should see it without the reveals.

## Changes that cross files

| Change | Check together |
| --- | --- |
| Programmes or teaching format | Brief, all three dictionaries, Ways/Subjects rendering, FAQ and trial message |
| Booking number | Site config, header/hero/trial/contact links and real-device WhatsApp destination |
| Gallery or testimonial | Client permission, placeholder label removal, image alt text or attribution, all locales |
| Theme or header | CSS tokens, OS dark mode, stored override, mobile header and keyboard focus |
| Deploy path/domain | Site config, route manifest, built asset URLs, canonical and social metadata |

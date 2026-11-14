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

## Build and route boundaries

The [site configuration](https://github.com/chowxingshao/one23balloon/blob/3bb1034/site.config.ts) activates landing motion and i18n while disabling the template's blog, project collection and RSS. English is unprefixed; Simplified Chinese is under `/zh/`. [Route discovery](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/routing/manifest.ts) and [path construction](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/routing/paths.ts) apply the configured GitHub Pages base path. The landing YAML supplies chapter copy, image references and service messages; the page entries select the language's landing content.

The [landing schema](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/schema.ts) and [locale parity check](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/parity.ts) protect the content shape across languages. Translation must retain service IDs, image references and CTA intent. [Astro Image](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/ServicesChapter.astro) emits responsive service images. The [hero](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/HeroChapter.astro) chooses a portrait poster below 48rem and responsive landscape poster widths elsewhere, with eager, high-priority loading.

## Enquiry path

Each service record in the [landing content](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/content/landing/en.yaml) carries its own `message`, photo, alt text and link label. [WhatsAppLink](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/WhatsAppLink.astro) delegates URL construction to [`whatsappUrl`](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/contact/whatsapp.ts), which requires an international 10–15 digit number and nonempty message, then URL-encodes the text. The closing CTA uses the same component with a general enquiry message. Changing the contact number requires checking header, service and closing actions in both languages.

## Progressive enhancement

[LandingView](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/LandingView.astro) renders six chapters as HTML before client scripts. [LandingStage](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/LandingStage.astro) supplies decorative canvas over the poster. [`landing.ts`](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/scripts/landing.ts) starts after load, checks WebGL/device capability and reduced-motion preference, and delays the stage on low-tier devices until interaction. It disposes the stage if reduced motion becomes active. The [formation triggers](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/scripts/formation-triggers.ts) move one cluster through chapter formations rather than mounting a separate scene per section.

The [chapter motion](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/scripts/landing-motion.ts) coordinates hero splitting, statement emphasis, card stacking, signature marquee, celebrations wall and closing flood. Animation must never be needed to expose text or activate a link.

## Changes that cross files

| Change | Check together |
| --- | --- |
| Add or remove a service | Both YAML files, schema/parity validation, service rendering, WhatsApp message and image permission |
| Replace a celebration image | YAML image and alt, caption, [photo ledger](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md), customer-name/face approval |
| Change a colour block | [block definitions](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/blocks.ts), [CSS tokens](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/styles/tokens.css), contrast tests and text pairing |
| Change stage timing | Stage lifecycle, formation tests, reduced-motion path, phone interaction delay and poster fallback |
| Change deployment path | Site `url` and `base`, route tests, asset URLs, canonical/OG URLs and both public routes |

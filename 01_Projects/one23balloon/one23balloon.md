---
created: 2026-11-11
status: active
tags: [project, one23balloon, astro, website, client]
---

# one23balloon

A bilingual (English and Simplified Chinese) single-page showcase site for one23balloon, a balloon decoration studio in Kepong, Kuala Lumpur, serving KL and Selangor. It presents the studio's real work as premium event styling and turns visitors into WhatsApp enquiries, each service card opening a chat with the occasion already typed in. Static Astro site, deployed to GitHub Pages under `/one23balloon/`.

Related: [[Frontend]] · [[Design]] · [[Figma]]

**Repository**: https://github.com/chowxingshao/one23balloon
**Source reviewed**: [`3bb1034`](https://github.com/chowxingshao/one23balloon/tree/3bb1034) (merge of PR #6 `redesign-showcase`, 2026-11-03)
**Public URL (configured)**: https://chowxingshao.github.io/one23balloon/ and `/one23balloon/zh/`. The live site was not opened while writing these notes.

Last checked against source: 2026-11-16

## Notes

| Note | What it covers |
| --- | --- |
| [[one23balloon - Site Architecture]] | Stack, config, content collections, data flow, i18n, SEO plumbing |
| [[one23balloon - Pages and Routes]] | Every built URL, what renders on it, metadata, sitemap and robots |
| [[one23balloon - Components]] | Inventory of every Astro component and client script, used and dormant |
| [[one23balloon - Motion and 3D Stage]] | GSAP chapter motion, the Three.js balloon stage, capability tiers, fallbacks |
| [[one23balloon - Content and Design]] | Copy model, chapters, colour-block system, typography, photo provenance |
| [[one23balloon - Deployment]] | CI, GitHub Pages, Docker/nginx, security headers, scripts, env vars |
| [[one23balloon - Launch Readiness]] | Client sign-offs, code-derived launch blockers, performance and a11y state |

## Project Overview

**Start Date**: 2026-10-29 (initial commit; the repo is a copy of the author's `canvas-base` Astro starter, so `package.json` is still named `canvas-base`)
**Target Completion**: none recorded in the repo or brief
**Status**: Active. Showcase redesign merged to `main` on 2026-11-03; waiting on client sign-off. No commits since.

## Objectives

- [x] One landing page in English (`/`) and Simplified Chinese (`/zh/`) with structural parity enforced at build time.
- [x] Six service cards, each with its own prefilled WhatsApp message.
- [x] A 3D balloon stage and showcase motion that never hide content: everything is in static HTML, reduced motion gets a static page.
- [x] Real client photos with a per-photo source ledger.
- [ ] Client approval of copy, photos, booking number and registration number.
- [ ] Desktop Lighthouse performance back above 90 (currently 71-72).

## Context

The client wanted the site to feel grand, refined and colourful (宏大、高级、不低俗、不幼稚), speaking like a styling studio rather than a party shop. The first version (2026-10-29, "Gala atelier": intro animation, palette picker, FAQ, venues marquee, three 3D islands) was rejected for small type, overlapping balloons, two colour schemes, arched photo frames and characterless fonts. The 2026-10-30 to 11-03 redesign ("Colour block") replaced it with six full-screen chapters, one travelling balloon stage and an off-white canvas with saturated blocks.

Hard rules from the [brief](https://github.com/chowxingshao/one23balloon/blob/3bb1034/brief.md): no prices, no past-client names or logos, no licensed characters, and no testimonials, statistics, FAQ or booking steps the client has not confirmed.

## Success Criteria

- The client approves both languages' copy, the occasion label under each of the 40 celebration photos, both hero poster stills and every photo with a face, printed name or incidental mark.
- The booking WhatsApp number, permanent Xiaohongshu URL and on-site SSM number are confirmed.
- Every WhatsApp link (header, six services, closing) opens the right chat with the right text on a phone.
- Both live URLs render, with reduced motion, without WebGL and without JavaScript.
- The live site serves the intended commit; template leftovers (favicon) are replaced.

## Key Resources

- Client brief and pending-confirmation checklist: [brief.md](https://github.com/chowxingshao/one23balloon/blob/3bb1034/brief.md)
- Design direction: [design-direction.md](https://github.com/chowxingshao/one23balloon/blob/3bb1034/design-direction.md)
- Photo ledger: [docs/photo-sources.md](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md)
- Measured evidence (gates, Lighthouse, browser checks): [docs/quality-report.md](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/quality-report.md)
- Redesign spec: [2026-10-30 redesign design](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/superpowers/specs/2026-10-30-one23balloon-redesign-design.md)
- Decision records: [0006 font subsetting](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/decisions/0006-font-subsetting.md), [0007 Three.js](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/decisions/0007-three-for-3d-balloons.md)
- Client channels: Instagram `@one23balloon`, Xiaohongshu (short link only)

## Progress Log

### 2026-10-29 - Repo created, first landing built

- Copied from the `canvas-base` starter; configured identity, `en`/`zh`, GitHub Pages base path.
- Added WhatsApp link builder, typed landing collection with locale parity, client photos from Instagram, EN and ZH copy, "Gala atelier" look with three lazy 3D islands. Merged as PR #5 on 2026-10-30.

### 2026-10-30 - Performance follow-up

- Decision: start WebGL, motion and islands only after the load event and an idle period; low-tier devices wait for the first interaction. Reason: Lighthouse mobile was 40-41, nearly all from WebGL scene construction during load. Result: mobile 92/90. See [decision 0007](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/decisions/0007-three-for-3d-balloons.md).
- Source Sans 3 subset from 170 KB to 44 KB.

### 2026-10-30 to 2026-11-03 - Showcase redesign (PR #6)

- Decision: replace "Gala atelier" with "Colour block" and one travelling stage. Reason: client rejection of the first look (see Context).
- Added 26 photos (40 in the celebrations wall), poster stills, Unbounded and Noto Sans SC Black.
- Accepted regression: desktop Lighthouse performance fell from 91/90 to 71/72 because the high-tier stage builds its environment map on the main thread. Mobile stayed 99 (en) and 96 (zh).
- Final fixes: stage drops back to the poster when motion is off, reduced or failed; covered service cards leave the tab order.

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

### 2026-11-13 - Given its own project note

- Decision: keep this repository separate from `tteducationplus`. Reason: each site has its own client brief, code and release decisions.

### 2026-11-16 - Notes rebuilt against source

- Re-read every component, script, scene, config, workflow and doc at `3bb1034`; split into seven topic notes.
- Corrected: phones also pin the service-card stack (only smooth scrolling and the hero pin need a wide screen); social links sit in the closing chapter, not the footer; the WhatsApp number lives in the landing YAML, not site config; security headers exist only in the Docker image, not on GitHub Pages; the favicon is still the starter's.

## Open Questions

- Is the number from the October 2026 hiring post the booking WhatsApp number?
- What is the permanent Xiaohongshu profile URL (config has only an `xhslink.com` short link)?
- Which printed names, faces and incidental brand marks may stay; which photos need a blur or replacement?
- May the SSM registration number be shown in the footer?
- Is a custom domain planned? Canonicals, JSON-LD `url` and the sitemap all point at `chowxingshao.github.io`.
- Is desktop performance 71-72 acceptable to the client, or should the stage build be split?

## Next Actions

- [ ] Send the client the confirmation list in [[one23balloon - Launch Readiness]].
- [ ] Replace the starter favicon with a one23balloon mark.
- [ ] After approvals, edit or replace flagged photos, update the ledger, rerun `pnpm fonts:subset` if Chinese copy changes.
- [ ] Open both live URLs and test every WhatsApp link on a phone.

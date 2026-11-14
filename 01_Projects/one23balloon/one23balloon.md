---
created: 2026-11-11
status: active
tags: [project, one23balloon, astro, website]
---

# one23balloon

A bilingual landing page for a Kuala Lumpur balloon decoration studio. It presents real event work and sends visitors to WhatsApp to ask about a specific occasion.

**Repository**: https://github.com/chowxingshao/one23balloon
**Source reviewed**: [`3bb1034`](https://github.com/chowxingshao/one23balloon/tree/3bb1034), 2026-11-14. Live deployment and client approval were not verified.

Related: [[Frontend]] · [[Design]] · [[Figma]]

## Note map

- [[one23balloon - Site Architecture]] explains the Astro build, content loading, routes, enquiry links and progressive enhancement.
- [[one23balloon - Content and Design]] records the chapters, photo provenance, visual system and motion rules.
- [[one23balloon - Launch Readiness]] separates client approval from code and published-site checks.

## Objectives

- Present the studio as a premium event-styling service for Kuala Lumpur and Selangor.
- Show its services and real work in English and Simplified Chinese.
- Make WhatsApp the main enquiry route, with an occasion-specific message from each service card.
- Keep the site usable when motion is reduced or JavaScript is unavailable.

## Audience and scope

The [project brief](https://github.com/chowxingshao/one23balloon/blob/3bb1034/brief.md) names couples, parents, businesses and new-car buyers as the main audiences. The page covers weddings and proposals, grand openings, birthdays, baby celebrations, car handovers, bouquets and balloon sculptures. It does not show prices or unapproved testimonials and claims.

The site has one landing page in English and a Simplified Chinese route. Its six chapters are hero, statement, services, signature pieces, recent celebrations and closing enquiry. The footer holds business and social details. See [[one23balloon - Site Architecture]].

## Current implementation

- Astro builds a static site configured for GitHub Pages under `/one23balloon/`; the [deployment workflow](https://github.com/chowxingshao/one23balloon/blob/3bb1034/.github/workflows/deploy.yml) runs verification before deploying on a push to `main`. This describes configuration, not a confirmed live release.
- The landing page uses bilingual content files, real work photos and a source ledger for those photos. Six service cards prepare different WhatsApp messages.
- Three.js supplies the balloon scene. Motion is gated for reduced-motion and device conditions; static content and poster stills carry the page without the 3D effect.
- Blog, project portfolio, RSS, contact form and analytics features are disabled in [site configuration](https://github.com/chowxingshao/one23balloon/blob/3bb1034/site.config.ts).

## Success criteria

- The client approves the English and Chinese copy, hero stills, gallery labels and the use of the selected photos.
- The booking number, Xiaohongshu destination and displayed registration number are confirmed.
- Every service enquiry opens the correct WhatsApp chat with useful context.
- The published English and Chinese pages render, navigate and load their images on mobile and desktop; reduced-motion and no-JavaScript paths remain usable.
- The GitHub Pages deployment and enquiry links are checked on the actual published site.

## Launch readiness

The [brief's pending-confirmation list](https://github.com/chowxingshao/one23balloon/blob/3bb1034/brief.md#pending-client-confirmation) is the source of truth. The main blockers are booking-number confirmation, a full Xiaohongshu profile URL, copy and image approval, occasion labels, registration-number approval, and permission to show faces, customer names and incidental marks in photos. The [photo ledger](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md) records the individual images to review. See [[one23balloon - Launch Readiness]].

## Progress log

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

### 2026-11-13 - Given its own project note

- Decision: keep this repository separate from `tteducationplus`. Reason: each site has its own client brief, code and release decisions.

### 2026-11-14 - Repository reviewed

- Filled this note from the project brief, configuration, landing components and deployment workflow at `3bb1034`.
- Kept unconfirmed client details as open tasks; no launch or approval is inferred from repository configuration.

## Open questions

- Is the number currently in the site content the approved booking WhatsApp number?
- What is the permanent Xiaohongshu profile URL?
- Which customer names, faces and incidental marks can be published in the selected photos?
- Have the English and Chinese copy and gallery labels been approved?

## Next actions

- [ ] Resolve the client confirmations in [[one23balloon - Launch Readiness]].
- [ ] Replace or edit photos that the client does not approve, then update the photo ledger and captions.
- [ ] Check both published language routes, WhatsApp messages and motion/accessibility behaviour after deployment.

## Decisions that shape future work

- The brief omits prices, client logos, testimonials and invented performance claims. Adding any of these requires client approval.
- Service enquiries carry the occasion in the WhatsApp message. Preserve this context when changing a card or CTA.
- The hero's 3D scene enhances an art-directed poster; all information and enquiry links are server-rendered.
- Photo provenance and customer permission are separate. The source ledger identifies origins but does not approve printed names or faces.

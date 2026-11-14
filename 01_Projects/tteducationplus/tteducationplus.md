---
created: 2026-11-11
status: active
tags: [project, tteducationplus, astro, website, education]
---

# tteducationplus

A site for TT Education⁺, a Malaysian private tutoring centre founded in 2014. It explains the teaching formats and programmes, builds parents' trust and invites visitors to book a trial class through WhatsApp.

**Repository**: https://github.com/chowxingshao/tteducationplus
**Source reviewed**: [`f273365`](https://github.com/chowxingshao/tteducationplus/tree/f273365), 2026-11-14. Live deployment and client approval were not verified.

Related: [[Frontend]] · [[Design]]

## Note map

- [[tteducationplus - Site Architecture]] maps routes, content dictionaries, components and interaction boundaries.
- [[tteducationplus - Content and Design]] records the teaching offer, visual system and placeholder state.
- [[tteducationplus - Launch Readiness]] separates client content approval, translation and published-site checks.

## Objectives

- Present one-to-one, small-group and online tuition for secondary students aged 13 and above.
- Explain the Lower Secondary, Upper Secondary/SPM and IGCSE programmes clearly.
- Give parents enough information to ask about a **30-minute trial class** on WhatsApp.
- Support English first, then Malay and Chinese after review of the translations.

## Audience and scope

The [client brief](https://github.com/chowxingshao/tteducationplus/blob/f273365/brief.md) names parents, students and adult learners. Lower Secondary covers Bahasa Melayu, Mathematics, Science and Sejarah; Upper Secondary adds Chemistry and Physics; IGCSE covers Chemistry and Physics. Fees are handled by enquiry rather than published figures.

The site is a scrolling landing page with hero, teaching formats, subjects, gallery, testimonials, arrangements, trial-class action, FAQ, tutor profile and contact. There is no contact form, blog or portfolio. See [[tteducationplus - Site Architecture]].

## Current implementation

- Astro builds the static site. The [site configuration](https://github.com/chowxingshao/tteducationplus/blob/f273365/site.config.ts) sets English, Malay and Traditional Chinese locales and a GitHub Pages base path under `/tteducationplus/`.
- The primary action is a WhatsApp trial-class message. **The configured number is still a placeholder**, so the link is not launch-ready.
- Gallery photos, real testimonials, tutor qualifications, fees and the production domain are still outstanding in the brief. The current page labels sample testimonials as placeholders.
- The [deployment workflow](https://github.com/chowxingshao/tteducationplus/blob/f273365/.github/workflows/deploy.yml) is configured to verify and deploy on a push to `main`; this is not proof of a live release.
- Scroll reveals, a compact responsive header, language menu and theme toggle were added in the latest [decision record](https://github.com/chowxingshao/tteducationplus/blob/f273365/docs/decisions/0007-tteducationplus-client-refresh.md).

## Success criteria

- The client confirms the WhatsApp number, tutor profile, qualifications, programme descriptions and fee wording.
- Real, approved gallery photos and testimonials replace the clearly marked placeholders.
- English copy is signed off; Malay and Chinese text is reviewed by fluent speakers before those routes are promoted.
- The trial-class action reaches the correct chat with the intended message.
- The published site is checked on mobile and desktop, including keyboard navigation, theme switching and reduced-motion behaviour.

## Launch readiness

The site has a real client brief and a working page structure, but the contact destination and several trust-building elements remain placeholders. See [[tteducationplus - Launch Readiness]] for the concrete sign-offs and release checks.

## Progress log

### 2026-11-11 - Added to vault

- Project note created by the setup wizard.

### 2026-11-13 - Given its own project note

- Decision: keep this repository separate from `one23balloon`. Reason: the two sites have different clients, content and release decisions.

### 2026-11-14 - Repository reviewed

- Filled this note from the client brief, site configuration, page components and latest decision record at `f273365`.
- Kept placeholder content and contact details visible as open work rather than treating the site as launch-ready.

## Open questions

- What is the confirmed WhatsApp booking number?
- Which tutor qualifications and experience details may be published?
- When will the client supply approved gallery photos, real testimonials and fee or schedule details?
- Is a custom domain planned, or is the GitHub Pages address the intended public URL?
- Who will approve the Malay and Chinese translations?

## Next actions

- [ ] Replace the placeholder WhatsApp destination and test the trial-class message.
- [ ] Collect client-approved content listed in [[tteducationplus - Launch Readiness]].
- [ ] Check the published language routes and responsive interactions before launch.

## Decisions that shape future work

- The client's later brief replaces the early door-to-door framing with one-to-one, small-group and online formats. Do not restore obsolete claims from older copy.
- The trial-class WhatsApp CTA is the conversion path; the configured number is still a placeholder. A functioning link is not yet a valid booking link.
- Gallery tiles and testimonial quotes are explicitly samples. The launch gate is real, permissioned material, not a passing build.
- English is the source copy. Malay and Traditional Chinese dictionaries remain draft until fluent review.

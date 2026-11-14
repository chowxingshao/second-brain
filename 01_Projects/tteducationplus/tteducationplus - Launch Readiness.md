---
created: 2026-11-14
status: active
tags: [project, tteducationplus, release, content]
---

# tteducationplus - Launch Readiness

Open content and release work for [[tteducationplus]], based on the [client brief](https://github.com/chowxingshao/tteducationplus/blob/f273365/brief.md) and [site configuration](https://github.com/chowxingshao/tteducationplus/blob/f273365/site.config.ts) at commit `f273365`.

## Client content

- [ ] Confirm the WhatsApp booking number; replace the placeholder destination before sharing the site.
- [ ] Approve the programme, teaching-format, trial-class and fees wording.
- [ ] Supply real gallery photos and permission to use them.
- [ ] Supply real parent or student testimonials and permission to publish names or identifying details; remove the sample quotes.
- [ ] Confirm tutor qualifications and biography details for the About section.
- [ ] Confirm schedule and fee information, or explicitly approve enquiry-only wording.
- [ ] Review Malay and Chinese translations with fluent speakers after the English copy is final.
- [ ] Decide whether the site will use a custom domain.

## Release check

- [ ] Open the trial-class WhatsApp link and verify the number and prefilled message.
- [ ] Check English, Malay and Chinese routes for missing or stale copy.
- [ ] Check mobile layout, language menu, theme toggle, keyboard access and reduced-motion behaviour.
- [ ] Confirm gallery and testimonials contain only approved content.
- [ ] Check the deployed site and confirm it serves the intended repository revision.

The [latest decision record](https://github.com/chowxingshao/tteducationplus/blob/f273365/docs/decisions/0007-tteducationplus-client-refresh.md) reports passing code checks for that implementation. Those results do not settle the client content and live-site checks above.

## Source status versus launch status

The later brief confirms teaching formats and subject tiers, but the [site configuration](https://github.com/chowxingshao/tteducationplus/blob/f273365/site.config.ts) still contains a dummy WhatsApp number and Pages origin. [Gallery](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Gallery.astro) still draws six placeholders. [Testimonials](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Testimonials.astro) labels sample quotes. These are concrete content blockers, regardless of code checks.

## Acceptance sequence

1. Confirm booking number, tutor biography/qualifications, fee and schedule wording, approved photos and genuine testimonials with publication permission.
2. Finalize English copy against the client brief. Remove placeholder labels only when real material replaces them.
3. Have fluent reviewers approve Malay and Traditional Chinese dictionaries against the final English version. Check that trial wording and subjects mean the same thing across locales.
4. Rebuild and inspect all public routes, dark/light theme, stored override, mobile header, language menu, keyboard focus and reduced-motion behavior.
5. Test every trial CTA with the real WhatsApp number and encoded message. Verify Instagram and any chosen custom domain.
6. Compare the deployed site with the intended commit and inspect metadata, images and links on the live address.

The old door-to-door copy is intentionally superseded. Reusing it from an earlier decision record would reintroduce a factual error.

---
created: 2026-11-14
status: active
tags: [one23balloon, design, content, motion]
---

# one23balloon - Content and Design

The site's selling material is the studio's real balloon work. Source: [brief](https://github.com/chowxingshao/one23balloon/blob/3bb1034/brief.md), [design direction](https://github.com/chowxingshao/one23balloon/blob/3bb1034/design-direction.md), [landing content](https://github.com/chowxingshao/one23balloon/tree/3bb1034/src/content/landing) and [chapter components](https://github.com/chowxingshao/one23balloon/tree/3bb1034/src/components/landing) at `3bb1034`.

## Audience and message

Couples, parents, businesses and new-car owners are the four audience groups. The studio serves Kuala Lumpur and Selangor from Kepong. The copy presents event styling with balloons, not a catalogue with prices. The brief forbids unconfirmed testimonials, statistics, booking steps, client brands and venue names. English and Simplified Chinese need separate approval.

| Chapter | Content job | Implementation |
| --- | --- | --- |
| Hero | Establish the large-scale party promise and service area | Two-line headline, art-directed poster and optional balloon stage in [HeroChapter](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/HeroChapter.astro) |
| Statement | Name weddings, openings, birthdays and 100-day celebrations | Four inline photo pills with source posts in the [YAML](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/content/landing/en.yaml) |
| Services | Offer six entries: weddings/proposals, corporate openings, birthdays, baby events, car handovers, bouquets/sculptures | One photo, colour block and occasion-specific WhatsApp message per [card](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/ServicesChapter.astro) |
| Signature | Show sculptures as a differentiator | Form-name marquee plus lion-dance and rose images in [SignatureChapter](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/SignatureChapter.astro) |
| Celebrations | Demonstrate variety through actual work | Four responsive columns of 40 captioned images in [CelebrationsChapter](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/CelebrationsChapter.astro); occasion labels await approval |
| Closing and footer | Convert interest and identify the business | General WhatsApp enquiry, Instagram, Xiaohongshu and registration detail in [ClosingChapter](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/components/landing/ClosingChapter.astro) and footer |

## Visual system

The chosen **Colour block** direction replaced an earlier visual direction after feedback about small type, overlapping balloons, arch-shaped photo frames and inconsistent palettes. An off-white canvas lets saturated service cards and real photos carry the page. [`blocks.ts`](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/lib/landing/blocks.ts) and [CSS tokens](https://github.com/chowxingshao/one23balloon/blob/3bb1034/src/styles/tokens.css) define paper, ink, muted, pink, cobalt, sunflower, emerald, tangerine and lilac. Cobalt takes white text; other blocks take ink. The block test checks token parity and contrast.

English display text uses Unbounded Black; body uses Source Sans 3. Chinese display and body use Noto Sans SC. Chapter headings are intentionally large. Photos use one rounded rectangle shape or full bleed, with captions below rather than text over the image. The design has one light palette, not a theme switcher. On narrow screens, multi-column sections collapse and the celebrations wall loses its tilt.

## Motion and fallback

One Three.js renderer animates a travelling balloon cluster across the chapters. GSAP coordinates the headline split, statement emphasis, pinned service-card stack, marquee, angled celebration wall and pink closing flood. Smooth scrolling and pins are gated to wider fine-pointer devices with motion allowed. Committed desktop and portrait poster stills carry the hero before canvas load and remain when it cannot run. The decorative canvas is hidden from assistive technology. All copy and CTAs are server-rendered.

## Photo provenance and permission

The [photo ledger](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md) links displayed images to the client's Instagram posts or export. The redesign added 26 gallery images. The ledger does not settle permission for printed customer names, small family photos, a background performer or incidental marks. `gallery-30.jpg` has a full child name; other flagged images and exact issues are listed in the [brief](https://github.com/chowxingshao/one23balloon/blob/3bb1034/brief.md#pending-client-confirmation). Source attribution is not consent.

## Editing rule

Update English and Chinese YAML together, preserve per-image alt text and source provenance, and verify rendered service messages. For layout or motion edits, check both languages, narrow screens, reduced motion and no-JavaScript rendering. See [[one23balloon - Site Architecture]] and [[one23balloon - Launch Readiness]].

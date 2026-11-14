---
created: 2026-11-14
status: active
tags: [tteducationplus, content, design, website]
---

# tteducationplus - Content and Design

Source: [client brief](https://github.com/chowxingshao/tteducationplus/blob/f273365/brief.md), [design direction](https://github.com/chowxingshao/tteducationplus/blob/f273365/design-direction.md), [decision 0007](https://github.com/chowxingshao/tteducationplus/blob/f273365/docs/decisions/0007-tteducationplus-client-refresh.md) and [home components](https://github.com/chowxingshao/tteducationplus/tree/f273365/src/components/home) at `f273365`. Related: [[tteducationplus]] · [[tteducationplus - Site Architecture]].

## Offer and audience

TT Education⁺ is a private tutoring centre led by Teacher Thomas, established in 2014, serving secondary students aged 13 and above. Parents are the primary trust audience; students and adult learners can also enquire. The confirmed teaching formats are **one-to-one, small-group and online**. The later client brief supersedes earlier door-to-door wording.

| Programme | Subjects in the confirmed brief |
| --- | --- |
| Lower Secondary, Forms 1–3 | Bahasa Melayu, Mathematics, Science, Sejarah |
| Upper Secondary, Forms 4–5 / SPM | Chemistry, Physics, Mathematics, Science, Sejarah |
| IGCSE | Chemistry, Physics |

The desired action is to ask about a **30-minute trial class** through WhatsApp. Fees are enquiry-only until the client provides figures or approves final wording. There is no form, blog or portfolio.

## Page narrative

The hero states the tutoring offer and gives the first trial CTA. Ways explains the three formats; Subjects organizes the programme tiers. Gallery and Testimonials are trust proof slots, but currently contain styled placeholder tiles and marked sample quotes. Schedule explains arrangements and fee enquiry; a yellow trial band repeats the CTA. FAQ addresses anticipated questions; About needs verified tutor credentials; Contact closes with WhatsApp and Instagram. The [home composer](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/HomePage.astro) fixes this order.

Copy lives in three dictionaries. The English text is the working source; Malay and Traditional Chinese are drafts pending fluent review. A programme correction must be carried through hero, subject cards, FAQ, schedule and trial message, not made in one section alone.

## Highlighter Study visual system

The chosen direction uses a black/white foundation and restrained yellow highlights. [Tokens](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/styles/tokens.css) set light surfaces and a designed dark palette, with `#f5c518` as UI accent; the supplied logo's yellow ring is `#ffcc00`. [BrandBadge](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/BrandBadge.astro) reconstructs the supplied periodic-table `Tt` symbol and 2014 number as inline SVG, allowing crisp scaling and dark-theme adaptation.

Bricolage Grotesque supplies display character, Source Sans 3 body clarity, Space Mono small labels and Noto Sans TC Chinese fallback. The hero uses faint graph-paper texture. Rounded cards, soft borders and generous whitespace support the formal teaching tone. A highlighter sweep marks key words in large headings. The header combines anchor navigation, locale menu and stored theme override; motion is limited to gentle scroll reveals and hover lifts.

## Content debt

The [gallery](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Gallery.astro) renders six numbered placeholder tiles, not student photographs. [Testimonials](https://github.com/chowxingshao/tteducationplus/blob/f273365/src/components/home/Testimonials.astro) renders three sample quotes and a visible sample note. The About section cannot claim qualifications that are not supplied. The WhatsApp number and production domain in site config are placeholders. See [[tteducationplus - Launch Readiness]] before treating the page as publishable.

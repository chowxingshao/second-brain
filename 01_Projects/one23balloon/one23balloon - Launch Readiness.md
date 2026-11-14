---
created: 2026-11-14
status: active
tags: [project, one23balloon, release, content]
---

# one23balloon - Launch Readiness

Open approval and release checks for [[one23balloon]]. These are drawn from the [project brief](https://github.com/chowxingshao/one23balloon/blob/3bb1034/brief.md) and [photo ledger](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md) at commit `3bb1034`; the brief's detailed checklist remains authoritative.

## Client confirmation

- [ ] Confirm the booking WhatsApp number used by the site.
- [ ] Supply the full Xiaohongshu profile URL.
- [ ] Approve English and Simplified Chinese headlines, service copy and gallery occasion labels.
- [ ] Approve the hero poster stills and the 26 photos added in the redesign.
- [ ] Approve or replace photos with recognisable faces, customer names or incidental brand and venue marks. Review the individual rows in the photo ledger.
- [ ] Confirm permission to display the business registration number.

## Release check

- [ ] Verify the published English and Chinese routes and the `/one23balloon/` base path.
- [ ] Open each service's WhatsApp action and confirm the destination and prefilled occasion message.
- [ ] Check real photos, captions, source attribution, mobile layout and keyboard access.
- [ ] Check the page with reduced motion and with JavaScript unavailable.
- [ ] Confirm the deployed build comes from the intended repository revision and that the live site shows the approved content.

Do not mark the project complete from a passing build alone; the client sign-offs and live checks are separate work.

## Evidence and status

The [quality report](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/quality-report.md) records prior redesign verification: frozen install, lint, Astro/type checks, unit tests and build, plus browser, Lighthouse and reduced-motion checks. Those are historical results for the documented revision and preview environment. They do not verify current published Pages content or client approval.

The brief says the contact number came from a hiring post. The YAML uses it for WhatsApp, but its *booking* role is unconfirmed. Configuration has a Xiaohongshu short link; the brief still requests a permanent full profile URL. The registration number appears in content but its display has not been signed off.

## Content acceptance sequence

1. Confirm the booking number and permanent social destinations; test the rendered links after replacing them.
2. Approve English copy and occasion labels first. The `gallery-14.jpg` label is explicitly inferred.
3. Approve Chinese copy against the final English meaning, including all six service enquiry messages.
4. Review the [photo ledger](https://github.com/chowxingshao/one23balloon/blob/3bb1034/docs/photo-sources.md) item by item. Publish, crop, blur or replace every flagged face, name and mark. `gallery-30.jpg` exposes a full child name.
5. Approve both hero poster stills and the displayed registration number.

## Technical acceptance sequence

1. Build the exact revision intended for release and run the repository verification scripts.
2. Inspect English and Chinese at phone, tablet and desktop widths. Check image loading, headings, captions, keyboard focus and service-card stack.
3. Verify each service CTA and the closing CTA open the approved number with the correct prefilled text.
4. Recheck stage behavior with motion allowed, reduced motion, unavailable WebGL and JavaScript disabled. Text and enquiry actions must work in every case.
5. Verify live URLs, base-path assets, canonical metadata and the deployed revision after Pages publishes.

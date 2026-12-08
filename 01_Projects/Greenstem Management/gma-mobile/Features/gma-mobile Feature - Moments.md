---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Moments

The `gma-mobile` side of the Moments module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Moments]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Moments]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Moments]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/moment`.

- Screens: `MomentsFeedScreen`, `MomentComposerScreen` / `MomentFormScreen` (create),
  `MomentEditScreen`, `MomentVideoTrimScreen`.
- `MomentMediaProcessor` uses ffmpeg on the device to trim video and fit every photo and video onto
  one fixed-aspect canvas (never cropped) with a blurred, white or black background, so a mixed
  carousel shares one shape. The server only sees the processed files.
- The composer allows up to 20 media items (`_kMaxMomentMedia`).
- Likes are optimistic in `MomentsController`; no realtime channel.
- `Moment.coverImage` falls back to the first media item, which can be a video.
- Date filters are sent as date-only `createdOn.gte` / `.lte`.
- Edit and delete controls show for the author (and Super-Admin per the server rule); the client does
  not duplicate the server check.
- Kept separate from the `note` slice on purpose, mirroring separate backend modules.

## Status and gaps

- Implemented on API and mobile.

## Open questions

- `05-api-reference.md` and the mobile feature doc both still say 1–9 files. Source (`MaxFiles = 20`)
  and the mobile composer use 20; the docs are stale.
- Note notifications deep-link to `/moments`, which suggests notes were meant to show on the Moments
  screen, but the mobile notes rail is not mounted anywhere (see [[gma-mobile Feature - Notes]]).

## Source docs

- [docs/features/moment.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/moment.md) — mobile slice

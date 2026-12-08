---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Notes

The `gma-mobile` side of the Notes module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Notes]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Notes]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Moments]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/note`.

- Widgets: `NotesRail` (horizontal rail), `NoteViewerSheet` (full-screen viewer), `NoteEditorDialog`
  (post and edit). Controller: `NotesController`.
- Reaction toggle is client logic: the same emoji again removes it, a different one replaces it.
- No age filtering on the client; it trusts `/notes/recent`.
- No realtime channel; reloads after every mutation.
- No single-note fetch; the viewer is handed the already-loaded `Note`.
- `Note.reactionCount` is computed from the tallies, not sent by the server.
- **Not reachable in the app**: no route is registered and nothing outside the slice references
  `NotesRail` (confirmed by search on 2026-11-12).
- Kept separate from the `moment` slice on purpose, mirroring separate backend modules.

## Status and gaps

- Mobile data, domain and widgets are built but not mounted, so users cannot see notes on mobile.

## Open questions

- Should the mobile `NotesRail` be mounted (likely on the Moments screen, given the `/moments` deep
  link), or is the feature parked?
- The mobile feature doc does not list `GET /{id}/reactions` or `GET /{id}/reads`; the mobile client
  relies on the lists embedded in `/recent`, so these may be web-only or unused.
- `07-features.md` on mobile says backend module names are "still plural (`GMA.Modules.Notes`)". The
  backend was renamed to `GMA.Modules.Note` on 2026-08-29; the empty `GMA.Modules.Notes` folder that
  remains holds only build output.

## Source docs

- [docs/features/note.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/note.md) — mobile slice
- [docs/07-features.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/07-features.md) — module-to-slice naming rule, Notes split from Moments

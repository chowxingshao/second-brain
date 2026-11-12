---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Notes

Short Instagram-style text notes: each employee can have one active note that colleagues see for 24
hours, with "seen by" read receipts and one reaction per person. Any signed-in employee can post, read
and react.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Moments]] · [[GMA Module - Notifications]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who |
| --- | --- |
| Post a note (replaces my previous one) | Any user |
| Delete my note | Author |
| List recent notes (last 24 hours) with authors, reactions and readers | Any user |
| Mark a note read | Any user |
| React to a note (emoji or short text), change or remove my reaction | Any user |
| See who reacted, see who read | Any user |

## Domain rules

- At most one active note per user. Posting replaces the old note along with its reactions and reads.
- No stored expiry. "Recent" is a rolling window of `RecentWindowHours = 24` from `CreatedOn`, applied
  by the `GET /recent` query.
- Text required, trimmed, at most 280 characters (`Note.MaxTextLength`). Empty text gives `Note.Empty`.
- One reaction per note and user. Reacting again replaces it; removing clears it. Reaction content is
  an emoji or short text up to 280 characters; the wire field stays `emoji` for compatibility.
- Read tracking: one `NoteRead` row per note and user; marking read is idempotent.
- Deleting my note clears its reactions and reads; idempotent.
- Author, reactor and reader identities are stored as ids only; names, avatars and departments are
  resolved at read time through the shared user directory.
- Notifications (best effort): posting broadcasts `note.posted` ("New note") to everyone except the
  author; reacting sends a push-only `note.reacted` to the author (not when reacting to your own
  note). Both deep-link to `/moments`.

## API

Base route: `/api/v1/notes`. All endpoints need authentication.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/recent` | Any user | Notes from the last 24 hours, newest first, as a bare array |
| POST | `/` | Any user | Post or replace my note: `{ text }` → id |
| DELETE | `/me` | Author | Remove my note |
| POST | `/{id}/read` | Any user | Mark read |
| POST | `/{id}/reactions` | Any user | `{ emoji }` upsert my reaction |
| DELETE | `/{id}/reactions` | Any user | Remove my reaction |
| GET | `/{id}/reactions` | Any user | Who reacted, with what |
| GET | `/{id}/reads` | Any user | Who read it and when, newest first |

Each recent note carries the resolved author, a read count and whether the caller read it, the
caller's own reaction, a per-emoji tally, and the full reactor and reader lists, so clients need no
follow-up calls.

## Data

Schema `note` (renamed from `notes` on 2026-08-29).

| Table | Entity | Notable fields |
| --- | --- | --- |
| `notes` | `Note` | `AuthorId`, `Text`, `CreatedOn` |
| `note_reactions` | `NoteReaction` | `NoteId`, `UserId`, `Emoji` |
| `note_reads` | `NoteRead` | `NoteId`, `UserId`, `CreatedOn` (= read time) |

## Mobile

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

- Backend implemented (`GMA.Modules.Note`). It was split out of Moments earlier; the date is not in
  the changelog.
- Mobile data, domain and widgets are built but not mounted, so users cannot see notes on mobile.
- 2026-08-29: module renamed to singular; error prefix `Notes.*` became `Note.*`.

## Open questions

- Notes do not appear in `04-modules.md` or `05-api-reference.md`, and the changelog has no entry
  for the module beyond the rename (a localization entry noted the module had no catalog keys at one
  point). All rules above come from source.
- Should the mobile `NotesRail` be mounted (likely on the Moments screen, given the `/moments` deep
  link), or is the feature parked?
- The mobile feature doc does not list `GET /{id}/reactions` or `GET /{id}/reads`; the mobile client
  relies on the lists embedded in `/recent`, so these may be web-only or unused.
- `07-features.md` on mobile says backend module names are "still plural (`GMA.Modules.Notes`)". The
  backend was renamed to `GMA.Modules.Note` on 2026-08-29; the empty `GMA.Modules.Notes` folder that
  remains holds only build output.

## Source docs

- `gma-api/src/Modules/GMA.Modules.Note/` — `Domain/Note.cs`, `Domain/NoteReaction.cs`, `Domain/NoteRead.cs`, `Features/`, `NoteModule.cs`
- `gma-api/docs/CHANGELOG.md` — 2026-08-29 rename entry
- `gma_mobile/docs/features/note.md` — mobile slice
- `gma_mobile/docs/07-features.md` — module-to-slice naming rule, Notes split from Moments

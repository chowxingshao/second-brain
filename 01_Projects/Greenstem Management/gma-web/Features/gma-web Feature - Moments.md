---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Moments

The `gma-web` side of the Moments module: staff browse a photo feed, post photos with a caption, like and comment, and a rail of 24-hour team notes (the Notes module) sits above the feed. Managers have a separate moderation list. Notes has no page of its own on the web, so it is documented here. What the modules do, their business rules, endpoints and data are in [[gma-api Module - Moments]] and [[gma-api Module - Notes]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Moments]] · [[gma-mobile Feature - Moments]] · [[gma-api Module - Notes]] · [[gma-mobile Feature - Notes]] · [[gma-api Module - Media]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Notifications]] · [[gma-web Feature - Walkthrough]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/moments/` (`api.ts`, `gallery.ts`) and `src/features/notes/` (`api.ts`, `NotesRail.tsx`). `features/notes` has one importer, `(app)/moments/page.tsx`, and no route or nav item of its own.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/moments` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Moments is in `EMPLOYEE_NAV_ITEMS` |
| `/admin/moments` | Admin, Super-Admin | `AdminGate`. The page is not in `ADMIN_NAV`, so `adminRouteMinRole` falls back to Admin. Reachable by URL only ([[gma-web - Architecture]] already asks whether to keep it) |

- A colleague's profile also lists their posts: `useMoments({ authorId })` on `/people/[userId]` ([[gma-web Feature - People]]).

### Feed (`/moments`)

- **Header**: **Share a moment**, search by caption (350 ms debounce) and a "Posted between" date range. The dates go out as `createdOn.gte` and `createdOn.lte` in `yyyy-MM-dd`, as in the mobile client.
- **Layout**: `NotesRail`, then a grid of `MomentCard` (one column, two from `xl`, three from `2xl`), cursor pages and **Load more**. The feed does not poll; it refreshes on remount after the 30 s `staleTime` or after the user's own writes.
- **`MomentCard`**:
  - Author via `PersonLink` with department and time ago; title and caption with line breaks kept.
  - Media grid of 1, 2 or 3 columns by count. At most nine tiles show; a "+N" chip opens the rest in the lightbox. Videos play inline with `controls` and the server's poster; photos open `ImageLightbox`.
  - `momentGallery()` builds the lightbox list from photos only and a `mediaId` to gallery-index map. Using the media index instead would open the wrong photo on a post that mixes videos and photos. If every hidden tile is a video, the "+N" chip opens the lightbox at index 0.
  - Like button and comment toggle with counts. Comments load on demand (`useComments`, cursor pages), with an input that sends on Enter.
- **Composer** (`ComposerDialog`): optional title, caption (max 4000, required) and photos only (`accept="image/*"`), 1 to 20 (`MAX_MOMENT_PHOTOS`).
- **Delete**: a trash button on your own posts, with no confirmation. A comment can be deleted only by its author (`currentUserId === c.authorId`).

### Data hooks and query keys

All in `moments/api.ts`, root key `['moments']`.

| Hook | Key | Call |
| --- | --- | --- |
| `useMoments(filters)` | `['moments', search, from, to, authorId]` | `GET /moments`; accepts a bare search string for old call sites |
| `useCreateMoment` | invalidates root | `POST /moments`, multipart: `title?`, `caption`, repeated `files` |
| `useDeleteMoment` | invalidates root | `DELETE /moments/{id}` |
| `useToggleLike` | optimistic | `POST` or `DELETE /moments/{id}/likes`; patches every cached feed variant and rolls back on error. No refetch afterwards |
| `useComments(id, enabled)` | `['moments', id, 'comments']` | `GET /moments/{id}/comments` |
| `useAddComment`, `useDeleteComment` | invalidate comments and root | `POST /moments/{id}/comments` with `{ body }`, `DELETE .../{commentId}` |

### Admin moderation list (`/admin/moments`)

- A plain list: author, department, full timestamp, title, caption, like and comment counts and "N attachment(s)". It shows no media and no comments, and has search but no date filter.
- Every row has a delete button that opens a confirmation and calls the same `useDeleteMoment`. Errors show in the dialog.

### Notes rail

- **Query**: `useRecentNotes` (`['notes']`, `GET /notes/recent`), polled every 120 s. Notes come back with the author, tallies, the viewer's own reaction, and the full `reactors` and `readers` lists embedded.
- **`NotesRail`** (`data-tour="notes-rail"`): your own bubble first ("Add note", or "Your note" once you have one), then everyone else's. An unread note has a ring; your reaction shows as a badge on the avatar. With no notes at all, a one-line empty message.
- **Compose** (`ComposeNoteDialog`): `NOTE_MAX_LENGTH` is 280, matching the API. The textarea stops at 330 characters, shows a counter, and **Post** is disabled once the trimmed text passes 280. With an existing note the button reads **Replace**, a warning says replacing clears its reactions and readers, and **Clear** deletes it (`DELETE /notes/me`).
- **`NoteDialog`**, for someone else's note:
  - Six quick reactions (`❤️ 😂 👍 🔥 👏 🎉`) and an `EmojiPicker`. Tapping your current reaction removes it.
  - A "reply" box sends text as the reaction (cut to 280). A reply replaces any earlier reaction.
  - Opening it calls `POST /notes/{id}/read` once if it is unread and not yours.
- **`NoteDialog`**, for your own note: tabs **Reactions** and **Seen by**, rendered from the embedded lists. The web never calls `GET /notes/{id}/reactions` or `GET /notes/{id}/reads`.
- **Optimistic cache**: `useReactToNote` and `useRemoveNoteReaction` patch the viewer's reaction and the per-emoji tallies (the old emoji's count comes down as the new one goes up), then invalidate on settle. `useMarkNoteRead` bumps `readCount` at once.
- **Tour**: `web.notes.v1` (matches `/moments`, no role) points at the rail ([[gma-web Feature - Walkthrough]]).
- **Deep links**: `note.posted` and `note.reacted` notifications link to `/moments`; `resolveDeepLink` lets that path through, so they land on this page ([[gma-web Feature - Notifications]]).

### Gotchas

- **No video on web.** The composer takes images only and does no trimming or processing; mobile sends video and normalises media ([[gma-mobile Feature - Moments]]). The feed still plays videos posted from a phone.
- **No edit on web.** There is no hook for `PUT /moments/{id}`; mobile has an edit screen.
- **Silent failures.** A failed like rolls back. A failed comment, comment delete or own-post delete shows nothing: the input keeps its text and the post stays. Only the admin delete dialog shows an error.
- **No client length limits** on the title (API: 256) or a comment (API: 2000); a too-long value fails at the server.
- **Super-Admin moderation is partial.** The API lets a Super-Admin delete any moment and any comment. The workspace feed shows delete only to the author, and no screen deletes comments for moderation. Only `/admin/moments` deletes others' posts.

## Open questions

- **Possible issue:** `/admin/moments` is open to Admins (default `minRole`), and every row offers delete. [[gma-api Module - Moments]] allows moment deletion only for the author or a Super-Admin (`DeleteMoment` checks `AppRoles.SuperAdmin` in the handler). An Admin deleting someone else's post gets `Moment.NotAuthor` (403) in the dialog. Either raise the route to Super-Admin or accept that the page is Super-Admin-only in practice.
- **Possible issue:** The note dialog says "only the author sees who sent what", but `GET /notes/recent` returns every reactor with their reaction text, and every reader, to every caller ([[gma-api Module - Notes]] says the lists are embedded so clients need no follow-up call, and `ListRecentNotes` does not filter by viewer). The privacy of replies is enforced only by what the web UI draws. Decide whether the API should return the lists to the author only.
- [[gma-mobile Feature - Notes]] asks whether the mobile rail should be mounted, since nothing on mobile shows notes. On the web the rail is mounted and works, so today the web is the only client that can post, read or react to notes, and the `/moments` deep link only makes sense there.
- [[gma-api Module - Notes]] guesses that `GET /{id}/reactions` and `GET /{id}/reads` are web-only or unused. The web does not call them either, so neither client does.
- [[gma-api Module - Moments]] and [[gma-mobile Feature - Moments]] both note that the API reference still says 1 to 9 files. The web composer uses 20, like source.

## Source docs

- [src/features/moments/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/moments/api.ts) - types, feed filters, hooks
- [src/features/moments/gallery.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/moments/gallery.ts) - lightbox gallery
- [src/app/(app)/moments/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/moments/page.tsx) - feed, card, comments, composer
- [src/app/admin/moments/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/moments/page.tsx) - moderation list
- [src/features/notes/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notes/api.ts) - note hooks and optimistic reactions
- [src/features/notes/NotesRail.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notes/NotesRail.tsx) - rail, compose and note dialogs
- [src/features/walkthrough/tours/notes.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/notes.ts) - notes tour
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route roles

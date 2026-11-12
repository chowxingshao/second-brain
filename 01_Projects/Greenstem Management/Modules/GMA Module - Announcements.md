---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Announcements

Company-wide announcements published by a Super-Admin and delivered live to every web and mobile
client (SSE stream plus FCM push), with the history kept in the database. Every signed-in employee
reads them; read tracking feeds the Home dashboard.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Notifications]] · [[GMA Module - Media]] · [[GMA Module - Dashboard]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who |
| --- | --- |
| Publish an announcement (title, body, category, files) | Super-Admin |
| Edit an announcement (text, category, add or remove files) | Super-Admin |
| Delete an announcement | Super-Admin |
| List history (cursor paged, search over title and body) | Any user |
| Read one announcement with its attachments | Any user |
| Mark an announcement read | Any user |
| Receive new and edited announcements live (SSE) | Any user, web and mobile |

## Domain rules

- Category is a fixed enum `AnnouncementCategory`: `Announcement` (default), `Memo`, `Policy`. The
  frontend colours announcements by these names, so the set is not admin-editable. Stored as the
  enum's name.
- Title required, at most 256 characters. Body required, at most 8000 characters.
- Attachments: images and documents (PDF, Word, Excel, PowerPoint, TXT, CSV). Video is rejected by the
  `AnnouncementMedia` media category since 2026-07-28. Files go to the media folder
  `announcements/{id}`.
- `CreatedOn` is the publish time. The database row is the durable record; SSE and push are best-effort
  delivery on top.
- Publishing raises an `announcement` SSE event with action `published`; editing raises one with
  action `updated`. The stream is a broadcast to every open connection, not per user.
- Publishing also calls `INotificationService.BroadcastAsync`: an `announcement.published` push at
  High priority to every registered device (a no-op when FCM is not configured).
- Read tracking: one `AnnouncementRead` row per user and announcement. `POST /{id}/read` is
  idempotent, including a concurrent double tap. Rows are removed with the announcement.
- Dashboard feed: an announcement from the last 14 days that the caller did not write and has not
  read appears as an `announcement.unread` item. `Policy` items rank High, others Normal. The 14-day
  window stands in for an expiry date, which announcements do not have.
- Author name, avatar and department are resolved at read time; the stored `AuthorName` column was
  dropped 2026-07-22, so renames show the current name.

## API

Base route: `/api/v1/announcements`. Writes need policy `Announcement.Manage` (Super-Admin).

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/` | Super-Admin | Multipart publish: `title`, `body`, `category`, `files` |
| GET | `/` | Any user | Cursor page, newest first; `search` over title and body; carries `hasAttachments` |
| GET | `/{id}` | Any user | Detail including `media` |
| PUT | `/{id}` | Super-Admin | Multipart update: `title`, `body`, `category`, `removeMediaIds` (CSV), new `files` |
| DELETE | `/{id}` | Super-Admin | Delete |
| POST | `/{id}/read` | Any user | Mark read for the caller |
| GET | `/stream` | Any user | SSE; accepts `?access_token=` because browser `EventSource` cannot send headers |

SSE frame: event name `announcement`, data `{ id, action, title, body, publishedOn }` where `action`
is `published` or `updated`.

## Data

Schema `announcement` (renamed from `announcements` on 2026-08-29; tables kept their names).

| Table | Entity | Notable fields |
| --- | --- | --- |
| `announcements` | `Announcement` | `Title`, `Body`, `Category`, `AuthorId`, `CreatedOn` |
| `announcement_media` | `AnnouncementMedia` | Announcement id, media id, order |
| `announcement_reads` | `AnnouncementRead` | One row per user and announcement, cascade delete |

The live stream is in memory (`InMemoryAnnouncementStream`, a singleton), so it only fans out within
one API instance.

## Mobile

Slice `lib/features/announcement`.

- Screens: `AnnouncementsScreen` (list), `AnnouncementDetailScreen`, `AnnouncementFormScreen` (create
  and edit, managers only).
- Live updates through `BaseApi.sse()` on `/announcements/stream`, subscribed for the controller's
  lifetime. Errors are logged and swallowed; pull-to-refresh still works.
- A live publish is not inserted while a search is active, to avoid showing a non-matching item.
- The form uses `AppMediaPicker(allowVideo: false, allowFiles: true)` so users cannot pick a file the
  backend would reject.
- `attachmentCount` falls back to 1 when only the list's `hasAttachments` flag is known, so a card can
  undercount until the detail is opened.
- Role gating: create, edit and delete controls appear only for `Role.canManageAnnouncements`.
- No pause-on-background handling for the SSE stream is documented.

## Status and gaps

- Implemented on API and mobile.
- 2026-07-22: stored author name dropped, resolved at read time.
- 2026-07-28: video no longer accepted.
- 2026-09-04: category CRUD added; replaced on 2026-09-05 by the fixed `category` enum.
- Read tracking and the dashboard `announcement.unread` item added with the Dashboard v2 work
  (2026-11-05).
- The live stream is single-instance; scaling out needs a shared backplane.

## Open questions

- `05-api-reference.md` shows publish and update as JSON `{ title, body }`. Source binds multipart
  form fields with `category` and `files`; the reference is stale.
- `05-api-reference.md` still uses pre-rename names: policy `Announcements.Manage` and error
  `Announcements.NotFound`. Source uses `Announcement.Manage`; the 2026-08-29 rename made error
  prefixes singular too. The reference also shows `Announcement.NotFound` for the read endpoint, so it
  contradicts itself.
- `04-modules.md` describes the entity as only `Title` and `Body`; it omits category and media.
- The mobile doc says announcements were "mis-documented elsewhere as a `/ping` scaffold" and that
  `chat` is described as the only SSE consumer; `gma_mobile/docs/features/chat.md` still claims chat
  is "the one feature" using SSE.

## Source docs

- `gma-api/docs/04-modules.md` — Announcements section
- `gma-api/docs/05-api-reference.md` — Announcements endpoints and SSE frame
- `gma-api/docs/CHANGELOG.md` — 2026-07-22, 2026-07-28, 2026-09-04, 2026-09-05, 2026-08-29 entries
- `gma-api/src/Modules/GMA.Modules.Announcement/` — `Domain/`, `Features/`, `AnnouncementPolicies.cs`, `AnnouncementUnreadFeedSource.cs`, `Realtime/`
- `gma_mobile/docs/features/announcement.md` — mobile slice

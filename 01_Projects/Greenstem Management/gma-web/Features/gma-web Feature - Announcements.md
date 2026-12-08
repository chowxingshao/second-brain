---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Announcements

The `gma-web` side of the Announcements module: staff read the company noticeboard and open a post on its own page, and Super-Admins publish, edit and delete posts with attachments. What the module does, its business rules, endpoints and data are in [[gma-api Module - Announcements]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Announcements]] · [[gma-mobile Feature - Announcements]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Dashboard]] · [[gma-web Feature - Notifications]] · [[gma-api Module - Media]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/announcements/` (`api.ts`, `announcement-article.tsx`, `category.tsx`, `constants.ts`).

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/announcements`, `/announcements/[id]` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; the item is in `EMPLOYEE_NAV_ITEMS` for everyone |
| `/admin/announcements` | Super-Admin | `AdminGate` with `minRole: 'Super-Admin'` on the `ADMIN_NAV` item (`adminRouteMinRole`) |

- The API's write policy is `Announcement.Manage` (Super-Admin only), so the web gate and the API agree. The nav comment explains the choice: Admins would otherwise write a whole post and only meet a 403 on publish.
- Nothing in the feature reads the role. Edit and delete controls exist only on the admin page.

### Screens

- **`/announcements`**: search (350 ms debounce) over title and body, cursor pages with **Load more**. On an unfiltered list the newest post is a large "Latest" card; the rest are rows. Every card is a link (`StretchedLink`) to `/announcements/[id]`, with the author byline lifted above it so it opens the person peek ([[gma-web Feature - People]]). Each shows a category badge, "New", a "Files" badge when `hasAttachments`, and a clamped excerpt.
- **`/announcements/[id]`**: `AnnouncementArticle` inside a glass panel, with the category and "New" badges in the header. On load it fires `useMarkAnnouncementRead` once per loaded id.
- **`AnnouncementArticle`** is shared with the admin read dialog, so an admin proofreads exactly what staff see:
  - Byline with `PersonLink`, publish time and a reading time ("N min read" only above one minute, 200 wpm).
  - Body as plain text with `whitespace-pre-wrap`, so the author's line breaks are the only formatting.
  - Images in a grid that opens `ImageLightbox`; other files as download chips that open in a new tab. Both go through `resolveMediaUrl`.
- **`/admin/announcements`**: a two-column card grid with search, **New announcement**, and per-card **Edit** and **Delete** (a confirmation dialog). The title opens a read dialog (`ViewAnnouncementDialog`) with an Edit button.
- **Form** (`AnnouncementForm`, one dialog for create and edit): title (max 256), category select (default `Announcement`), body (max 8000, required), existing files with a "Remove" checkbox each (sent as `removeMediaIds`, comma-joined), and new files. The limits mirror the API's rules in [[gma-api Module - Announcements]].
- **Category** (`category.tsx`): the closed set `Memo | Announcement | Policy`. `CategoryBadge` always renders, even for the default, and falls back to the Announcement look for an unknown value. Tones: Policy warning, Memo info, Announcement neutral.
- **"New" badge**: `NEW_WINDOW_MS`, 48 hours from `publishedOn`, shared by the list, the detail page and the dashboard preview. It is time-based, not read-based.

### Data hooks and query keys

All in `api.ts`, root key `['announcements']`.

| Hook | Key | Call |
| --- | --- | --- |
| `useAnnouncements(search?)` | `['announcements', search]` | `GET /announcements`, cursor pages, newest first |
| `useAnnouncement(id)` | `['announcements', id]` | `GET /announcements/{id}` (includes `media`) |
| `useMarkAnnouncementRead` | none | `POST /announcements/{id}/read`; invalidates nothing because the web reads no read flag back |
| `useCreateAnnouncement`, `useUpdateAnnouncement`, `useDeleteAnnouncement` | invalidate the root key | `POST /announcements` and `PUT /announcements/{id}` as multipart, `DELETE /announcements/{id}` |

- `toForm` always sends `category`, so editing a Policy cannot silently retag it as the API default.
- The dashboard preview reuses `useAnnouncements()` and `CategoryBadge` ([[gma-web Feature - Dashboard]]).

### Realtime

None. The web never opens `GET /announcements/stream`. A new post shows on the next fetch: the query client's `staleTime` is 30 s and window-focus refetch is off, so the list refreshes on navigation after 30 s or on reload. The foreground push handler invalidates only `['notifications']` ([[gma-web Feature - Notifications]]), so a push does not refresh this list either.

### Gotchas

- **Read tracking is write-only on web.** The detail page marks a post read so the phone's "unread announcements" Home item clears (the hook's own comment says so). Nothing on the web shows read or unread, and opening the admin read dialog does not mark it read.
- **No file-type filter.** The attachment input has no `accept` value, so a video or an unsupported type is rejected by the API only after submit, and the error shows in the dialog alert. Mobile restricts its picker up front ([[gma-mobile Feature - Announcements]]).
- **Search is server-side** on title and body, unlike Handbook, where the web filters locally ([[gma-web Feature - Handbook]]).

## Open questions

- [[gma-api Module - Announcements]] says posts reach every web and mobile client live over SSE and FCM push, and lists `GET /stream` for both. The web consumes neither the stream nor the push for this list; see Realtime above. Confirm whether the web is meant to subscribe.

## Source docs

- [src/features/announcements/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/announcements/api.ts) - types, hooks, multipart form
- [src/features/announcements/announcement-article.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/announcements/announcement-article.tsx) - shared article view
- [src/features/announcements/category.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/announcements/category.tsx) and [constants.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/announcements/constants.ts) - category badge, "New" window
- [src/app/(app)/announcements/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/announcements/page.tsx) and [[id]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/announcements/%5Bid%5D/page.tsx) - list and detail
- [src/app/admin/announcements/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/announcements/page.tsx) - admin list, read dialog, form
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - Super-Admin `minRole`

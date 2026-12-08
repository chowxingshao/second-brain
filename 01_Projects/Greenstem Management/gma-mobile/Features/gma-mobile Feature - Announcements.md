---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Announcements

The `gma-mobile` side of the Announcements module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Announcements]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Announcements]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Announcements]]

Last checked against source: 2026-11-12

## Implementation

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

## Open questions

- The mobile doc says announcements were "mis-documented elsewhere as a `/ping` scaffold" and that
  `chat` is described as the only SSE consumer; [docs/features/chat.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/chat.md) still claims chat
  is "the one feature" using SSE.

## Source docs

- [docs/features/announcement.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/announcement.md) — mobile slice

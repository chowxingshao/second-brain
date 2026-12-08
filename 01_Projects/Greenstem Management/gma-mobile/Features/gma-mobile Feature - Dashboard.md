---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Dashboard

The `gma-mobile` side of the Dashboard module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Dashboard]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Dashboard]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Dashboard]]

Last checked against source: 2026-11-12

## Implementation

Feature slice `lib/features/dashboard`, the Home tab (first item in the bottom nav). The dashboard owns no backend data of its own beyond the header image; it composes other modules' data through the dashboard endpoints only.

Screen layout, top to bottom (`DashboardScreen`):

1. **Hero header** (`DashboardHeroHeader`), fixed while the body scrolls: a green band with the menu button, title and notification bell (badged from the `notifications.unread` tile), a time-of-day greeting, and the building photo. The photo is the admin-set image for the current theme from `/dashboard/hero-image`; the bundled image shows while it loads and stays if there is none, the fetch fails or the image is broken. It never shows an error.
2. **Update warning** (`DashboardUpdateBanner`): only when the app is out of date (`appUpdateMonitorProvider`). It opens the store and has no close button. This is the Home half of the mobile version guard: the API answers builds below the configured minimum with HTTP 426 `App.UpdateRequired`, which triggers a blocking update dialog at the app root; a build below the latest (but above the minimum) only gets this banner.
3. **Team board card** (`TeamBoardCard`): present / not in / late counts plus your own status; tap for the full roster sheet. This is the only place the team board appears.
4. **Handbook carousel** (`DashboardHandbookCarousel`): a paging carousel of the Home handbook articles, auto-advancing every 5 seconds (paused on touch, offstage, under reduced motion, or with one article). Tapping opens the article and marks it read. Hidden when empty or on error.
5. **Needs your attention** (`DashboardFeedSection`): the ranked feed, with inline Accept / Decline / Complete. Shows "You're all caught up" when empty and a quiet note when a source degraded.
6. **At a glance** (`DashboardTileGrid`): tiles in a two-column grid. The unread-notifications tile is never shown here (its count is the bell badge).

Behaviour:

- Pull to refresh reloads feed, tiles, handbook and team board.
- Summary and feed controllers re-fetch on a timer using the server's `refreshAfterSeconds`, so the bell badge re-syncs about every minute while Home is open.
- Feed commands are optimistic: the item disappears immediately; on success the feed and summary re-fetch; on failure the item comes back with an error snackbar. A 409 such as `Event.AlreadyResponded` counts as success. Each command asks for confirmation first.
- Unknown payload kinds, action types and priorities parse to safe defaults instead of crashing. Unknown or incomplete targets make the card non-tappable.
- Some targets open a list instead of a detail screen (`leave.request` opens the Leave screen; filter params on `ticket.queue` and `leave.approvals` are dropped).
- A one-off entrance animation plays the first time Home appears; reduced motion skips it.
- No role gating on Home itself; the server decides what each user gets.
- **Offline/caching**: none.

## Status and gaps

- **2026-11-10**: mobile version guard (426); Home shows the update banner.
- The handbook carousel's 3D illustrations and the bundled hero images come from a free personal-use licence; the mobile doc flags that a paid licence must be confirmed before release.

## Source docs

- [docs/features/dashboard.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/dashboard.md) — Home tab layout, controllers, command handling, header image
- [docs/04-networking-and-api.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/04-networking-and-api.md) — mobile version guard (426) section
- [docs/07-features.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/07-features.md) — the dashboard feature summary

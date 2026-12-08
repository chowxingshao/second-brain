---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Notifications

The `gma-web` side of the Notifications module: a bell and a full page for each portal's notification feed, browser push through a service worker, and, for managers, a page to send an ad-hoc notification and (Super-Admin) a push delivery log. What the module does, its business rules, endpoints and data are in [[gma-api Module - Notifications]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Notifications]] · [[gma-mobile Feature - Notifications]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Chat]] · [[gma-web Feature - Events]] · [[gma-web Feature - Reminders]] · [[gma-web Feature - Dashboard]] · [[gma-web Feature - Walkthrough]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/notifications/` (`api.ts`, `notification-card.tsx`, `delivery-log.tsx`, `use-push.ts`), the shell pieces `src/components/layout/notification-bell.tsx` and `push-registrar.tsx`, and the service worker `public/firebase-messaging-sw.js`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/notifications` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check. The bell in the header links to it; there is no sidebar item |
| `/admin/notifications` | Admin, Super-Admin | `AdminGate`; `ADMIN_NAV` item "Notifications" has `minRole: 'Admin'` |
| Delivery log tab on `/admin/notifications` | Super-Admin | The page itself: it renders the tab only when `me.role === 'Super-Admin'`. The API enforces the same on the log endpoints |
| Compose form on `/admin/notifications` | Shown to Admin and Super-Admin | Same page, no extra check. The API policy `Notification.Manage` is Super-Admin only (see Open questions) |

### Feed and bell

- **Hooks** (`api.ts`, root key `['notifications']`):
  - `useUnreadCount(scope)`: `GET /notifications/unread-count`, polled every 30 s and on window focus.
  - `useNotifications(unreadOnly, enabled, scope)`: `GET /notifications`, cursor pages. It does not poll.
  - `useNotificationsByType(types, limit)`: `GET /notifications?type=…`, used by the dashboard's mentions card ([[gma-web Feature - Dashboard]]).
  - `useMarkNotificationRead` and `useMarkAllNotificationsRead`: `POST /notifications/{id}/read` and `POST /notifications/read-all`. Both invalidate the whole root key.
- **Scope**: the API splits the feed by `deepLink` (approval-queue items start with `/admin/`). `AppShell` mounts `NotificationBell scope={portal}`, so the admin console's bell and badge count only approval items and the workspace's count the rest. `/notifications` always asks for `employee`.
- **Bell** (`NotificationBell`): a red badge capped at "9+", and a 320 px popover that fetches only once opened. It lists up to 12 rows, **Mark all read**, and a "View all" link. Clicking a row marks it read and navigates to `notificationHref(n)`.
- **`/notifications`**: All and Unread tabs (with the count), **Mark all read**, cursor pages and **Load more**, each item a `NotificationCard`.
- **Mark all read has no scope.** The call sends no `scope`, so it clears the other portal's items as well as the ones on screen.

### Cards, actions and deep links

- **`NotificationCard`**: sender avatar or media preview (with a play mark for video) or a bell icon; title, body, time ago; a "Priority" badge for `High`; an unread dot; and an outcome badge (approved, rejected and so on) once resolved.
- **Quick actions** come from the item's `actions` JSON string. Only two run in place: `reminder-due` with `complete` (`useCompleteReminder`, [[gma-web Feature - Reminders]]) and `event-invite` with `accept` or `decline` (`useRespondToEvent`, [[gma-web Feature - Events]]). Every other action only opens the deep link. Buttons hide once `outcome` is set or an action ran.
- **Resolution**: the web does not open the notifications SSE stream, so a card resolved elsewhere keeps its buttons until the feed refetches. Pushes of type `notification.resolved` (silent) invalidate the feed in the foreground handler and close the tray item in the service worker.
- **Deep links** (`notificationHref`): `deepLink` when it starts with `/`, else `data.url` from the JSON `data`. `resolveDeepLink` then collapses shapes that have no web page: `/leave/…` to `/leave`, `/admin/leave/…` to `/admin/leave`, `/moments/…` to `/moments`, `/events/{id}/…` and deeper to `/events`, `/announcements/{id}/…` and deeper to `/announcements`, `/reminders…` to `/reminders`, every `/handbook/…` path to `/handbook`, and legacy `/meetings/{id}` to `/events/{id}`. Ticket paths pass through untouched.
- The service worker has its own copy of this mapping (`mapDeepLink`). See Gotchas.

### Push (browser)

- **`PushRegistrar`** (in `AppShell`) runs `usePushNotifications()` on mount. Unless permission is already denied it calls `enablePush()`:
  - Asks for notification permission immediately; there is no in-app opt-in or settings switch.
  - Needs `NEXT_PUBLIC_FIREBASE_VAPID_KEY` ([[gma-web - Build and Deployment]]); without it, push is skipped with a console warning.
  - Registers the service worker, waits for it to be active (10 s cap), gets the FCM token, and posts `{ token, platform: 'Web' }` to `POST /notifications/devices` only when the token differs from `gma_fcm_token` in `localStorage`.
- **Sign-out**: `unregisterPush()` (`DELETE /notifications/devices?token=`, then `deleteToken`, then clears the key) is the first step of `signOut()` in `app-shell.tsx` ([[gma-web - Auth and Session#Sign-out]]).
- **Foreground messages** (`onMessage`):
  - `notification.resolved`: refresh the feed, no toast.
  - `chat.message` for the group you are viewing: ignored, since SSE already delivered it ([[gma-web Feature - Chat]]).
  - Anything else: refresh the feed, then hand the payload to the service worker (`GMA_SHOW_NOTIFICATION`) so a focused tab gets the same system notification as a background one.
- **Service worker** (`public/firebase-messaging-sw.js`, loads Firebase from gstatic with `importScripts`):
  - Pushes are data-only; the worker builds the notification from `payload.data`. It shows at most two action buttons, falls back to one "Open"-style button labelled from a per-type table, and keeps attendance reminders on screen until dismissed (`requireInteraction`).
  - The tag is `subjectType:subjectId`, else `collapseKey`, so a repeat replaces the earlier one and a resolved subject closes it.
  - **Receipts**: for any push carrying a `batchId` it posts `Received`, `Displayed`, `Tapped`, and for chat `Decrypted` or `DecryptFailed`, to `POST /api/proxy/notifications/deliveries/receipt` (best effort, errors swallowed). This is what fills the Super-Admin timeline.
  - **Chat**: shows the generic notification, then asks an open tab to decrypt (`GMA_DECRYPT_CHAT`, 3 s) and re-shows it with the text ([[gma-web Feature - Chat]]).
  - **Click**: `dismiss` does nothing; otherwise it focuses an existing app tab and navigates it to the mapped link, or opens a new window. The fallback is `/notifications`.
  - The file carries the Firebase web app config; that is public client configuration, not a secret.

### Send and delivery log (`/admin/notifications`)

- **Compose** (`ComposeCard`): a "Broadcast to everyone" checkbox (on by default) or a recipient chosen with `UserPicker`, a title (max 256) and a message (max 4000). It calls `POST /notifications/push` through `useSendNotification` and sends no `type`. A success alert shows; the form clears the text but keeps the audience choice.
- **`DeliveryLog`** (Super-Admin tab, tour `web.admin.push-log.v1`, [[gma-web Feature - Walkthrough]]):
  - Filters: recipient (`UserPicker` over the user list), status, platform, free-text type.
  - `usePushDeliveries` reads `GET /notifications/deliveries?sort=-createdOn` in cursor pages. A row shows time, recipient, type, platform, a status badge, latency and the most useful reason (`errorCode`, then `apnsReason`, then message, then "Attempt n").
  - A row opens `BatchTimelineDialog` (`GET /notifications/deliveries/{batchId}/timeline`): sends and device receipts merged on one timeline, with the 12-character token prefix.
  - Read only. The per-notification fan-out and receipt-list endpoints are not called.

### Gotchas

- **No SSE on web.** `GET /notifications/stream` is never opened. The unread badge is a 30 s poll plus push-triggered invalidation; the list refreshes on mount, on push, or on a mark-read.
- **Two copies of deep-link mapping.** `resolveDeepLink` (app) and `mapDeepLink` (service worker) are hand-synced and have already drifted: the app lets `/announcements/{id}` through to the post page, while the worker still collapses it to `/announcements`. A push tap on a new announcement lands on the list; the same item clicked in the bell lands on the post.
- **Permission prompt without a gesture.** `enablePush()` asks as soon as the shell mounts. Browsers may suppress prompts that are not tied to a click, and a user who dismisses it has no web control to try again.
- **The GMA bot reuses this feed.** `features/chat/gma-bot.tsx` reads `useNotifications` and shows the items in a chat-style screen, filtered by whether `deepLink` starts with `/admin` ([[gma-web Feature - Chat]]).

## Open questions

- **Possible issue:** `/admin/notifications` is open to Admins and shows the compose form, but `POST /notifications/push` needs `Notification.Manage`, which [[gma-api Module - Notifications]] gives to Super-Admins only. An Admin can fill the form and gets a 403 on send. Hide the form for Admins, or raise the nav `minRole` to Super-Admin like the log tab.
- **Possible issue:** `PUSH_DELIVERY_STATUSES` and its label and tone tables list nine statuses. [[gma-api Module - Notifications]] lists eleven, including `SuppressedDuplicate` and `Expired`. A delivery with either status renders an empty badge and cannot be filtered for. Add both.
- [[gma-api Module - Notifications]] describes the SSE feed as serving the web portal, and [[gma-mobile Feature - Notifications]] says the phone does not use it. The web does not use it either, so no client consumes `GET /notifications/stream` or its `notification-resolved` event.
- [[gma-mobile Feature - Notifications]] runs card actions through a catalog that maps each `(type, key)` to a domain endpoint. The web runs only the reminder and event-invite actions in place; every other button, including leave approve and reject, just opens the deep link. For leave that is `/admin/leave` ([[gma-web Feature - Leave]]), which an Admin cannot use.
- The mobile doc lists meeting RSVP actions that may be stale after Meetings merged into Events (its own open question). The web already rewrites legacy `/meetings/{id}` links to `/events/{id}`.

## Source docs

- [src/features/notifications/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notifications/api.ts) - feed hooks, deep links, delivery log types
- [src/features/notifications/notification-card.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notifications/notification-card.tsx) - card and inline actions
- [src/features/notifications/use-push.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notifications/use-push.ts) - push registration and foreground messages
- [src/features/notifications/delivery-log.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/notifications/delivery-log.tsx) - Super-Admin delivery log
- [src/components/layout/notification-bell.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/notification-bell.tsx) and [push-registrar.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/push-registrar.tsx) - header bell and registrar
- [public/firebase-messaging-sw.js](https://github.com/greenstem-web/gma-web/blob/22dbccf/public/firebase-messaging-sw.js) - service worker
- [src/app/(app)/notifications/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/notifications/page.tsx) - feed page
- [src/app/admin/notifications/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/notifications/page.tsx) - compose and log tab
- [src/features/walkthrough/tours/push-delivery-log.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/push-delivery-log.ts) - delivery log tour

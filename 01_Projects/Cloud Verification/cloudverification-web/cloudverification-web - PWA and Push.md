---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/ca713de65cefaadeeb48bf55eca8ae8a992b64e2/docs/pwa-and-push.md
---

> [!info] Mirrored from [docs/pwa-and-push.md](https://github.com/greenstem-web/cloudverification-web/blob/ca713de65cefaadeeb48bf55eca8ae8a992b64e2/docs/pwa-and-push.md) at `ca713de`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# The bell, browser push and the PWA

Phase 6 adds four things on top of the API's inbox and web push (the Phase 5 plan in `docs/superpowers/plans/`):

- a **notification bell** in the header of both portals;
- **browser push** through Firebase Cloud Messaging;
- **deep links**: a bell item or a push opens or focuses the tab for its link;
- an installable **PWA**: manifest, icons, a precached app shell, an install prompt and an update prompt.

| Where                                     | What                                                                                     |
| ----------------------------------------- | ---------------------------------------------------------------------------------------- |
| `src/features/inbox/`                     | The inbox queries and mutations, and `InboxBell`                                         |
| `src/components/ui/notification-bell.tsx` | The bell's look: badge, popover, list rows. It holds no data                             |
| `src/features/web-push/`                  | Firebase in the page: the opt-in, token registration, foreground pushes, worker messages |
| `src/lib/app-link.ts`                     | `resolveAppLink`: which links may open, and where                                        |
| `src/sw.ts`, `src/sw/`                    | The service worker: precache, navigation fallback, notification clicks, Firebase         |
| `src/app/pwa/`                            | Registering the worker, the update prompt, "Install app" and the iOS steps               |
| `src/config/push.ts`                      | The push settings from `env`, and when the worker runs                                   |
| `vite.config.ts`, `pwa-assets.config.ts`  | `vite-plugin-pwa` (the manifest and the worker build) and the icon generator             |

## The bell

The bell reads `api/inbox`. The inbox follows the portal: an admin token reads the staff member's items, a company token (staff viewing a company included) reads the company's. So a bell item's link is always a path of the current portal.

The popover lists the newest items first, 20 at a time ("Load more"), with an All/Unread toggle and "Mark all as read". There is no inbox page.

There is no polling. The unread count refreshes when the app loads, when the window regains focus, when the popover opens, and when a push arrives (`useRefreshInbox`).

## Push

Push needs five public values, set in `.env` or on IIS in `config.js` (docs/deployment-iis.md). Set all five or none; with none, push is off and the rest of the PWA still works.

| Variable                            | Where to find it (Firebase console, project `greenstem-app`)        |
| ----------------------------------- | ------------------------------------------------------------------- |
| `VITE_FIREBASE_API_KEY`             | Project settings → General → Your apps → the Web app's config       |
| `VITE_FIREBASE_PROJECT_ID`          | Same place                                                          |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | Same place                                                          |
| `VITE_FIREBASE_APP_ID`              | Same place                                                          |
| `VITE_FIREBASE_VAPID_KEY`           | Cloud Messaging → Web Push certificates → the key pair's public key |

How it works:

- **Opting in.** While the browser's permission is `default`, the bell's footer offers "Enable browser notifications". Browsers only allow the permission prompt from a click, so the app never asks on its own. Once permission is granted, the app gets this browser's FCM token and posts it to `api/web/push-tokens`.
- **Every sign-in re-registers.** With permission granted, `PushBridge` posts the token again on every sign-in and page load. The API upserts it, so this is harmless.
- **Nothing to do on logout or switching.** The token belongs to the sign-in: the API deletes it at logout, and switching portal or company keeps the same sign-in, so pushes follow the portal on their own.
- **A push while the app is visible** shows a toast with its title and an "Open" action, and refreshes the bell.
- **A push while the app is hidden** is shown by Firebase as a system notification (the API sends a `notification` block). The worker tells any open page to refresh the bell.
- **Firebase is loaded lazily** (`src/features/web-push/lib/firebase.ts`, the only page file that imports it), so it is not in the main bundle.
- **`getToken`** is deprecated in Firebase 13 in favour of Installation-ID registration (`register` / `onRegistered`). The API sends to FCM registration tokens, so the app keeps `getToken` until the API can send to Installation IDs.

## Deep links

The API stores links as app paths, such as `/admin/devices?company=COMP-0001&user=a@b.c`. A push also carries them in `data.link`, plus an absolute `fcmOptions.link` in production.

`resolveAppLink(link, portal, origin)` accepts only same-origin paths under `/admin` or `/company`. An accepted path goes to `navigate()`, and the workspace opens or focuses its tab (docs/workspace.md). A path of the other portal shows "That notification belongs to the other portal." and stays put. Anything else is ignored.

A clicked system notification reaches the app through the worker. Its own `notificationclick` handler is registered before Firebase's, and stops it, so Firebase does not also open `fcmOptions.link`. The handler focuses an open app window and posts the link to it; with no window open, it opens one at the link.

## The service worker

One worker, `src/sw.ts`, built into `dist/sw.js` by `vite-plugin-pwa` (injectManifest, classic `iife` format). It uses relative imports only, has its own TypeScript project (`tsconfig.sw.json`, with the `WebWorker` lib), and:

- precaches the app shell (JS, CSS, HTML, images; never `config.js` or `mockServiceWorker.js`);
- answers navigations with the precached `index.html`, except under `/api/`;
- never caches the API: API calls always go to the network;
- runs Firebase messaging when its URL carries the Firebase settings.

The worker cannot read `config.js` (it sets `window.__APP_CONFIG__`, and a worker has no `window`), so the page registers `/sw.js?apiKey=…&projectId=…&messagingSenderId=…&appId=…` (`serviceWorkerUrl`). The VAPID key stays in the page.

**When it runs:** only in production builds with `VITE_ENABLE_MOCKS=false` (`SERVICE_WORKER_ENABLED`). The mock API's worker (MSW) claims the same scope `/`, so in `pnpm dev`, in E2E and anywhere the mock API is on, there is no app worker and no push.

**Trying it locally:**

1. In `.env.local`, set `VITE_ENABLE_MOCKS=false`, `API_PROXY_TARGET=https://localhost:7287` and the five Firebase values.
2. Run `pnpm build && pnpm preview`. `http://localhost:4173` counts as a secure origin, and `/api` is proxied to the API.
3. To start over, unregister the worker in DevTools → Application → Service workers.

**Updates:** a new worker waits. A toast says "A new version is available" until the user clicks "Reload", which tells the worker to take over and reloads the page. Nothing reloads by itself, so an unsaved tab is never lost.

## Install

"Install app" is a row in the sidebar footer, above the account card. On Chrome and Edge it opens the browser's install prompt (kept from `beforeinstallprompt`). On iPhone and iPad it opens the Share → Add to Home Screen steps. It is hidden once the app runs installed. On iOS, web push works only in the installed app (iOS 16.4 or later), and the bell's footer says so.

The icons in `public/brand/` are generated from `logo.png` by `pnpm pwa:icons` (`pwa-assets.config.ts`). To change them, replace the source with square art (512 px or larger, or an SVG) and run it again.

## IIS

- The PWA and push need HTTPS.
- `web.config` never caches `sw.js`, `manifest.webmanifest`, `config.js` or HTML (`src/test/iis-config.guard.test.ts` checks it). A cached `sw.js` would keep an old app alive.
- The Content-Security-Policy (`public/web.config`, docs/security.md) allows `worker-src 'self'` and Firebase's endpoints (`fcmregistrations.googleapis.com`, `firebaseinstallations.googleapis.com`). A new Firebase endpoint needs adding there, and the E2E and live checks show the violation.

## Limitations

- A push of the other portal clicked with no app window open lands on the portal's start tab without a notice.
- Without push permission, the badge updates only on focus, on opening the bell, or after a reload.
- The push text is the English text the API builds.
- The icons are an upscale of a small logo.
- Workbox precaches every built script, the lazily loaded Firebase chunks included.

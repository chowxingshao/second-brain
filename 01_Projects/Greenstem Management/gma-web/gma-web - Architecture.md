---
created: 2026-11-16
tags: [gma, gma-web, nextjs, react, architecture]
---

# gma-web - Architecture

How the `gma-web` Next.js app is put together: the two portals, the BFF that sits between the browser and [[gma-api]], the four source layers, how a request flows end to end, the client-side resilience layer (session recovery, maintenance overlay), realtime and push, and the conventions every feature follows. Auth details are in [[gma-web - Auth and Session]]; look and feel in [[gma-web - UI and Theme]]; release in [[gma-web - Build and Deployment]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web - Build and Deployment]] · [[gma-api - Architecture]] · [[gma-mobile - Architecture]] · [[GMA - Decisions]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-16 (gma-web `22dbccf`)

## Mental model

- **Two portals, one app.** The employee **workspace** (top-level routes such as `/dashboard`, `/leave`, `/chat`) and the **admin console** (`/admin/*`) share one shell, one design system and one set of data hooks. Most admins are also employees and switch between the two in one session.
- **No data of its own.** Every byte lives in `gma-api`. The web app renders UI and acts as a **BFF** (Backend-for-Frontend).
- **Tokens never reach browser JavaScript.** The browser only calls the same-origin Next server; the server holds the JWTs in httpOnly cookies and forwards calls to the API with a bearer header.

```
Browser ──same-origin──► Next.js BFF (/api/bff/*, /api/proxy/[...path]) ──Bearer──► gma-api /api/v1
```

## Stack

| Concern | Choice |
| --- | --- |
| Framework | Next.js 16.2.10, App Router, Turbopack. `middleware.ts` is now `src/proxy.ts` |
| UI runtime | React 19.2.4 (server and client components; almost every page is a client component) |
| Language | TypeScript, strict |
| Styling | Tailwind CSS v4, tokens as CSS variables in `src/app/globals.css` (no Tailwind colour config) |
| Server state | TanStack Query v5, one `QueryClient` (`staleTime` 30 s, `retry` 1, no refetch on focus) |
| Motion | `motion` v12 (Framer Motion) + `@formkit/auto-animate` + React `<ViewTransition>` for route exits |
| Icons | `lucide-react` only |
| Push | Firebase JS SDK v12 (FCM web push) + a service worker |
| Chat crypto | `@privacyresearch/libsignal-protocol-typescript`, `curve25519-typescript`, WebCrypto |
| Other | `docx-preview` (Word templates in Forms), `qrcode.react` (chat device-link QR) |

`hash-wasm` is declared in `package.json` (its docs name it as the Argon2id backup KDF) but nothing in `src/` imports it.

There is no test runner. Quality gates are `npm run lint` and `npx tsc --noEmit` (both run in CI) plus four `tsx` self-check scripts (`verify:e2ee`, `verify:preferences`, `verify:userpicker`, `verify:events`).

## Source layers

| Layer | Folder | Job |
| --- | --- | --- |
| Routing | `src/app/` | Folder = URL, `page.tsx` = screen, `layout.tsx` wraps children. `(app)` and `(auth)` are route groups (not in the URL); `admin/` is a real segment |
| BFF | `src/app/api/bff/*`, `src/app/api/proxy/[...path]` | Login, logout, current user, and the authenticated pass-through |
| Presentation | `src/components/ui/` (39 primitives), `src/components/layout/` (shell, nav, gates) | Business-free UI kit and the app frame |
| Domain | `src/features/<domain>/` | One folder per domain: `api.ts` (typed TanStack Query hooks + wire types) plus domain components |
| Infrastructure | `src/lib/` | `api/` (client, types, roles, server fetch), `auth/` (cookies, refresh), `env.ts`, `runtime.ts`, `media.ts`, `firebase.ts`, `maintenance/`, `utils/` |
| Route guard | `src/proxy.ts` | Cookie-presence check before every page render |

### Domains in `src/features/`

`activity`, `announcements`, `attendance`, `auth`, `calendar`, `chat` (with `components/`, `crypto/`, `stream/`), `dashboard`, `departments`, `events`, `forms`, `gif`, `handbook`, `home-hero`, `leave`, `media`, `moments`, `notes`, `notifications`, `office-locations`, `payroll`, `people`, `preferences`, `profile`, `public-holidays`, `reminders`, `tickets`, `users`, `walkthrough`, `work-schedules`. Each has a feature note; see [[gma-web]].

**`api.ts` is the endpoint source of truth.** The repo's own rule: confirm a route in the domain's `api.ts`, never in a backend summary. A page never calls `fetch` on a backend URL; it calls a hook, and mutations `invalidateQueries` on success. The employee `/leave` and admin `/admin/leave` screens share `features/leave/api.ts`.

## Route map

| Area | Folder | Who | Layout chain |
| --- | --- | --- | --- |
| Employee workspace | `src/app/(app)/*` | Any signed-in user | `(app)/layout.tsx` → `AppGate` → `PreferencesProvider` → `WalkthroughProvider` → `AppShell portal="employee"` |
| Admin console | `src/app/admin/*` | Admin or Super-Admin, per-route minimum role | `admin/layout.tsx` → `AdminGate` → same providers → `AppShell portal="admin"` |
| Sign-in | `src/app/(auth)/login` | Anonymous | Bare page (sign in, activation, password reset) |
| Dev harnesses | `src/app/dev/*` | Anyone, no session needed | 13 design previews that render without a backend |
| Root | `src/app/page.tsx` | Signed-in | Redirects managers to `/admin/dashboard`, others to `/dashboard` |

Employee routes (24 pages): `dashboard`, `tickets` (+ `[id]`, `general/[id]`), `activity`, `leave`, `attendance`, `chat` (+ `[groupId]`, own split-pane layout), `announcements` (+ `[id]`), `handbook` (+ `[contentId]`), `calendar`, `events` (+ `[id]`), `reminders`, `forms` (+ `[id]`), `moments`, `notifications`, `people/[userId]`, `profile`, `settings`.

Admin routes (31 pages): `dashboard`, `activity` (+ `customers`), `users`, `departments`, `work-schedules`, `leave`, `attendance`, `payroll` (+ `rules`), `public-holidays`, `office-locations`, `announcements`, `handbook` (+ `[categoryId]`, `[categoryId]/[contentId]`), `forms` (+ `new`, `[id]`, `[id]/responses`), `tickets` (+ `new`, `[id]`, `settings`), `notifications`, `home-photo`, `calendar`, `moments`, `chat` (+ `[groupId]`, redirected to `/chat`).

Redirects in `next.config.ts`: `/meetings` → `/events` and `/meetings/:id` → `/events/:id`, both 307 (Meetings merged into Events on 2026-11-03; old notification links still say `/meetings`).

### Navigation and route roles

`src/components/layout/nav-config.ts` is the single source of the menus **and** of admin route access.

- `EMPLOYEE_NAV_ITEMS`: one flat list, no headings, because each user reorders it in Settings (`prefs.sidebarOrder`, applied by `applyNavOrder`; unknown hrefs are dropped, new items append at the end).
- `ADMIN_NAV`: four sections, each item with an optional `minRole`. `filterNav` hides items above the user's role.
- `adminRouteMinRole(pathname)` picks the longest matching nav href and returns its `minRole`; admin routes not in the nav default to `Admin`. `AdminGate` redirects to `/admin/dashboard` when the role is too low, so typing a URL cannot bypass the nav.

| Admin section | Item | `minRole` |
| --- | --- | --- |
| Overview | Dashboard | (Admin) |
| Overview | Activity report | Admin |
| People | Users | Admin |
| People | Departments | Super-Admin |
| People | Work schedules | Admin |
| Time & pay | Leave approvals | Super-Admin |
| Time & pay | Attendance, Payroll, Pay rules, Public holidays, Office locations | Super-Admin |
| Content | Announcements | Super-Admin |
| Content | Handbook, Forms, Notifications, Mobile home photo | Admin |
| Content | Ticket types | Super-Admin |

`/admin/calendar` and `/admin/moments` exist but are not in the nav, so any manager can open them by URL. `/admin/chat*` is always redirected to `/chat`: chat lives only in the workspace.

## A request end to end

Employee opens `/leave`:

1. `src/proxy.ts` sees the `gma_access` cookie and lets the page render. Without it, it redirects to `/login?next=/leave`.
2. `AppGate` calls `useCurrentUser()` → `GET /api/bff/me`, which calls `GET /auth/me` on the API (refreshing once on 401) and returns the user.
3. The page calls `useMyLeave()` → `api.get('/leave/mine')` → `fetch('/api/proxy/leave/mine', { cache: 'no-store' })`.
4. `src/app/api/proxy/[...path]/route.ts` reads the access token from the cookie, adds `Authorization: Bearer`, and forwards to `<GMA_API_URL>/leave/mine`. On 401 it refreshes once and retries.
5. The JSON lands in the TanStack Query cache and the page renders it with `components/ui` primitives.

### What the proxy forwards

- Request headers: only `content-type`, `accept`, `accept-language`, plus the bearer. Body is buffered so it can be replayed after a refresh. Every call also carries `ngrok-skip-browser-warning: true` (`src/lib/api/server-fetch.ts`).
- Response: status, `content-type`, `content-disposition` and the body stream, verbatim. PDFs, CSVs, GIF bytes and SSE pass straight through.
- Caching: `cache-control: no-store` on everything; SSE gets `no-cache, no-store, no-transform` and `x-accel-buffering: no` so IIS or a tunnel cannot buffer small frames (2026-10-29).
- Failures that are the BFF's own (API unreachable, refresh could not complete) return **503** ProblemDetails with title `Bff.ApiUnreachable`, never a 401, so the client shows "updating" instead of logging the user out.

### The browser client (`src/lib/api/client.ts`)

| Piece | What it does |
| --- | --- |
| `api.get/post/put/patch/delete` | JSON calls to `/api/proxy`, always `cache: 'no-store'` |
| `api.postForm/putForm` | Multipart; the browser sets the boundary, the proxy forwards it |
| `api.download(path, fallbackName)` | Fetches a file through the proxy, reads the name from `Content-Disposition` (RFC 5987 first), keeps failures on the `ApiError` path |
| `ApiError` | `status`, `message` (ProblemDetails `detail` or `title`), `fieldErrors`, `code` (ProblemDetails `title`, e.g. `Attendance.OnLeave`), `extensions` (extra members, plus `retryAfterSeconds` folded in from `Retry-After`); `isRateLimited` for 429 |
| `onApiError(listener)` | Global error bus. Used by `SessionRecovery` (401), `MaintenanceGate` (503) and chat (`Chat.DeviceNotRegistered`) |
| `cursorQuery()` / `listQuery()` | Query strings; `listQuery` repeats keys for multi-select (`?label=a&label=b`) |

Rule across the codebase: branch on `err.code`, never on message text.

## Resilience layer

Three pieces keep a backend hiccup from looking like a logout. All are client-side and mounted once.

| Piece | Trigger | Behaviour |
| --- | --- | --- |
| `SessionRecovery` (`src/features/auth/session-recovery.tsx`) | First 401 from any call | Re-asks `/api/bff/me` once (which refreshes the cookies); if a user comes back, invalidates every query. 10-second cooldown so a burst of 401s costs one recovery |
| `MaintenanceGate` (`src/components/layout/maintenance-gate.tsx` + `src/lib/maintenance/monitor.ts`) | Any 503 | Full-screen "We're updating" overlay. Polls `/api/proxy/health` every 5 s; any non-503 answer dismisses it and invalidates all queries. Mirrors mobile's `MaintenanceGate` |
| `SessionUnavailable` (`src/components/layout/session-unavailable.tsx`) | `/api/bff/me` fails with anything but 401 | "Can't reach the server, you are still signed in" panel with a retry; `useCurrentUser` re-polls every 5 s while failing |

The 503 comes from IIS serving `app_offline.htm` while the API deploys, or from the BFF's own `Bff.ApiUnreachable`.

## The shell

`src/components/layout/app-shell.tsx` frames both portals:

- Sidebar (collapsible, user-ordered in the workspace), floating top bar with the portal chip ("My workspace" green, "Admin console" amber), `NotificationBell` scoped to the portal, workspace switcher.
- Mounts, for every signed-in page: `PushRegistrar` (FCM registration), `ChatStreamProvider` (one SSE connection for chat), `WelcomeOverlay` (greeting after login or portal switch, triggered by a `sessionStorage` flag), and `PageTransition` around `<main>`.
- Owns `signOut()`; see [[gma-web - Auth and Session#Sign-out]].

## Realtime and push

| Channel | Used for | How |
| --- | --- | --- |
| SSE `GET /chat/stream` | Chat messages, edits, deletes, typing, read and delivered receipts, membership and group changes | One `EventSource` at `/api/proxy/chat/stream`; the BFF adds the bearer, so no token goes in the URL. Events patch the TanStack cache directly. See [[gma-web Feature - Chat]] |
| FCM web push | Notifications while the tab is closed or in the background | `src/features/notifications/use-push.ts` + `public/firebase-messaging-sw.js`. Data-only messages; the service worker renders them. See [[gma-web Feature - Notifications]] |
| Polling | Unread counts and queues | `refetchInterval`: notifications unread count 30 s, chat groups and unread total 30 s, notes 120 s, ticket cancellation queue 60 s, form responses 20 s, team board at least 30 s |

Why SSE and not WebSocket or SignalR: the BFF cannot proxy a WebSocket upgrade, and SignalR wants the token in JavaScript, which would break the no-tokens model.

## Per-user isolation

The `QueryClient` and `localStorage` live for the whole tab, so an identity change must wipe per-user state:

- Login success and sign-out both call `queryClient.clear()` and `resetAppearance()`.
- Every BFF and proxy response is `no-store`, and every client fetch uses `cache: 'no-store'`. The cookie-based BFF sends no `Vary: Cookie`, so a URL-keyed HTTP cache would otherwise serve one user's data to the next.
- Preferences are cached per user id (`gma-preferences:{userId}`); walkthrough progress likewise. See [[gma-web Feature - Profile]] and [[gma-web Feature - Walkthrough]].

## Environment switching

| Setting | Where | Notes |
| --- | --- | --- |
| `isLocal` | `src/lib/runtime.ts` | One boolean; `false` at HEAD. Chooses the built-in API and media hosts |
| `GMA_API_URL` | Server-only env | Overrides `isLocal`. Must include `/api/v1`. Never `NEXT_PUBLIC_` |
| `NEXT_PUBLIC_MEDIA_BASE_URL` | Browser env, inlined at build | Origin that serves `/uploads/...`, without `/api/v1`. Must match the API host |
| `NEXT_PUBLIC_FIREBASE_VAPID_KEY` | Browser env | Web-push key; push registration is skipped without it |

`resolveMediaUrl()` (`src/lib/media.ts`) prefixes the API's site-relative `/uploads/...` URLs with the media origin and passes `http(s):`, `blob:` and `data:` through. Chat attachments are the exception: they are ciphertext, fetched through the BFF and decrypted in the browser. See [[gma-web Feature - Forms]], where the media feature is documented.

## Conventions

- New data access: add a hook to `src/features/<domain>/api.ts`, call it from the page. Shared wire types go in `src/lib/api/types.ts`, domain types in the domain's `api.ts`.
- New navigation: edit `nav-config.ts`; role visibility through `minRole`.
- Every new feature ships a walkthrough tour with a versioned id (`web.<feature>.v1`); see [[gma-web Feature - Walkthrough]].
- Roles: the API returns `Super-Admin | Admin | User` but writes take `SuperAdmin | Admin | User`; convert with `roleToWrite` / `writeToRole` (`src/lib/api/roles.ts`). `isManager()` = Admin or Super-Admin.
- React 19 hook lint rules are errors: no `setState` in an effect body, no impure render (bare `Date.now()`). Use lazy `useState(() => …)`, derive during render, or mount a child that initialises from props.
- `Button` has no `asChild`; wrap `<Link><Button/></Link>`. Grid items holding cards need `min-w-0`.
- Adding or deleting a route file while `next dev` runs can wedge the dev server; restart it and clear `.next`.
- Read `node_modules/next/dist/docs/` before writing Next-specific code (`AGENTS.md`: "this is NOT the Next.js you know").

## Differences from mobile

| Area | Web | Mobile ([[gma-mobile - Architecture]]) |
| --- | --- | --- |
| Token storage | httpOnly cookies on the Next server; no token in JS | Access token in memory, refresh token in secure storage |
| Refresh | Server-side, coalesced per refresh token with a 10 s grace cache | Client-side, one in-flight refresh behind a `Completer` |
| Live updates | SSE for chat, FCM web push for notifications | FCM push |
| Local persistence | None beyond `localStorage` caches (preferences, walkthrough, FCM token) | Drift (SQLite), shared preferences, secure storage |
| Errors | `ApiError` thrown from hooks, surfaced by TanStack Query | Sealed `AppException` and `Result<T>` |
| Session platform | `Web` | `Android` or `Ios` |
| Admin console | Full admin console under `/admin` | Admin actions inside the employee screens |

## Gotchas and known issues

- **Docs drift.** `docs/02-architecture.md` was last reviewed 2026-07. It still lists Claims (removed), an admin chat UI (now a redirect), `0.75rem` radii and an evergreen sidebar (now "Aurora Glass", `--radius: 1rem`, violet rail). `docs/03-site-map.md` still lists Policies and says the form builder and leave entitlements are "not built"; both exist. `CLAUDE.md` says Users is Super-Admin; the nav lets Admins in, but the API agrees with CLAUDE.md (writes need Super-Admin); see [[gma-web Feature - Identity]]
- **Dev harnesses are public in production.** `src/proxy.ts` lists `/dev` as public and the comment says "remove or gate it in production". They render mock data only, but they are reachable without a session on the live site.
- **`.env.example` has an uncommented line.** `--- Production ---` lacks its `#`, and the production block below it is live, not commented out.
- **No tests.** Only lint, typecheck and the four `verify:*` scripts.

## Open questions

- Should `/dev/*` be removed or gated before the next release, as its own comment asks?
- `/admin/calendar` and `/admin/moments` are reachable by URL but not linked from the admin nav. Keep, link or delete?

## Source

- [README.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/README.md) and [CLAUDE.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/CLAUDE.md) - stack, conventions, security rules
- [docs/02-architecture.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/docs/02-architecture.md) - codebase tour (partly stale, see above)
- [src/app/api/proxy/[...path]/route.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/api/proxy/%5B...path%5D/route.ts) - the pass-through
- [src/lib/api/client.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/api/client.ts) - browser client and `ApiError`
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - menus and admin route roles
- [src/components/layout/admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) and [app-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/app-gate.tsx) - portal gates
- [src/app/providers.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/providers.tsx) - `QueryClient`, `SessionRecovery`, `MaintenanceGate`
- [src/lib/maintenance/monitor.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/maintenance/monitor.ts) - maintenance detection
- [next.config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/next.config.ts) - standalone output, view transitions, `/meetings` redirects

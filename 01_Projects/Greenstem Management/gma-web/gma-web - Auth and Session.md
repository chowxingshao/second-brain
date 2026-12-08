---
created: 2026-11-16
tags: [gma, gma-web, auth, security, nextjs]
---

# gma-web - Auth and Session

How `gma-web` signs people in and keeps them signed in: the BFF that holds the JWTs in httpOnly cookies, the route guard and portal gates, server-side refresh with rotation-safe coalescing, the sign-in page (password, account activation, OTP password reset), sign-out, and how a backend outage is kept apart from a logout. The token model itself (lifetimes, rotation, per-platform sessions, roles) belongs to the API and is in [[gma-api - Auth and Security]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-web - Architecture]] · [[gma-api - Auth and Security]] · [[gma-api Module - Auth]] · [[gma-api Module - Identity]] · [[gma-mobile Feature - Auth]] · [[gma-web Feature - Profile]] · [[gma-web Feature - Identity]] · [[gma-web Feature - Notifications]]

Last checked against source: 2026-11-16 (gma-web `22dbccf`)

## Model at a glance

- **BFF with no tokens in browser JavaScript.** The Next server is the only party that ever holds the access and refresh JWTs. They live in two httpOnly cookies; the browser only talks to the same-origin Next app.
- **One scheme for every call.** Client code calls `/api/proxy/<api-path>`; the proxy adds `Authorization: Bearer <access>` server-side. No CORS, no CSRF token, no `?access_token=` in URLs (even for SSE).
- **Platform `Web`.** The BFF always logs in with `platform: 'Web'`, so a web sign-in never ends the phone's session and vice versa. A second web sign-in (another browser) does end the first web session, because the API keeps one session per platform.
- **Gates are UX, the API is the boundary.** `src/proxy.ts` checks only that the access cookie exists; `AppGate` and `AdminGate` check the user and role; the API enforces RBAC on every call.
- The repo's rule, in `CLAUDE.md`: never add client-side token handling.

## Cookies

Set and cleared in `src/lib/auth/cookies.ts`.

| Cookie | Holds | Flags | Expires |
| --- | --- | --- | --- |
| `gma_access` | Access JWT | `httpOnly`, `sameSite=lax`, `path=/`, `secure` in production only | At the **refresh** token's expiry, so the guard keeps letting the user through and the refresh path renews the JWT inside it |
| `gma_refresh` | Refresh token | Same | At the refresh token's expiry (30 days by API default) |

The browser can see neither. `secure` is off in development so `http://localhost:3000` works.

## BFF endpoints

| Route | Method | What it does |
| --- | --- | --- |
| `/api/bff/login` | POST | Reads `{ email, password }`, calls `POST /auth/login` with `platform: 'Web'`, writes both cookies, returns only `{ user }`. On failure returns `{ message }` from ProblemDetails `detail` or `title` with the API's status |
| `/api/bff/logout` | POST | If an access cookie exists, calls `POST /auth/logout` with the bearer and **no body** (best effort, errors ignored), then clears both cookies |
| `/api/bff/me` | GET | Calls `GET /auth/me`; on 401 refreshes once and retries. Returns `{ user }` (200), `{ user: null }` (**401**, signed out) or `{ user: null, error: 'unavailable' }` (**503**, could not find out) |
| `/api/proxy/[...path]` | any | Authenticated pass-through; refreshes once on 401 and retries with the buffered body. See [[gma-web - Architecture#What the proxy forwards]] |

Every BFF response is `cache-control: no-store`.

Anonymous API endpoints (activation, OTP reset) also go through `/api/proxy`; with no cookie the proxy simply sends no bearer.

## Refresh (`src/lib/auth/refresh.ts`)

The API rotates the refresh token on every refresh and treats reuse of a rotated token inside the current session as theft, ending the whole session. A tab with several pollers fires a burst of 401s the moment the access token expires, so naive per-request refresh would kill valid sessions. The BFF prevents that with two process-wide maps keyed by the refresh token:

1. **`inFlight`** coalesces concurrent refreshes of the same token onto one `POST /auth/refresh`.
2. **`rotations`** is a 10-second grace cache: a straggler still holding the just-rotated token gets the new session back instead of presenting a revoked one. It walks the rotation chain to the newest session, so a request two rotations behind never writes a superseded token over a newer cookie.
3. **Every participant rewrites the cookies** on its own response, so the rotation survives even if the response of the request that performed it is discarded (user navigates mid-flight).

Outcome mapping, the key design choice:

| `/auth/refresh` result | `RefreshResult` | Cookies |
| --- | --- | --- |
| 200 | `refreshed` | New pair written |
| 401 | `signed-out` | Cleared |
| No refresh cookie at all | `signed-out` | Cleared |
| 5xx, unreachable, unparseable | `unavailable` | **Left untouched** |

Only a 401 from `/auth/refresh` logs anyone out. A 503 mid-deploy or an API restart must not delete a 30-day session.

How callers use it:

| Caller | `refreshed` | `signed-out` | `unavailable` |
| --- | --- | --- | --- |
| `/api/bff/me` | Retry `/auth/me` | 401 `{ user: null }` | 503 |
| `/api/proxy` | Retry the original request | Return the API's own 401 body (so the client still sees `Auth.SessionEnded`, `Auth.TokenRevoked` and so on) | 503 `Bff.ApiUnreachable` |

The maps are in memory, which is safe because PM2 runs exactly one Next process (see [[gma-web - Build and Deployment]]). More than one instance would need a shared store.

## Client side

| Piece | File | Job |
| --- | --- | --- |
| `useCurrentUser` | `src/features/auth/use-current-user.ts` | Query `['me']` over `/api/bff/me`. 401 resolves to `null` (settled: signed out). Any other failure **throws**, so it is never cached as "nobody". `retry: false`, re-polls every 5 s while in error, `staleTime` 60 s |
| `useLogin` | `src/features/auth/use-auth.ts` | Posts to `/api/bff/login`; on success `queryClient.clear()`, `resetAppearance()`, and sets `sessionStorage.gma_welcome` for the greeting |
| `SessionRecovery` | `src/features/auth/session-recovery.tsx` | On the first 401 from any API call, re-fetches `['me']` once (which makes the BFF refresh); if a user comes back, invalidates all queries. 10 s cooldown |
| `AppGate` | `src/components/layout/app-gate.tsx` | Spinner while pending; `SessionUnavailable` panel on error; `/login` only on a settled `null` |
| `AdminGate` | `src/components/layout/admin-gate.tsx` | As `AppGate`, plus: non-manager → `/dashboard`; `/admin/chat*` → `/chat`; role below the route's `minRole` → `/admin/dashboard` |
| Route guard | `src/proxy.ts` | No `gma_access` cookie and not a public path → `/login?next=<path>`. Signed-in user on `/login` → `/` |

Public paths in the guard: `/login`, `/dev/*`, `/privacy-policy.html`. The matcher skips `/api/*`, Next internals and any path with a file extension (so `public/` assets, the service worker and the push icon load without a session; before this fix the login page's logo came back as a redirect to `/login`).

`/` routes managers to `/admin/dashboard` and everyone else to `/dashboard`. After sign-in, though, everyone lands on `/dashboard` (or `?next=`), and admins switch to the console from there.

## Sign-in page (`/login`)

One page, three modes, chosen in state (`?mode=activate&email=...` opens activation directly).

### Sign in

- Email and password → `/api/bff/login`. Error text is the API's ProblemDetails `detail`; wrong email, wrong password, disabled and not-yet-active accounts all get the same `Auth.InvalidCredentials` message from the API.
- On success: `router.replace(next ?? '/dashboard')` then `router.refresh()`.
- The login does not send an FCM device token. Push registers separately after the shell mounts (`POST /notifications/devices`, platform `Web`); see [[gma-web Feature - Notifications]].

### Activate an invited account

Accounts are created by an admin as `Invited` and the invitee gets a 6-digit code by email (see [[gma-api - Auth and Security]]).

| Step | Call | UI rules |
| --- | --- | --- |
| 1. Verify | `POST /auth/activation/verify` `{ email, code }` | Returns the invited record; the form pre-fills display name, NRIC, birthday, contact number, TIN, EPF. The code is not consumed yet |
| 2. Details | `POST /auth/activation/complete` `{ email, code, displayName, nric, birthday, contactNumber, tin?, epf?, password }` | Password at least 8 characters and confirmed; birthday picker capped at today; typing a valid Malaysian IC fills the birthday (`birthdayFromNric`, `src/lib/utils/nric.ts`) |
| Done | - | Back to sign in, email pre-filled, banner "Your account is now active" |

### Forgot password (OTP)

The web uses the **OTP** reset, not the emailed reset link the API also offers.

| Step | Call | Notes |
| --- | --- | --- |
| 1. Request | `POST /auth/forgot-password/otp` `{ email }` | Always 204, so the UI always advances (no account enumeration) |
| 2. Enter code | none | There is no verify endpoint; this step only collects the code |
| 3. New password | `POST /auth/reset-password/otp` `{ email, code, newPassword }` | At least 8 characters, confirmed. A wrong code fails here with `Auth.InvalidOtp` |
| Done | - | Back to sign in with a "password has been reset" banner |

These anonymous endpoints are IP rate-limited by the API (`auth-strict`); `ApiError.isRateLimited` and `retryAfterSeconds` expose the 429.

### Signed-in account actions

On `/profile` (see [[gma-web Feature - Profile]]): change password (`POST /auth/change-password`), request an email change (`POST /auth/email/change-request`; the verification link goes to the new address and is handled entirely by the API's own landing page), profile picture.

## Sign-out

`signOut()` in `src/components/layout/app-shell.tsx`, in order:

1. `unregisterPush()`: `DELETE /notifications/devices?token=...` for this browser's FCM token, `deleteToken()`, remove `localStorage.gma_fcm_token`. Best effort.
2. Revoke this browser's chat encryption device (`crypto.revoke()`) and `resetChatCrypto()`. The chat keys stay on disk, so signing back in re-registers the same device. See [[gma-web Feature - Chat]]. Best effort.
3. `POST /api/bff/logout` (ends the web session at the API, clears cookies).
4. `queryClient.clear()` and `resetAppearance()` so the next user on this browser starts clean.
5. `router.replace('/login')` and `router.refresh()`.

**After a password change** the profile page runs a shorter sign-out: it calls `POST /api/bff/logout` directly and skips `signOut()`, so no push unregister, no chat-device revoke, no `queryClient.clear()` and no `resetAppearance()`. See [[gma-web Feature - Profile]].

## Roles in the UI

- `CurrentUser.role` is `Super-Admin | Admin | User`. Writes (invite, change role, `?role=` filters) send `SuperAdmin | Admin | User`; `roleToWrite` / `writeToRole` in `src/lib/api/roles.ts` convert. This settles the spelling question in [[gma-api - Auth and Security]] for the web: both strings are in use, by direction.
- `isManager(role)` (Admin or Super-Admin) unlocks the admin console and the workspace switcher.
- Admin page access follows the nav's `minRole` table in [[gma-web - Architecture#Navigation and route roles]]. Admin gates differ from the API in both directions: some web gates are stricter (`/admin/leave` is Super-Admin only although `Leave.CanApprove` admits Admins) and some are looser (the nav admits Admins to Users, where the API requires Super-Admin). Each feature note lists its own gaps; the roll-up is in the possible issues of [[Greenstem Management]].

## Differences from mobile

| Area | Web | Mobile ([[gma-mobile Feature - Auth]]) |
| --- | --- | --- |
| Token storage | httpOnly cookies held by the Next server | Secure storage on the device |
| Refresh | Server-side, coalesced across all tabs' requests by refresh token | In-app, single in-flight refresh |
| Platform sent at login | `Web` | `Android` / `Ios` |
| FCM token | Registered after login via `/notifications/devices` | Sent in the login body |
| Password reset | OTP flow | OTP flow |
| Biometric re-login | None | Yes |
| Outage handling | 503 → "We're updating" overlay; `/me` failure → "Can't reach the server" panel | `MaintenanceGate` |

## Gotchas and known issues

- **All web traffic shares one client IP at the API.** The BFF forwards only `content-type`, `accept` and `accept-language`; it adds no `X-Forwarded-For`. The API's rate limiter partitions by client IP, so every web user's logins and OTP requests fall into the web server's single bucket (`auth-login` 10 per 5 minutes, `auth-strict` 5 per 5 minutes by API default). A busy morning, or one person mistyping, can 429 everyone else on the web. Confirm against the API's `TrustForwardedFor` setup before relying on it.
- **`?next=` is used unchecked.** After sign-in the page calls `router.replace(params.get('next') ?? '/dashboard')`. The guard only ever sets a path, but a crafted link could carry an absolute URL. Worth restricting to same-origin paths.
- **Dead `?error=forbidden` branch.** The login page renders a "forbidden" notice for `?error=forbidden`, but nothing in the app sets that parameter any more.
- **In-memory refresh maps assume one Node process.** Running two PM2 instances (or a second server) would reintroduce the concurrent-refresh session kills the maps exist to prevent.
- **Access cookie outlives its JWT on purpose.** Its expiry is the refresh token's, so a stale access cookie is normal and is refreshed on the first 401.

## Open questions

- Should the BFF forward the browser's IP (`X-Forwarded-For`) to the API so rate limiting is per user rather than per web server?
- The API offers a reset **link** flow (`/auth/forgot-password` + `/auth/set-password`, built from `ClientApp:BaseUrl`). The web has no page for it. Is the link flow still used by anything, and does `ClientApp:BaseUrl` point at a route that exists?

## Source

- [src/app/api/bff/login/route.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/api/bff/login/route.ts), [logout/route.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/api/bff/logout/route.ts), [me/route.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/api/bff/me/route.ts) - BFF auth endpoints
- [src/lib/auth/cookies.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/auth/cookies.ts) - cookie names and flags
- [src/lib/auth/refresh.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/auth/refresh.ts) - coalesced, rotation-safe refresh
- [src/proxy.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/proxy.ts) - route guard and public paths
- [src/features/auth/use-auth.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/auth/use-auth.ts), [use-current-user.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/auth/use-current-user.ts), [session-recovery.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/auth/session-recovery.tsx) - client hooks
- [src/app/(auth)/login/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28auth%29/login/page.tsx) - sign in, activation, OTP reset
- [src/components/layout/app-shell.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/app-shell.tsx) - `signOut()`
- [src/lib/api/roles.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/api/roles.ts) - role string conversion

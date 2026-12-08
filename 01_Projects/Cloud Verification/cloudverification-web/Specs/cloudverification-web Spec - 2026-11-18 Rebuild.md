---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-18-cloudverification-web-rebuild-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-18-cloudverification-web-rebuild-design.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-18-cloudverification-web-rebuild-design.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Cloud Verification — combined web portal rebuild (design)

- **Date:** 2026-11-18
- **Status:** Draft, awaiting review
- **Branch:** `rebuild` (cloudverification-web); API work on `development` (cloudverification-api)

## 1. Context

Today there are two Create React App portals:

- `cloudverification-web`: the company portal.
- `cloudverification-admin`: the staff portal.

Problems with the current state:

- The two apps duplicate code (baseapi, DataTable, forms).
- There is no token refresh and no role guard.
- Calls are wasted:
  - the company portal re-fetches `GetCompanyFullDetailsByCode` on every screen and pages in the browser;
  - the admin pickers download every company on each keystroke.

cloudverification-api is now stable on `development`. Both portals become **one** React app, `cloudverification-web`, built on the starter `react-bedrock`.

### Goals

- A cleaner screen set.
- An in-app **tab workspace**: opening anything opens or focuses an in-app tab and never navigates away.
- A cards/table switch on every list.
- Staff can **switch to the company portal**.
- A notification bell with browser push.
- An installable **PWA**.

Small API changes are approved.

## 2. Decisions

| Topic | Decision |
|---|---|
| API changes | Allowed, on the API `development` branch, delivered as separate phases. |
| Notifications | A bell inbox with browser/phone push, plus a Notification history module. No compose/send screen. |
| Switch portal | A mode switch. Staff pick a company and the app shows the company portal with a "Viewing as &lt;Company&gt; — Back to admin" banner. Admin tabs are kept and restored. |
| Tabs | All tabs are restored after refresh or reopen (per user and portal). Each tab has a URL. Form drafts are not persisted. |
| Lists | Every list screen has a **Cards / Table toggle**, remembered per user and screen. Records default to cards, logs to table. Phones always use cards. |
| Repo | Same repo (`cloudverification-web`), new branch `rebuild`, react-bedrock as the base. The admin repo is archived after cutover. |
| Hosting | IIS static site over HTTPS. |
| Sessions | Web refresh tokens: a short access token plus a rotating httpOnly refresh cookie. "Remember me" = 30 days. |
| Tab architecture | Tabs on top of the router, kept alive with React `<Activity>`, LRU cap 15, browser back = previous tab. |

### Rules

- Use only react-bedrock's components and conventions. Missing pieces are built in bedrock style.
- Never copy code from the old web or admin apps.
- Keep the sidebar layout.

## 3. Screens

### 3.1 Admin portal (staff)

The sidebar is grouped.

**Clients**

- **Companies**
  - Card actions: open, edit, activate/deactivate, *Switch to portal*.
  - The company record tab has inner sections: profile, subscriptions, users, devices, DB connection (with test), and Maps keys.
  - Create Company opens a draft tab.
- **Subscriptions**
  - Record and create tabs. Create handles several applications at once.
  - Cards show expiry countdown, seats used/total and access hours.
  - Quick filter: "Expiring ≤30 days".
- **Devices**
  - Opens filtered to Pending.
  - Approve, deny, deactivate and delete, plus multi-select bulk actions.
- **Users**
  - A single *New user* flow replaces both "New User" and "Onboard User".
  - Memberships and subscriptions are managed inside the user record tab.

**Platform**

- **Applications:** create, edit and delete, with icon upload.
- **Staff:** create, edit and delete.

**Monitoring**

- **Audit log:** new, using `AuditLog/paged` and record history.
- **Mobile sessions:** revoke rather than delete.
- **Notification history:** notifications and their deliveries.

### 3.2 Removed

- The Admin Dashboard, with `Report/stats`, the analytics calls and chart.js. Its job goes to sidebar badges (e.g. a pending-devices count), quick filters and the bell.
- User activity.
- The General page, with User Company and User Subscription as standalone tables.
- Raw `PUT …/multiple` calls.
- The "Invite by email" stub, the fake DB tab, the legacy create-user form, and calls to endpoints that don't exist.

### 3.3 Company portal

Used by company accounts, and by staff viewing as a company.

- **Subscriptions** (start tab, replaces company Home): read-only cards for seats, devices, expiry and access hours, plus a record tab.
- **Devices:** limited to this company.
- **Users:** onboard, edit, assign subscriptions, Active and Offline switches, remove from company.
- **Notification history:** this company only.
- **Company profile:** read-only. The DB password is never shown.

### 3.4 Shared

- **Login:** one login for staff and company, with a company picker.
- **Forgot password:** a single page with email, code and new-password steps.
- **Change password:** forced when must-change-password is set.
- **Header:** bell, theme, profile menu with Contact us and Install app, and the "viewing as" banner.
- **Other:** a Privacy page. English only, with i18n kept for later.

## 4. Web architecture

### 4.1 Base

- react-bedrock: React 19, Vite, TypeScript, pnpm, TanStack Query, Zustand, RHF+Zod, shadcn/Radix, Tailwind v4.
- Delete the `example` feature. Set `VITE_ENABLE_MOCKS=false` in production builds.
- Create each module with `pnpm gen feature …`.
- Follow bedrock's `CLAUDE.md` rules: `http`, `notify`, `useConfirm`, `paths`, `t()`, tokens.css, `QueryState`, one `PageHeader` h1, and features imported only through their index.

### 4.2 Portals and permissions

- Route trees `/admin/*` and `/company/*`, plus the public `/login`, `/forgot-password` and `/privacy`.
- The portal is chosen from `me.kind` / acting-as.
- Roles map to bedrock permissions in `src/config/permissions.ts` (`admin.*`, `company.*`).
- `navigation.ts` gains groups, sections and badges.

### 4.3 Auth

- A new `src/core/auth/token-strategy.ts` (the bedrock-documented extension point) keeps the access token in memory and refreshes it through the httpOnly cookie (`withCredentials`).
- `fetchCurrentUser` calls `/api/web/auth/me`.
- The existing single-flight 401 refresh in `src/core/api/interceptors.ts` is reused.

### 4.4 Tab workspace

New: a `src/features/workspace` store, plus TabBar, TabSwitcher and TabOutlet in the layout.

- **Store:** Zustand, persisted to `localStorage` under `tabs:{userId}:{portal}`. A tab is `{key, url, title, icon, pinned}`.
- **Opening:** route handles declare `tab: { key(params), title(params|data), singleton }`. `openTab(url)` focuses the tab if its key is already open. Create forms get a unique draft key.
- **Rendering:** TabOutlet renders each open tab's route element inside `<Activity mode>`. Least-recently-used tabs beyond 15 are unmounted and remount when reactivated.
- **Closing and arranging:** close with ×, middle-click, "close others" or "close to the right"; pin; drag to reorder. Closing a tab with unsaved changes asks via `useConfirm` / `use-unsaved-changes-warning`.
- **Back button:** activating a tab pushes it onto browser history. `popstate` activates (or reopens) the tab for that URL.
- **Mobile:** a scrollable strip plus a full-screen switcher sheet.
- **Cross-tab freshness:** all tabs share one TanStack Query cache.

### 4.5 Data

- Orval generates the client from the API swagger (`openapi/`).
- The response interceptor unwraps `{success,message,data}`. The error mapping is adapted in `src/core/api/errors.ts`.
- Paging, search, filters and sort run on the server (`PagedQueryDto`). Each tab's state lives in its URL (`useUrlState`).
- Pickers search the server as you type.

### 4.6 New UI pieces

Built in bedrock style, in `src/components/ui`:

- Combobox
- TabBar / TabSwitcher
- NotificationBell
- ViewToggle (cards/table)
- ImageUpload
- UsageMeter

### 4.7 PWA and IIS

- `vite-plugin-pwa` in injectManifest mode, with Firebase messaging in the same service worker.
- A manifest and icons; precache the app shell; API calls are network-only.
- An install prompt and iOS standalone meta.
- `public/web.config` provides the SPA rewrite and no-cache for `sw.js`, `index.html` and `config.js`.
- A runtime `config.js` carries the API URL.

## 5. API changes (cloudverification-api, `development`)

### 5.A Web sessions

A new `Controllers\WebAuthController.cs` at `api/web/auth`. The old login endpoints are untouched.

- A `WebSession` table: hashed rotating refresh token, expiry, revoked time, replaced-by, user agent, last used.
- `login` returns a 15-minute access token plus the refresh cookie (30 days with Remember me, otherwise a session cookie).
- `refresh` rotates the token. Reuse of an old token revokes the session.
- `logout` revokes the session.
- `me` returns kind, name, codes, acting-as and mustChangePassword.
- `switch-company` and `exit-company` are staff only and reuse the existing acting-company token claims (`ActingStaffCode` / `ActingStaffEmail`).

### 5.B Access control

- `[Authorize(Roles="Admin")]` on Staff, Applications, Company create/delete/list-all, CompanySubscription writes, AuditLog and UserSession. First inventory what the mobile and salesman apps call, so they aren't broken.
- For company tokens, scope Device, User, UserCompany, CompanySubscription and Notification lists to the token's company. Another company's record returns 404.
- Remove `refreshTokenHash` and `fcmToken` from UserSession responses.
- Add `PUT api/Device/status {deviceCodes[], status}`.

### 5.C Inbox and push

- A `WebPushToken` table: owner, token, user agent, last seen.
- An `InboxItem` table: recipient, type, title, body, link, data, created, read.
- Endpoints:
  - `POST` / `DELETE api/web/push-tokens`
  - `GET api/inbox/paged`
  - `GET api/inbox/unread-count`
  - `POST api/inbox/{id}/read`
  - `POST api/inbox/read-all`
- Events:
  - Device pending approval → all staff and the company.
  - Subscription expiring in 30/7/1 days, or expired → the company and staff (a daily background job).
- Push goes out through Firebase with web settings and a deep link.
- The retention job also covers the inbox.
- `Staff.FcmToken` keeps working for the old admin app.

### 5.D Out of scope

- `[Authorize]` on `Notification/send`.
- `UserSession.UserEmail` length.
- Live migration timing.

## 6. Delivery

One spec (this document), one implementation plan per phase.

1. **API A+B:** web sessions, switch portal, access control, bulk device status.
2. **Web foundation:** bedrock on `rebuild`, config/IIS, token strategy, two portals, grouped sidebar, tab workspace, auth screens, new UI pieces.
3. **Admin modules.**
4. **Company portal and switching portal.**
5. **API C:** inbox, push tokens, events, expiry job.
6. **Web bell, push, deep links and PWA.**
7. **Cutover:** IIS over HTTPS, CORS origin, retire the old apps after sign-off.

Constraints:

- The old apps keep running until phase 7.
- Nothing is merged to `main` in either repo without explicit user OK.
- The final domain is decided at cutover, with a test URL first.

### Phase 1 key API files

- `Controllers\` (new WebAuthController)
- `Models\` (WebSession, with data annotations per the API's CLAUDE.md)
- `Services\TokenService\TokenService.cs`
- `Services\AuthenticationService\WebsiteAuthenticationService\`
- `Services\Middleware\AuthenticationMiddleware.cs`
- `Services\AccessValidationService\AccessValidationService.cs`
- `Controllers\BaseController.cs`
- `Program.cs` (cookie and CORS)
- One new migration

Plans for phases 2–7 are written as each previous phase lands.

## 7. Verification

### API phases

- `dotnet build` with 0 errors.
- `dotnet ef migrations has-pending-model-changes --context ApplicationDbContext` reports no changes.
- The idempotent script contains no stray `ALTER COLUMN`.
- LocalDB integration scripts (like the earlier NotifTest/notif-e2e) cover:
  - login → refresh → rotate / reuse-revoke → logout;
  - switch-company → audit actor "(as COMP-x)";
  - company-token scoping (404 on other companies);
  - admin-only 403s;
  - the mobile/salesman login flows unchanged.

### Web phases

- `pnpm typecheck`, `pnpm lint`, `pnpm test`.
- Playwright + axe e2e:
  - login as staff and as company;
  - open more than 15 tabs, refresh and confirm restore;
  - back button goes to the previous tab;
  - unsaved-changes prompt on close;
  - switch portal and back;
  - cards/table toggle persists.
- A manual run against the dev API (`Cloud_Verification_Dev` with migrations applied).

### PWA

- Lighthouse installability.
- Install on Android Chrome and iOS Safari.
- A push opens the right tab.
- The IIS deploy serves `sw.js` uncached.

---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/dd31866e9ea620bfa5f8280f2a7837e5933963cb/docs/auth.md
---

> [!info] Mirrored from [docs/auth.md](https://github.com/greenstem-web/cloudverification-web/blob/dd31866e9ea620bfa5f8280f2a7837e5933963cb/docs/auth.md) at `dd31866`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Authentication and permissions

## Cloud Verification sign-in

Greenstem staff and company accounts sign in on **separate pages and endpoints**: staff at `/admin/login` (`POST /api/web/auth/staff/login`), companies at `/login` (`POST /api/web/auth/company/login`). A staff account and a company may share an email: every sign-in and password call names its kind of account, so neither ever gets the other's session or reset. The strategy is `tokenStrategy` (`src/core/auth/token-strategy.ts`), selected in `src/core/auth/strategy.ts`. It talks to `api/web/auth` of `cloudverification-api`. A new database's first admin is invited by email (`PlatformAdmin:Email`); see the API's `CLAUDE.md`. No account is ever forced to change its password.

1. **Tokens.** The access token (15 minutes) is kept **in memory only**: never in localStorage, sessionStorage or a readable cookie. `prepareRequest` sends it as `Authorization: Bearer <token>`.
2. **Refresh cookie.** The API sets the httpOnly cookie `cv_web_rt` on the path `/api/web/auth`. JavaScript never sees it. The API replaces it on every refresh and revokes the whole sign-in when an old one is reused. A second refresh with the same cookie within 30 seconds (another tab) gets an access token and no new cookie, so the browser keeps the newest one. The strategy also runs **one refresh at a time**: the startup refresh and the HTTP layer's refresh share the call in flight. Without that, StrictMode's double startup effect sent two refreshes on every reload in development.
3. **`X-Requested-With: cv-web`.** `refresh` and `logout` send this header. The API refuses them without it (403). The custom header forces a CORS preflight, which a cross-site form cannot pass.
4. **App start (bootstrap).** No token is in memory after a reload, so `fetchCurrentUser` calls `POST /api/web/auth/refresh`. 200 signs the user in; 401 means "signed out" and shows the sign-in page. **No answer at all** (offline, a timeout, or the API taken offline by a deploy) says nothing about the session, so it is kept: `AuthProvider` shows a full-page "Can't reach Cloud Verification" screen (`session-restore-unreachable.tsx`) with Try again, and tries again by itself every `SESSION_RESTORE_RETRY_MS` (15 s) and whenever the browser comes back online. The moment the API answers, the app carries on as if the reload had just happened. A 5xx is an answer, so it still clears the session and shows the sign-in page, as does any other failure.
5. **Login.** `login({ portal, email, password, companyCode?, rememberMe })` calls `POST /api/web/auth/staff/login { email, password, rememberMe }` for `portal: 'admin'` and `POST /api/web/auth/company/login { email, password, companyCode?, rememberMe }` for `portal: 'company'`. Each route only knows its own kind of account: a staff login typed on the company page gets the plain 401, with no hint. The answer is one of:
   - `{ accessToken, accessTokenExpiresAt, me }`: signed in.
   - `{ requiresCompanySelection: true, availableCompanies }` (company route only): several company accounts share this email. The strategy throws an AppError with the code `COMPANY_SELECTION_REQUIRED` and `details.companies`; the login page shows the company picker and signs in again with `companyCode`. Check it with `isCompanySelectionRequired(error)`.
   - 401 with the API's message (wrong email or password).
6. **401 on an ordinary request.** The HTTP layer calls `refresh` once (shared by concurrent requests), then retries each request once. If the refresh is refused, the session ends and `<RequireAuth>` redirects to the sign-in of the path's portal: `/admin/*` to `/admin/login?returnTo=…`, anything else to `/login?returnTo=…` (`portalOfPath`, `paths.signIn`).
7. **Logout.** `POST /api/web/auth/logout` (cookie and header), then the token, the session store, the query cache and the app's sessionStorage keys are cleared. Sign out (in the sidebar footer) then opens the sign-in of the account's kind: staff (also while viewing a company) `/admin/login`, companies `/login`.
8. **Switching portals (staff only).** `useAuth().switchCompany(companyCode)` calls `POST /api/web/auth/switch-company` and returns a user in the company portal with `actingAs` set. `exitCompany()` calls `POST /api/web/auth/exit-company` and returns to the admin portal. Both replace the access token, keep the refresh cookie, and clear the query cache. The API keeps the viewed company on the sign-in, so a reload stays in the company portal. Screens use `useSwitchPortal()` (`@/components/workspace`) rather than these calls: it asks first when a tab has unsaved changes, reports a failure (400: the company is not active), and leaves the navigation to `RequirePortal`, which opens the other portal once the new user is stored. The "Viewing as" banner (`ActingBanner`) and the Companies "Switch to portal" actions use it.
9. **A refresh can change the portal.** `strategy.refresh()` resolves to the refreshed user. When the company a staff member views is deactivated, the API refuses their requests with 401 and the refresh answers with the admin portal; the provider then clears the query cache, stores the new user and shows `portal.viewingEnded` ("<Company> is no longer active. You are back in the admin portal."). After a full reload into that state the user simply lands in admin, without the notice.

Password endpoints (`/api/auth/forgot-password`, `reset-password`, `change-password`) always send `role`: `Admin` for staff, `Company` for companies (`PasswordRole`, `roleOfPortal` in `@/features/account`). The staff reset page is `/admin/forgot-password`, the company one `/forgot-password`; the account page sends the role of `user.kind`, the forced first change `Admin`. (`verify-otp` needs none: the code is kept per email.) Without a role the API would guess "staff first", which a company sharing a staff email could never get past. They run with `{ skipAuthRefresh: true, silent: true }`, because a wrong current password answers 401.

**Staff passwords must be strong** (8+ characters with a lowercase letter, a capital, a number and a symbol; `src/lib/password-rules.ts` mirrors the API's `PasswordRules`). The staff forms check it before the API does, with a live `PasswordChecklist` under the new-password field: the account page and the forced first change when the account is staff (`accountRole` `Admin`), the staff reset (`/admin/forgot-password`) and the accept-invite page. Company passwords keep the 8-character minimum. Staff emails must be on `greenstem.com.my` (`src/lib/email-domain.ts`, the staff form schemas); companies and users may use any domain. Admins never set another staff member's password: staff choose their own when they accept their invitation, and use Forgot password after that.

**Staff invitations (G2).** Admins add staff by inviting them (Staff → Invite staff: name and a `@greenstem.com.my` email; `POST /api/Staff/invite`). The API creates the staff row with the status `Invited` and no password, and emails a link to `/admin/accept-invite?email=…&code=…` and the 6-digit code, valid for 72 hours; 5 wrong codes lock it. The record of an invited row shows the invitation (sent at and by, expiry, expired or locked) with **Resend** (`POST /api/Staff/{code}/invite/resend`: a new code and 72 more hours) and **Revoke** (deletes the row); its name and email stay editable, and it has no status field (only accepting leaves `Invited`). The list shows `Invited`, or "Invitation expired" for an expired or locked one, and its Status filter offers `Invited`.

The invitee's page, `/admin/accept-invite` (`AcceptInvitePage`, public, in the invite layout with the admin look: the guest layout without `RequireGuest`, so the email link opens it even in a browser where someone is signed in), reads the email and code from the link once and removes them from the address bar, then checks them at once (`POST /api/staff-invitations/verify`, which answers with their name). They then choose a strong password with the checklist (`POST /api/staff-invitations/accept`), and the page opens `/admin/login` with the email filled in (navigation state `{ email }`); there is no automatic sign-in. If someone is signed in, the page says so, and signs them out once the password is set, before opening the sign-in. Every refusal is the API's one message, "This invitation is invalid or has expired.", with the code `INVITATION_INVALID`, on which the page adds "Ask an admin to resend your invitation." No page links to it: invitees reach it only from the invitation email. Invited rows cannot sign in or reset a password.

**Reserve 401 for "not signed in".** The HTTP layer treats every 401 from an ordinary endpoint as an expired session. Send any other request that may answer 401 with `{ skipAuthRefresh: true }` (docs/data-fetching.md).

## Sign-in pages

The guest pages share `AuthLayout` (`src/components/layout/auth-layout.tsx`), which takes the portal; the guest layout picks it from the path (`portalOfPath`):

| Page                                     | Portal  | Look                                                                                                                                                                                                                                                                                                                              |
| ---------------------------------------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `/login`, `/forgot-password`             | company | Emerald brand panel with the app preview; the logo in the logo row links to the staff sign-in (named "Admin portal"; it lifts and flips on hover, the `hover-flip` utility)                                                                                                                                                       |
| `/admin/login`, `/admin/forgot-password` | admin   | Slate brand panel (`--auth-panel-admin` tokens) with an "Admin portal" badge and "Greenstem staff only", no preview; an "Admin portal" badge in the logo row too (it shows below `lg`); heading "Staff sign in"; a slate Sign in button (`variant="admin"`); the logo links back to the company sign-in (named "Company sign-in") |

The logo is a link only on the two sign-in pages; on forgot password and accept invite it is a plain image. The switch drops `?returnTo=`.

Both sign-ins are one component, `LoginPage({ portal })` (`src/app/routes/login.tsx`; `admin-login.tsx` renders it with `portal="admin"`), and both reset pages are `ForgotPasswordPage({ portal })`. The page titles are "Sign in" and "Staff sign in".

- From `lg` (1024px) the page splits. On the left is the brand panel: for companies a deep-emerald one (`--auth-panel` tokens) with a headline (`auth.panel.headline`, one phrase in `<accent>`) over `AuthPreview`, a drawn picture of the app; for staff the slate one above. On the right is the form column.
- `AuthPreview` is markup and tokens, not a screenshot, so it follows the theme and the language. It fetches nothing and is `aria-hidden` and `inert`. Its numbers are fixed demo values.
- The form column has the GS logo and the app name with the theme toggle, the page in `<main>`, and the privacy line (`auth.privacyNotice`). Its `<Trans>` tag is `<policy>`: i18next treats `<link>` as a void HTML element and would close it before its text.
- Each page starts with `AuthHeading` (from `@/components/layout`), the page's only `h1`.
- Below `lg` the panel is hidden and the form column is the whole page.
- Motion: each page in `<main>` rises in (`enter`) as it opens. Its wrapper is keyed on the path, so Sign in and Forgot password each rise in, while the layout stays mounted between them. On first load the panel's headline rises in, then the preview, one `--duration-fast` step later. The logo row and the privacy line stay still.
- Every password field is a `PasswordInput` (show/hide toggle, docs/design-system.md). In Playwright, find it with `getByLabel('Password', { exact: true })`: without `exact`, the label also matches the "Show password" toggle.

## Portals and permissions

`me.portal` picks the portal. `permissionsFor(me)` (`src/core/auth/web-auth-schemas.ts`) maps it to the frontend permissions in `src/config/permissions.ts`:

| Who                     | Portal     | Permissions                       |
| ----------------------- | ---------- | --------------------------------- |
| Staff                   | `/admin`   | `portal.admin`, `portal.switch`   |
| Staff viewing a company | `/company` | `portal.company`, `portal.switch` |
| Company account         | `/company` | `portal.company`                  |

`SessionUser.id` is `staff:<staffId>` (a GUID, never shown in the UI) or `company:<companyCode>`. The tab workspace uses it to keep each user's tabs apart. `useCompanyCode()` (`@/stores/session-store`) gives the company the company portal shows: the account's own, or `actingAs.companyCode`.

Company tokens never receive the company's database settings: the API leaves `databaseServer`, `databaseName`, `databaseUsername` and `databasePort` out of every company it returns to them (`[HiddenFromCompanyAccounts]`).

What a company token may do to its users (staff viewing a company included):

- It cannot edit the global account: `PUT api/User/{code}` is admin only (403). The company portal shows the profile read-only and manages the membership instead: `PUT api/UserCompany/{code}/status` and `/isOffline`, the subscriptions, and Remove.
- It is held to a subscription's seats: onboarding or assigning past `numberOfEmailAccounts` is refused (400). Staff in the admin portal may go over.
- Removing a user from the company signs them out of their sessions there.
- Its email lookup (`GET api/User/email/{email}`) only finds its own users, so an account at another company looks new. Onboarding then links that account (`accountExisted` in the response), and the person keeps their own password.

## Using auth in components

```tsx
const { user, isAuthenticated, hasPermission, login, logout, switchCompany, exitCompany } =
  useAuth();

<Can permission="portal.switch">
  <Button>{t('…')}</Button>
</Can>;
```

- Guards: see docs/routing.md.
- Sidebar entries take a `permission` and are hidden without it.
- **The server is the real authority.** Frontend checks only decide what to show.

Keep secrets out of the errors a strategy throws: when `refresh()` fails, the HTTP layer logs that error's message (and Sentry receives it when configured).

## Tests and mocks

The MSW handlers in `src/mocks/handlers/web-auth.ts` and `password.ts` implement these endpoints in the API's response envelope; each sign-in route and each password call only matches its own kind of mock account. Handler tests sign in with `mockTokenOf(email)` (`src/mocks/sign-in.ts`), which picks the route. In tests, `render(ui, { auth: 'staff' })` (from `@/test/render`) marks that mock account as signed in, so the bootstrap refresh restores it. The mock refresh cookie is not httpOnly (MSW sets mocked cookies through `document.cookie`); the real one is.

## Demo accounts (mock API only)

| Email                    | Password | Account                                        | Signs in at            |
| ------------------------ | -------- | ---------------------------------------------- | ---------------------- |
| staff@greenstem.com.my   | demo1234 | Staff (admin portal)                           | `/admin/login`         |
| invited@greenstem.com.my | (none)   | Invited staff: accept with code `123456` first | `/admin/accept-invite` |
| admin@acme.test          | demo1234 | Company account (company portal)               | `/login`               |
| group@holding.test       | demo1234 | Two company accounts: shows the company picker | `/login`               |

The forgot-password code is `123456`, and so is every mock invitation code. The mock staff list also holds an expired (Evan Expired) and a locked (Lina Locked) invitation. Mock staff ids are fixed GUIDs (`STAFF_IDS` in `src/mocks/fixtures/accounts.ts`); the real API generates them. A password chosen by accepting an invitation lasts until the page reloads, like the rest of the mock API's state.

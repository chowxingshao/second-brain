---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/63ccdce1b4f81378ce9be49762f3671519f9b355/docs/superpowers/specs/2026-11-26-separate-sign-ins-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-26-separate-sign-ins-design.md](https://github.com/greenstem-web/cloudverification-web/blob/63ccdce1b4f81378ce9be49762f3671519f9b355/docs/superpowers/specs/2026-11-26-separate-sign-ins-design.md) at `63ccdce`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Separate staff and company sign-ins: design

Sub-project K of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). It touches
the API (`cloudverification-api`, branch `development`) and the web (`cloudverification-web`, branch
`rebuild`). It came out of G1 (`specs/2026-11-26-staff-rules-and-invitations-design.md`) and is built
before G1's web tasks, which depend on it.

## Goal

The user asked:

1. Separate the staff and company sign-in endpoints.
2. The sign-in page gets a small "Admin portal" button that leads to a staff sign-in, at
   `/admin/login`.
3. Each sign-in looks different, so a user knows at once whether they are on the admin portal or the
   company portal.

## Why

Today one page (`/login`) and one endpoint (`POST /web/auth/login`) serve both kinds of account. The
API tries staff first and falls through to companies, and the forgot and change password endpoints,
called without a role, also resolve an email "staff first". So a company that shares its email with
a staff account can never reset its own password from the web. G1 first tried to forbid companies
and users from using `greenstem.com.my` (too broad: the dev database has 8 companies and 17 mobile
users on it), then to forbid a staff account and a company sharing an email. Separate sign-ins
remove the cause instead: every web call says which kind of account it means, so a shared email
does no harm.

## Decisions (brainstorm, 2026-11-26)

- **Two endpoints:** `POST /web/auth/company/login` and `POST /web/auth/staff/login`. The combined
  `POST /web/auth/login` is removed, not repurposed, so an out-of-date client gets a 404 instead of
  a silent change of meaning. Only this web app calls it.
- **Routes:** companies keep `/login` and `/forgot-password`; staff use `/admin/login` and
  `/admin/forgot-password`.
- **Look A:** the admin page has a dark slate brand panel with an "Admin portal" badge and "Greenstem
  staff only" instead of the app preview; the company page keeps today's emerald look and gains a
  small "Admin portal" link. Rejected: a second brand hue for admin (one more colour family to keep
  in every button and accent), and a banner on an otherwise identical page (easy to miss).
- **A staff login on the company page gets the plain error** ("Invalid email or password" from the
  API), with no hint toward the admin portal.
- **No domain check at sign-in.** A staff member still on another domain can sign in until their row
  is fixed; G1's domain rule applies only when a staff email is saved.
- **The web always sends `role`** to forgot, reset and change password. The API keeps `role`
  optional: the mobile apps already send `User`, and other callers may send none.

## API

### Sign-in (`Controllers/AuthenticationController/WebAuthController.cs`, `api/web/auth`)

| Endpoint | Body | Looks at |
| --- | --- | --- |
| `POST /web/auth/company/login` | `{ email, password, companyCode?, rememberMe }` (today's `WebLoginRequestDto`) | Company accounts only |
| `POST /web/auth/staff/login` | `{ email, password, rememberMe }` (new `WebStaffLoginRequestDto`) | Staff accounts only |
| `POST /web/auth/login` | removed | |

`WebAuthService.LoginAsync` splits into `CompanyLoginAsync` and `StaffLoginAsync`, each the matching
half of today's method; the fall-through from a wrong staff password to companies goes away. Both
return today's `WebAuthResult`, so the response (`WebAuthResponseDto`), the cookie, the company
picker (`RequiresCompanySelection`) and the forced change (`MustChangePassword`) are unchanged.
`me`, `refresh`, `logout`, `switch-company` and `exit-company` stay shared: a session already knows
its kind.

A refused sign-in on either endpoint is today's 401 with today's message, whatever the reason
(unknown email, wrong password, an account of the other kind).

### Passwords (`api/auth`)

Unchanged. The web now sends `role` (`Admin` or `Company`) on every forgot, reset and change call,
so the "staff first" resolution only serves callers that send none.

## Web

### Routes (`src/config/paths.ts`, the guest layout in `src/app/router.tsx`)

| Path | Page | Calls |
| --- | --- | --- |
| `/login` | Company sign-in | `company/login` |
| `/forgot-password` | Company password reset | password endpoints with `role: 'Company'` |
| `/admin/login` | Staff sign-in | `staff/login` |
| `/admin/forgot-password` | Staff password reset | password endpoints with `role: 'Admin'` |

`/admin/login` and `/admin/forgot-password` sit in the guest layout (signed-out only), like the
company pages, not under the admin portal's workspace.

### Pages

- **One sign-in page with a `portal` prop** (`'company' | 'admin'`; `src/app/routes/login.tsx` and an
  `admin-login.tsx` route that renders it with `portal="admin"`). Company: the company picker. Admin:
  the forced first password change. Each links "Forgot password?" to its own reset page.
- **`ForgotPasswordPage` takes `portal`** and sends the matching role; its "Back to sign in" goes to
  its own sign-in.
- **`AuthLayout` takes `portal`.**
  - Company: unchanged (emerald panel, headline, app preview). Under the form, a small ghost link
    with a shield icon, "Admin portal", to `/admin/login`.
  - Admin: the panel uses new tokens `--auth-panel-admin`, `--auth-panel-admin-foreground` and
    `--auth-panel-admin-muted` (slate, with light and dark values in `src/styles/tokens.css`). It
    shows an "Admin portal" badge, the headline "Greenstem staff only" and a one-line subline, and
    no app preview. The heading reads "Staff sign in". Under the form, "Company sign-in" links to
    `/login`.
  - The Sign in button on the admin page takes a slate `variant` (from the same tokens), so the
    page has no emerald accent; no new brand colour.
  - Document titles differ: "Staff sign in" and "Sign in".
- **Demo hint (mock API only):** each page lists only its own demo accounts.

### Redirects

- `RequireAuth` (`src/core/auth/guards.tsx`): signed out on `/admin/*` → `/admin/login?returnTo=…`;
  anywhere else → `/login?returnTo=…`.
- Sign out (`src/components/layout/user-menu.tsx`): staff → `/admin/login`, companies → `/login`.
- The root redirect (`portal-redirect.tsx`) still sends a signed-out visitor to `/login`.
- `RequireGuest` keeps forwarding a signed-in user from either sign-in page to their own portal.

### Auth core and passwords

- The auth strategy's `login` takes the portal and calls the matching endpoint; the credentials type
  drops `companyCode` for staff.
- `requestPasswordReset`, `resetPassword` and `changePassword` (`src/features/account/api/password-api.ts`)
  take the role. The account page sends it from `user.kind`; the forced change sends `Admin`.
- **G1's strong-password rule follows the account kind, not the email:** the account page applies it
  when `user.kind === 'Staff'`, and the staff reset and the forced change always do. (`isStaffEmail`
  stays for the staff forms' domain rule.)

### Mocks

`src/mocks/handlers/web-auth.ts` serves both login endpoints,
each matching only its own kind of mock account; the combined handler goes. The password handlers
accept the role.

## Testing

- **API (xUnit):** staff login refuses company credentials and company login refuses staff
  credentials (401); a staff account and a company sharing one email each sign in on their own
  endpoint; the company picker and the forced change keep their tests on the new routes; the old
  route is gone (404). Existing `WebAuthLoginTests`, `WebAuthRefreshTests` and
  `WebAuthSwitchCompanyTests` move to the new routes.
- **Web (Vitest):** both sign-in pages (heading, badge, links, the endpoint each calls, picker on
  company, forced change on admin); both reset pages send their role; `RequireAuth` redirects by
  path; sign out goes to the right page; the account page sends its role and applies the strong
  rule only for staff.
- **E2E (Playwright, MSW):** `auth.spec.ts` and `e2e/fixtures.ts` sign staff in at `/admin/login`;
  a new spec follows the Admin portal link and back, checks the badge, and checks that a signed-out
  visit to an `/admin/*` page lands on `/admin/login`. axe runs on `/admin/login` as well.

## Docs

`docs/auth.md` (sign-in, routes, redirects), `docs/routing.md` (the two guest routes), `docs/design-system.md` (the
admin panel tokens and the slate button variant), the roadmap (K), and G1's spec and plan (the
strong-password rule follows the account kind).

## Out of scope

- Mobile and Despatch sign-in (other endpoints, unchanged).
- Making `role` required on the password endpoints.
- G2 (invitations); its `/accept-invite` page will use the admin look.

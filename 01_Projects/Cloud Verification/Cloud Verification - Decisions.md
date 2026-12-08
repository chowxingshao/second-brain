---
created: 2026-12-08
tags: [cloud-verification, decisions]
status: active
---

# Cloud Verification - Decisions

The decisions behind the rebuilt [[Cloud Verification]], newest first, drawn from the design specs in both repos. Each entry links the spec that holds the full reasoning and the options that were rejected.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-web]]

## 2026-12-02 - Server settings come from GitHub secrets

- **Decision**: each environment (preprod, production) keeps all its server-specific API settings in one GitHub environment secret, `CV_API_APPSETTINGS`, written by the deploy as `appsettings.Server.json` and loaded last. The Firebase key comes from a second secret. The file wins over environment variables, and the API warns at start-up about any setting set in both.
- **Why**: settings lived in IIS app pool variables, so nobody could see what a server was set to without remote access, and leftovers were invisible. Production's connection string turned out not to come from its app pool at all.
- **Rejected**: one secret per setting pushed into app pool variables, and values written into `web.config`.
- Source: [[cloudverification-api Spec - 2026-12-02 Server Settings from GitHub]]

## 2026-11-27 - Despatch signs companies in as a key caller

- **Decision**: the Despatch web app signs companies in through `POST /api/web/auth/company/login` as a key caller. The Despatch backend keeps the Cloud Verification access and refresh tokens in its server-side session; the browser holds only a session id. Key callers also receive the company's Google Maps key and map ID.
- **Why**: lets the API drop the old website login, and survives the new 15-minute access tokens without a Cloud Verification token ever reaching the browser.
- **Rejected**: a 409 retry like the phone app (new frontend retry logic, an extra round trip per expiry), and giving the browser the refresh token (it would sit in `localStorage`).
- Source: [[cloudverification-web Spec - 2026-11-27 Despatch Key Caller Login]] · [[Despatch Management - Cloud Verification Integration]]

## 2026-11-27 - One web sign-in, old logins removed

- **Decision**: the API keeps one web sign-in family, `api/web/auth`, named like the mobile one, and removes the logins and report endpoint that only the old admin app and Despatch used. A request whose `X-Client-Key` matches a configured server key is a key caller: only key callers get tenant database credentials, and they get the refresh token in the body instead of a cookie. Despatch signs in companies only; staff can no longer sign in to Despatch.
- **How**: two phases. Phase 1 adds and renames without changing anything for browsers; phase 2 only removes, held until Despatch production has moved and the old admin app is retired.
- Source: [[cloudverification-web Spec - 2026-11-27 API Cleanup Web Auth]]

## 2026-11-27 - Staff get a GUID id; no forced password change

- **Decision**: staff are keyed by a `StaffId` GUID instead of the `STAFF-n` sequence code, in one in-place migration that also rewrites old audit rows. `MustChangePassword` is removed. The first platform admin is seeded as an invitation, so no password sits in configuration.
- **Why**: after invitations, nothing set the flag except the seeder. Only staff move to GUIDs: users, companies, devices, subscriptions and applications keep their codes because the mobile app and the companies' data depend on them. The GUID is never shown in the web.
- Source: [[cloudverification-web Spec - 2026-11-27 Staff ID and No Forced Password Change]]

## 2026-11-26 - Separate staff and company sign-ins

- **Decision**: two endpoints, `POST /web/auth/company/login` and `POST /web/auth/staff/login`; the combined login is removed so an out-of-date client gets a 404 rather than a silent change of meaning. Companies sign in at `/login`, staff at `/admin/login`. The admin page looks different (dark slate panel, "Admin portal" badge). The web always sends `role` to the password endpoints.
- **Why**: one login tried staff first and fell through to companies, so a company sharing an email with a staff account could never reset its own password. Separate sign-ins remove the cause instead of policing emails.
- Source: [[cloudverification-web Spec - 2026-11-26 Separate Sign-ins]]

## 2026-11-26 - Staff rules and invitations

- **Decision**: staff emails must be on `greenstem.com.my`; staff passwords need at least 8 characters with a lowercase letter, a capital, a digit and a symbol (company and mobile passwords unchanged). Creating staff becomes an invitation: an email with a link and a code, valid 72 hours, resendable and revocable. Admins no longer set staff passwords. A pending invitee is a `Staff` row with status `Invited` plus a `StaffInvitation` row.
- **Why**: the rules apply when an email or password is saved, never on read or sign-in; existing data is fixed by hand. A domain ban for companies and users was dropped during the build: the dev database had 8 companies and 17 mobile users on the domain, and separate sign-ins solved the real clash.
- **Rejected**: an invitation table alone (two lists, uniqueness across two tables) and the in-memory OTP store (loses codes on an app-pool recycle).
- Source: [[cloudverification-web Spec - 2026-11-26 Staff Rules and Invitations]]

## 2026-11-25 to 2026-11-28 - Look and feel

The polish round, tracked in [[cloudverification-web Roadmap - Polish]]:

- **App shell** - the bell, theme and account menu move into the sidebar, the tab bar becomes the top bar, the page header stays put. [[cloudverification-web Spec - 2026-11-25 App Shell]]
- **Colour tokens** - an emerald brand colour, warmer greys, and status, error and destructive colours used consistently, all through the design tokens. [[cloudverification-web Spec - 2026-11-25 Color Tokens]]
- **Form fields** - helper and error text no longer changes a field's height; required fields show `*`. [[cloudverification-web Spec - 2026-11-25 Form Fields]]
- **Hover and clickable items** - more hover feedback; clicking a card or row opens it, or selects it in selectable lists. [[cloudverification-web Spec - 2026-11-26 Hover and Clickable Items]]
- **Motion** - screens animate in, and skeletons fade into the real UI, using the existing motion tokens. [[cloudverification-web Spec - 2026-11-26 Motion]]
- **Page header layout** - on phones, many filters fold into one "Filters" sheet; few filters sit on the title row. [[cloudverification-web Spec - 2026-11-26 Page Header Layout]]
- **Sign-in page** - a split page with the form on one side and a brand panel on the other; "Forgot password" beside "Remember me". [[cloudverification-web Spec - 2026-11-26 Sign-in Page]]
- **Shell layout** - the body sits in a container card, the tab strip outside it, Sign out and theme in the sidebar, the selected item as a primary-colour pill. [[cloudverification-web Spec - 2026-11-28 Shell Layout]]

## 2026-11-18 - One web portal, rebuilt on react-bedrock

- **Decision**: the two Create React App portals (company: `cloudverification-web`; staff: `cloudverification-admin`) become one React app in `cloudverification-web`, built fresh on [[react-bedrock]] without copying old code. The admin repo is archived after cutover.
- **What it brings**: an in-app tab workspace (tabs restored after refresh, a cap of 15, browser back goes to the previous tab); a cards/table switch on every list; staff can switch into a company's portal with a "Viewing as" banner; a notification bell with browser push and a notification history (no compose screen); an installable PWA; web refresh tokens (a short access token plus a rotating httpOnly cookie, "Remember me" for 30 days); hosting as an IIS static site.
- **Dropped**: the admin dashboard and its charts (replaced by sidebar badges, quick filters and the bell), user activity, the general page, and calls to endpoints that did not exist.
- **Why**: the two apps duplicated code, had no token refresh or role guard, and wasted calls (re-fetching company details on every screen, downloading every company on each keystroke in pickers).
- Source: [[cloudverification-web Spec - 2026-11-18 Rebuild]]

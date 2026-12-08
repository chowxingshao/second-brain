---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/polish-roadmap.md
---

> [!info] Mirrored from [docs/superpowers/polish-roadmap.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/polish-roadmap.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Polish round (November 2026): roadmap

The single source of truth for the polish round the user asked for on 2026-11-25, after CI/CD and
preprod were in place. **Read this first** in any session that touches this work, and keep it up to
date: tick a sub-project off when it lands, and add decisions and open questions as they come.

The work spans this repo (web) and `../cloudverification-api` (API).

## How to work through it

- One sub-project at a time, in the order below unless the user says otherwise.
- Each sub-project: brainstorm with the user (`superpowers:brainstorming`, one question at a time),
  write a spec to `docs/superpowers/specs/`, write a plan to `docs/superpowers/plans/`
  (`superpowers:writing-plans`), then execute it. The user chose **inline execution with
  checkpoints** for A (a checkpoint after every 2-3 tasks, with a look in the browser).
- Commits: Conventional Commits, message written to a scratchpad file and committed with
  `git commit -F`, ending with the `Co-Authored-By` line. Stage explicit paths only; never stage
  `.claude/` (or the API's untracked `wwwroot/uploads/images/*.png`).
- **Never push, and never merge into `main`, without the user's word.** A push to the web's
  `rebuild` (or the API's `development`) deploys preprod, through temporary triggers.
- Finish each sub-project with `pnpm lint && pnpm typecheck && pnpm test` and `pnpm test:e2e`, and
  a look at the app (the `web-mocks` preview, light and dark).

## Sub-projects

| # | Sub-project | Status |
| --- | --- | --- |
| A | Colour tokens and attention states | **Done** on `rebuild` (`f93cdc4` … `e6c0f15`); not pushed |
| B | Form fields: steady height, required `*` | **Done** on `rebuild` (`8300bb0` … `9c8bac4`, then docs); not pushed |
| C | App shell: sidebar holds the header, tab bar on top, fixed page header, shrinking tabs | **Done** on `rebuild` (`6df1e22` … `649d696`, then docs); not pushed |
| D | Page header layout: inline filters, mobile filters | **Done** on `rebuild` (`49f4695` … `30a40ad`, then docs); not pushed |
| E | Sign-in page redesign | **Done** on `rebuild` (`32574f7` … `2d042d9`, then docs); not pushed |
| H | Motion: screen enter and skeleton-to-content transitions | **Done** on `rebuild` (`4a0c00e` … `c72c2ae`, built on `polish-h-motion`, fast-forwarded); not pushed |
| I | Hover states: cards, table rows | **Done** on `rebuild` with J (`64bc7a7` … `d35ea25`, then docs); not pushed |
| J | Clickable cards and rows, whole-card/row selection | **Done** on `rebuild` with I (`64bc7a7` … `d35ea25`, then docs); not pushed |
| F | API cleanup: unused controllers | **Done** on API `development`: phase 1 (`4463cbb` … `2a7a6d9`, pushed) and, at the user's request, phase 2 brought forward (`beb0b46`, `46cbd9d`), all pushed. The web's Swagger snapshot is refreshed (Task 9). Despatch moved in the same round (`docs/superpowers/plans/2026-11-27-despatch-key-caller-login.md`) |
| G | Staff rules (email domain, strong password), then staff invitations | **Done**: G1 API `b6ccf3a` … `dc7fd4c`, web `c28f751` … `dbd508e`; G2 API `d4a0553` … `3248bed` on `development`, web `326e117` … `80662ea` (+ E2E) on `rebuild`, then docs; pushed |
| K | Separate staff and company sign-ins (`/admin/login`, distinct looks) | **Done**: API `87ea8d0` on `development`, web `62e345f` … `d84c71d` on `rebuild`, then docs; pushed. G1's web tasks next |
| L | Staff id (GUID) instead of `STAFF-n`; no forced password change | **Done**: API `8046fd9` … `a347aee` on `development`, web `61f9b8e` … `2269a88` on `rebuild`, then docs; pushed |

The UI track (A-E, H-J) and the API track (F, G) touch different files and can run in parallel.
G's domain rule also touches the web (validation in the staff forms). K (separate sign-ins) came
out of G1 and goes before G1's web tasks.
I and J are best done together (the hover is the "this is clickable" cue for J), after C and D,
since those change the list pages.

### A. Colour tokens and attention states: done

The user asked: more colour than black and white; an emerald primary (reference `#1F6F5F`, not
traffic-light green; mist white `#EEEEEE`); and the right colours on chips, warnings, errors and
danger actions.

Spec `specs/2026-11-25-color-tokens-design.md`, plan `plans/2026-11-25-color-tokens.md`. Decisions:
accent + tinted neutrals (the sidebar stays light), soft status chips by default, the subtle token
pairs, an `Alert` callout for form-level errors, red destructive menu items, contrast tested in
`src/styles/tokens.test.ts`.

Left over from A (small, for whichever sub-project is nearby):
- The Deny button on each device card is still a neutral outline; only the menus turned red.
- "Invalid credentials" on sign-in is the mock API's wording; check the real API's message.

### B. Form fields: done

The user asked:
1. Helper or error text under an input changes that field's height, so two inputs in a row end up
   different heights. Make the heights consistent.
2. A required input shows `*` on its label.

Spec `specs/2026-11-25-form-fields-design.md`, plan `plans/2026-11-25-form-fields.md`. Decisions:
a reserved one-line slot under every field, owned by `FormMessage` (the hint, or the error in its
place); `FormDescription` removed; an explicit `<FormItem required>` (a `*` beside the label,
outside the `<label>`, plus `aria-required`); no legend; nothing marked on sign-in and forgot
password. `ImageUpload` shows its error in place of its hint.

Left over from B:
- `DatePicker`'s trigger is a `Button`, where `aria-required` is not allowed. No date field is
  required today; if one becomes required, give the trigger a role that allows it (or mark it
  another way) before adding `required`.

### C. App shell: done

The user asked (reference: a screenshot of an "Untitled UI" style sidebar, with the account card at
the bottom and icons beside the logo):
1. Move the top header's notification bell, theme toggle and account menu into the sidebar.
2. Give collapsing the sidebar its own button.
3. The tab bar becomes the top bar, with the page header below it.
4. The page header (title, subtitle, search, filters, table/card switch) stays put and doesn't
   scroll with the content, so search and filters stay in reach on a long list.
5. Too many tabs: no horizontal scrollbar; tabs shrink as more open, the way Chrome's do.

Spec `specs/2026-11-25-app-shell-design.md`, plan `plans/2026-11-25-app-shell.md`. Decisions:
sidebar layout A (bell and collapse button beside the logo; the account card at the bottom with
Account, Theme, Install app, Sign out and the version); `Header` and `AppFooter` removed; the tab
bar row is the top bar (with the phone's navigation button); tabs shrink to a 6rem floor, then
overflow into a "+N" menu, the active tab always in the strip, pinned tabs icon-only; the page
header is sticky inside a tab on every page (only its `toolbar` on phones), built with
`position: sticky` in the tab panel; list toolbars and record section tabs moved into
`PageHeader`'s `toolbar`; the devices selection bar pins under the header.

Left over from C:
- The sidebar's top row and the tab bar line up only while the "Viewing as" strip is hidden.
- `e2e/staff.spec.ts` matched a badge in the hidden Staff list tab under load; its check is now
  scoped to the record's tab panel. Other specs using a bare `getByText` could flake the same way.

### D. Page header layout: done

The user asked:
1. On mobile, many filters take so much height that no content shows.
2. When search and filters are few, put them on the title row, on the right of the title and
   subtitle.

Spec `specs/2026-11-26-page-header-layout-design.md`, plan `plans/2026-11-26-page-header-layout.md`.
Decisions: below `lg` (1024px) every list's filters fold into a Filters button (icon-only on
phones) with a count badge, opening a bottom sheet where changes apply live, with Clear all and
Done; search stays outside the sheet and isn't counted; Devices' link chips stay in view; from
`lg`, lists with search and at most one filter put the toolbar on the title row (`inline`:
Applications, Staff, Companies, and company-portal Users, Devices, Subscriptions); Notification
history's search and filters moved into its page header. Built as a shared `ListToolbar`, an
`inline` flag on `PageHeader` and `clearFilters()` on `useListFilters`.

### E. Sign-in page

The user asked (reference: a "Lawyered Up" split sign-in page):
1. Change the logo beside "Cloud Verification". `public/brand/greenstem-logo.png` exists; today
   the page shows a generic icon (`Logo` from the icon barrel). Decided: the GS globe.
2. Put "Forgot password" on the same row as "Remember me", and change the checkbox label to just
   "Remember me".
3. Move the privacy link and the theme toggle somewhere else; the page has room.
4. Follow the reference's split layout, but with the form on the **right**.

### H. Motion: done

The user asked: more animation and transitions, when a screen opens and when a skeleton changes
into the real UI.

Spec `specs/2026-11-26-motion-design.md`, plan `plans/2026-11-26-motion.md`. Built in parallel with
E, on its own branch `polish-h-motion` (worktree `.claude/worktrees/polish-h-motion`). Decisions:
only new screens enter (a tab shown again replays nothing); a screen rises, content replacing a
shown skeleton fades in place; card grids stagger their first eight cards through a shared
`CardGrid`, tables come in as one block; skeletons shimmer. A `usePlayOnce` hook drops each
animation class once it has run, because a hidden `<Activity>` restarts CSS animations.

Left over from H:
- Done after E landed (`rebuild` merged into `polish-h-motion`): the sign-in and forgot-password
  pages rise in, and the brand panel staggers its headline, then its preview.
- Checked in front on 2026-11-26 (`web-mocks`, requests slowed by 1.5 s to hold the skeleton): a
  new screen rises in ~185 ms, the shimmering skeleton then gives way to content fading in place in
  ~185 ms (`--duration-normal`), card grids step ~53 ms per card; dark mode reads well (the shimmer
  keeps a faint emerald sheen on the dark card). Nothing to change.

Notes: the motion tokens and utilities already exist and are mostly unused: `enter`, `exit`,
`stagger`, `shimmer`, `press`, `hover-lift` in `src/styles/globals.css`, documented under "Motion"
in docs/design-system.md. Likely places: the workspace tab content (screen enter), `QueryState` /
`AsyncBoundary` and the skeleton presets in `src/components/feedback/` (skeleton to content). Must
respect `prefers-reduced-motion` (the tokens already drop to zero). Best done after C, since C
changes the shell the screens enter into.

### I. Hover states: done (with J)

The user asked: more hover effects; today hovering a card does nothing.

Spec `specs/2026-11-26-hover-and-clickable-items-design.md`, plan
`plans/2026-11-26-hover-and-clickable-items.md` (I and J together). Built: only clickable items get
the cue; a clickable card lifts with `shadow-md` and a `border-primary/30` border; a clickable row
washes with `accent` (no new token), a selected one with `bg-primary/10`; keyboard focus inside an
item shows the same tint without the lift. The audit of other surfaces found one fix: an inactive
workspace tab hovered with the active tab's `muted` fill, and now hovers `accent`.

Decided (2026-11-25):
- Cards lift (`hover-lift`, `--move-sm`), the shadow deepens, and the border takes a faint emerald
  tint.
- Table rows get an emerald wash (`primary-subtle`); selected rows keep a slightly stronger one.
- Tokens only; under reduced motion the lift drops to zero (the tokens already do this).

Notes: `hover-lift` and `interactive` in `src/styles/globals.css` exist but are unused outside
stories. Cards: `src/features/*/components/*-cards.tsx`; rows: `src/components/ui/data-table.tsx`.
Check the other hoverable surfaces (sidebar items, tabs, menu items) while there. Overlaps H.

### J. Clickable cards and rows: done (with I)

Built (spec and plan under I): a guarded click on the card or row (`ignoresItemClick`,
`Card`/`TableRow` `onItemClick`, `DataTable` `onRowClick`), not a stretched link or a focusable row.
Companies, Subscriptions, Users, Applications and Staff open the record's tab; Audit log,
Notifications and Deliveries open the details sheet; Devices toggles selection; Mobile sessions has
nothing to open and stays still. The open questions below were settled in the brainstorm: "open" is
the record's tab or the sheet (no list has an edit dialog); no row role or tab stop (the inner link,
button or checkbox is the keyboard path); text drags and portal clicks never trigger; a tap is a
click. Docs: docs/list-screens.md, "Clickable items".

Left over from I and J:
- In light mode the selected row (`bg-primary/10`) and the hover wash (`accent`) are close; the
  selected one is a little deeper. Strengthen it if the user asks.

The user asked:
1. Clicking a card or a table row opens the item, instead of `⋯` then Edit.
2. In selectable lists, clicking anywhere on the card or row selects it, not only the small
   checkbox.

Decided (2026-11-25): in selectable lists, a click anywhere on the card or row toggles selection;
the item's name stays a link that opens it, and the `⋯` menu still works. In non-selectable lists,
a click opens the item. Buttons, links, menus and inputs inside a card or row never trigger the
card or row click.

Open questions, settle in J's brainstorm:
- Does "open" mean the detail tab where one exists (e.g. a company) and the edit dialog otherwise?
- Keyboard access (Enter or Space on a focused row) without nesting interactive elements.
- Dragging to select text shouldn't toggle or open.
- Tap behaviour on mobile, and screen-reader semantics for a clickable row.

Notes: `DataTable`'s `selection` config (`useRowSelection`), `selection-bar.tsx`, and each
feature's `*-actions.tsx` for the edit action. Today rows have no click handler and selection is
only through the checkbox column.

### F. API cleanup (API repo)

Spec: `docs/superpowers/specs/2026-11-27-api-cleanup-web-auth-design.md`; plan:
`docs/superpowers/plans/2026-11-27-api-cleanup-web-auth.md`.

Decided: one web sign-in, `api/web/auth` (route kept, like `api/mobile/auth`), its controller and
service renamed `WebAuthenticationController` / `WebAuthenticationService`. Despatch signs in
companies only, through `company/login` as a key caller (`X-Client-Key` in
`WebSession:ServerClientKeys`, fail closed): it gets the tenant database credential and the refresh
token in the body, and refreshes and signs out with a body token. `UserActivity` stays. Phase 1
(renames and key callers) is on `development`; phase 2 removes `api/website/auth`,
`api/staff/auth` and `api/Report`. Phase 2 was first held for the production cutover; the user
brought it forward onto `development` once Despatch's adaptation (and its other cleanups) was
built, so the old Despatch build and the old admin app stop signing in wherever it deploys.

### G. Staff rules and invitations (API + web)

The user asked:
1. Every staff email must be on `greenstem.com.my`, and no company account or user may use that
   domain. Enforce it in the API and in the web forms.
2. Staff passwords must be strong: a lowercase letter, a capital letter, a number and a
   non-alphanumeric character.
3. Creating staff becomes an invitation: the API emails a code (OTP or similar), and the invitee
   uses it to sign up in the portal and sets their own password, instead of an admin setting it.

Notes: do 1 and 2 first; 3 builds on them. The API already has OTP by email (`IOtpService`,
MailKit SMTP; codes in `IMemoryCache`) for password reset. The preprod API pool has no SMTP
settings yet. `src/lib/password.ts` exists in the web.

**G1 so far** (spec `specs/2026-11-26-staff-rules-and-invitations-design.md`, plan
`plans/2026-11-26-staff-rules-g1.md`): the API part is committed on `development`. Staff emails must
be on `greenstem.com.my`; companies and users may use any domain (a first ban on them was lifted
after the dev database showed 8 companies and 17 mobile users on it). Staff passwords must be strong;
admins no longer set them; `POST`/`PUT /api/Staff/multiple` are gone.
`Scripts/Sql/004_CheckEmailDomains.sql` lists the staff to fix before deploying (on the dev
database: STAFF-3 and STAFF1, both on gmail).

**G1 done** (web after K). The staff forms need a `@greenstem.com.my` email; staff passwords must be
strong, with a live checklist (`PasswordChecklist`) on the account page, the forced first change, the
staff reset and New staff; the rule follows the account kind (staff), not the email. The staff
record has no Reset password any more; New staff takes a typed strong temporary password until G2.
The mock and demo staff moved to `@greenstem.com.my`. The API client is regenerated (`dbd508e`) for
G1 and K. **Before deploying:** fix the rows the SQL report lists, and deploy the API and the web
together (K removed `POST /web/auth/login`).

**G2 done** (plan `plans/2026-11-27-staff-invitations-g2.md`). New staff became Invite staff: the API
creates an `Invited` row (no password) and a `StaffInvitation` (hashed 6-digit code, 72 hours, 5
wrong codes lock it) and emails a link and the code, rolling back when the email fails; Resend and
Revoke are on the record; the public `/admin/accept-invite` page (admin look) checks the code and
sets a strong password, then opens `/admin/login` with the email filled in. Refined while planning:
the page is under `/admin/` (not `/accept-invite`), the refusal code is `INVITATION_INVALID` (error
bodies may now carry `code`), `/admin/login` links to the page, `POST /api/Staff` is gone. Invited
rows cannot sign in or reset a password. **Before deploying:** the migration `AddStaffInvitations`
ships with the API; preprod and production need `SmtpSettings` to send invitations; deploy the API
and the web together (`POST /api/Staff` is gone). **Next:** F, after the production cutover.

### K. Separate staff and company sign-ins (API + web)

The user asked (during G1): separate the staff and company sign-in endpoints; a small "Admin portal"
button on the sign-in page leads to a staff sign-in at `/admin/login`; each sign-in looks different.
Spec: `specs/2026-11-26-separate-sign-ins-design.md`. Decided: `POST /web/auth/company/login` and
`POST /web/auth/staff/login` replace `POST /web/auth/login`; the admin page has a slate panel with an
"Admin portal" badge; a staff login on the company page gets the plain error; the web always sends
`role` to the password endpoints. Built before G1's web tasks, whose strong-password check follows
the account kind.

**Done** (plan `plans/2026-11-26-separate-sign-ins.md`). Build refinements:
- The admin Sign in button and the logo-row badge got their own `--auth-admin-action` tokens: in dark
  mode the panel's slate sank into the page, so they turn light slate there (found in the browser
  check; `tokens.test.ts` now checks the admin pairs and the button at 3:1 on the page).
- The handler tests share one mock sign-in helper (`src/mocks/sign-in.ts`), which picks the route.
- E2E `signIn` waits for the portal itself: its old `/(admin|company)/` wait matched `/admin/login`
  and returned before the sign-in finished (28 specs failed that way at first).
- `ChangePasswordForm`'s new prop is `accountRole`, not `role` (jsx-a11y reads `role` as an ARIA role).

Deploy the API and the web together: the old `POST /web/auth/login` is gone. G1's web tasks (its plan's
Tasks 6-11) come next, revised against this code first; they also run the API client regeneration
for both G1 and K.

### L. Staff id and no forced password change (API + web)

The user asked (2026-11-27, after G2): remove `mustChangePassword` entirely, and key staff by a
GUID `StaffId` instead of the `Seq_STAFF` code. Spec:
`specs/2026-11-27-staff-id-and-no-forced-password-change-design.md`. Decided: the first admin is
seeded as an invitation (`PlatformAdmin:Email` only; the code is emailed, or logged if email
fails); only Staff moves to a GUID (other tables keep their codes); one in-place migration switches
every reference (invitation, web session, push delivery, staff inbox items, Staff audit rows); the
GUID is never shown in the web. Ships in the same paired deploy as G and K; remove
`PlatformAdmin__Password` from the app pools first.

**Done** (2026-11-27). The JWT claims are `StaffId` and `ActingStaffId` (the user confirmed the
Despatch backend does not read `ActingStaffCode`). Build refinements:

- The rehearsal on a copy of the dev database caught invalid dynamic SQL in the migration
  (`EXEC(... + QUOTENAME(...))`); fixed in `4fd6bba`, then Up, Down and Up again passed through
  the deploy's migration runner, with `005_CheckStaffIds.sql` clean and a staff sign-in working.
- `Down` is lossy in a way that matters: renumbering can put a deleted member's audit rows under
  another member's new code. Restore the backup instead of running it.
- `PushDeliveryReadDto.staffName` is looked up from the Staff table; dynamic filters accept GUIDs.
- The web also lost `ChangePasswordForm`'s `currentPassword` prop (only the forced change used it)
  and the `newStaff` demo account (its row is now Nadia Noor); the sign-in demo hint names one account.
- **Open:** the audit log (list, cards, entry sheet) and a record's history show the raw record
  key, so a Staff row shows its GUID there (the Insert entry also lists `StaffId` as a field).
  Names there would need the API to send a display name per audit row.

**Before deploying:** remove `PlatformAdmin__Password` from the app pools; back up; run
`005_CheckStaffIds.sql` after the migration; deploy the API and the web together.

## Other open items (not polish, but they interact with it)

- Production cutover, merging `rebuild` into `main` (web) and `development` into `main` (API), and
  removing the temporary preprod triggers: see docs/deployment-iis.md sections 7-9.
- `src/app/router.test.tsx` timed out at 3 s under a full `pnpm test` run (its first test pays the
  cold import of the shell and a lazy page: 1.7 s alone, 2.9-3.2 s under load). Since H, that
  file's async waits are raised to 10 s. Finding the slow lazy route is still open.

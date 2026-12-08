---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/a7bfec70abc910f15d85664fa0d0a5a84554699f/docs/superpowers/specs/2026-11-26-staff-rules-and-invitations-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-26-staff-rules-and-invitations-design.md](https://github.com/greenstem-web/cloudverification-web/blob/a7bfec70abc910f15d85664fa0d0a5a84554699f/docs/superpowers/specs/2026-11-26-staff-rules-and-invitations-design.md) at `a7bfec7`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Staff rules and invitations: design

Sub-project G of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). It touches
both repositories: the API (`cloudverification-api`, branch `development`) and the web
(`cloudverification-web`, branch `rebuild`). It is built in two parts, each with its own plan:
**G1** (the rules) first, then **G2** (invitations), which builds on G1.

## Goal

The user asked:

1. Every staff email must be on `greenstem.com.my`, and no company account or user may use that
   domain. Enforce it in the API and in the web forms.
2. Staff passwords must be strong: a lowercase letter, a capital letter, a number and a
   non-alphanumeric character.
3. Creating staff becomes an invitation: the API emails a code, and the invitee uses it to sign up
   in the portal and set their own password, instead of an admin setting it.

## Decisions (brainstorm, 2026-11-26)

- **Existing data is fixed by hand before release.** The rules apply when an email or password is
  saved, never on read or sign-in. A SQL script lists the accounts that break the domain rule.
- **Strong password: at least 8 characters**, with a lowercase letter, a capital, a digit and a
  symbol (any character that is not a letter or a digit).
- **Strong passwords apply to staff only.** Company and mobile-user passwords keep today's rules; the
  mobile apps are not affected.
- **The invitation email carries a link and a code.** The link opens the portal's sign-up page with
  the email and code filled in; the code is also printed, to type in if the link is mangled.
- **An invitation is valid for 72 hours.** An admin can resend it (a new code; the old one stops
  working) or revoke it.
- **Admins no longer set staff passwords at all.** Today's "set a temporary password" on the staff
  record is removed. Staff who forget use "Forgot password" on the sign-in page.
- **A pending invitation is a `Staff` row with status `Invited`** (approach A), plus a
  `StaffInvitation` row for the code. Rejected: an invitation table alone (pending invitees would
  need their own list, and email uniqueness would span two tables), and the in-memory OTP store (it
  loses every code on an app-pool recycle and is fixed at 10 minutes).
- **One spec, two plans:** G1 is planned, built and checked before G2's plan is written.
- **Revised during the G1 build (2026-11-26): no domain ban for companies and users.** The report on
  the dev database found 8 companies and 17 mobile users on `greenstem.com.my` (demo companies and
  Greenstem people's own app logins). Mobile users never collide with staff (own table, own sign-in),
  and the only real company problem is a company and a staff account sharing one email: the web's
  forgot and change password pick staff first, so that company could never reset its password. A
  clash check was tried next and dropped: the user chose **separate staff and company sign-ins**
  (sub-project K, `specs/2026-11-26-separate-sign-ins-design.md`), where every web call names its
  kind of account, so a shared email does no harm. Item 1 is now **staff emails on
  `greenstem.com.my`, nothing more**; companies and users may use any domain.
- **The strong-password rule in the web follows the account kind** (K): staff pages and staff
  accounts, not "an email on the staff domain".
- **Refined while planning G2 (2026-11-27):** the accept page is `/admin/accept-invite` (the admin
  look, like `/admin/login`), not `/accept-invite`; the refusal code is `INVITATION_INVALID` (the
  web only uses upper-snake codes), carried in a `code` field of error bodies; `/admin/login` links
  to the page ("I have an invitation code"), where a mangled link's code can be typed; the email
  has no button when `WebPortal:BaseUrl` is unset; `POST /api/Staff` and `StaffCreateDto` are
  removed.

## G1: the rules

### Domain rule

An email is **on the staff domain** when the part after the last `@` equals `greenstem.com.my`,
compared case-insensitively after trimming. Subdomains (`x.greenstem.com.my`) are not on it.

| Account kind      | Rule                        | Where it is checked                                   |
| ----------------- | --------------------------- | ----------------------------------------------------- |
| Staff             | Must be on the staff domain | Create (G2: invite) and any change of the staff email |
| Company, user     | None (any domain)           | n/a                                                   |

**API.** A static `EmailDomainRules` helper (`StaffDomain`, `IsStaffDomain(email)`,
`EnsureStaffEmail`) checks the domain. A violation throws the exception that `ExecuteAsync` maps to
400 ("A staff email must be on greenstem.com.my."). Existing rows are not checked on read or sign-in.

**Web.** `src/lib/email-domain.ts` exports `STAFF_EMAIL_DOMAIN` and `isStaffEmail(email)`, written to
match the API's rule exactly. The staff form schemas refine the email to "must be on the staff
domain"; the message is translated and shows under the field.

**Existing data.** `Scripts/Sql/004_CheckEmailDomains.sql` in the API lists staff whose email is not
on the staff domain. The user fixes these by hand before release. The script only reads.

### Strong password (staff only)

The rule is at least 8 characters, with a lowercase letter (`a-z`), a capital (`A-Z`), a digit
(`0-9`) and a symbol (any character that is not a letter or digit).

**API.** A static `PasswordRules.IsStrong(password)` helper is enforced wherever a staff account's
password is set:

- `POST /api/auth/change-password` when the resolved role is staff (this includes the seeded admin's
  forced first change);
- `POST /api/auth/reset-password` when the resolved role is staff;
- (G2) accepting an invitation.

A weak password is a 400 that names the rule. Company and mobile-user passwords keep today's rules.

**Web.** A `strongPasswordSchema` (Zod) and a `PasswordChecklist` component show the five rules
under the new-password field and tick each one as it is met (an icon and the text, not colour alone;
announced politely to screen readers). They are used:

- by the account page's change-password form when the account is staff (`user.kind === 'Staff'`),
  and by the forced first change on the staff sign-in;
- by the staff forgot-password reset (`/admin/forgot-password`, sub-project K);
- (G2) by the accept-invite page.

### Removing admin-set staff passwords

- API: `Password` leaves `StaffUpdateDto`, along with the code in `StaffController.Update` that
  hashes it and sets `MustChangePassword`. `POST /api/Staff/multiple` (bulk create with passwords)
  and `PUT /api/Staff/multiple` (takes raw `Staff` entities, including hashes) are removed: nothing
  in the web calls them. `MustChangePassword` stays for the seeded admin.
- Web: the record page's Password section, `staff-password-form.tsx` and `staffPasswordSchema` are
  removed. `generatePassword` (`src/lib/password.ts`) stays for mobile users.
- **Interim, until G2 ships:** creating staff still needs a first password, so `StaffCreateDto`
  keeps `Password`, now held to the strong rule, and the New staff form keeps its password field
  (strong rule and checklist; the generator button and `password-field.tsx` go, since the generator
  makes no symbols). G2 removes both when create becomes invite.

## G2: invitations

### Data (API)

- `Status` gains `Invited`.
- `Staff.StaffHashedPassword` and `Staff.StaffSaltedPassword` become nullable (one migration).
  Every reader of them already filters to Active staff or is changed to (see "Closing gaps").
- New table `StaffInvitation`:

  | Column           | Type                  | Notes                                               |
  | ---------------- | --------------------- | --------------------------------------------------- |
  | `StaffCode`      | PK, FK to `Staff`     | One invitation per staff row; cascades on delete    |
  | `CodeHash`       | string                | SHA-256 of the 6-digit code, as the reset OTP does  |
  | `ExpiresAt`      | datetime (UTC)        | Sent time + 72 hours                                 |
  | `FailedAttempts` | int                   | 5 wrong codes lock the invitation                   |
  | `SentAt`         | datetime (UTC)        | Last send                                           |
  | `SentBy`         | string                | The admin's email                                   |

  It is `IAuditable`, so the audit interceptor records it like any table.

### Admin endpoints (`[Authorize(Roles = "Admin")]`)

- **`POST /api/Staff/invite`** `{ staffEmail, staffName, roleCode }` replaces `POST /api/Staff`.
  It checks the domain rule and that the email is unused, then, in one DB transaction, creates the
  `Invited` staff row and its invitation and sends the email. If the email fails to send, the
  transaction rolls back and the admin gets an error ("The invitation email could not be sent.");
  no row exists for someone who was never told. Returns the new `StaffReadDto`.
- **`POST /api/Staff/{code}/invite/resend`** issues a new code, resets `ExpiresAt` and
  `FailedAttempts`, sets `SentAt`/`SentBy`, and emails again, under the same rollback rule. Only an
  `Invited` row can be resent (otherwise 400).
- **Revoke** is the existing `DELETE /api/Staff/{code}` (the invitation cascades).
- **`PUT /api/Staff/{code}`** refuses to move a row into or out of `Invited`; only accepting
  activates it. Name and email stay editable on an invited row; changing an invited row's email
  does not resend.
- **`StaffReadDto`** gains `invitation: { sentAt, sentBy, expiresAt, locked } | null` (null for
  every non-invited row). `locked` is `FailedAttempts >= 5`.

### Public endpoints (no auth), `StaffInvitationController`

- **`POST /api/staff-invitations/verify`** `{ email, code }` → `{ staffName, staffEmail }`. The
  sign-up page greets the invitee before they choose a password.
- **`POST /api/staff-invitations/accept`** `{ email, code, password }` checks the code again (it
  never trusts an earlier verify) and the strong-password rule, then sets the password, marks the
  row `Active` with `MustChangePassword = false`, deletes the invitation and returns 200.
- **One generic error.** An unknown email, a wrong code, an expired invitation and a locked one all
  return the same 400 ("This invitation is invalid or has expired."), so neither endpoint reveals
  which emails exist. The response carries a code (`invitation_invalid`) the web uses to show the
  "ask an admin to resend" hint. Every wrong code, on either endpoint, increments `FailedAttempts`.
  A weak password on accept is a separate 400 and does not count as an attempt.

### The email

`EmailTemplateService.StaffInvitation(staffName, code, link, expiresAt)`: a greeting by name, a
button to `<web origin>/accept-invite?email=…&code=…`, the code printed as text, and the expiry time
(Malaysia time). The web origin comes from `WebPortalSettings.BaseUrl` and its URL helper, which
already build portal links. Subject: "You're invited to Cloud Verification".

### Closing gaps

- **Forgot password ignores `Invited` rows.** Otherwise a reset would let an invitee set a password
  and skip the invitation. `PasswordResetService` resolves, names and updates only non-invited
  staff, so forgot-password for an invited email silently does nothing, as for an unknown email.
- **Sign-in rejects `Invited`** the same way it already rejects every non-Active status, and never
  reads a null password hash.
- **Preprod has no SMTP settings yet**, so invitations cannot be sent there until the app pool has
  them (docs/deployment-iis.md lists the settings). Inviting then fails cleanly with the error above.

### Web

**Invite staff (replaces New staff).** The `staff-new-page` tab becomes "Invite staff": name and
email (staff-domain rule); the role is the fixed staff role, as today. Submitting calls
`POST /Staff/invite`, shows "Invitation sent to ‹email›" and opens the new record's tab, as create
does today. The sidebar entry, page title and the list's button read "Invite staff"; `paths.*` keep
their values.

**List and cards.** `Invited` gets its own status badge; an invitation that is expired or locked
shows "Invitation expired" instead. The list's Status filter gains `Invited`. The record's status
select never offers it (`STAFF_STATUSES` stays the three hand-set statuses).

**Record page of an invited row.** The status section is replaced by an invitation panel: sent at,
sent by, "Expires ‹time›" or "Expired" (or "Locked after too many wrong codes"), with **Resend
invitation** and **Revoke invitation**. Revoke confirms through `useConfirm`, deletes the row and
closes the tab. The name and email stay editable. Once accepted, the page is the normal one.

**Public `/accept-invite` route.** In `AuthLayout`, like forgot-password, outside the workspace.

1. **Check the code:** email and code fields, filled from the link's query. When both come from the
   link the page verifies at once. The query is removed from the address bar after it is read
   (`history.replaceState`), so the code does not stay in history.
2. **Set a password:** "Welcome, ‹name›", new password and confirmation, with `PasswordChecklist`.
3. **Done:** goes to sign-in with the email filled in and a success toast. No automatic sign-in;
   auth stays unchanged.

Any failure shows the generic message; on `invitation_invalid` it adds "Ask an admin to resend your
invitation." The page has one `h1`, labelled fields and full keyboard use.

**Plumbing.** `pnpm api:pull` and `pnpm codegen:api` once the API lands (commit `openapi/` and
`src/api/generated` together). MSW handlers for invite, resend, verify and accept, with fixtures
holding an invited, an expired and a locked staff member. English keys for all new text.

## Testing

**API (xUnit, `tests/CloudVerification.Api.Tests`).**

- G1: `EmailDomainRules` and `PasswordRules` cases (case, whitespace, subdomains, each missing
  character class, length 7 and 8); staff create and email change reject a wrong domain; a legacy
  staff row can still be renamed; a company and a user may use `greenstem.com.my`; change and reset
  reject a weak staff password and accept a weak company one.
- G2: invite creates an `Invited` row and an invitation; a failed send leaves nothing; resend
  replaces the code and resets attempts; verify and accept with a wrong, expired or locked code all
  give the same 400; the fifth wrong code locks; accept activates and deletes the invitation;
  forgot-password does nothing for an invited email; sign-in refuses an invited row; update cannot
  set or clear `Invited`.

**Web (Vitest).**

- G1: `isStaffEmail`; the staff schemas; `strongPasswordSchema`;
  `PasswordChecklist` ticks; change-password and forgot-password pick the strong rule for staff
  only; the record page has no Password section.
- G2: the invite form; the badges and filter; the invitation panel (resend, revoke with confirm);
  both steps of `/accept-invite`, the link pre-fill and auto-verify, and the generic error with the
  hint.

**E2E (Playwright, against MSW).** Invite → accept from the link → sign in; axe on `/accept-invite`.

## Out of scope

- Strong passwords for companies and mobile users.
- Sending invitations in bulk, and inviting companies or users.
- Cleaning up expired invitations automatically: they stay until resent or revoked.
- Configuring SMTP on preprod (a deployment step, noted above).

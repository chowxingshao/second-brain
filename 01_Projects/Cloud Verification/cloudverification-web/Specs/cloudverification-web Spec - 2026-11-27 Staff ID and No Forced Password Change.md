---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/d94db7d01ce8627e1def1cb7fbc806e5e13dec5f/docs/superpowers/specs/2026-11-27-staff-id-and-no-forced-password-change-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-27-staff-id-and-no-forced-password-change-design.md](https://github.com/greenstem-web/cloudverification-web/blob/d94db7d01ce8627e1def1cb7fbc806e5e13dec5f/docs/superpowers/specs/2026-11-27-staff-id-and-no-forced-password-change-design.md) at `d94db7d`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Staff id and no forced password change: design

Sub-project L of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). It touches
both repositories: the API (`cloudverification-api`, branch `development`) and the web
(`cloudverification-web`, branch `rebuild`). It builds on G (staff rules and invitations,
`specs/2026-11-26-staff-rules-and-invitations-design.md`) and ships in the same paired deploy.

## Goal

The user asked, after G2 shipped locally:

1. Remove `mustChangePassword` entirely.
2. Staff are no longer keyed by `StaffCode` from the `Seq_STAFF` sequence (`STAFF-n`). They get a
   `StaffId`, a GUID.

## Why the flag can go

After G1 and G2 nothing sets `mustChangePassword` except the Platform Admin seeder: invited staff
choose their own password, admins never set another staff member's password (G1), and
`POST /api/Staff` is gone (G2). The seeder's case (a first password held in server configuration)
is handled better by seeding an invitation, so no password ever sits in configuration.

## Decisions (brainstorm, 2026-11-27)

- **The first admin is seeded as an invitation.** Configuration holds only `PlatformAdmin:Email`
  (and optional `PlatformAdmin:Name`); `PlatformAdmin:Password` is ignored, with a warning.
- **Only Staff moves to a GUID.** User, Company, Device, subscriptions, user-company links, sessions
  and Application keep their sequence codes: the mobile app and the companies' data depend on them.
  (The old `CodeGeneratorService` was already removed; nothing else uses it.)
- **One in-place migration.** Existing rows get new GUIDs and every column that refers to staff is
  switched in the same migration. Rejected: keeping `StaffCode` beside the new id as a read-only
  column (it keeps the sequence code the user wants gone).
- **Old audit history follows the staff row.** `AuditLog.RecordKey` for the `Staff` table is
  rewritten to the new id, a one-time exception to "audit rows are never updated".
- **The GUID is never shown in the web.** Tabs, lists and the notification sheet show names.

## 1. Data model and migration (API)

### `Staff`

- New primary key `StaffId uniqueidentifier`. EF generates it in the app (its default sequential
  GUID generator for SQL Server keeps the clustered index ordered); no database default, no sequence.
- Removed: `StaffCode`, its default constraint `DF_Staff_StaffCode`, the sequence `Seq_STAFF`, and
  the column `MustChangePassword`.

### Columns that refer to staff

Switched in the same migration, each mapped old code → new id through a join on `Staff` before
`StaffCode` is dropped:

| Table.column | Before | After |
| --- | --- | --- |
| `StaffInvitation.StaffCode` (FK, one-to-one) | varchar | `StaffId uniqueidentifier`, FK to `Staff` (cascade as today) |
| `WebSession.StaffCode` | varchar | `StaffId uniqueidentifier` (nullable, as today); signed-in staff stay signed in |
| `PushDelivery.StaffCode` (send history) | varchar | `StaffId uniqueidentifier` (nullable, no FK, as today) |
| `InboxItem.RecipientCode` where `RecipientKind = Staff` | `STAFF-3` | the id as text; the column stays a string (company codes share it) |
| `AuditLog.RecordKey` where the table is `Staff` or `StaffInvitation` (keyed by the staff member too) | `STAFF-3` | the id as text |

**Text form of the id:** lowercase `D` format (`3f2b6c1e-…`), what .NET's `Guid.ToString()` writes.
The migration writes `LOWER(CONVERT(varchar(36), StaffId))`, because SQL Server's own conversion is
uppercase; the API tests assert the code writes the same form.

Rows that point at a staff code with no staff row (history of deleted staff) keep their old text in
`InboxItem`/`AuditLog`, and get a null `StaffId` in `PushDelivery`.

**Idempotent script.** The pipeline applies migrations as one idempotent script in one transaction
(`docs/deployment-iis.md`, step 8). The migration's data SQL goes through `migrationBuilder.Sql`
in `EXEC(N'…')` form, so a statement that refers to a column added earlier in the same script still
compiles.

**`Down`** is lossy: it rebuilds `StaffCode` as `STAFF-1…n` in `CreatedDateTime` order, recreates
`Seq_STAFF` (starting after the highest number) and `DF_Staff_StaffCode`, restores
`MustChangePassword` (false), and maps every column above back.

**`Scripts/Sql/001_CreateCodeSequences.sql`** loses its `Seq_STAFF` block, so a fresh database
never recreates the sequence. A new read-only report, **`Scripts/Sql/005_CheckStaffIds.sql`**,
counts staff and every reference that matches no staff row (invitations, web sessions, push
deliveries, staff inbox items, Staff audit rows), for the rehearsal and for each server after it
migrates.

## 2. API behaviour

### No `mustChangePassword`

- Not checked in the three sign-in paths (`WebAuthService`, `WebsiteAuthenticationService`,
  `StaffAuthenticationService`), in `WebAuthService`'s refresh, or in `AccessValidationService` (the
  403 "Password change required" goes).
- Removed from `StaffReadDto`, `WebMeDto`, `WebAuthResponseDto`, `WebsiteLoginResponseDto` and
  `StaffLoginResponseDto`, and from `PasswordResetService`, `StaffInvitationService` and the seeder.
- `POST /api/auth/change-password` stays: the web's Account page changes your own password with it.

### The first-admin seeder

`PlatformAdminSeeder` runs at startup when **no staff row is `Active`**:

| State | What it does |
| --- | --- |
| No row has `PlatformAdmin:Email` | Creates an `Invited` Admin row and its invitation: the same code, hash and 72-hour lifetime as `POST /api/Staff/invite` |
| That row exists and is `Invited` | Issues a fresh code, as Resend does (so an expired first invitation is renewed by recycling the app pool) |
| That row exists with any other status | Logs a warning; changes nothing |
| `PlatformAdmin:Email` unset | Logs a warning (as today); changes nothing |

It emails the invitation. If the email fails (SMTP not set up yet), it **keeps the row and logs the
code once at Warning**, unlike an admin's invite, which rolls back. The code is single-use, locks
after 5 wrong tries and expires in 72 hours. The invitation's `SentBy` is `system (startup)`. If
`PlatformAdmin:Password` is set, it logs a warning that the setting is ignored. The invitation
logic is shared with `StaffInvitationService` rather than copied; the seeder runs outside a
request, so it does not depend on `ICurrentActor`.

### `StaffId` in contracts

- Routes: `GET`, `PUT` and `DELETE /api/Staff/{id:guid}`, `POST /api/Staff/{id:guid}/invite/resend`.
  An id that is not a GUID gets 404 from the route constraint.
- JWT claims: `StaffCode` → `StaffId`, `ActingStaffCode` → `ActingStaffId`;
  `IPrincipalClaimsService.TryGetStaffId` returns `Guid?`. A token issued before the deploy fails
  once and the web refreshes it (the session now holds `StaffId`).
- DTOs: `StaffReadDto.staffId`, `WebMeDto.staffId`, `PushDeliveryReadDto.staffId` plus a new
  `staffName` (null when that staff member was deleted).
- The notification history filter `StaffCode` → `StaffId`; the log property `StaffCode` → `StaffId`;
  inbox recipients for staff use the id's text form.
- The staff list search covers name, email and role (no code).
- `CHANGELOG.md` gets a dated section (with the migration under Database, "back up first"); the
  API's `CLAUDE.md` (access validation, Platform Admin) is updated; the Swagger snapshot is
  refreshed.

## 3. Web

- `pnpm api:pull` then `pnpm codegen:api`; `openapi/` and `src/api/generated` committed together.
- **Staff screens.** The `Staff` type: `staffCode` → `staffId`, no `mustChangePassword`. Route
  `/admin/staff/:staffId`, `paths.admin.staffMember(id)`; table links, row ids and card keys use the
  id. The record tab is titled with the staff name once loaded (`useTabTitle`, already there); until
  then the route's title is a translated "Staff member", never the id. The "Password state" column
  and the badge on the cards and the record page go, with their locale keys. `useIsSelf` compares
  `user.staffId`; record history uses `recordKey={member.staffId}`; the invitation panel's Resend
  and Revoke use the id.
- **Sign-in.** `login.tsx` loses its "change" step. `PASSWORD_CHANGE_REQUIRED`,
  `isPasswordChangeRequired`, their branch in the token strategy and their error locale key go.
  `web-auth-schemas`: no `mustChangePassword` in `me` or the login response; `staffCode` →
  `staffId`. The session key becomes `staff:<staffId>`, so tabs persisted before the deploy are not
  restored (no dead `/admin/staff/STAFF-3` tabs). The Account page's change-password form stays.
- **Notification history.** The delivery sheet shows `staffName`, or "Deleted staff member" when it
  is null, instead of the code.
- **Mocks.** Staff fixtures get fixed literal GUIDs instead of `STF-000n`; new mock rows use
  `crypto.randomUUID()`; handlers find by id; search drops the code. The `newstaff@…` demo account
  goes (fixtures, `e2e/fixtures.ts`, the demo table in `docs/auth.md`); the mock login no longer
  returns `{ mustChangePassword: true }`.
- **E2E.** `auth.spec.ts` drops "an account flagged for a new password sets one first";
  `staff.spec.ts`, `a11y.spec.ts` and `shell.spec.ts` stop using `STF-000n` URLs and text (navigate
  from the list or use the fixture ids; assert on names).
- **Docs.** `docs/auth.md` (sign-in steps, demo accounts) and the roadmap.

## 4. Testing and deployment

### API tests

- Existing tests move to `StaffId`; the forced-change tests go
  (`Staff_who_must_change_password_gets_no_session`, the flag in `PasswordRoleResolutionTests` and
  `Seed.StaffAsync`).
- New:
  - a staff route with a non-GUID id is 404;
  - web sign-in and refresh tokens carry `StaffId`; acting-as tokens carry `ActingStaffId`;
  - staff inbox items and the `Staff` audit `RecordKey` are the lowercase `D` text form;
  - `PushDeliveryReadDto` carries `staffName`;
  - the seeder: empty table → `Invited` Admin and an email; email fails → row kept, code logged;
    existing `Invited` row → fresh code; an `Active` staff row → nothing; `PlatformAdmin:Password`
    set → warning.
- `dotnet ef migrations has-pending-model-changes` reports no changes.

### Migration rehearsal

The test database comes from `EnsureCreated`, not migrations, so the data mapping is rehearsed by
hand:

1. Copy the dev database to a local rehearsal database.
2. Generate the idempotent script (as the pipeline does) and run it with
   `.github/deploy/Invoke-MigrationScript.ps1`, in one transaction.
3. Run `005_CheckStaffIds.sql`: the dangling-reference counts are 0, apart from audit and push
   history of deleted staff.
4. Sign in through the API as a dev staff account and open your own record.
5. Run `Down` on the copy to `AddStaffInvitations`, check it, then `Up` again.

### Web checks

`pnpm lint`, `typecheck`, `test`, `build` and `test:e2e`; the `web-mocks` preview in light and dark:
staff list, record tab title, invitation panel, notification sheet, sign-in without the change step.

### Deployment

- Nothing is pushed without the user's word. L joins G and K in the paired API + web deploy.
- Back up first (the migration is listed under Database in `CHANGELOG.md`).
- Remove `PlatformAdmin__Password` from the preprod and production app pools if it is set.
- The migration runs on preprod first (pipeline); run `005_CheckStaffIds.sql` there afterwards.
- Signed-in users stay signed in: their access token fails once, the refresh issues one with
  `StaffId`.

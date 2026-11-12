---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Identity

Identity owns the `User` aggregate: who each employee is, their role, department, office, status and personal details, plus self-service profile edits and the Super-Admin user console. Every other module reads people through its `IUserDirectory` port instead of touching the user table. Since 2026-09-10 the same project also hosts [[GMA Module - Auth]] (login, sessions, OTP), but the two keep separate schemas.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA - Auth and Security]] · [[GMA Module - Auth]] · [[GMA Module - Department]] · [[GMA Module - Profile]] · [[GMA Module - Media]] · [[GMA Module - Notifications]] · [[GMA Module - Calendar]] · [[GMA Module - Office Location]] · [[GMA Module - Leave]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Slice (`Features/`) |
| --- | --- | --- |
| Read my profile | Signed-in user | `Me` (`GET /auth/me`) |
| Edit my own personal info (name, NRIC, birthday, contact, TIN, EPF) | Signed-in user | `EditUserProfile` (`PUT /auth/me`) |
| Change my password (current + new) | Signed-in user | `ChangePassword` |
| Set or remove my profile picture | Signed-in user | `SetProfilePicture`, `ClearProfilePicture` |
| Read and save my UI preferences (synced across devices) | Signed-in user | `UserPreferences` |
| List and search users (people pickers, colleague profiles, admin console) | Any signed-in user, with redaction | `ListUsers` |
| Provision a user and email an activation OTP | Super-Admin | `CreateUser` |
| Re-send the activation invite | Super-Admin | `ReinviteUser` |
| Edit another user's whole account | Super-Admin | `EditUser` |
| Change role, status, department or office one field at a time | Super-Admin | `SetUserRole`, `SetUserStatus`, `SetUserDepartment`, `SetUserOfficeLocation` |
| Publish employee birthdays to the calendar | System | `BirthdayCalendarSource` |
| Resolve names, avatars, departments and role members for other modules | System | `UserDirectory` (implements `IUserDirectory`) |

Login, refresh, logout, activation, password reset and email change are in [[GMA Module - Auth]].

## Domain rules

### Roles and status

- `UserRole`: `User`, `Admin`, `SuperAdmin`. In claims and policies they become `User`, `Admin`, `Super-Admin` (`ToClaim`). The API returns the enum form (`SuperAdmin`) on the users list and the claim form (`Super-Admin`) on `/auth/me`; clients must accept both.
- `UserStatus`: `Invited` → `Active` → `Disabled`, and an admin can re-enable. A user cannot sign in while `Invited` or `Disabled`.
- Only activation moves an account out of `Invited` (since 2026-11-10; see [[GMA Module - Auth]]).
- There is no "Head of Department" role. Older notes and the mobile `CLAUDE.md` mention one; the code has only the three roles above.

### Admin guards

- There must always be at least one active Super-Admin. Demoting or disabling the last one fails with `409 User.LastSuperAdmin` (role change, status change, and `EditUser`).
- A Super-Admin cannot disable their own account (`409 User.CannotDisableSelf`).
- Email must be unique (`409 Auth.EmailInUse`). Emails are stored trimmed and lower-cased.
- Department and office ids are validated through ports (`400 Department.NotFound`, `400 OfficeLocation.NotFound`).
- Re-invite works only while the account is `Invited` (`409 User.NotInvited`). It issues a fresh 7-day code and the previous code stops working.

### Session side-effects

- Disabling a user revokes all tokens, clears all device tokens and pushes a sign-out.
- A role or department change ends the user's sessions, because both are baked into the access token. An office change does not, because office is not in the token.
- Changing your own password ends all your sessions and sends a confirmation email.

### Two edit endpoints, on purpose

- `PUT /auth/me` (`EditUserProfile`) is self-service. It edits only the caller's personal fields. NRIC and contact number are required here.
- `PUT /users/{id}` (`EditUser`) is Super-Admin. It edits email, display name, role, department, office and personal fields of any user. Personal fields are optional because the target may not have activated yet. Passing `null` for department, office or a personal field **clears** it.
- Account status and leave entitlements are deliberately not part of `EditUser`. The client calls `SetUserStatus` and the Leave module's `SetUserEntitlement` separately.

### Validation limits

- Display name required, at most 200 characters.
- NRIC at most 20; contact number, TIN and EPF at most 32 each.
- New password at least 8 characters.
- Preferences blob at most 8,000 characters. The server stores it verbatim; the web app owns its schema.
- Profile picture: images only, at most 5 MB (Media category `Avatar`). A new picture replaces the old object in place (`UploadOrReplaceAsync`).

### Privacy

- `GET /users` has no admin policy because it backs people pickers and colleague profiles. Since 2026-08-19 it **redacts** `nricNumber`, `tinNumber`, `epfNumber` and `birthday` (all `null`) unless the caller is Admin or Super-Admin. A user's own copy comes from `GET /auth/me` unredacted.
- `mobileApp` (platform, version, build, last reported) is filled only for a Super-Admin caller.
- Birthdays still reach everyone through the calendar's `birthday` source, which is deliberate.

### Birthdays on the calendar

- `BirthdayCalendarSource` implements `ICalendarEventSource` with source key `birthday`. It moved into Identity on 2026-10-30 so the Calendar module stays a pure aggregator.
- 29 February birthdays show on 28 February in non-leap years.

## API

Two route groups. All require a bearer token.

**Self-service** (base `/api/v1/auth`):

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/auth/me` | Signed-in | Own profile as a full, unredacted `UserSummary` |
| PUT | `/auth/me` | Signed-in | Update own personal info; returns the refreshed profile |
| POST | `/auth/change-password` | Signed-in | `{ currentPassword, newPassword }`; `400 Auth.WrongCurrentPassword` |
| PUT | `/auth/me/profile-picture` | Signed-in | Multipart field `file`; uploads and sets in one call, returns `MediaInfo` |
| DELETE | `/auth/me/profile-picture` | Signed-in | Remove the avatar |
| GET | `/auth/me/preferences` | Signed-in | Read the preferences JSON blob |
| PUT | `/auth/me/preferences` | Signed-in | `{ preferences }`, a JSON string |

**Users** (base `/api/v1/users`):

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/users` | Any signed-in user (redacted for non-admins) | Search, filter, sort, cursor or offset paging over users |
| POST | `/users` | Super-Admin (`Identity.ManageUsers`) | `{ email, displayName, role, departmentId?, officeLocationId? }`; creates an `Invited` account and emails the OTP. `201 { id }` |
| PUT | `/users/{id}` | Super-Admin | Edit the whole account; returns the refreshed `UserSummary` |
| POST | `/users/{id}/reinvite` | Super-Admin | Re-send the activation code |
| PUT | `/users/{id}/role` | Super-Admin | `{ role }` |
| PUT | `/users/{id}/status` | Super-Admin | `{ disabled }` |
| PUT | `/users/{id}/department` | Super-Admin | `{ departmentId }` (null clears) |
| PUT | `/users/{id}/office-location` | Super-Admin | `{ officeLocationId }` (null clears) |

`GET /users` uses the shared list query surface: `search` matches a substring of display name or email (changed from prefix match on 2026-08-04), dynamic filters such as `?role=Admin&status.neq=Disabled`, `sort`, and either `cursor`/`limit` or `page`.

Both `/auth/me` and `/users` return the same `UserSummary` record: `id`, `email`, `displayName`, `role`, `departmentId` + `departmentName`, `officeLocationId` + `officeLocationName`, `status`, `nricNumber`, `birthday`, `contactNumber`, `tinNumber`, `epfNumber`, `createdOn`, `profilePictureMediaId`, `profilePictureUrl`, and `mobileApp` (Super-Admin viewers of the list only). `RedactedFor(currentUser)` blanks the government identifiers and birthday for non-admins.

The `includeAvailability` parameter and `availability` field were removed on 2026-11-06 with the Availability module.

## Data

Schema `identity`, `IdentityDbContext`:

- `users`: the `User` aggregate. Email (normalized), display name, password hash, role, `DepartmentId`, `OfficeLocationId`, status, `ProfilePictureMediaId`, security stamp, `WebSessionId`, `MobileSessionId`, and personal fields captured at activation (`NricNumber`, `Birthday`, `ContactNumber`, `TinNumber`, `EpfNumber`, all nullable until then). Audited (`CreatedOn/By`, `ModifiedOn/By`).
- `user_preferences`: one row per user, opaque JSON blob.
- `user_mobile_apps`: one row per user with platform, app version, app build, `FirstSeenOn`, `LastReportedOn` (added 2026-11-10, migration `AddUserMobileApp`). Kept off `users` so app updates do not overwrite the audit stamp of the last real admin edit.

Department and office are references by id only. Departments live in the `department` schema ([[GMA Module - Department]]) and offices in `officelocation` ([[GMA Module - Office Location]]). Refresh tokens and OTPs live in the `auth` schema ([[GMA Module - Auth]]).

## Mobile

Slice `lib/features/identity/`. It owns user and profile **mutations**; reading the signed-in user stays in `auth`.

- **Repositories**:
  - `ProfileRepository`: self-service changes (change password, request email change, edit profile, upload profile picture).
  - `UsersRepository`: admin management (list, create, edit, set role, status, department, office). Every method is gated on `Role.canManageUsers` (Super-Admin).
- **Screens**:
  - Self-service, under `/profile/*`, pushed from [[GMA Module - Profile]]: `EditProfileScreen`, `ChangePasswordScreen`, `ChangeEmailScreen`.
  - Admin console, under `/users/*`, reached from the drawer only when `canManageUsers` is true: `UsersScreen` (cursor-paginated), `InviteUserScreen`, `EditUserScreen`.
- `EditUserScreen` shows the user's last-reported app build read-only, from `UserAccount.mobileApp`.
- `UserCard` (on the shared `AppPhotoCard`) shows name, a role · office · department chip row, email and contact number ("-" when empty).
- The invite and edit forms fill their department and office pickers from the `department` and `office_location` slices' providers, never by importing those slices' data layers.
- Profile picture upload uses `BaseApi.putMultipart` with one `file` field. On success the screen invalidates the auth controller so `/auth/me` is re-read; the avatar URL goes through `resolveMediaUrl`.
- Email change is a link flow: the app only requests it; the user opens the link outside the app.
- Gotcha: `editUser` with `null` department, office or personal fields clears them.

## Status and gaps

- **Implemented.**
- Auth was merged into this project on 2026-09-10. Departments were split out into their own module ([[GMA Module - Department]]).
- Known gap from 2026-11-10: accounts that became `Active` through the old reset path with no NRIC, birthday or contact number were not cleaned up.
- Recent changes:
  - 2026-11-10: `user_mobile_apps` table and `mobileApp` on `GET /users`.
  - 2026-11-06: `availability` removed from `GET /users`.
  - 2026-10-30: birthday calendar source moved into Identity; `IUserDirectory.GetBirthdaysAsync` removed.
  - 2026-10-22: `POST /users/{id}/reinvite`.
  - 2026-08-19: government identifiers and birthday redacted on `GET /users` for non-admins.
  - 2026-08-04: substring user search; password-changed email.
  - 2026-07: `PUT /users/{id}` admin edit.

## Open questions

- `05-api-reference.md` says every `/api/v1/users` route requires `Identity.ManageUsers`. Source and the 2026-08-19 changelog show `GET /users` is open to any signed-in user and redacts instead. The API reference is stale on this point.
- `04-modules.md` still says departments are managed inside Identity under policy `Identity.ManageDepartments` in table `identity.departments`. Source has a separate Department module with policy `Department.Manage` and table `department.departments`. The mobile docs repeat the old policy name.
- `04-modules.md` lists Identity use cases (Login, Refresh, ForgotPassword) with links to `Features/` paths that no longer exist there; they moved to `Auth/Features/` and the link reset was removed.
- `07-security-and-auth.md` says `Admin` can "approve within their department". No department scoping was found in Identity or Leave; see [[GMA Module - Leave]].
- The 2026-08-19 changelog says birthday greetings come from "the Calendar module's own source". Since 2026-10-30 that source lives in Identity. Older entry, now stale.
- `05-api-reference.md` documents `GET /auth/me` with only seven fields and `GET /users` items with seven fields. Source returns the full `UserSummary` for both. The reference undersells the shape.

## Source docs

- `gma-api/docs/04-modules.md` — Identity section (partly pre-split)
- `gma-api/docs/05-api-reference.md` — "Identity — Auth" and "Identity — Users (admin)"
- `gma-api/docs/07-security-and-auth.md` — roles, policies, claims, provisioning
- `gma-api/docs/01-overview.md` — platform module table
- `gma-api/docs/CHANGELOG.md` — entries dated 2026-11-10, 2026-11-06, 2026-10-30, 2026-10-22, 2026-09-10, 2026-08-19, 2026-08-04, 2026-07
- `gma-api/src/Modules/GMA.Modules.Identity/` — `Domain/User.cs`, `Domain/Enums.cs`, `Features/`, `UserDirectory.cs`, `BirthdayCalendarSource.cs`, `Persistence/IdentityDbContext.cs`
- `gma_mobile/docs/features/identity.md` — mobile identity slice
- `gma_mobile/docs/06-security-and-auth.md` — RBAC and the auth/identity/profile split

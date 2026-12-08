---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Identity

The `gma-mobile` side of the Identity module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Identity]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Identity]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Identity]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/identity/`. It owns user and profile **mutations**; reading the signed-in user stays in `auth`.

- **Repositories**:
  - `ProfileRepository`: self-service changes (change password, request email change, edit profile, upload profile picture).
  - `UsersRepository`: admin management (list, create, edit, set role, status, department, office). Every method is gated on `Role.canManageUsers` (Super-Admin).
- **Screens**:
  - Self-service, under `/profile/*`, pushed from [[gma-mobile Feature - Profile]]: `EditProfileScreen`, `ChangePasswordScreen`, `ChangeEmailScreen`.
  - Admin console, under `/users/*`, reached from the drawer only when `canManageUsers` is true: `UsersScreen` (cursor-paginated), `InviteUserScreen`, `EditUserScreen`.
- `EditUserScreen` shows the user's last-reported app build read-only, from `UserAccount.mobileApp`.
- `UserCard` (on the shared `AppPhotoCard`) shows name, a role · office · department chip row, email and contact number ("-" when empty).
- The invite and edit forms fill their department and office pickers from the `department` and `office_location` slices' providers, never by importing those slices' data layers.
- Profile picture upload uses `BaseApi.putMultipart` with one `file` field. On success the screen invalidates the auth controller so `/auth/me` is re-read; the avatar URL goes through `resolveMediaUrl`.
- Email change is a link flow: the app only requests it; the user opens the link outside the app.
- Gotcha: `editUser` with `null` department, office or personal fields clears them.

## Open questions

- `04-modules.md` still says departments are managed inside Identity under policy `Identity.ManageDepartments` in table `identity.departments`. Source has a separate Department module with policy `Department.Manage` and table `department.departments`. The mobile docs repeat the old policy name.

## Source docs

- [docs/features/identity.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/identity.md) — mobile identity slice
- [docs/06-security-and-auth.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/06-security-and-auth.md) — RBAC and the auth/identity/profile split

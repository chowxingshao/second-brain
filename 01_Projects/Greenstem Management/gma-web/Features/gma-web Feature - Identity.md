---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Identity

The `gma-web` side of the Identity module: the admin Users console, where managers invite people, edit accounts, enable or disable them and re-send activation invites, plus the shared user directory hooks that every colleague picker uses. What the module does, its business rules, endpoints and data are in [[gma-api Module - Identity]]. A user's own profile screens are in [[gma-web Feature - Profile]]; the read-only colleague view is [[gma-web Feature - People]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Identity]] · [[gma-mobile Feature - Identity]] · [[gma-web Feature - Department]] · [[gma-web Feature - Office Location]] · [[gma-web Feature - Leave]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/users/` (`api.ts`, `user-dialogs.tsx`, `user-picker.tsx`, `mobile-app-cell.tsx`) and the page `src/app/admin/users/page.tsx`.

### Route and who can open it

| Route | Who | Guard |
| --- | --- | --- |
| `/admin/users` | Admin and Super-Admin | `AdminGate` → `canAccessAdminRoute`, from the nav item's `minRole: 'Admin'` in `nav-config.ts` |

- The page checks no role itself, except one thing: the **Mobile app** column shows only when `useCurrentUser().role === 'Super-Admin'`, because the API returns `mobileApp` to Super-Admins only.
- The API side is stricter than the guard. See Open questions.

### Users page

- Filters: free-text search over name and email (350 ms debounce, server-side `search`), role and status selects. The role filter sends the write spelling (`User`, `Admin`, `SuperAdmin`; see [[gma-web - Auth and Session#Roles in the UI]]).
- Table: person (a `PersonLink`, so the name opens the peek from [[gma-web Feature - People]]), role badge, status badge, department, the Mobile app cell, actions. "Load more" pages through the cursor.
- Row actions:
  - **Edit** opens `EditUserDialog`.
  - **Resend invite** appears on `Invited` rows (`POST /users/{id}/reinvite`) and shows a success banner naming the user.
  - **Disable** or **Enable** appears on every other row (`PUT /users/{id}/status` with `{ disabled }`). There is no confirmation.
- **Invite user** opens `InviteUserDialog`.

### Dialogs

- **`InviteUserDialog`**: email, display name, role, department, office, and optional leave days per type for each of `CONFIGURABLE_LEAVE_TYPES`.
  - `POST /users` has no entitlement field, so after it succeeds each non-zero entitlement is written with `PUT /leave/users/{id}/entitlements` ([[gma-web Feature - Leave]]).
  - Each entitlement write is isolated. If some fail, the invite still stands, the dialog stays open and a warning names the failed types and points to Admin → Leave.
- **`EditUserDialog`**: email, display name, role, department, office, and the personal fields (NRIC, birthday, contact, TIN, EPF), in one `PUT /users/{id}`.
  - The form prefills from the list row. The personal fields are non-null only for managers; the API redacts them for everyone else, which is why the type comments forbid reusing them on workspace screens.
  - Blank fields are sent as absent, which the API treats as clearing them.
  - A warning appears when the role or department changed, because the API ends the user's sessions on either.
  - Field errors map from PascalCase validation keys (`Email`, `DisplayName`, `Nric` and so on); other errors, such as the last-Super-Admin guard, show as one alert.
  - Status and leave entitlements are not in this dialog, matching the API's split.
- **`ChangeRoleDialog`** and `useSetUserRole` still exist but nothing imports them. `EditUserDialog` replaced them.

### Mobile app column

`mobile-app-cell.tsx` shows platform, version and build from `UserSummary.mobileApp`, with a badge from `GET /app/version-policy?platform=` for `Android` and `Ios` (`useAppVersionPolicies`, 5-minute `staleTime`):

| Build | Badge |
| --- | --- |
| Below `minimumBuild` | Update required |
| Below `latestBuild` | Outdated |
| Otherwise | Latest |

The comparison uses the build number, never the version string. Someone who has never used the mobile app shows "—".

### Data hooks and query keys

All in `api.ts`. Base key `['users']`; every mutation invalidates it, and invite also invalidates `['leave']`.

| Hook | Notes |
| --- | --- |
| `useUsers(filters)` | Infinite, cursor pages of `GET /users`; key adds role, status, search and `departmentId` |
| `useAllUsers()` | Drains every **Active** user at `limit=100` into one entry (key `['users','all-active']`, 5-minute `staleTime`, capped at 20 pages). Backs every colleague picker |
| `useInviteUser`, `useEditUser`, `useSetUserStatus`, `useReinviteUser` | As above. Re-invite does not invalidate, since only the emailed code changes |
| `useSetUserRole` | Unused |

`UserRow` extends `UserSummary` with `officeLocationId`, the personal fields and `mobileApp`. The list returns `nricNumber`, `tinNumber` and `epfNumber`, while the edit request takes `nric`, `tin` and `epf`.

### `UserPicker`

A shared single-colleague picker (`user-picker.tsx`), used on tickets, attendance, work schedules and notification targeting, among others.

- The panel opens on the full roster with a search box; filtering runs in memory over `useAllUsers()`, so search covers everyone.
- `departmentId` floats that department's people to the top under a heading; `scope="department-only"` restricts to it. `excludeIds` hides people already chosen.
- `groupForPicker` is the pure grouping function, checked by the repo's `verify:userpicker` script.

### Gotchas

- **No page-level 403 handling.** A failed save shows the API's message in the dialog; nothing tells an Admin the whole console is read-only to them.
- **Disabled and invited people have no profile page.** The `PersonLink` in the table leads to a peek that only knows Active users ([[gma-web Feature - People]]).

## Open questions

- **Possible issue:** `/admin/users` is `minRole: 'Admin'` in `nav-config.ts` and shows Invite, Edit, Resend invite and Disable, but `IdentityPolicies.ManageUsers` is Super-Admin only (`GMA.Modules.Identity/IdentityModule.cs:79`) and `CreateUser`, `EditUser`, `ReinviteUser`, `SetUserStatus`, `SetUserRole`, `SetUserDepartment` and `SetUserOfficeLocation` all require it, as [[gma-api Module - Identity]] lists. Every write returns 403 for an Admin. Two other pieces of the web already treat the page as Super-Admin only: the admin-orientation tour step for Users carries `minRole: 'Super-Admin'` and its text says "Super-Admin only", and [[gma-mobile Feature - Identity]] gates the same console on `Role.canManageUsers` (Super-Admin). The fix is probably `minRole: 'Super-Admin'` on the nav item, or a read-only view for Admins. The empty office picker for Admins in [[gma-web Feature - Office Location]] is a symptom of the same mismatch.

## Source docs

- [src/features/users/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/users/api.ts) - types, hooks, query keys
- [src/features/users/user-dialogs.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/users/user-dialogs.tsx) - invite, edit and the unused role dialog
- [src/features/users/user-picker.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/users/user-picker.tsx) - shared colleague picker
- [src/features/users/mobile-app-cell.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/users/mobile-app-cell.tsx) - build status badge
- [src/app/admin/users/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/users/page.tsx) - the Users page
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - `minRole` table and route guard helpers
- [src/features/walkthrough/tours/admin-orientation.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/admin-orientation.ts) - the tour step that calls Users Super-Admin only

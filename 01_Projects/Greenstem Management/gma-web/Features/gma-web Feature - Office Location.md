---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Office Location

The `gma-web` side of the Office Location module: a Super-Admin keeps the list of offices, each with network ranges and an optional GPS geofence, which Attendance uses to decide whether a clock-in is on-site. What the module does, its business rules, endpoints and data are in [[gma-api Module - Office Location]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Office Location]] · [[gma-mobile Feature - Office Location]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Attendance]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/office-locations/api.ts` and `src/app/admin/office-locations/page.tsx`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/admin/office-locations` | Super-Admin only | `AdminGate` → `canAccessAdminRoute`; the nav item has `minRole: 'Super-Admin'`. Matches `OfficeLocation.Manage` in [[gma-api Module - Office Location]] |

### Page

- **Table** (`GET /locations`): name, network CIDRs (truncated), geofence as "lat, lng (radius m)" or a dash, Active yes or no, edit and delete. Delete runs straight from the row button with no confirm; errors show under the table.
- **LocationDialog**: name (required), network CIDRs as a comma-separated string, latitude, longitude and radius as free text parsed to numbers (blank becomes null), and an Active checkbox **on edit only**. A new location is created without sending `isActive`, so the API's default applies.
- The form does no range or format check. A bad CIDR, an out-of-range coordinate or a half-filled geofence goes to the API; [[gma-api Module - Office Location]] says unparseable entries are skipped silently and that the validators require a non-empty CIDR list.

### Data hooks and query keys

Key `['office-locations']`: `useOfficeLocations` (`GET /locations`), create (`POST`), update (`PUT /locations/{id}`), delete. Mutations invalidate the key. The invite and edit user dialogs read the same hook for their office picker ([[gma-web Feature - Identity]]).

## Open questions

- **Possible issue:** nav-versus-API mismatch on user management, owned by [[gma-web Feature - Identity]]. `/admin/users` is `minRole: 'Admin'` and shows Invite and Edit, but `IdentityPolicies.ManageUsers` is Super-Admin only and `CreateUser`, `EditUser` and `SetUserOfficeLocation` all require it, so every save returns 403 for an Admin. The office picker in those dialogs calls `GET /locations` (also Super-Admin), so it is empty for an Admin (`offices ?? []`, no message); that is a symptom of the same mismatch, not a separate bug. [[gma-api Module - Office Location]] raises the risk only as hypothetical.
- [[gma-api Module - Office Location]] and [[gma-mobile Feature - Office Location]] ask whether the geofence is a gate or advisory, and whether a user's assigned office should matter at clock-in. The web page does not explain either to the admin: it offers CIDRs and a geofence with no hint of how they combine.
- The web has no map picker or "use my location" helper; coordinates are typed by hand.

## Source docs

- [src/features/office-locations/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/office-locations/api.ts) - type, hooks, query key
- [src/app/admin/office-locations/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/office-locations/page.tsx) - table and dialog
- [src/features/users/user-dialogs.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/users/user-dialogs.tsx) - the office picker that reads the list
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - route role guard

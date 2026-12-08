---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Office Location

The `gma-mobile` side of the Office Location module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Office Location]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Office Location]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Office Location]]

Last checked against source: 2026-11-12

## Implementation

Feature slice `lib/features/office_location`.

- **Screens**: `OfficeLocationsScreen` (list and delete) and `OfficeLocationFormScreen` (create/edit, with latitude, longitude and radius fields for the geofence).
- **Entry point**: the "Office Locations" drawer item, shown only when `Role.canManageAttendance` is true (Super-Admin). The screen itself does no further role check.
- **Data flow**: the `officeLocations` Riverpod provider loads the whole list; create, update and delete call the repository and then invalidate the provider.
- **Cross-feature use**: Identity's `InviteUserScreen` and `EditUserScreen` read `officeLocationsProvider` to fill an office picker. The mobile Attendance feature never calls this module; the check happens server-side.
- **Naming leftover**: several localisation keys still start with `attendanceLocation*` from before the split.
- **Offline/caching**: none.

## Open questions

- **Gate or advisory?** Four sources disagree on the geofence's role:
  - The mobile `office_location.md` says the same.
- **Assigned office unused.** The mobile doc says the backend resolves the caller's assigned office at clock-in. The resolver ignores assignment and checks all active offices. Is per-user office assignment intended to restrict where someone may clock in?
- **List is admin-only.** Identity's invite and edit screens read the office list; that works because only Super-Admins use those screens. If an Admin role ever gets user management, `GET /locations` would return 403 for them.

## Source docs

- [docs/features/office_location.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/office_location.md) — mobile slice and screens

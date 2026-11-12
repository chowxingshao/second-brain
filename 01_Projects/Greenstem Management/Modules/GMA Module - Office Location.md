---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Office Location

Office Location stores the company's offices: for each one, a list of office network ranges and an optional GPS geofence (centre point and radius). Super-Admins manage the list. Attendance uses it at clock-in to decide whether an employee is on-site or off-site; Identity uses it to assign an office to a user.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Attendance]] · [[GMA Module - Identity]] · [[GMA - Auth and Security]]

Last checked against source: 2026-11-12

## What it does

| Use case | Slice (`Features/`) | Who |
| --- | --- | --- |
| List office locations | `ListOfficeLocations` | Super-Admin |
| Create an office location | `CreateOfficeLocation` | Super-Admin |
| Update a location (including switching it on or off) | `UpdateOfficeLocation` | Super-Admin |
| Delete a location | `DeleteOfficeLocation` | Super-Admin |

Two port implementations let other modules use the data without referencing this module:

- `OfficeNetworkResolver` implements `IOfficeNetworkResolver`. Attendance calls it at clock-in. It reports two independent facts: whether the client IP is in any active office's network list, and whether the GPS fix is inside any active office's geofence. It also returns the nearest geofenced office's distance and radius. It reports signals only; Attendance owns the on-site policy.
- `OfficeLocationDirectory` implements `IOfficeLocationDirectory`. Identity uses it to validate an office when assigning one to a user (the office must be active) and to resolve office names (works for inactive offices too, so an old assignment still shows its name).

The management policy is `OfficeLocation.Manage`, held by Super-Admin only.

## Domain rules

- **Fields**: `Name` (required, up to 128 characters), `NetworkCidrs` (required, up to 1,024 characters), optional `GeofenceLat`, `GeofenceLng`, `GeofenceRadiusMeters`, and `IsActive`.
- **Network list format**: comma-separated entries, each either a CIDR range or a single IP. IPv4-mapped IPv6 addresses are normalised to plain IPv4 before matching. Unparseable entries are skipped silently.
- **Only active locations count** for both the network match and the geofence check.
- **Geofence check**: when the client sends GPS and at least one active office has a complete geofence, the resolver computes the great-circle distance to each geofenced office. Inside any one radius counts. `withinGeofence` is null when there is no GPS or no office has a geofence.
- **On-site rule (owned by Attendance, current code)**: a clock-in is on-site if inside any geofence or on any office network. Otherwise it is off-site, allowed only with a reason, and the error carries the distance to the nearest office and its radius.
- **Bootstrap**: while no active location exists, Attendance does not ask for an off-site reason at all.
- **Which office matched** is stored on the session as `LocationId` (the network match only).
- **Any office, not the assigned one**: the resolver checks every active office. A user's assigned office (set in Identity) is not consulted at clock-in.

## API

Base route: `/api/v1`. Routes sit at the top level.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/locations` | Super-Admin | List all locations |
| POST | `/locations` | Super-Admin | Create: `{ name, networkCidrs, geofenceLat?, geofenceLng?, geofenceRadiusMeters? }` → `201 { id }` |
| PUT | `/locations/{id}` | Super-Admin | Update the same fields plus `isActive` |
| DELETE | `/locations/{id}` | Super-Admin | Delete; `404 Attendance.LocationNotFound` if missing |

The list returns a bare JSON array. Error codes keep the old `Attendance.` prefix from before the module split.

## Data

Schema `officelocation` (`OfficeLocationDbContext`).

- `office_locations`: `Name`, `NetworkCidrs`, `GeofenceLat`, `GeofenceLng`, `GeofenceRadiusMeters`, `IsActive`, audit columns.

Real network ranges are configuration data and are deliberately not recorded in this vault.

## Mobile

Feature slice `lib/features/office_location`.

- **Screens**: `OfficeLocationsScreen` (list and delete) and `OfficeLocationFormScreen` (create/edit, with latitude, longitude and radius fields for the geofence).
- **Entry point**: the "Office Locations" drawer item, shown only when `Role.canManageAttendance` is true (Super-Admin). The screen itself does no further role check.
- **Data flow**: the `officeLocations` Riverpod provider loads the whole list; create, update and delete call the repository and then invalidate the provider.
- **Cross-feature use**: Identity's `InviteUserScreen` and `EditUserScreen` read `officeLocationsProvider` to fill an office picker. The mobile Attendance feature never calls this module; the check happens server-side.
- **Naming leftover**: several localisation keys still start with `attendanceLocation*` from before the split.
- **Offline/caching**: none.

## Status and gaps

Implemented. Key dated changes:

- **2026-07-29**: on-site became "inside a geofence or on an office network"; the resolver checks every geofenced office, not just the first; the off-site error gained distance and radius.
- **2026-08-29**: internal port folder renamed from `OfficeLocations` to singular (no API change).

Known limitations:

- The geofence depends on the device GPS. Since 2026-11-11 Attendance discards an impossible fix (exactly `0, 0`, out of range, not finite) before the check.
- The network check depends on the client IP the API sees. Behind a reverse proxy, Attendance must be configured to trust the forwarded header or every request will look like it comes from the proxy.

## Open questions

- **Gate or advisory?** Four sources disagree on the geofence's role:
  - The `OfficeLocation` entity doc comment and `04-modules.md`/`05-api-reference.md`/`01-overview.md` say the network list is the authoritative gate and the geofence is advisory and never blocks.
  - The mobile `office_location.md` says the same.
  - The 2026-07-29 changelog, `OfficeNetworkResolver` and Attendance's `ClockIn` say inside a geofence counts as on-site on its own, and the network is the optional alternative.
  The running code follows the changelog. The other docs look stale.
- **"Network is optional" vs required field.** The changelog calls the network list optional, but both create and update validators reject an empty `networkCidrs`. A geofence-only office is not possible without a placeholder value.
- **Assigned office unused.** The mobile doc says the backend resolves the caller's assigned office at clock-in. The resolver ignores assignment and checks all active offices. Is per-user office assignment intended to restrict where someone may clock in?
- **List is admin-only.** Identity's invite and edit screens read the office list; that works because only Super-Admins use those screens. If an Admin role ever gets user management, `GET /locations` would return 403 for them.

## Source docs

- `gma-api/docs/04-modules.md` — Attendance section, office vs off-site
- `gma-api/docs/05-api-reference.md` — `/locations` routes
- `gma-api/docs/01-overview.md` — module table ("advisory geofence")
- `gma-api/docs/CHANGELOG.md` — 2026-07-29 entries on the geofence gate and distance message
- `gma-api/src/Modules/GMA.Modules.OfficeLocation/` — `Domain/OfficeLocation.cs`, `OfficeNetworkResolver.cs`, `OfficeLocationDirectory.cs`, `Features/*`, `OfficeLocationPolicies.cs`
- `gma_mobile/docs/features/office_location.md` — mobile slice and screens

---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, api, reference]
---

# cloudverification-api - API Reference

Every route in `cloudverification-api`, grouped by controller, with who can call it. 188 endpoints across 23 controllers. Swagger UI at `/swagger` is the live version of this list.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-api - Architecture]] · [[cloudverification-api - Auth and Access Control]] · [[cloudverification-api - Mobile Login Flow]] · [[cloudverification-api - Supporting Services]]

Last checked against source: 2026-11-13, from the route attributes in `Controllers/`.

## Reading this note

- Routes written `api/[controller]` take the controller's class name: `/api/Company`, `/api/UserSubscription`. Routing is case-insensitive.
- Every response uses the envelope in [[cloudverification-api - Architecture#BaseController and the response envelope]].
- **Access** column:
  - **Anonymous** - no token needed.
  - **Any token** - `[Authorize]` with no role. A token from any of the four login surfaces is accepted.
  - **Admin** - `[Authorize(Roles = "Admin")]`, a staff token.
- A mobile `User` token and a `Company` token also pass the live check in [[cloudverification-api - Auth and Access Control#Per-request access check]] before reaching any route.

## Common shapes

Most entity controllers share this set. Where a table below says "standard CRUD", it means these routes.

| Route | Purpose |
| --- | --- |
| `GET paged` | Paged list with search, filters and sort (`PagedQueryDto` in the query string) |
| `GET full-paged` | Same, returning the joined `FullDetailDto` |
| `GET` | Everything, unpaged |
| `GET {code}` | One by code, 404 if missing |
| `POST` | Create one |
| `POST multiple` | Create many |
| `PUT {code}` | Update one; only fields sent are changed |
| `PUT multiple` | Update many |
| `DELETE {code}` | Delete one |
| `DELETE multiple` | Delete many; body is a list of codes |

## Authentication

### `/api/mobile/auth` - MobileAuthenticationController

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| POST | `login` | Anonymous | Mobile login with step flags |
| POST | `refresh-token` | Anonymous (refresh token in body) | New access token |
| POST | `switch-company` | Anonymous (refresh token in body) | List companies, or switch to one |
| POST | `logout` | Anonymous (refresh token in body) | Revoke the session |
| POST | `vb6-hashing` | Any token | Compute the tenant validation hash. Parameters `CompanyCode`, `SecurityKey`, `DDNS` in the query string |

### `/api/salesmanApp/auth` - SalesmanAppAuthenticationController

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| POST | `Salesman-login` | Anonymous | Issue a 360-day token |
| POST | `Salesman-check-status` | Salesman token | `true` or `false`: may this user, company, app and device still work |

Both groups above bypass `AuthenticationMiddleware`. Detail: [[cloudverification-api - Mobile Login Flow]].

### `/api/staff/auth` and `/api/website/auth`

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/api/staff/auth/login` | Anonymous | Staff login, role `Admin` |
| POST | `/api/website/auth/login` | Anonymous | Company login, role `Company`; may return `RequiresCompanySelection` |

### `/api/auth` - AuthenticationController

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| POST | `forgot-password` | Anonymous | Email an OTP. Body: `Email`, `Role` |
| POST | `verify-otp` | Anonymous | Mark the OTP verified. Body: `Email`, `Otp` |
| POST | `reset-password` | Anonymous | Set a new password after a verified OTP |
| POST | `change-password` | Anonymous | Change password given the current one |

`Role` selects the table: `Admin` staff, `Company` company, `User` user.

## Core entities

### `/api/Application` - ApplicationController

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| GET | `paged` | **Admin** | Paged list. The only role-checked route in the API |
| GET | `` | Any token | All applications |
| GET | `{code}` | Any token | One |
| POST | `` | Any token | Create. Code is client-supplied; `APP-<n>` if omitted |
| PUT | `{code}` | Any token | Update |
| POST | `{code}/uploadApplicationIcon` | Any token | Multipart image upload |
| DELETE | `{code}` | Any token | Delete |

### `/api/Company` - CompanyController

Access: any token.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `paged`, ``, `{code}` | Lists and one by code |
| GET | `email/{email}` | Companies sharing an email |
| POST | ``, `multiple` | Create. Hashes the password, encrypts the four database fields |
| PUT | `{code}` | Update. Re-hashes and re-encrypts only what is sent. Triggers force logout on a status change away from `Active` |
| PUT | `multiple` | Update many from raw entities. No hashing, encryption or force logout |
| POST | `{code}/uploadCompanyLogo` | Multipart image upload |
| DELETE | `{code}` | Delete, then force logout |
| DELETE | `multiple` | Delete many. No force logout |
| GET | `GetCompanyFullDetailsByCode` | Full detail for the company in the caller's token |
| GET | `GetCompanyFullDetailsByCode/{companyCode}` | Full detail for any company |
| POST | `TestDbConnection` | Test a company's stored database details, or details sent in the body |

Full detail includes the company's subscriptions, devices and users with counts by status.

### `/api/CompanySubscription` - CompanySubscriptionController

Access: any token. Standard CRUD including `full-paged`.

- `POST` checks that the company and application exist.
- `PUT {code}` triggers force logout on a status change away from `Active`.
- `DELETE {code}` triggers force logout. `DELETE multiple` does not.

### `/api/User` - UserController

Access: any token. Standard CRUD including `full-paged`, plus:

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `email/{email}` | One user by email |
| POST | `{code}/uploadProfileImage` | Multipart image upload |
| GET | `{code}/subscriptions` | The user with their subscription codes under the caller's company |
| POST | `onboard` | Create or reuse user, membership and subscriptions in one call |
| DELETE | `{userCode}/company/{companyCode}` | Remove the user from a company; deletes the user if it was their last |
| PUT | `{userCode}/company/{companyCode}/subscriptions` | Replace the member's subscription set. Body: list of subscription codes |

`PUT {code}` and `DELETE {code}` trigger force logout. Onboarding is described in [[cloudverification-api - Supporting Services#User onboarding]].

### `/api/UserCompany` - UserCompanyController

Access: any token.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `paged`, `full-paged`, ``, `{code}` | Lists and one by code |
| POST | `` | Create a membership |
| PUT | `{code}` | Update; force logout if the status left `Active` |
| PUT | `{code}/status` | Change status only; 400 if unchanged |
| PUT | `{code}/isOffline` | Toggle the salesman offline flag |
| DELETE | `{code}` | Delete |

### `/api/UserSubscription` - UserSubscriptionController

Access: any token.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `paged`, `full-paged`, ``, `{code}` | Lists and one by code |
| GET | `subscription/{code}` | Assignments under one company subscription |
| POST | `` | Assign |
| PUT | `{code}` | Update |
| DELETE | `{code}` | Remove |

### `/api/Device` - DeviceController

Access: any token. Standard CRUD including `full-paged`, plus:

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `id/{deviceId}` | One by the device's own id |
| GET | `companySubscription/{companySubscriptionCode}` | Devices under one subscription |
| PUT | `{code}/status` | **Approve or deactivate a device.** 400 if unchanged. Triggers force logout when leaving `Active` |

- `POST` rejects a `DeviceId` that already exists anywhere, so the admin app cannot register one device under two subscriptions. Login can, because it writes rows directly.
- `PUT {code}` can also change `Status` but skips force logout. Use the `status` route.
- `DELETE {code}` triggers force logout. `DELETE multiple` does not.

### `/api/Staff` - StaffController

Access: any token. Standard CRUD without `full-paged`, plus `GET email/{email}`.

- `POST` rejects a duplicate email and hashes the password.
- Any valid token can create a staff account, and a staff account logs in as `Admin`.

### `/api/UserSession` - UserSessionController

Access: any token. Read-only.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `paged` | Sessions, searchable by code, email, company, application, device, revoke reason, FCM token |
| GET | `{code}` | One session |

There is no endpoint to revoke a session by hand.

## Supporting

### `/api/UserActivity` - UserActivityController

Access: any token. Reads come from log files, not the table: [[cloudverification-api - Supporting Services#Audit log viewer]].

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `paged` | Audit log summaries with filters |
| GET | `detail` | One entry by `traceId`, optional `date` |
| GET | `analytics/dashboard` | All analytics in one call |
| GET | `analytics/summary` | Totals |
| GET | `analytics/activity-over-time` | Time series |
| GET | `analytics/by-application` | Breakdown by application |
| GET | `analytics/by-company` | Breakdown by company |
| GET | `analytics/event-distribution` | Count per event type |
| GET | `analytics/peak-hours` | Activity by hour |
| GET | `analytics/top-users` | Most active users; `top` defaults to 20 |
| POST | `multiple` | Insert rows into the `UserActivity` table |
| PUT | `multiple` | Update rows from raw entities |
| DELETE | `multiple` | Delete rows by integer code |

### `/api/Report` - ReportController

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| GET | `stats` | Any token | The admin dashboard in one response |

### `/api/Notification` - NotificationController

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| POST | `send` | **Anonymous** | Push a notification to users of one company and application, chosen by email |

## Bluetooth printer

All under `/api/bluetooth-printer`. **Access: anonymous** on all six controllers, 71 endpoints. Each has `GET`, `GET {id}`, `POST`, `POST multiple`, `PUT {id}`, `PUT multiple`, `DELETE {id}`, `DELETE multiple`, plus the lookups below. Ids are strings.

| Route prefix | Extra routes |
| --- | --- |
| `document-types` | `GET headers`, `GET by-code/{typeCode}`, `GET {parentId}/details` |
| `document-fields` | `GET by-document-type/{documentTypeId}`, `GET by-field-code/{fieldCode}` |
| `font-settings` | `GET default`, `GET by-code/{fontCode}`, `GET by-family/{fontFamily}` |
| `hardware-settings` | `GET by-company/{companyCode}`, `GET default/{companyCode}`, `GET by-command/{commandStandard}`, `PATCH {id}/set-default` |
| `print-templates` | `GET by-company/{companyCode}`, `GET active/{companyCode}`, `GET by-document-type/{documentTypeId}`, `GET default`, `GET by-hardware/{hardwareSettingId}`, `PATCH {id}/toggle-active`, `PATCH {id}/set-default` |
| `print-template-elements` | `GET by-template/{templateId}`, `GET by-template/{templateId}/type/{elementType}`, `POST bulk/{templateId}` (replace all elements of a template), `DELETE by-template/{templateId}` |

## Access summary

| Access | Controllers |
| --- | --- |
| Anonymous by design | The four login controllers, `/api/auth` |
| Anonymous, probably not by design | `NotificationController`, the six Bluetooth printer controllers |
| Any token | `Application` (except `paged`), `Company`, `CompanySubscription`, `Device`, `Report`, `Staff`, `User`, `UserActivity`, `UserCompany`, `UserSession`, `UserSubscription`, and `vb6-hashing` |
| Admin only | `GET /api/Application/paged` |

The practical reading: [[cloudverification-admin]] and [[cloudverification-web]] decide what a caller sees. The API itself does not separate staff from companies from mobile users on these routes.

---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, api, notifications, email]
---

# cloudverification-api - Supporting Services

The parts of `cloudverification-api` that are not login or CRUD: push notifications, email, image upload, the audit log viewer, the dashboard report, user onboarding and the Bluetooth printer template store.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-api - Architecture]] · [[cloudverification-api - Auth and Access Control]] · [[cloudverification-api - API Reference]]

Last checked against source: 2026-11-13

## Push notifications (FCM)

**Setup**: `FirebaseInitializer.Initialize` runs once at startup and loads a service-account key from the path in `Firebase:ServiceAccountPath`. If it fails, the error is written to the console and the API starts anyway; every later send then fails at call time.

**Sending**: `FirebaseNotificationService.SendAsync(tokens, title, body, data)`.

- Drops empty tokens and tokens that do not match `^[a-zA-Z0-9_\-:]+$`, and reports them as skipped or invalid.
- Sends one multicast message with a notification (title, body) and a data map.
- Returns `NotificationResponseDto`: success and failure counts, skipped, invalid and failed tokens with reasons.
- Never throws. A transport failure comes back as `Error` with every token counted as failed.
- Logs heavily, including full failed tokens.

**Collapse tag**: `NotificationTag.Resolve` gives Android notifications a tag so repeated pushes about the same thing replace each other instead of stacking.

- An explicit `notification_tag` in the data wins.
- Otherwise, when the data has both `action` and `document_no` (or `documentNo`), the tag is `action:documentNo`.
- The resolved tag is also written back into the data as `notification_tag`.

**Who sends pushes**

| Sender | To | Content |
| --- | --- | --- |
| Force logout | The sessions being ended | `action = force_logout`, with `reason` and `source` |
| Login with `ForceLogin` | The user's other sessions | `action = force_logout` |
| New device registered | Every staff member with an FCM token | `type = device_pending_approval`, device code, id, subscription, status |
| `POST /api/Notification/send` | Chosen users | Caller-supplied title, body and data |

**Where tokens live**: a mobile session's token is on `UserSession.FcmToken`, set at login. A staff member's is on `Staff.FcmToken`, set at staff login.

### The send endpoint

`POST /api/Notification/send` lets another system push to users of one company and application. It looks built for the other Greenstem backends to notify mobile users about documents: the `document_no` tagging above points at that use. No caller is visible from this repo, so that is an inference.

Request: `CompanyCode`, `ApplicationCode`, `Title`, `Body` (all required), `Email` (one address or a comma-separated list) and/or `Emails` (a list), optional `Data`.

Behaviour:

1. Load the unrevoked sessions for that company and application.
2. Keep those whose user email is in the list and that have an FCM token.
3. Send to the distinct tokens. No tokens: a zero-count result, not an error.

Notes:

- The match on `ApplicationCode` is exact. A session opened under the parent app `WMA` is not found by a request naming a module code.
- The controller has no `[Authorize]`. Anyone who can reach the API can send.

## Email

`EmailService.SendAsync(toEmail, subject, htmlBody)` sends HTML mail through `System.Net.Mail.SmtpClient` with the settings under `SmtpSettings` (host, port 587, SSL on, username, password, from address and name). `MailKit` is referenced by the project but not used.

Templates are static methods on `EmailTemplateService` that return HTML:

| Template | Subject | Sent when | Awaited |
| --- | --- | --- | --- |
| `PasswordResetOtp` | Your Password Reset OTP | Forgot password | yes |
| `PasswordResetConfirmation` | Your Password Has Been Reset / Changed | After reset or change | no |
| `NewDeviceLogin` | New Device Registered to Your Account | A device row is created at login | no |
| `UserOnboarded` | You have been invited - Welcome aboard | A new user is onboarded | no |

"Not awaited" means `Task.Run` fire-and-forget: a failure is logged as a warning and the request still succeeds.

The onboarding email contains the password the admin typed, in plain text, and passes the company **code** where the template expects the company name.

## User onboarding

`POST /api/User/onboard`, `UserService.OnboardUserAsync`. One call that makes a person able to log in under a company.

1. **Company**: from `CompanyCode` in the body (admin app) or, when absent, from the caller's token (company portal).
2. **User**: reuse the row with that email, or create one with the given name, contact number and password. An existing user's password is left alone.
3. **Membership**: reuse it, or create it as `Active` with `DatabaseValidation` set from the company's password salt (see [[cloudverification-api - Mobile Login Flow#How the stored hash gets there]]).
4. **Subscriptions**: add any of the requested `CompanySubscriptionCode` values the member does not already hold.
5. **Email**: only for a newly created user.

Related calls:

- `PUT /api/User/{userCode}/company/{companyCode}/subscriptions` replaces the member's subscription set: removes those not in the list, adds the new ones.
- `DELETE /api/User/{userCode}/company/{companyCode}` removes the subscriptions and the membership. If the user has no company left, the user row is deleted too.
- `GET /api/User/{code}/subscriptions` returns the user with their subscription codes under the caller's company (from the token).

The requested subscription codes are not checked against the company. A code belonging to another company would be stored.

## Image upload

`ImageUploadService.UploadAsync(IFormFile)`, used by three endpoints:

| Endpoint | Saves the URL to |
| --- | --- |
| `POST /api/Company/{code}/uploadCompanyLogo` | `Company.CompanyLogo` |
| `POST /api/User/{code}/uploadProfileImage` | `User.UserProfileImage` |
| `POST /api/Application/{code}/uploadApplicationIcon` | `Application.ApplicationIcon` |

Rules:

- Multipart form with one `Image` field.
- Maximum size from `ImageUploadSettings:MaxFileSizeBytes` (5 MB as configured).
- Extension must be allowed: `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.bmp`.
- Content type, when sent, must start with `image/`. The file's bytes are not inspected.
- Stored as `<guid><ext>` under `ImageUploadSettings:DirectoryPath`, which is `wwwroot/uploads/images`.

The saved value is an absolute URL built from the incoming request's scheme and host. `UseStaticFiles` serves the file with no authentication. Because the host is baked in at upload time, URLs break if the API's public address changes.

Old files are not deleted when a new image replaces them. Four uploaded PNGs are committed to the repo under `wwwroot/uploads/images/`.

## Audit log viewer

`UserActivityController`, `/api/UserActivity`. Despite the name, its read endpoints do **not** query the `UserActivity` table. They read the request logs that other Greenstem backends write to disk.

**Source**: `AuditLog:Projects` in configuration, a list of `{ Name, Path }`. As configured there are two: `WarehouseBackend` and `SparepartsManagementBackend`. A single `AuditLog:Path` is accepted as a fallback. The paths are on the server's file system, so this API must run on the same machine as those backends, or see their log folders.

**Files**: for a path such as `logs/audit.json`, the controller reads every `audit<yyyyMMdd>.json` in that folder, and the same names inside any `.zip` archive there. A date filter selects files by the date in their name.

**Lines**: one JSON object per line with `TraceId` and `Properties.Log`, which holds `Timestamp`, `HttpMethod`, `Endpoint`, `StatusCode`, `ElapsedMs`, `RequestBody`, `ResponseBody`, `AccessToken` and `RefreshToken`. Unparseable lines are skipped.

**Enrichment**:

- The access token in each line is decoded (not verified) to get user code, email, company, application, session and device.
- The request body is searched for the same fields, which fills them in for login requests that carry no token.
- Each entry is classified: `Login`, `Logout` or `TokenRefresh` by endpoint name, otherwise `Read` for GET, `Write` for POST and PUT, `Delete` for DELETE, else `Other`.
- Bodies are sanitised before they are returned or searched: values of `password`, `fcmtoken`, `refreshtoken`, `token` and `secret` are masked.

**Endpoints**

| Route | Returns |
| --- | --- |
| `GET paged` | Summary rows, filterable by date range, project, user, company, application, method, status code, event type, endpoint, device, free text and text inside the request body. Page size capped at 500 |
| `GET detail?traceId=&date=` | One entry with full sanitised bodies, joined to user, company, device and subscription names. Without `date` it scans back 7 days |
| `GET analytics/dashboard` | Everything below in one response |
| `GET analytics/summary` | Totals for the range |
| `GET analytics/activity-over-time` | Time series at a chosen granularity |
| `GET analytics/by-application`, `by-company` | Breakdown |
| `GET analytics/event-distribution` | Count per event type |
| `GET analytics/peak-hours` | Activity by hour |
| `GET analytics/top-users?top=20` | Most active users |

All of this is computed in memory from the files on every call. A wide date range over busy logs reads and parses every line.

`BodySearch` is the "who did X" tool: search a document number or stock code and the matching entries carry the user who sent it.

The three remaining endpoints (`POST`, `PUT`, `DELETE` on `multiple`) do write the `UserActivity` table. Nothing in this repo reads those rows back.

## Dashboard report

`GET /api/Report/stats` returns one `DashboardReportDto` for the admin home page:

- **Customer stats**: total and active companies, new this month, growth against last month
- **Subscription stats**: total, active, expiring count
- **Subscription trend** and **customer growth trend**: last 6 months
- **Status distribution**: subscriptions per status
- **Expiring subscriptions**: those ending within 30 days, with company and application names
- **Application stats**: total and active subscriptions per application
- **Recent activities**: the latest 10

Several of these load whole tables and count in memory. There is no PDF or export, although `itext.pdfhtml` is referenced.

## Test database connection

`POST /api/Company/TestDbConnection` lets the admin app check a customer's database details.

- With `companyCode`: load the company, require all five database fields, decrypt them, and test.
- Without: test the credentials sent in the body.

It answers "Database connection successful." or 400 "Database connection failed." It does not say why a connection failed. The `DatabaseConnectionStatus` enum (`Offline`, `InvalidCredential`, `DatabaseNotFound`, `Timeout`) exists but is not used.

Because the body form takes any server, port and credentials, this endpoint makes the API open a SQL connection to an address the caller chooses.

## Bluetooth printer templates

Six controllers under `/api/bluetooth-printer` store label and receipt layouts for the mobile apps to print over Bluetooth. Tables are described in [[cloudverification-api - Data Model#Bluetooth printer tables]].

- Each controller is plain CRUD with `multiple` variants, backed by a `GenericRepository` over `BluetoothPrinterDbContext`.
- Lookups: document types by code and by parent, fields by document type or field code, fonts by code or family and the default font, hardware settings by company or command standard and the company default, templates by company, document type or hardware setting, and the active or default template.
- `PATCH hardware-settings/{id}/set-default` and `PATCH print-templates/{id}/set-default` mark one row as the default. `PATCH print-templates/{id}/toggle-active` flips the active flag.
- `POST print-template-elements/bulk/{templateId}` and `DELETE print-template-elements/by-template/{templateId}` write or clear all elements of one template.

None of these controllers has `[Authorize]`, and nothing checks that the `companyCode` in a request is the caller's.

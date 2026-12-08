---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/data-model.md
---

> [!info] Mirrored from [Docs/data-model.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/data-model.md) at `031578a`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Data model

The tables behind the API: the entity classes in `Models/`, their configuration in `Context/ApplicationDbContext.cs`, and the migrations in `Migrations/Application/`. Column types are the data annotations on the model properties, taken from the live schema on 2026-11-18 (see [[#Column types|Column types]]).

The API uses two `DbContext`s:

| Context | Database | Migrations |
|---|---|---|
| `ApplicationDbContext` | The main `Cloud_Verification` database (`ConnectionStrings:DefaultConnection`) | Yes, `Migrations/Application/` |
| `DatabaseValidationDbContext` | Each tenant company's own legacy VB6 database, opened at runtime with the company's decrypted credentials | None. This API does not own that schema |

## Conventions

- **Code keys.** Most business tables are keyed by a string code (`COMP-12`, `USER-7`, ...). A `DEFAULT` constraint fills it from a `Seq_*` sequence (see [[#Seq_ sequences|Sequences]]). EF sees `HasDefaultValueSql(...)` + `ValueGeneratedOnAdd()`, so it leaves the column out of the `INSERT` and reads the generated value back. Never compute codes in C#.
- **GUID keys.** `Staff`, and the machine-written tables `AuditLog`, `Notification`, `PushDelivery`, `InboxItem`, `WebSession` and `WebPushToken`, are keyed by a `uniqueidentifier`. EF generates it (sequential GUID) when the row is added. `StaffInvitation` shares its key with `Staff`.
- **IDENTITY.** Only `UserActivity.UserActivityCode` (`int`) uses one. The phone apps send it back in `PUT`/`DELETE /api/UserActivity/multiple`.
- **Enums are stored as strings.** Every enum column is configured with `HasConversion<string>()` in `OnModelCreating`: `Status` on Company, CompanySubscription, User, Device, UserCompany and Staff; `PushDeliveryStatus`, `WebSessionKind` and `RecipientKind`.
- **Few relationships are modelled.** EF knows about only three foreign keys (see [[#Relationships|Relationships]]). Every other link between tables is a plain code or email column that the repositories join by hand. According to earlier versions of `CLAUDE.md` and the `AddUniqueIndexesAndApplicationCodeSequence` migration, the live database has foreign keys that the model does not know about. Which columns they cover is not recorded in the repo.
- **Audit.** Entities that implement `IAuditable` get `CreatedBy`/`CreatedDateTime` stamped on insert and `ModifiedBy`/`ModifiedDateTime` stamped on insert and update by `AuditSaveChangesInterceptor`. Each save also writes one `AuditLog` row per changed record. All audit columns are `nvarchar(256)` / `datetime2`, nullable, except where a table already had its own `CreatedDateTime` (noted per table).

## Column types

The entity classes were first written by hand against existing tables, so every column's type is now declared once, as data annotations on its property, matching the live database:

| Database column | Annotation |
|---|---|
| `varchar(n)` | `[Unicode(false)]` + `[MaxLength(n)]` |
| `nvarchar(n)` | `[MaxLength(n)]` |
| `datetime` | `[Column(TypeName = "datetime")]` |
| NOT NULL, but the C# type is nullable | `[Required]` |
| allows NULL | a nullable C# type |

`OnModelCreating` holds conversions, keys, indexes, relationships and defaults, never column types. When you map a new column, look up its real type in the database (`sys.columns`) and annotate the property the same way. Tests build their database from the model (`EnsureCreated`), so they can't catch a model/database type mismatch.

## Entities of `ApplicationDbContext`

Notation: `varchar(n)` = `[Unicode(false)] [MaxLength(n)]`; `nvarchar(n)` = `[MaxLength(n)]`; "NN" = NOT NULL; "null" = nullable.

### Application

Table `Application`. An app, or a module of an app. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `ApplicationCode` **PK** | varchar(50) NN | Usually supplied by the client. If omitted, filled from `Seq_APP` → `APP-n` (`DF_Application_ApplicationCode`, added by migration `AddUniqueIndexesAndApplicationCodeSequence`) |
| `ApplicationName` | varchar(100) NN | |
| `ApplicationDescription` | varchar(255) NN | |
| `ParentApplicationCode` | varchar(50) null | Points to the parent `Application` for a module. Modules are one level deep. No FK in the model |
| `ApplicationIcon` | nvarchar(1000) null | |
| `CreatedDateTime` | datetime2 null | Added by `AddAuditTrail` |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- No status column.
- An application that other applications name as their parent is "a parent". It is only a sign-in context, and companies cannot subscribe to it (`APPLICATION_HAS_MODULES`).
- No indexes besides the PK.

### Company

Table `Company`. A tenant. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `CompanyCode` **PK** | varchar(50) NN | `Seq_COMP` → `COMP-n` |
| `CompanyName` | varchar(100) NN | |
| `CompanyAddress` | varchar(200) null | |
| `CompanyEmail` | varchar(100) NN | Sign-in email of the company account. **No unique index** |
| `CompanyContactNo` | nvarchar(50) null | |
| `CompanyLogo` | nvarchar(1000) null | |
| `CompanyHashedPassword`, `CompanySaltedPassword` | nvarchar(256) NN | Argon2 hash + salt ([[cloudverification-api - Services#Passwords]]). Logged as `***` in the audit trail |
| `Status` | varchar(50) NN, `Status` enum as string | |
| `DatabaseServer`, `DatabaseName`, `DatabaseUsername`, `DatabasePassword` | nvarchar(256) null | The tenant database credentials, **stored encrypted** (`IEncryptionService`) |
| `DatabasePort` | int null | |
| `GoogleMapsApiKey`, `GoogleMapsMapID` | nvarchar(512) null | |
| `CreatedDateTime` | datetime NN | Pre-existing column (not nullable) |
| `CompanyCodeReference` | nvarchar(100) null | The company's code in its VB6 database. Used for the VB6 validation key |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- No indexes besides the PK.
- `[HiddenFromCompanyAccounts]` does not appear on any model property. It is on `Dtos/CompanyDtos/CompanyReadDto.cs`: `DatabaseServer`, `DatabaseName`, `DatabaseUsername`, `DatabasePort`. These fields are removed from responses to Company-role tokens. `DatabasePassword` is not on the read DTO at all.

### CompanySubscription

Table `CompanySubscription`. A company's subscription to one application (in practice a module, or an app without modules). `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `CompanySubscriptionCode` **PK** | varchar(50) NN | `Seq_SUBS` → `SUBS-n` |
| `CompanyCode` | varchar(50) NN | → `Company` (no FK in the model) |
| `ApplicationCode` | varchar(50) NN | → `Application` (no FK in the model) |
| `SubscriptionDate` | datetime NN | |
| `ExpirationDate` | datetime NN | |
| `Status` | varchar(50) NN, `Status` enum as string | |
| `NumberOfEmailAccounts` | int NN | Seat count |
| `CreatedDateTime` | datetime2 null | Added by `AddAuditTrail` |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- `AccessibleStartTime` and `AccessibleEndTime` were dropped by `DropUnusedSubscriptionAndDeviceFields`.
- No indexes besides the PK.

### Device

Table `Device`. A phone registered under one company subscription. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `DeviceCode` **PK** | varchar(50) NN | `Seq_DLK` → `DLK-n` |
| `DeviceId` | varchar(100) NN | The phone's own device id |
| `DeviceRemarks` | varchar(255) NN | |
| `Status` | varchar(50) NN, `Status` enum as string | `Pending` until approved (see the inbox's `device_pending_approval`) |
| `CreatedDateTime` | datetime null | |
| `CurrentUseBy` | varchar(100) null | Email of the user currently on the device. Joined to `User.UserEmail` |
| `CompanySubscriptionCode` | varchar(50) NN | → `CompanySubscription` (no FK in the model) |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- Unique index **`UX_Device_DeviceId_CompanySubscriptionCode`** (`DeviceId`, `CompanySubscriptionCode`): one row per device per subscription.
- `LastActiveDateTime` and `LoginDateTime` were dropped by `DropUnusedSubscriptionAndDeviceFields`.

### User

Table `User`. A mobile app user. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `UserCode` **PK** | varchar(50) NN | `Seq_USER` → `USER-n` |
| `UserName` | varchar(100) NN | |
| `UserEmail` | varchar(150) NN | Unique. Most other tables refer to a user by this email, not by `UserCode` |
| `UserContactNo` | nvarchar(50) NN | |
| `UserProfileImage` | nvarchar(1000) null | |
| `UserHashedPassword`, `UserSaltedPassword` | nvarchar(255) NN | Secret in the audit trail |
| `Status` | varchar(50) NN, `Status` enum as string | |
| `CreatedDateTime` | datetime null | |
| `LastActiveDateTime` | datetime null | Noise column: an update that only touches it is not audited |
| `LastDeviceUsed` | varchar(128) null | Noise column |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- Unique index **`UX_User_UserEmail`** (`UserEmail`).

### UserCompany

Table `UserCompany`. Membership of a user in a company. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `UserCompanyCode` **PK** | varchar(50) NN | `Seq_USER_COMP` → `USER-COMP-n` |
| `UserCode` | varchar(50) NN | → `User` (no FK in the model) |
| `CompanyCode` | varchar(50) NN | → `Company` (no FK in the model) |
| `Status` | nvarchar(20) NN, `Status` enum as string | |
| `DatabaseValidation` | nvarchar(max) null | The salt for the VB6 validation hash. Secret in the audit trail |
| `isOffline` | bit NN | (lower-case `i` in the property name) |
| `CreatedDateTime` | datetime2 null | Added by `AddAuditTrail` |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- Unique index **`UX_UserCompany_UserCode_CompanyCode`** (`UserCode`, `CompanyCode`).

### UserSubscription

Table `UserSubscription`. Assigns a membership (`UserCompany`) to one of the company's subscriptions. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `UserSubscriptionCode` **PK** | nvarchar(50) NN | `Seq_USER_SUBS` → `USER-SUBS-n` |
| `UserCompanyCode` | varchar(50) NN | → `UserCompany` (no FK in the model) |
| `CompanySubscriptionCode` | varchar(50) NN | → `CompanySubscription` (no FK in the model) |
| `SubscriptionDateTime` | datetime NN | |
| `CreatedDateTime` | datetime2 null | Added by `AddAuditTrail` |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- Unique index **`UX_UserSubscription_UserCompanyCode_CompanySubscriptionCode`**.
- No status column. The user's access is gated by the statuses of the related membership, subscription, company and device.

### UserSession

Table `UserSession`. One mobile sign-in (refresh-token session). `IAuditable`: **no**.

| Column | Type | Notes |
|---|---|---|
| `UserSessionCode` **PK** | nvarchar(50) NN | `Seq_SESSION` → `SESSION-n` |
| `UserEmail` | varchar(50) NN | → `User.UserEmail` (by value) |
| `CompanyCode` | varchar(50) NN | → `Company` |
| `ApplicationCode` | varchar(50) NN | The application code sent at login (the parent app for modular apps). `RefreshTokenSettings:LifetimeDaysByApplication` is keyed by it |
| `DeviceId` | varchar(50) NN | → `Device.DeviceId` (by value) |
| `CreatedDateTime` | datetime NN | |
| `RefreshTokenHash` | varchar(512) NN | Hash of the refresh token. Non-unique index **`IX_UserSession_RefreshTokenHash`** |
| `RefreshTokenExpiryDays` | datetime NN | Despite the name, this is the expiry **date/time** |
| `RevokedDateTime` | datetime null | `IsActive` (not mapped) = `RevokedDateTime == null` |
| `RevokedReason` | varchar(200) null | |
| `ReplacedByUserSessionCode` | nvarchar(50) null | Self-FK → `UserSession` (`OnDelete Restrict`). Navigation properties `ReplacedByUserSession` / `ReplacedSessions`. Index `IX_UserSession_ReplacedByUserSessionCode` (snapshot) |
| `FcmToken` | varchar(512) null | Push token of the phone |

### UserActivity

Table `UserActivity`. An activity log the phone apps post. `IAuditable`: no.

| Column | Type | Notes |
|---|---|---|
| `UserActivityCode` **PK** | int IDENTITY | |
| `UserEmail` | nvarchar(100) NN | |
| `ApplicationCode` | nvarchar(100) NN | |
| `ActionCode` | nvarchar(100) NN | |
| `ActionDateTime` | datetime NN | `DatabaseGenerated(Computed)`: set by the database, never written by EF |
| `DeviceId` | nvarchar(255) null | |
| `DeviceInfo` | nvarchar(500) null | |
| `BeforeChanges`, `AfterChanges`, `ActionResult` | nvarchar(max) null | |

- No indexes besides the PK.

### Staff

Table `Staff`. A Greenstem staff account, which signs in to the admin web portal. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `StaffId` **PK** | uniqueidentifier NN | Generated by EF (sequential). Replaced `StaffCode`/`Seq_STAFF` in `StaffIdReplacesStaffCode`. Text references use its **lowercase** form |
| `StaffName` | varchar(100) NN | |
| `StaffEmail` | varchar(100) NN | Unique |
| `StaffHashedPassword`, `StaffSaltedPassword` | nvarchar(255) **null** | Null while the row is `Invited`. Secret in the audit trail |
| `CreatedDateTime` | datetime NN | |
| `RoleCode` | varchar(50) NN | Invitations set `"Admin"` (`Role.Admin`) |
| `FcmToken` | nvarchar(max) null | Secret and noise column in the audit trail |
| `Status` | nvarchar(20) NN, `Status` enum as string, default `Active` | Only `Active` staff can sign in. `Invited` until the invitation is accepted |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

- Navigation `Invitation` → `StaffInvitation` (1 to 0..1).
- Unique index **`UX_Staff_StaffEmail`** (`StaffEmail`).

### StaffInvitation

Table `StaffInvitation`. The pending invitation of an `Invited` staff row. `IAuditable`: yes.

| Column | Type | Notes |
|---|---|---|
| `StaffId` **PK, FK** | uniqueidentifier NN | FK `FK_StaffInvitation_Staff_StaffId` → `Staff.StaffId`, **ON DELETE CASCADE** (revoking an invite = deleting the staff row) |
| `CodeHash` | varchar(64) NN | Base64 SHA-256 of the 6-digit code. Secret in the audit trail |
| `ExpiresAt` | datetime2 NN | UTC. Last send + 72 h |
| `FailedAttempts` | int NN | 5 locks the invitation until it is resent |
| `SentAt` | datetime2 NN | UTC |
| `SentBy` | nvarchar(256) NN | Email of the admin who sent it |
| `CreatedDateTime` | datetime null | |
| `CreatedBy`, `ModifiedBy`, `ModifiedDateTime` | audit | |

### AuditLog

Table `AuditLog`. Append-only change history of `IAuditable` tables. `IAuditable`: no.

| Column | Type | Notes |
|---|---|---|
| `AuditLogId` **PK** | uniqueidentifier NN | EF sequential GUID (was bigint IDENTITY before `GuidKeysAndRemoveSubscriptionExpiryNotice`) |
| `TableName` | nvarchar(128) NN | e.g. `Company` |
| `RecordKey` | nvarchar(128) NN | PK of the changed row (comma-joined if composite). For Staff/StaffInvitation, the lowercase StaffId |
| `Action` | nvarchar(10) NN | `Insert` / `Update` / `Delete` |
| `Changes` | nvarchar(max) NN | JSON. Secrets written as `***` |
| `ChangedBy` | nvarchar(256) NN | Email or code, `anonymous` or `system` |
| `ChangedByRole` | nvarchar(50) null | |
| `ActingAsCompanyCode` | nvarchar(50) null | Set when staff act while viewing a company |
| `ChangedDateTime` | datetime2 NN | |
| `IpAddress` | nvarchar(64) null | |
| `RequestPath` | nvarchar(512) null | |
| `CorrelationId` | nvarchar(64) null | |

Indexes: `IX_AuditLog_TableName_RecordKey_ChangedDateTime`, `IX_AuditLog_ChangedDateTime`, `IX_AuditLog_ChangedBy`.

### Notification

Table `Notification`. One push notification the API sent or tried to send. Written by `NotificationHistoryWriter` and purged after `Notifications:RetentionDays`. `IAuditable`: no.

| Column | Type | Notes |
|---|---|---|
| `NotificationId` **PK** | uniqueidentifier NN | EF sequential GUID |
| `Source` | nvarchar(50) NN | `NotificationSources`: `api`, `force-logout`, `new-device-alert`, `device-pending`, `unspecified` |
| `CompanyCode` | nvarchar(50) null | Null for notifications to staff |
| `ApplicationCode` | nvarchar(50) null | |
| `Title` | nvarchar(500) NN | |
| `Body` | nvarchar(max) NN | |
| `DataJson` | nvarchar(max) null | |
| `SentBy` | nvarchar(256) NN | |
| `SentByRole` | nvarchar(50) null | |
| `Error` | nvarchar(1000) null | Set when the whole send failed |
| `AcceptedCount`, `FailedCount`, `NoDeviceCount` | int NN | |
| `CorrelationId` | nvarchar(64) null | |
| `CreatedDateTime` | datetime2 NN | |

- Navigation `Deliveries` → `PushDelivery` (1 to many).
- Indexes: `IX_Notification_CompanyCode_CreatedDateTime`, `IX_Notification_CreatedDateTime`.

### PushDelivery

Table `PushDelivery`. The result of one notification for one token, or for one recipient who had no device. Never updated. `IAuditable`: no.

| Column | Type | Notes |
|---|---|---|
| `PushDeliveryId` **PK** | uniqueidentifier NN | EF sequential GUID |
| `NotificationId` **FK** | uniqueidentifier NN | `FK_PushDelivery_Notification_NotificationId` → `Notification`, **ON DELETE CASCADE** |
| `RecipientEmail` | nvarchar(256) null | |
| `UserSessionCode` | nvarchar(50) null | → `UserSession` (no FK) |
| `StaffId` | uniqueidentifier null | → `Staff` (no FK). Null for deleted staff |
| `TokenPrefix` | nvarchar(12) null | First 12 characters of the FCM token only |
| `Status` | nvarchar(30) NN, `PushDeliveryStatus` as string | |
| `ErrorCode` | nvarchar(100) null | |
| `ErrorMessage` | nvarchar(512) null | |
| `FirebaseMessageId` | nvarchar(200) null | |
| `CreatedDateTime` | datetime2 NN | |

Indexes: `IX_PushDelivery_NotificationId`, `IX_PushDelivery_RecipientEmail_CreatedDateTime`, `IX_PushDelivery_UserSessionCode`.

### WebSession

Table `WebSession`. One refresh token of a web portal sign-in. Each refresh replaces the row, and all rows of one sign-in share a `SessionKey`. `IAuditable`: no.

| Column | Type | Notes |
|---|---|---|
| `WebSessionId` **PK** | uniqueidentifier NN | EF sequential GUID |
| `SessionKey` | uniqueidentifier NN | Carried in the access token as the `WebSessionKey` claim. Index `IX_WebSession_SessionKey` |
| `Kind` | nvarchar(20) NN, `WebSessionKind` as string | `Staff` / `Company` |
| `StaffId` | uniqueidentifier null | → `Staff` (no FK) |
| `CompanyCode` | varchar(50) null | The company account, or the company a staff member is viewing. Null in the admin portal |
| `Email` | nvarchar(256) NN | |
| `RefreshTokenHash` | varchar(64) NN | Base64 SHA-256. Unique |
| `RememberMe` | bit NN | |
| `CreatedDateTime`, `ExpiresDateTime`, `LastUsedDateTime` | datetime2 NN | |
| `RevokedDateTime` | datetime2 null | |
| `RevokedReason` | nvarchar(200) null | |
| `ReplacedByWebSessionId` | uniqueidentifier null | → `WebSession` (the next row). No FK in the model. Set with `ExecuteUpdate` in `WebSessionRepository` |
| `UserAgent` | nvarchar(512) null | |

Unique index **`UX_WebSession_RefreshTokenHash`**.

### WebPushToken

Table `WebPushToken`. A browser's FCM token, registered for one web sign-in. `IAuditable`: no.

| Column | Type | Notes |
|---|---|---|
| `WebPushTokenId` **PK** | uniqueidentifier NN | EF sequential GUID |
| `Token` | varchar(512) NN | Unique |
| `SessionKey` | uniqueidentifier NN | → `WebSession.SessionKey` (no FK; many rows share a key). Index `IX_WebPushToken_SessionKey` |
| `UserAgent` | nvarchar(512) null | |
| `CreatedDateTime`, `LastSeenDateTime` | datetime2 NN | |

Unique index **`UX_WebPushToken_Token`**.

### InboxItem

Table `InboxItem`. One message in a staff member's or a company's web portal inbox (the bell). `IAuditable`: no.

| Column | Type | Notes |
|---|---|---|
| `InboxItemId` **PK** | uniqueidentifier NN | EF sequential GUID |
| `RecipientKind` | nvarchar(20) NN, `RecipientKind` as string | `Staff` / `Company` |
| `RecipientCode` | varchar(50) NN | Lowercase StaffId text, or the CompanyCode |
| `Type` | varchar(50) NN | `InboxTypes` (currently only `device_pending_approval`) |
| `Title` | nvarchar(200) NN | |
| `Body` | nvarchar(1000) NN | |
| `Link` | nvarchar(500) null | Web portal path |
| `DataJson` | nvarchar(max) null | |
| `CreatedDateTime` | datetime2 NN | |
| `ReadDateTime` | datetime2 null | |

Indexes: `IX_InboxItem_RecipientKind_RecipientCode_CreatedDateTime`, `IX_InboxItem_CreatedDateTime`.

## Relationships

Legend: `═` marks a foreign key EF knows about. `─` marks a link by a code or email column that the repositories join by hand (the database may or may not hold an FK for it). `1─*` means one to many.

```
                      Application ◄─┐ ParentApplicationCode (module → parent, one level)
                      PK ApplicationCode
                           │ 1
                           │ ApplicationCode
                           │ *
 Company  1 ──────── *  CompanySubscription  1 ──────── *  Device
 PK CompanyCode   CompanyCode  PK CompanySubscriptionCode   PK DeviceCode
    │ 1                    │ 1        CompanySubscriptionCode     │ CurrentUseBy (= User.UserEmail)
    │ CompanyCode          │ CompanySubscriptionCode              │
    │ *                    │ *                                    │
 UserCompany  1 ──────── *  UserSubscription                      │
 PK UserCompanyCode  UserCompanyCode  PK UserSubscriptionCode     │
    │ *                                                           │
    │ UserCode                                                    │
    │ 1                                                           │
 User ◄───────────────────────────────────────────────────────────┘
 PK UserCode, UX UserEmail
    │ 1
    │ UserEmail
    │ *
 UserSession                    CompanyCode ─► Company
 PK UserSessionCode             ApplicationCode ─► Application
                                DeviceId ─► Device.DeviceId
                                ReplacedByUserSessionCode ═► UserSession (self FK, Restrict)

UserActivity: UserEmail, ApplicationCode, DeviceId (plain text, no links)

┌──────────────────┐ 1  ═══  0..1 ┌──────────────────────┐
│ Staff            ╞══════════════╡ StaffInvitation      │  FK StaffId, ON DELETE CASCADE
│ PK StaffId (guid)│              │ PK/FK StaffId        │
└──┬───────────────┘              └──────────────────────┘
   │ StaffId (no FK)
   ├──────────────── WebSession.StaffId
   ├──────────────── PushDelivery.StaffId
   └──────────────── InboxItem.RecipientCode (lowercase guid, RecipientKind = Staff)

┌──────────────────┐ 1  ═══  * ┌──────────────────────┐
│ Notification     ╞═══════════╡ PushDelivery         │  FK NotificationId, ON DELETE CASCADE
│ PK NotificationId│           │ UserSessionCode ─────┼──► UserSession
│ CompanyCode ─────┼─► Company │ RecipientEmail       │
└──────────────────┘           └──────────────────────┘

┌──────────────────────┐ SessionKey  1 ─ *  ┌──────────────────┐
│ WebSession           ├────────────────────┤ WebPushToken     │
│ PK WebSessionId      │ (shared key, rows  │ PK WebPushTokenId│
│ SessionKey (shared)  │  of one sign-in)   │ UX Token         │
│ ReplacedByWebSession─┼─► WebSession (next)└──────────────────┘
│ CompanyCode ─────────┼─► Company
└──────────────────────┘

InboxItem.RecipientCode ─► Company.CompanyCode (RecipientKind = Company)
AuditLog (TableName, RecordKey) ─► any IAuditable row
```

The same links as a list:

| From | To | Cardinality | Modelled FK? |
|---|---|---|---|
| `CompanySubscription.CompanyCode` | `Company` | Company 1─* CompanySubscription | No |
| `CompanySubscription.ApplicationCode` | `Application` | Application 1─* CompanySubscription | No |
| `Application.ParentApplicationCode` | `Application` | parent 1─* module | No |
| `UserCompany.CompanyCode` / `.UserCode` | `Company` / `User` | Company 1─* UserCompany *─1 User | No |
| `UserSubscription.UserCompanyCode` / `.CompanySubscriptionCode` | `UserCompany` / `CompanySubscription` | UserCompany 1─* UserSubscription *─1 CompanySubscription | No |
| `Device.CompanySubscriptionCode` | `CompanySubscription` | CompanySubscription 1─* Device | No |
| `Device.CurrentUseBy` | `User.UserEmail` | by value | No |
| `UserSession.UserEmail` / `.CompanyCode` / `.ApplicationCode` / `.DeviceId` | `User.UserEmail` / `Company` / `Application` / `Device.DeviceId` | by value | No |
| `UserSession.ReplacedByUserSessionCode` | `UserSession` | self, * → 1 | **Yes** (Restrict) |
| `StaffInvitation.StaffId` | `Staff` | Staff 1─0..1 StaffInvitation | **Yes** (Cascade) |
| `PushDelivery.NotificationId` | `Notification` | Notification 1─* PushDelivery | **Yes** (Cascade) |
| `PushDelivery.UserSessionCode` / `.StaffId` | `UserSession` / `Staff` | by value | No |
| `Notification.CompanyCode` | `Company` | by value | No |
| `WebSession.StaffId` / `.CompanyCode` | `Staff` / `Company` | by value | No |
| `WebSession.ReplacedByWebSessionId` | `WebSession` | next row in the chain | No |
| `WebPushToken.SessionKey` | `WebSession.SessionKey` | one sign-in → many tokens | No |
| `InboxItem.RecipientKind + RecipientCode` | `Staff` (lowercase id) or `Company` | by value | No |

## Enums

In `Enums/`. Every enum stored in a column is a string, and the API writes them as strings in JSON too.

| Enum | Values | Stored where |
|---|---|---|
| `Status` | `Active`, `Inactive`, `Pending`, `Suspended`, `Deleted`, `Invited` (staff only) | As a string in `Company`, `CompanySubscription`, `Device`, `User`, `UserCompany`, `Staff` |
| `Role` | `Admin`, `Company`, `User` | Not a column. The JWT role claim. `Staff.RoleCode` holds `"Admin"` |
| `PushDeliveryStatus` | `Accepted`, `NoDevice`, `InvalidToken`, `TransientFailure`, `PermanentFailure`, `ConfigurationError`, `NotSent` | `PushDelivery.Status` (string) |
| `RecipientKind` | `Staff`, `Company` | `InboxItem.RecipientKind` (string) |
| `WebSessionKind` | `Staff`, `Company` | `WebSession.Kind` (string) |
| `DatabaseConnectionStatus` | `Success`, `Offline`, `InvalidCredential`, `DatabaseNotFound`, `Timeout`, `Unknown` | Not stored. Result of a tenant-database connection test |

## `Seq_*` sequences

Each sequence is `AS INT ... INCREMENT BY 1 NO CACHE`. It starts after the highest number already used with that prefix. A `DEFAULT` constraint prefixes it: `'<PREFIX>' + CONVERT(varchar(20), NEXT VALUE FOR dbo.Seq_X)`.

| Sequence | Column | Format | Default constraint | Created by |
|---|---|---|---|---|
| `Seq_USER` | `User.UserCode` | `USER-n` | `DF_User_UserCode` | `Scripts/Sql/001_CreateCodeSequences.sql` |
| `Seq_COMP` | `Company.CompanyCode` | `COMP-n` | `DF_Company_CompanyCode` | 001 |
| `Seq_DLK` | `Device.DeviceCode` | `DLK-n` | `DF_Device_DeviceCode` | 001 |
| `Seq_SUBS` | `CompanySubscription.CompanySubscriptionCode` | `SUBS-n` | `DF_CompanySubscription_CompanySubscriptionCode` | 001 |
| `Seq_USER_COMP` | `UserCompany.UserCompanyCode` | `USER-COMP-n` | `DF_UserCompany_UserCompanyCode` | 001 |
| `Seq_USER_SUBS` | `UserSubscription.UserSubscriptionCode` | `USER-SUBS-n` | `DF_UserSubscription_UserSubscriptionCode` | 001 |
| `Seq_SESSION` | `UserSession.UserSessionCode` | `SESSION-n` | `DF_UserSession_UserSessionCode` | 001 |
| `Seq_APP` | `Application.ApplicationCode` (only when the client sends none) | `APP-n` | `DF_Application_ApplicationCode` | Migration `AddUniqueIndexesAndApplicationCodeSequence` |
| ~~`Seq_STAFF`~~ | was `Staff.StaffCode` | `STAFF-n` | — | Dropped by migration `StaffIdReplacesStaffCode` |

The same expressions appear in `OnModelCreating` as `HasDefaultValueSql(...)`, so a database built by `EnsureCreated` (the tests) also gets the defaults. The tests create the sequences themselves.

## Unique indexes

None of them has a filter: every indexed column is NOT NULL. On a violation, `BaseController.HandleError` returns **409** with the message from `Context/UniqueConstraintMessages.cs`. A duplicate on any other unique or primary key gets the fallback message "This record already exists."

| Index | Table | Columns | Filter | 409 message | Created by |
|---|---|---|---|---|---|
| `UX_User_UserEmail` | `User` | `UserEmail` | none | A user with this email already exists. | `AddUniqueIndexesAndApplicationCodeSequence` |
| `UX_Staff_StaffEmail` | `Staff` | `StaffEmail` | none | A staff account with this email already exists. | same |
| `UX_Device_DeviceId_CompanySubscriptionCode` | `Device` | `DeviceId`, `CompanySubscriptionCode` | none | This device is already registered under this subscription. | same |
| `UX_UserCompany_UserCode_CompanyCode` | `UserCompany` | `UserCode`, `CompanyCode` | none | This user is already linked to this company. | same |
| `UX_UserSubscription_UserCompanyCode_CompanySubscriptionCode` | `UserSubscription` | `UserCompanyCode`, `CompanySubscriptionCode` | none | This user already has this subscription. | same |
| `UX_WebSession_RefreshTokenHash` | `WebSession` | `RefreshTokenHash` | none | This sign-in token already exists. | `AddWebSession` |
| `UX_WebPushToken_Token` | `WebPushToken` | `Token` | none | This push token is already registered. | `AddInboxAndWebPush` |

`IsDuplicateKey` matches SQL Server errors 2601 and 2627. `UX_SubscriptionExpiryNotice_Subscription_Days_Expiry` existed between `AddInboxAndWebPush` and `GuidKeysAndRemoveSubscriptionExpiryNotice`, and was dropped with its table.

### Other (non-unique) indexes

| Index | Table | Columns |
|---|---|---|
| `IX_UserSession_RefreshTokenHash` | `UserSession` | `RefreshTokenHash` (non-unique on purpose: never checked for duplicates). The migration skips it if any index already leads on the column |
| `IX_UserSession_ReplacedByUserSessionCode` | `UserSession` | `ReplacedByUserSessionCode` (FK index in the snapshot. Not created by any migration, so presumably from the baseline database) |
| `IX_AuditLog_TableName_RecordKey_ChangedDateTime`, `IX_AuditLog_ChangedDateTime`, `IX_AuditLog_ChangedBy` | `AuditLog` | |
| `IX_Notification_CompanyCode_CreatedDateTime`, `IX_Notification_CreatedDateTime` | `Notification` | |
| `IX_PushDelivery_NotificationId`, `IX_PushDelivery_RecipientEmail_CreatedDateTime`, `IX_PushDelivery_UserSessionCode` | `PushDelivery` | |
| `IX_WebSession_SessionKey` | `WebSession` | |
| `IX_WebPushToken_SessionKey` | `WebPushToken` | |
| `IX_InboxItem_RecipientKind_RecipientCode_CreatedDateTime`, `IX_InboxItem_CreatedDateTime` | `InboxItem` | |

## Audit trail columns (`AuditSaveChangesInterceptor`)

- **`SecretColumns`** are written as `***` in `AuditLog.Changes`: `StaffHashedPassword`, `StaffSaltedPassword`, `CodeHash`, `UserHashedPassword`, `UserSaltedPassword`, `CompanyHashedPassword`, `CompanySaltedPassword`, `DatabaseServer`, `DatabaseName`, `DatabaseUsername`, `DatabasePassword`, `DatabaseValidation`, `GoogleMapsApiKey`, `FcmToken`.
- **`NoiseColumns`**: an update that changes only these columns writes no audit row: `LastActiveDateTime`, `LastDeviceUsed`, `FcmToken`.
- The audit columns themselves (`CreatedBy`, `CreatedDateTime`, `ModifiedBy`, `ModifiedDateTime`) are left out of the change JSON. On update, `CreatedBy` and `CreatedDateTime` are marked unmodified, so they cannot be overwritten.
- Tables that implement `IAuditable`: `Application`, `Company`, `CompanySubscription`, `Device`, `User`, `UserCompany`, `UserSubscription`, `Staff`, `StaffInvitation`.
- Tables that don't: `UserSession`, `UserActivity`, `AuditLog`, `Notification`, `PushDelivery`, `WebSession`, `WebPushToken`, `InboxItem`.

## `DatabaseValidationDbContext` (tenant VB6 databases)

`DatabaseValidationDbContext` is not registered in DI. `DatabaseValidationService.CreateAsync(credential)` builds it with `UseSqlServer` against a company's own database, using the decrypted `Company.Database*` credentials and the `DatabaseValidation:ConnectTimeoutSeconds` timeout. It has **no migrations**: the API only reads tables in the tenant's legacy schema.

| DbSet / entity | Real table | Key | Columns mapped (C# name ← column) | Columns the API actually queries |
|---|---|---|---|---|
| `MobileUser` / `Mobile_User_tbl` | `Mobile_User_tbl` | `[Mobile User]` | `MobileUserName` ← `Mobile User`, `MobileDescription` ← `Mobile Description`, `CheckBy` ← `Check By`, `Status`, `FirstCreateDate`/`FirstCreateUserID`, `LastModifiedDate`/`LastModifiedUserID`, `LastPrintedDate`/`LastPrintedUserID`, `ModifyCount`, `PrintCount`, `GUserId` ← `GUSER_ID`, `ZoneCode`, `BranchCode`, `IssueBy` | `Mobile User`, compared to `User.UserEmail` (`AnyAsync`). The user must exist, otherwise 401 "UserEmail not found in server" |
| `VB6_Company` / `VB6_Company` | **`Mobile_Conn_tbl`** (`[Table("Mobile_Conn_tbl")]`, `[Keyless]`) | none | `CompanyCode` ← `Company Code`, `MobileCompanyCode` ← `Mobile CompanyCode`, `MobileDDNS` ← `Mobile DDNS`, `MobileDBValidation` ← `Mobile DBValidation` | Filters `Mobile CompanyCode` = `Company.CompanyCodeReference` and `Mobile DDNS` = the decrypted database server, then selects `Mobile DBValidation` |

How the check works:

1. The service builds a key as `CompanyCodeReference + "-" + DatabaseServer`.
2. It verifies the key against `Mobile DBValidation`, using `UserCompany.DatabaseValidation` as the salt (`Vb6KeyVerifier` / `HashDatabaseValidation`).
3. If the tenant database cannot be reached, the login is refused with 503 `COMPANY_DATABASE_UNAVAILABLE`. The exception is an application listed in `DatabaseValidation:SkipWhenUnreachableApplications`, for which the check is skipped.

## Migrations

EF Core migrations for `ApplicationDbContext` live in `Migrations/Application/`. The EF tools also find `DatabaseValidationDbContext`, so every command names the context:

```powershell
dotnet ef migrations add <Name> --context ApplicationDbContext --output-dir Migrations/Application
dotnet ef migrations script --context ApplicationDbContext --idempotent    # prints the SQL; doesn't connect
dotnet ef migrations has-pending-model-changes --context ApplicationDbContext
```

Rules:

- **The schema started database-first.** `InitialBaseline` is deliberately empty: it marks the existing `Cloud_Verification` schema as the starting point, and the model at that point lives in the snapshot. Never fill its `Up`/`Down` with `CreateTable`/`DropTable` (`Up` would fail on the existing tables, `Down` would drop them). Migrations alone therefore can't build a database from nothing; the tests use `EnsureCreated` instead.
- **Never run `dotnet ef database update`** (or `migrations list` without `--no-connect`) against a configured database unless you mean to: `DefaultConnection` may point at a live one. Generate the SQL with `migrations script --idempotent` and have it reviewed. The deploy applies pending migrations itself, in one transaction ([[cloudverification-api - Deployment]]).
- **A schema change ships with its migration**, in the same commit. The deploy fails when `has-pending-model-changes` finds a model change without one.
- **Read every generated migration.** Look for unintended `AlterColumn`/`DropColumn` and check that `Down` is safe. If EF generates an `AlterColumn` for a column whose database type is already right, remove it.
- **Keep each migration safe to apply while the API is offline**, and remember a rollback restores files, not the schema.
- Use `migrationBuilder.Sql(...)` for what EF doesn't model here, such as the `Seq_*` sequences and their defaults.
- `DatabaseValidationDbContext` never gets migrations.

In order:

| # | Migration | What `Up` does |
|---|---|---|
| 1 | `20261117044744_InitialBaseline` | Intentionally **empty**. Marks the existing database-first schema as the starting point. The model at that point lives only in the snapshot |
| 2 | `20261117092133_AddStaffStatusAndMustChangePassword` | Adds `Staff.MustChangePassword` (bit, default false) and `Staff.Status` (nvarchar(20), default `Active`) |
| 3 | `20261117093013_AddAuditTrail` | Adds `CreatedBy`/`ModifiedBy`/`ModifiedDateTime` (plus `CreatedDateTime` where missing: Application, CompanySubscription, UserCompany, UserSubscription) to the audited tables. Creates `AuditLog` (bigint IDENTITY key at the time) and its three indexes |
| 4 | `20261117093709_AddUniqueIndexesAndApplicationCodeSequence` | Creates `Seq_APP` and `DF_Application_ApplicationCode` (raw SQL). Creates the five `UX_*` indexes on User, Staff, Device, UserCompany, UserSubscription. Run `002_CheckBeforeUniqueIndexes.sql` first |
| 5 | `20261118024521_AddNotificationHistory` | Creates `Notification` and `PushDelivery` (bigint IDENTITY keys, `PushDelivery.StaffCode` at the time), the cascade FK and their indexes |
| 6 | `20261118040410_AlignModelWithExistingColumnTypes` | Model-only, **no SQL**. Moves the snapshot to the real types of 71 pre-existing columns |
| 7 | `20261118082131_AddWebSession` | Creates `WebSession` (bigint key, `StaffCode` at the time), `IX_WebSession_SessionKey`, `UX_WebSession_RefreshTokenHash` |
| 8 | `20261123075128_AddInboxAndWebPush` | Creates `InboxItem`, `WebPushToken` (`UX_WebPushToken_Token`) and `SubscriptionExpiryNotice` (later dropped) |
| 9 | `20261124042459_DropUnusedSubscriptionAndDeviceFields` | Drops `Device.LastActiveDateTime`, `Device.LoginDateTime`, `CompanySubscription.AccessibleStartTime`, `CompanySubscription.AccessibleEndTime` |
| 10 | `20261127013004_AddStaffInvitations` | Makes `Staff.StaffHashedPassword`/`StaffSaltedPassword` nullable. Creates `StaffInvitation` (keyed by `StaffCode` at the time, cascade FK to Staff) |
| 11 | `20261127033814_RemoveStaffMustChangePassword` | Drops `Staff.MustChangePassword` |
| 12 | `20261127034353_StaffIdReplacesStaffCode` | Adds a GUID `Staff.StaffId` and remaps StaffInvitation, WebSession, PushDelivery, InboxItem (staff recipients) and AuditLog (Staff/StaffInvitation record keys) to it. Drops `StaffCode` and `Seq_STAFF`. New PK `PK_Staff`, FK `FK_StaffInvitation_Staff_StaffId`. `Down` is lossy |
| 13 | `20261130075835_GuidKeysAndRemoveSubscriptionExpiryNotice` | Drops `SubscriptionExpiryNotice`. Rebuilds the keys of AuditLog, Notification, PushDelivery, InboxItem, WebSession and WebPushToken from bigint IDENTITY to uniqueidentifier, remapping `PushDelivery.NotificationId` and `WebSession.ReplacedByWebSessionId`. `Down` is lossy |
| 14 | `20261202025439_AddUserSessionRefreshTokenHashIndex` | Creates `IX_UserSession_RefreshTokenHash`, unless an index already leads on that column |

## Hand-written SQL

`Scripts/Sql/` holds SQL written by hand. New schema changes go through migrations; these stay for the record and for checks around particular migrations.

| Script | One line |
|---|---|
| `001_CreateCodeSequences.sql` | One-time, idempotent: creates `Seq_USER`, `Seq_COMP`, `Seq_DLK`, `Seq_USER_SUBS`, `Seq_SUBS`, `Seq_USER_COMP`, `Seq_SESSION` and their `DF_*` defaults. Predates migrations |
| `002_CheckBeforeUniqueIndexes.sql` | Read-only: lists the duplicates that would make `AddUniqueIndexesAndApplicationCodeSequence` fail |
| `003_RemoveDuplicateUsers.sql` | Data fix, preview by default (`@Apply = 1` to delete): removes duplicate `User` rows with no company link, and duplicate `UserCompany` rows with no subscriptions |
| `004_CheckEmailDomains.sql` | Read-only: lists staff whose email is not on `greenstem.com.my`. Still selects `StaffCode`, which no longer exists after migration 12, so it fails on a current database |
| `005_CheckStaffIds.sql` | Read-only: after `StaffIdReplacesStaffCode`, counts staff references that don't point at a staff row |
| `006_RemoveParentApplicationSubscriptions.sql` | Data fix, preview by default: deletes `CompanySubscription` rows (and their `UserSubscription` rows) on an application that has modules and is used by no `Device`. Lists the rest for manual handling |

## Non-entity classes in `Models/`

| Class | What it is | Config section (`Program.cs`) |
|---|---|---|
| `IAuditable` | Interface marking audited entities (`CreatedBy`, `ModifiedBy`, `ModifiedDateTime`) | — |
| `InboxRecipient` | `record (RecipientKind Kind, string Code)`: the owner of an inbox. Not a table | — |
| `JwtClaims` | Constants for claim names: `UserCode`, `ApplicationCode`, `UserSessionCode`, `DeviceCode`, `CompanyCode`, `StaffId`, `ActingStaffId`, `ActingStaffEmail`, `WebSessionKey`, `GoogleMapsApiKey`, `GoogleMapsMapId`, plus the standard NameIdentifier/Name/Email/Role | — (the JWT key is read directly as `Jwt:Key`; `Jwt:Issuer` in `TokenService`) |
| `SmtpOptions` | SMTP host, port, user, password, SSL, from address/name | `SmtpSettings` |
| `ReviewerAccountSettings` | App-store reviewer bypass account: credentials, company, tenant DB settings, canned `AvailableModules` | `ReviewerAccount` |
| `ImageUploadSettings` | `DirectoryPath`, `AllowedExtensions`, `MaxFileSizeBytes` (default 5 MB) | `ImageUploadSettings` |
| `RefreshTokenSettings` | Mobile refresh-token lifetime: `DefaultLifetimeDays` (1), `LifetimeDaysByApplication` (appsettings: `SMA` = 30) | `RefreshTokenSettings` |
| `WebSessionSettings` | Web portal sign-in: `AccessTokenMinutes` 15, `RememberMeDays` 30, `SessionHours` 12, `ReuseGraceSeconds` 30, `CookieName` `cv_web_rt`, `CookieSameSite` `Lax`, `ServerClientKeys` | `WebSession` |
| `WebPortalSettings` | `BaseUrl` of the web portal, plus `AbsoluteUrl(path)` | `WebPortal` |

Settings classes outside `Models/`, for completeness:

- `PasswordHashingSettings` (`PasswordHashing`) and `LoginProtectionSettings` (`LoginProtection`), bound in `Extensions/LoginProtectionExtensions.cs`.
- `DatabaseValidationSettings` (`DatabaseValidation`), declared in `Services/DatabaseValidationService/DatabaseValidationService.cs`.
- `PlatformAdmin`, read directly by `PlatformAdminSeeder`.

## Known quirks

Things in the model or scripts that look wrong or surprising, found while writing this page. None is fixed here.

1. **`VB6_Company` maps to `Mobile_Conn_tbl`**, not a table called `VB6_Company`. Earlier versions of `CLAUDE.md` named the tables as `Mobile_User_tbl` and `VB6_Company`. The DbSet is named `VB6_Company`, but the `[Table]` attribute says `Mobile_Conn_tbl`.
2. **`ReplacedByUserSessionCode` is never written.** Nothing in `Services/` or `Repositories/` sets it, and the model marks it "NOT IMPLEMENTED YET". Earlier versions of `CLAUDE.md` said superseded sessions are linked through it. Either the chain isn't maintained, or it is set somewhere not found here.
3. **`[ValueConverter(typeof(EnumToStringConverter<Status>))]`** on `Company`, `CompanySubscription` and `Device.Status` is `AutoMapper.Configuration.Annotations.ValueConverterAttribute`, an AutoMapper attribute that EF ignores. The string storage really comes from `HasConversion<string>()` in `OnModelCreating`.
4. **`[HiddenFromCompanyAccounts]` is on no model property.** It is only on `CompanyReadDto` (DatabaseServer/Name/Username/Port). `CompanyReadDto.GoogleMapsApiKey` is not hidden, although the audit trail treats it as a secret.
5. **No unique index on `Company.CompanyEmail`**, although it is the company sign-in email. The same email could exist twice.
6. **Email column widths differ**: `User.UserEmail` is varchar(150), but `UserSession.UserEmail` is varchar(50), `UserActivity.UserEmail` nvarchar(100), `Device.CurrentUseBy` varchar(100), `Staff.StaffEmail` and `Company.CompanyEmail` varchar(100). A user email longer than 50 characters would not fit in `UserSession`. Unconfirmed whether the live column really is 50.
7. **Device id widths differ**: `Device.DeviceId` varchar(100), `UserSession.DeviceId` varchar(50), `UserActivity.DeviceId` nvarchar(255).
8. **Code columns differ in Unicode**: `UserSession.UserSessionCode`, `UserSession.ReplacedByUserSessionCode` and `UserSubscription.UserSubscriptionCode` are nvarchar(50), while every other code key is varchar(50). `PushDelivery.UserSessionCode`, `Notification.CompanyCode`/`ApplicationCode` and `AuditLog.ActingAsCompanyCode` are nvarchar too. Presumably these match the live database, per the 2026-11-18 annotation pass.
9. **`CreatedDateTime` types are mixed**: `datetime` on Company, Device, User, Staff, UserSession and StaffInvitation, but `datetime2` on Application, CompanySubscription, UserCompany and UserSubscription (columns added by `AddAuditTrail`). Every `ModifiedDateTime` is `datetime2`. `UserCompany.Status` and `Staff.Status` are nvarchar(20), while the other `Status` columns are varchar(50).
10. **Stale comment in `OnModelCreating`**: it mentions "the AddApplicationCodeSequence migration", but the migration is named `AddUniqueIndexesAndApplicationCodeSequence`. The header of `001_CreateCodeSequences.sql` still says Application gets no sequence, which `Seq_APP` (added by that migration) has since superseded.
11. **`004_CheckEmailDomains.sql` selects `Staff.StaffCode`**, which migration 12 dropped, so the script fails on a current database. `002_CheckBeforeUniqueIndexes.sql` also uses `StaffCode`, but it is a pre-migration check.
12. **`Notification.Source` doc comment** lists `api`, `force-logout`, `new-device-alert`. `NotificationSources` also defines `device-pending` and `unspecified`.
13. **`UserSession.RefreshTokenExpiryDays`** is a `datetime` (an expiry timestamp), not a number of days.
14. **Database foreign keys**: earlier versions of `CLAUDE.md` and migration 4 say the live database has FKs the model doesn't know about ("several with foreign keys"). Which columns they cover cannot be confirmed from the repo. The relationship diagram shows the logical links.
15. **`IX_UserSession_ReplacedByUserSessionCode`** is in the snapshot, but no migration creates it. It presumably existed before the baseline. Unconfirmed in the live database.
16. **Versions**: the snapshot `ProductVersion` is 9.0.9 (EF Core 9 packages) on a `net8.0` project. The local `dotnet-ef` tool is 9.0.10. This works, but is worth knowing when reading generated code.
17. **`Mobile_User_tbl`** maps most columns as non-nullable `string`/`DateTime`, with the key on a nullable `string?`. Only `Mobile User` is queried (`AnyAsync`), so a NULL in another column doesn't matter today. Materialising whole rows could fail on NULLs.

---
created: 2026-11-13
tags: [cloud-verification, cloudverification-api, api, database]
---

# cloudverification-api - Data Model

The entities behind `cloudverification-api`, how they relate, how their codes are generated, the three `DbContext` classes, and the tables the API reads in each customer's own database.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-api - Architecture]] · [[cloudverification-api - Auth and Access Control]] · [[cloudverification-api - Mobile Login Flow]]

Last checked against source: 2026-11-13

## Two kinds of database

| Database | Owner | What the API does with it |
| --- | --- | --- |
| `Cloud_Verification` | Greenstem, central | Reads and writes everything below through `ApplicationDbContext` and `BluetoothPrinterDbContext` |
| One per customer company | The customer, on-premise | Opens a connection at login to validate the user against two legacy VB6 tables. Read-only |

The system is multi-tenant in this sense: the central database knows every company, and each `Company` row carries the encrypted connection details of that company's own database.

## Schema management

- **Database-first.** There is no `Migrations/` folder and no migration history.
- `ApplicationDbContext` is a hand-written `partial` class. Its `OnModelCreating` only declares code defaults, enum conversions and one self-reference.
- The only schema script in the repo is `Scripts/Sql/001_CreateCodeSequences.sql`.
- `dotnet-ef` 9.0.10 is pinned as a local tool, for scaffolding rather than migrations.

Table definitions, indexes and foreign keys are therefore not visible from the repo. The relationships below are the ones the code relies on; whether the database enforces them is unknown.

## Entities

### Relationships

```
Application ──(ParentApplicationCode)──> Application        parent app and its modules
Company ──< CompanySubscription >── Application             what a company has bought
Company ──< UserCompany >── User                            who belongs to which company
UserCompany ──< UserSubscription >── CompanySubscription    which subscriptions a member may use
CompanySubscription ──< Device                              devices registered per subscription
UserSession ── UserEmail, CompanyCode, ApplicationCode, DeviceId   one row per login
Staff                                                       Greenstem admins, standalone
UserActivity                                                activity rows, standalone
```

No navigation properties exist except `UserSession.ReplacedByUserSession`. Joins are written by hand in repositories, matching on code columns.

### Application

An app that can be subscribed to. Key: `ApplicationCode`, supplied by the client (for example `WMA`, `SMA`).

- `ApplicationName`, `ApplicationDescription`, `ApplicationIcon` (URL, up to 1000 characters)
- `ParentApplicationCode` - set on a **module** to point at its parent app. The warehouse app `WMA` has modules such as `WMA-SC` (Stock Check), `WMA-SP` (Stock Picking) and `WMA-SM` (Stock Movement).

The parent and module split drives login: a user logs in to the parent app, and the modules they can use come back as `AvailableModules`.

### Company

A customer. Key: `CompanyCode` (`COMP-<n>`).

- Profile: `CompanyName`, `CompanyAddress`, `CompanyEmail`, `CompanyContactNo`, `CompanyLogo`
- Login for the company portal: `CompanyHashedPassword`, `CompanySaltedPassword`
- `Status`
- Tenant database: `DatabaseServer`, `DatabaseName`, `DatabaseUsername`, `DatabasePassword` - all four **stored encrypted** - and `DatabasePort` in clear
- `CompanyCodeReference` - the company's code in its own VB6 system, used in tenant validation
- `GoogleMapsApiKey`, `GoogleMapsMapID` - copied into mobile tokens as claims
- `CreatedDateTime`

Several companies can share one `CompanyEmail`. Website login handles that by asking which company to enter.

### CompanySubscription

A company's licence for one application. Key: `CompanySubscriptionCode` (`SUBS-<n>`).

- `CompanyCode`, `ApplicationCode`
- `Status`, `SubscriptionDate`, `ExpirationDate`
- `NumberOfEmailAccounts`, `AccessibleStartTime`, `AccessibleEndTime` - stored and shown in the admin views, **not enforced** anywhere in the code

A subscription is valid when `Status` is `Active` and `ExpirationDate` is unset or in the future.

### User

A person who logs in to the mobile apps. Key: `UserCode` (`USER-<n>`).

- `UserName`, `UserEmail`, `UserContactNo`, `UserProfileImage`
- `UserHashedPassword`, `UserSaltedPassword`
- `Status`, `CreatedDateTime`, `LastActiveDateTime`
- `LastDeviceUsed` - never written by the code

One user row can belong to many companies. `UserEmail` is the identifier used by sessions and by tenant validation.

### UserCompany

Membership of a user in a company. Key: `UserCompanyCode` (`USER-COMP-<n>`).

- `UserCode`, `CompanyCode`, `Status`
- `DatabaseValidation` - a salt used in tenant validation. Set at onboarding to the first 10 bytes of the company's password salt, base64-encoded.
- `isOffline` - returned by the salesman login so the app knows whether this member may work offline

### UserSubscription

Which of the company's subscriptions a member may use. Key: `UserSubscriptionCode` (`USER-SUBS-<n>`).

- `UserCompanyCode`, `CompanySubscriptionCode`, `SubscriptionDateTime`

### Device

A physical device registered for one company subscription. Key: `DeviceCode` (`DLK-<n>`, from the older name "device licence key").

- `DeviceId` - the identifier the app sends
- `DeviceRemarks` - a friendly name the user types on first login
- `Status` - created as `Pending`, must be made `Active` by staff
- `CompanySubscriptionCode`
- `CurrentUseBy` - email of the last user on this device
- `CreatedDateTime`, `LoginDateTime`, `LastActiveDateTime`

**A device is scoped to a company subscription, not to a user.** One phone used with a parent app that has seven modules has seven `Device` rows, one per module subscription, each approved separately.

### UserSession

One row per successful mobile login. Key: `UserSessionCode` (`SESSION-<n>`).

- `UserEmail`, `CompanyCode`, `ApplicationCode`, `DeviceId`
- `RefreshTokenHash` (SHA-256, base64), `RefreshTokenExpiryDays` (a `DateTime` despite the name: creation time plus one day)
- `CreatedDateTime`, `RevokedDateTime`, `RevokedReason`
- `FcmToken` - where to push to this session
- `ReplacedByUserSessionCode` - self-reference with `Restrict` on delete. Mapped but never set by the code.
- `IsActive` - computed: `RevokedDateTime == null`. It does not look at expiry.

A session is bound to one company. Switching company revokes it and creates a new one.

### Staff

A Greenstem administrator. Key: `StaffCode` (`STAFF-<n>`).

- `StaffName`, `StaffEmail`, `StaffHashedPassword`, `StaffSaltedPassword`
- `RoleCode` - returned at login, not used for authorization
- `FcmToken` - where to push "new device pending approval"
- `CreatedDateTime`

### UserActivity

Key: `UserActivityCode`, an identity integer. `UserEmail`, `ApplicationCode`, `ActionCode`, `ActionDateTime` (computed by the database), `DeviceId`, `DeviceInfo`, `BeforeChanges`, `AfterChanges`, `ActionResult`.

Only the bulk create, update and delete endpoints touch this table. The activity views in the admin app read log files instead; see [[cloudverification-api - Supporting Services#Audit log viewer]].

## Status

One enum, `Status`, shared by `Company`, `CompanySubscription`, `User`, `UserCompany` and `Device`. Stored as a string.

| Value | Meaning in practice |
| --- | --- |
| `Active` | The only value that grants access |
| `Pending` | New device awaiting approval |
| `Inactive`, `Suspended`, `Deleted` | All treated the same by the access check: not `Active`, so denied |

A move from `Active` to anything else triggers force logout. No other transition has a side effect.

`Role` has three values: `Admin` (staff), `Company`, `User`.

## Codes and sequences

Eight entities have a string code generated by SQL Server:

| Entity | Prefix | Sequence |
| --- | --- | --- |
| User | `USER-` | `Seq_USER` |
| Company | `COMP-` | `Seq_COMP` |
| Device | `DLK-` | `Seq_DLK` |
| UserSubscription | `USER-SUBS-` | `Seq_USER_SUBS` |
| CompanySubscription | `SUBS-` | `Seq_SUBS` |
| UserCompany | `USER-COMP-` | `Seq_USER_COMP` |
| UserSession | `SESSION-` | `Seq_SESSION` |
| Staff | `STAFF-` | `Seq_STAFF` |

How it works:

- `001_CreateCodeSequences.sql` creates one `SEQUENCE` per entity, starting after the highest existing number, and a `DEFAULT` constraint on the code column: `'COMP-' + CONVERT(VARCHAR(20), NEXT VALUE FOR dbo.Seq_COMP)`.
- `OnModelCreating` declares the same default with `HasDefaultValueSql(...).ValueGeneratedOnAdd()`, so EF Core omits the column on insert and reads the generated value back.
- The script is idempotent and safe to run while an older build that supplies its own codes is still deployed, because a default only fires when the column is omitted.

**Why**: the earlier `CodeGeneratorService` read every code and added one in application code, which can hand the same number to two concurrent inserts. A sequence cannot.

`Application.ApplicationCode` is excluded on purpose. It stays client-supplied because the code is meaningful (`WMA`, `SMA`).

Sequences are created `NO CACHE`, so numbers do not jump after a restart. Gaps still appear when an insert fails.

## The three DbContexts

| Context | Registered in DI | Database | Tables |
| --- | --- | --- | --- |
| `ApplicationDbContext` | yes | `DefaultConnection` | `Application`, `Company`, `CompanySubscription`, `Device`, `User`, `UserSubscription`, `Staff`, `UserActivity`, `UserCompany`, `UserSession` |
| `BluetoothPrinterDbContext` | yes | `DefaultConnection`, the same database | `Document_Type`, `Document_Field`, `Font_Setting`, `Printer_Hardware_Setting`, `Print_Template`, `Print_Template_Elements` |
| `DatabaseValidationDbContext` | **no** | a tenant's own database | `Mobile_User_tbl`, `Mobile_Conn_tbl` |

`DatabaseValidationDbContext` is built at runtime by `DatabaseValidationService.Create(credential)` from decrypted company credentials. It opens and closes the connection once to prove it works, and returns `null` on any failure.

## Tenant database tables

Two tables in each customer's legacy VB6 database. The API only reads them.

**`Mobile_User_tbl`** - the users the customer has enabled for mobile. Column names contain spaces.

- `Mobile User` (key) - matched against `User.UserEmail`
- `Mobile Description`, `Check By`, `Status`, `Zone Code`, `Branch Code`, `Issue By`, plus the standard VB6 audit columns

**`Mobile_Conn_tbl`** (keyless, mapped as `VB6_Company`)

- `Company Code`
- `Mobile CompanyCode` - matched against `Company.CompanyCodeReference`
- `Mobile DDNS` - matched against the decrypted `Company.DatabaseServer`
- `Mobile DBValidation` - an Argon2 hash, compared at login

How these are used is in [[cloudverification-api - Mobile Login Flow#Tenant database validation]].

## Bluetooth printer tables

Six tables that describe label and receipt layouts for Bluetooth printers. They live in the central database and use snake_case columns and string ids, unlike the rest of the schema.

| Table | Holds |
| --- | --- |
| `Document_Type` | Kinds of printable document. `parent_type_id` and `is_detail` model header and detail sections |
| `Document_Field` | The data fields a document type offers: `field_code`, `field_label`, `data_type`, `format_pattern` |
| `Font_Setting` | Fonts: family, TTF file name and URL, default size, bold, italic, default flag |
| `Printer_Hardware_Setting` | Per company: dots per mm, paper mode, command standard, density, speed, direction, reference offsets, default printer MAC address and name |
| `Print_Template` | Per company: a layout for one document type and one hardware setting, with paper size, section, row height, rows per page, default and active flags |
| `Print_Template_Elements` | The elements on a template: position and size in dots, rotation, static text or field code with prefix and suffix, font, alignment, barcode settings, QR settings, line thickness, image URL or bytes |

`Printer_Hardware_Setting` and `Print_Template` carry a `company_code`. The others are global.

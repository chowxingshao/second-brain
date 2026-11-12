---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Activity

Activity is a structured daily work log that replaces the team's end-of-day WhatsApp report. Every employee logs short entries for the work they did (who it was for, what was done, how it ended); colleagues in the same department read the feed, everyone gets analytics, Admins get a report that names who has not logged anything, and Super-Admins clean up duplicate customer names. It has a real backend module (`GMA.Modules.Activity`) and a matching mobile feature; it is not mobile-only.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Department]] · [[GMA Module - Identity]] · [[GMA Module - Dashboard]] · [[GMA - Auth and Security]]

Last checked against source: 2026-11-12

## What it does

| Use case | Slice (`Features/`) | Who |
| --- | --- | --- |
| Log one entry | `CreateActivityEntry` | Any signed-in user (always as themselves) |
| Log a whole day at once (bulk paste) | `CreateActivityEntries` | Any signed-in user |
| Read the feed (Mine or Team) | `ListActivityEntries` | Any signed-in user, department-scoped |
| Edit an entry | `UpdateActivityEntry` | Author only, admins included |
| Delete an entry | `DeleteActivityEntry` | Author, or Admin/Super-Admin within the feed they can read |
| Customer-name autocomplete | `ListActivityCustomers` | Any signed-in user |
| Analytics (daily volume, status split, top customers, per person) | `GetActivityAnalytics` | Any signed-in user, department-scoped |
| Management report, including who logged nothing | `GetActivityReport` | Admin, Super-Admin (`Activity.ViewReport`) |
| List customer names with duplicates | `ListCustomerNames` | Super-Admin (`Activity.ManageCustomers`) |
| Merge spellings into one customer | `MergeCustomerNames` | Super-Admin |
| List and delete customer aliases | `ListCustomerAliases`, `DeleteCustomerAlias` | Super-Admin |

## Domain rules

### An entry

- `UserId`: always the caller. Nobody can log on someone else's behalf.
- `ActivityDate`: the working day the work belongs to, not the day it was typed. Back-filling yesterday is normal. Future dates are rejected (`Activity.FutureDate`).
- `Kind`: `Customer` (work for an outside company) or `Internal` (work for Greenstem itself). Deliberately only two values.
- `Customer`: the company name for a `Customer` entry, or an optional project/area name for an `Internal` one. Up to 160 characters.
- `ContactPerson`: the person on the customer's side who asked. Free text, up to 120 characters, never normalised.
  - A `Customer` entry needs a company **or** a contact person, not both (`Activity.CustomerRequired`). A row with only a contact counts as "no company yet" and can be fixed later.
- `Description`: what was done. Required, up to 1,000 characters.
- `Status`: `Done`, `Pending` (blocked or waiting), `FollowUp` (needs another visit or call), `InProgress` (being worked on, not blocked). Stored as text.
- `Remark`: optional, up to 500 characters; typically what a `Pending` entry waits on.
- `DepartmentId`: a snapshot of the author's department at write time, never re-synced. It exists so the report can filter by department in SQL.
- There is no separate time field. `CreatedOn` is when the line was logged. All rows from one bulk save share one `CreatedOn`, so clients can group them as one posting. When `CreatedOn`'s date differs from `ActivityDate`, the entry was written up later.
- Author name, avatar and department are resolved at read time, not stored.
- No notifications are sent; dozens of entries a day would flood the bell.

### Customer names

- Customer is free text on purpose: there is no customer master in GMA, and requiring one would block work for unregistered customers.
- `Customer` keeps the typed form with outer spaces trimmed and inner runs of spaces collapsed. `CustomerKey` is that upper-cased; filtering, grouping and autocomplete use it. So "ZETWIND Enterprise" and "zetwind  enterprise" are one customer.
- Autocomplete returns the spelling most of the team uses (highest row count, ties alphabetical), not the most recent one, so the list converges instead of drifting.
- Customer-facing aggregates filter on `Kind = Customer` first, so internal project names never show up as "top customers".

### Customer aliases and merging

- A `CustomerAlias` row says "this spelling means that customer".
- Aliases are applied at write time: every create and update resolves the typed name through the alias table before storing it. Read paths need no join.
- A merge does two things in one transaction: it back-fills existing entries to the canonical name, and it records aliases so future entries are canonicalised.
- Aliases are always one hop: merging B into C also repoints anything that pointed at B.
- At most 50 spellings per merge. An alias cannot point at itself (`Activity.AliasSelfReference`).
- A merge is not reversible. Deleting an alias only stops future redirects; entries already rewritten keep the new name.
- Super-Admin only, including the read screen, because a merge rewrites rows in every department and an Admin can only read their own.

### Scope (who sees which rows)

- The department is a boundary, not a filter. Everyone except a Super-Admin reads only their own department's entries; a `departmentId` they send is ignored.
- You always see your own entries, even ones logged before you joined a department or in a previous department.
- An entry with no department snapshot is visible only to its author and Super-Admins.
- A Super-Admin reads across departments; `departmentId` is an optional narrowing for them.
- Scope is applied first and cannot be widened by any filter, sort or search.
- The report is Admin+ **and** department-scoped.

### Edit and delete

- Only the author may edit, even an Admin may not. An entry is a record of what a person says they did.
- The author may always delete. A manager (Admin or Super-Admin) may delete entries they can see in their scope, for moderation. Outside scope returns `Activity.OutOfScope`.

### Aggregates

- Analytics and report cap the range at 366 days (`Activity.RangeTooLarge`) and aggregate in SQL.
- Analytics return a daily point for every day in the range, including zero days, because an empty day is a finding.
- Analytics are open to everyone because they only summarise rows the caller can already read. The report is gated because it also lists people from the active-user roster who logged **nothing**, which the feed does not reveal.
- Bulk save: at most 50 rows, all-or-nothing (`Activity.BulkEmpty`, `Activity.BulkTooLarge`). The client parses the pasted text into rows and the user reviews them before sending; the server only receives clean rows.

## API

Base route: `/api/v1/activities`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/` | Any user | Log one entry |
| POST | `/bulk` | Any user | Log up to 50 entries at once |
| GET | `/` | Any user | Feed; cursor by default, offset with `?page=` |
| PUT | `/{id}` | Author | Edit an entry |
| DELETE | `/{id}` | Author or manager in scope | Delete an entry |
| GET | `/customers?q=` | Any user | Customer names in use, most-used first |
| GET | `/analytics?from=&to=&departmentId=` | Any user | Volume, status split, top customers and internal projects, per-person volume |
| GET | `/report?from=&to=&departmentId=` | Admin, Super-Admin | Totals, per-person counts by status, top customers, people who logged nothing |
| GET | `/customers/names` | Super-Admin | Customer names for the dedupe screen |
| POST | `/customers/merge` | Super-Admin | Merge spellings into one name |
| GET | `/customers/aliases` | Super-Admin | List aliases |
| DELETE | `/customers/aliases/{aliasKey}` | Super-Admin | Remove an alias (future redirects only) |

Feed query parameters: `scope=mine`, `userId`, `customer`, `kind`, `noCompany` (customer entries with a contact but no company, a data-quality worklist), `status`, `departmentId` (Super-Admin only), `search` or `q`, plus generic filters such as `activityDate.gte`/`activityDate.lte`, `status.in`, `kind.in`, and `sort`. Default sort is newest working day, then newest logged.

## Data

Schema `activity` (`ActivityDbContext`, migration `InitialActivity`, 2026-08-26).

- `activity_entries`: `UserId`, `DepartmentId` (snapshot), `ActivityDate`, `Kind`, `Customer`, `CustomerKey`, `ContactPerson`, `Description`, `Status` (text), `Remark`, audit columns.
- `customer_aliases`: alias key pointing at the canonical name.

## Mobile

Feature slice `lib/features/activity`.

- **Screens**:
  - `ActivityScreen`: the feed with a Mine/Team toggle (same endpoint with or without `scope=mine`), cursor-paginated.
  - `ActivityFormScreen`: log or edit one entry.
  - `ActivityBulkScreen`: paste a whole day; `activity_bulk_parser.dart` turns the text into rows for review.
  - `ActivityAnalyticsScreen`: charts for any user (volume strip, status split bar, ranking lists).
  - `ActivityReportScreen`: Admin and Super-Admin.
  - `ActivityCustomerNamesScreen`: Super-Admin dedupe and merge tool, with alias rows.
- **Role gating**: reads `currentUserProvider` to show the report and customer-name screens only to the right roles. The client must not build a department filter for non-Super-Admins; the server ignores it anyway.
- **Data model notes**: analytics never name people who logged nothing; only the report does. The same stat shape is reused for top customers and top internal projects.
- **Naming**: `activity_ranking_list.dart` ranks people or customers by entry count inside this feature. It is unrelated to any attendance leaderboard and to Engagement.
- **Offline/caching**: none.

## Status and gaps

Implemented on both backend and mobile.

- **2026-08-26**: module created (feed, bulk, customers autocomplete, report, analytics).
- **2026-08-29**: plural-to-singular module rename; Activity was already singular and kept its `/activities` route.
- Later work visible in source but not in the changelog: `Kind` (Customer/Internal), `ContactPerson`, the `InProgress` status, department scoping, the `noCompany` filter, and the customer alias/merge tool.

Known limitations:

- No customer master; aliases are the only cleanup mechanism, and a merge cannot be undone.
- The department snapshot never follows a person who moves department, so their old entries stay in the old department's feed.

## Open questions

- **Not in the main API docs.** Activity is registered in `ApplicationModules.cs` and listed in `02-architecture.md`'s tier table, but `04-modules.md`, `05-api-reference.md` and `01-overview.md` do not describe it. The only backend description is the 2026-08-26 changelog entry.
- **Feed visibility changed without a changelog entry.** The 2026-08-26 changelog says "everyone can read the whole feed". The current source (`ActivityScope.cs`) and the mobile doc say non-Super-Admins see only their own department. When and why this changed is not recorded.
- **Wrong route in the Dashboard docs.** `05-api-reference.md` and the 2026-09-10 changelog point to `GET /api/v1/activity` and `/api/v1/activity/analytics`; the real base is `/api/v1/activities`.
- **Who may delete.** The 2026-08-26 changelog says Admin or Super-Admin can delete any entry. The source limits an Admin to their own department. The source is current.

## Source docs

- `gma-api/docs/CHANGELOG.md` — 2026-08-26 entry (module creation) and 2026-08-29 rename note
- `gma-api/docs/02-architecture.md` — tier table listing Activity as a feature module
- `gma-api/src/Modules/GMA.Modules.Activity/` — `Domain/ActivityEntry.cs`, `Domain/ActivityKind.cs`, `Domain/ActivityStatus.cs`, `Domain/CustomerAlias.cs`, `ActivityScope.cs`, `ActivityPolicies.cs`, `Features/*`
- `gma-api/src/GMA.Api/ApplicationModules.cs` — confirms the module is registered
- `gma_mobile/docs/features/activity.md` — mobile slice, screens, RBAC tiers
- `gma_mobile/lib/core/network/api_endpoints.dart` — `/activities` routes used by the app

---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Activity

The `gma-web` side of the Activity module: the daily work log that replaces the end-of-day WhatsApp report. Staff log what they did, read their department's feed and analytics; Admins get a report of who logged nothing, with CSV export; Super-Admins reconcile customer spellings. What the module does, its business rules, endpoints and data are in [[gma-api Module - Activity]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Activity]] · [[gma-mobile Feature - Activity]] · [[gma-web Feature - Walkthrough]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/activity/` (`api.ts`, `activity-composer.tsx`, `activity-feed.tsx`, `activity-filter-bar.tsx`, `activity-analytics.tsx`, `customer-input.tsx`, `department-picker.tsx`, `person-picker.tsx`, `day-stepper.tsx`, `parse.ts`, `highlight.tsx`). Charts come from `features/dashboard/charts` (`ActivityStrip`, `RankedBars`).

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/activity` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; "Activity log" is in `EMPLOYEE_NAV_ITEMS` for everyone |
| `/admin/activity` | Admin and Super-Admin | `AdminGate`: non-managers go to `/dashboard`. `ADMIN_NAV` lists "Activity report" with `minRole: 'Admin'`, and `canAccessAdminRoute` enforces it. The API gates the report the same way |
| `/admin/activity/customers` | Super-Admin | `AdminGate` lets any Admin in (no nav entry, so the route inherits `/admin/activity`'s `Admin`). The page itself shows "Super-Admin only" to an Admin, a UX guard on top of the API's `403`. Only a Super-Admin sees the "Customer names" button that leads there |

- Inside `/activity`, the role changes two things: `isManager(role)` turns on the person filter (Team view only) and the delete menu item on other people's entries.
- Department scope is the API's rule, not the page's. `DepartmentPicker` is a real dropdown (All departments plus each department) only for a Super-Admin. Everyone else gets a static label naming their own department, because the API ignores `departmentId` from non-Super-Admins. A person with no department sees only their own entries.

### Staff page (`/activity`)

- **Views**: Team, Mine, Analytics. Mine sends `scope=mine`; Team sends `scope=all`.
- **Day stepper** (`DayStepper`): defaults to today, steps back one day at a time, never past today. Clearing the day ("Search all dates") switches the feed from one offset page of up to 100 (`useActivityPage`) to the cursor feed (`useActivityFeed`) with Load more. A single day with more than 100 entries says "Showing the first 100 of N".
- **Filter bar** (`ActivityFilterBar`): live search (350 ms), and a collapsible panel with customer, kind, status and, for managers on Team, a person (`PersonPicker` over `UserPicker`). Search marks hits inside company, contact, task and remark (`Highlight`). Switching away from Team clears the person.
- **Feed** (`ActivityFeed`): day, then person, then kind, then "batches". Rows saved within five minutes of each other by the same person read as one posting, and a mixed-kind save shows its timestamp once. An entry shows company or project, contact, what was done, status and remark.
  - **Edit**: only the author (`isMine`), through a dialog with date, kind, subject, contact, description, status and remark. It is the same rule as the API ("only the author may edit, even an Admin").
  - **Delete**: the author, or any manager (`canModerate`), from the row menu. There is no confirmation. A failure shows an alert above the feed.
- **Composer** (`ActivityComposer`): collapsed by default ("What did you do today?"), then a form of rows saved in one `POST /activities/bulk` for one date (not after today).
  - Each row: kind, company or project, an optional contact (customer rows), description (1000), status.
  - The kind (a customer, or "Us") is remembered per browser in `localStorage` (`gma.activity.kind`); a per-row toggle covers a mixed day.
  - **Paste mode** (`parse.ts`, `parseActivityLines`): one job per line, `COMPANY - what was done - status`. It strips bullets and numbering, treats a leading `#` or `internal:` as internal work, and guesses status from words (done, pending, kiv, follow up, wip). The user reviews the rows before saving, and pasted rows are appended to anything already typed.
  - A row that is half-typed blocks nothing but is dropped silently from the save; the form says there is an incomplete row. `isActivityRowComplete` mirrors the server rule so the Save button can grey out.
  - `CustomerInput` is a small controlled listbox over `GET /activities/customers` (250 ms debounce, 5-minute `staleTime`, at most eight suggestions, separate pools for customers and internal projects).
- **Analytics view**: `ActivityAnalyticsPanel` for the last 7, 14 or 30 days, scoped by the department picker: totals, status split, a zero-filled daily strip, top customers, top internal projects, per-person volume, and the count of entries that name only a contact. The query has no `enabled` flag, so it runs on every visit to the page, including when the Team or Mine view is showing.
- **Tour**: `web.activity.v3`, `web.activity.person.v1` and `web.activity.analytics.v2` on `/activity` ([[gma-web Feature - Walkthrough]]).

### Admin report (`/admin/activity`)

- **Range**: Today, This week (Monday-first), This month or Custom (date pickers, capped at today). Department: a Super-Admin picks, an Admin is fixed to their own department's label, and the first load starts on the caller's own department for an Admin and on All departments for a Super-Admin.
- **Panels**: three stat cards (entries logged, people who logged, not logged yet), a "Nothing logged for this period" chip list (the reason the report is Admin-only), the analytics panel without its per-person bars, a per-person table with status split and last entry (click a person to filter the entries table below), then the entries table (25 per page, offset mode with page count).
- **No-company worklist**: a toggle appears when the analytics report any entries that name only a contact, and filters the table to them (`noCompany`).
- **Export CSV** (`useExportActivities`): walks the same filtered query 100 rows at a time up to 5,000 rows, writes `activity-<from>-to-<to>.csv`, and warns when capped. It exports what the filters select, not the visible page.
- The table is read-only: no edit or delete here.
- **Tours**: `web.activity.admin.v2` on this page and `web.activity.customers.v1` on the customers page.

### Customer names (`/admin/activity/customers`)

- Lists every customer name alphabetically (not by volume, so near-duplicates sit together) with entry count, number of people who typed it, first and last use, and a flag on names typed once by one person.
- Tick names, choose the canonical spelling (defaults to the most-used of the ticked names) and merge. The dialog shows the entry count first; a merge cannot be undone. After a merge the page reports entries moved and aliases created.
- A second list shows existing aliases grouped by canonical name, each removable. Removing one only stops future redirects.
- Search is debounced at 350 ms.

### Data hooks and query keys

All in `features/activity/api.ts`, under the key `['activity', ...]`: `feed`, `page`, `customers`, `report`, `analytics`, `customer-names`, `customer-aliases`.

| Hook | Notes |
| --- | --- |
| `useActivityFeed`, `useActivityPage` | Cursor and offset reads of `GET /activities`. The page variant keeps the previous data while the next loads |
| `useActivityAnalytics`, `useActivityReport` | Keep previous data on a range or department change, so charts do not flash a skeleton |
| `useActivityCustomers` | Autocomplete |
| `useCreateActivities`, `useCreateActivity`, `useUpdateActivity`, `useDeleteActivity`, `useMergeCustomers`, `useDeleteCustomerAlias` | Every one invalidates the whole `['activity']` tree. `useCreateActivity` (single row) has no caller; the composer uses the bulk hook |
| `useExportActivities` | Mutation that pages through the feed |

- No polling and no realtime channel (30 s `staleTime`, no refetch on window focus). The API sends no notifications for activity.

## Open questions

- **Possible issue:** [[gma-api Module - Activity]] caps a bulk save at 50 rows, all or nothing. `ActivityComposer` filters complete rows and sends them all, and paste mode appends however many lines are pasted. A day of more than 50 lines fails with the API's error and the user has to split it by hand.
- **Possible issue:** the same note caps a merge at 50 spellings. The customer-names page lets any number of rows be ticked and sends them all.
- [[gma-api Module - Activity]] says an Admin may delete an entry only within the feed they can read. The web shows Delete on every entry that appears in the feed for any manager, which is the same set because the feed is already scoped. If the scope ever widened on the API side, the web would offer deletes the API refuses.
- The `scope` value `all` that the Team view sends is not in [[gma-api Module - Activity]], which documents only `scope=mine`. It is probably ignored.
- [[gma-mobile Feature - Activity]] has a separate bulk screen. The web puts the same flow inside the composer.
- [[gma-api Module - Activity]] and [[gma-mobile Feature - Activity]] do not mention the web; this note now covers it.

## Source docs

- [src/features/activity/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/api.ts) - types, hooks, query keys, CSV export walker
- [src/features/activity/activity-feed.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/activity-feed.tsx) - grouping, edit and delete
- [src/features/activity/activity-composer.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/activity-composer.tsx) and [parse.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/parse.ts) - entry form and paste parser
- [src/features/activity/activity-filter-bar.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/activity-filter-bar.tsx), [department-picker.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/department-picker.tsx), [customer-input.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/customer-input.tsx) - filters and pickers
- [src/features/activity/activity-analytics.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/activity/activity-analytics.tsx) - analytics panel
- [src/app/(app)/activity/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/activity/page.tsx) - staff page
- [src/app/admin/activity/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/activity/page.tsx) - admin report
- [src/app/admin/activity/customers/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/activity/customers/page.tsx) - customer names and merge
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) and [admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - role gating
- [src/features/walkthrough/tours/activity.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/activity.ts) - the five activity tours

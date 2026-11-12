---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Department

Department is a small platform module that holds Greenstem's list of departments (a name and an optional short code such as `IT`). Super-Admins create, rename and delete departments; everyone else only reads the list, mostly through department pickers in user, event and ticket forms. Other modules reach it through the `IDepartmentDirectory` port, never by referencing the module.

Related: [[GMA Module - Identity]] · [[GMA Module - Auth]] · [[GMA Module - Leave]] · [[GMA Module - Tickets]] · [[GMA Module - Events]] · [[GMA - API Architecture]] · [[Greenstem Management]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Slice (`Features/`) |
| --- | --- | --- |
| List departments, with optional name/code search | Any signed-in user | `ListDepartments` |
| Create a department | Super-Admin | `CreateDepartment` |
| Rename or recode a department | Super-Admin | `UpdateDepartment` |
| Delete a department (blocked while users are assigned) | Super-Admin | `DeleteDepartment` |
| Validate a department and read its name or code for other modules | System | `DepartmentDirectory` (implements `IDepartmentDirectory`) |

`IDepartmentDirectory` offers: `ExistsAsync`, `GetNameAsync`, `GetNamesAsync` (batch), `GetBriefAsync` (name + code; Tickets uses the code as its ticket-key prefix, e.g. `IT-1024`) and `ListBriefsAsync` (every department, for per-department admin configuration).

## Domain rules

- A department has `Name` (required, at most 128 characters, unique) and `Code` (optional, at most 32 characters).
- A duplicate name fails with `409 Department.Exists` on create and update.
- Delete fails with `409 Department.InUse` while any user is still assigned. The check goes through the Identity port `IUserDirectory.AnyInDepartmentAsync`, so admins must reassign users first.
- Missing department on update or delete: `404 Department.NotFound`. Identity also returns `400 Department.NotFound` when a user is created or edited with an unknown department id.
- Changing a user's department (done in Identity, not here) ends that user's sessions, because the department id is baked into the access token as the `dept` claim.
- The list is not paginated. Departments are assumed to be a small, bounded set. It is ordered by name.
- Audited entity (`CreatedOn/By`, `ModifiedOn/By`).

## API

Base route: `/api/v1/departments`.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/departments?search=` | Any signed-in user | Bare array of `{ id, name, code }`; `search` matches a substring of name or code |
| POST | `/departments` | Super-Admin (`Department.Manage`) | `{ name, code? }` → `201 { id }` |
| PUT | `/departments/{id}` | Super-Admin | `{ name, code? }` → `204` |
| DELETE | `/departments/{id}` | Super-Admin | `204`; `409 Department.InUse` if users are assigned |

Assigning a user to a department is an Identity route: `PUT /users/{id}/department` or `PUT /users/{id}` (see [[GMA Module - Identity]]).

## Data

- Schema `department`, `DepartmentDbContext`, initial migration `InitialDepartment` (2026-06-29).
- Table `departments`: `Id`, `Name` (unique index), `Code`, audit columns.
- Users point at a department by `identity.users.DepartmentId`. There is no database foreign key across the two schemas; validity is checked in code through the port.

## Mobile

Slice `lib/features/department/`.

- Entity `Department` (`id`, `name`, optional `code`).
- Screens: `DepartmentsScreen` (list and delete) and `DepartmentFormScreen` (shared create and edit form), routed at `/departments` and `/departments/form`.
- The drawer shows the "Departments" entry only when `Role.canManageDepartments` (Super-Admin) is true. The screen itself does no extra role check.
- `DepartmentsController` backs both the management screen and the department pickers in `identity`'s invite and edit-user forms. Create, update and delete call the repository directly and then invalidate the controller so both consumers refresh.
- A delete that fails with `Department.InUse` is shown as an error; the client does not pre-check.
- No pagination, no caching beyond the provider.

## Status and gaps

- **Implemented.** Small CRUD module.
- History: departments started inside Identity (`identity.departments`) and now live in their own module and schema. The exact split date is not recorded in the changelog sections checked.
- No department-level permissions exist here. Department scoping, where it exists, is done by consuming modules (for example Tickets queues).

## Open questions

- `04-modules.md` (Identity section) and `05-api-reference.md` still say departments are managed in Identity, stored in `identity.departments`, under policy `Identity.ManageDepartments`. Source has a separate module, table `department.departments` and policy `Department.Manage`. `gma_mobile/docs/features/department.md` repeats the old policy name and says the feature mirrors the Identity module.
- The `search` query parameter on `GET /departments` exists in source but is not documented in `05-api-reference.md`.
- When the module was split out of Identity, and whether the old `identity.departments` table was migrated or dropped, could not be confirmed from the docs read.
- `07-security-and-auth.md` says an `Admin` approves "within their department". No department scoping for Admins was found in Leave; see [[GMA Module - Leave]].

## Source docs

- `gma-api/docs/04-modules.md` — Identity section, "Departments" paragraph (stale location)
- `gma-api/docs/05-api-reference.md` — "Identity — Departments"
- `gma-api/docs/01-overview.md` — platform module table (lists Department separately)
- `gma-api/src/Modules/GMA.Modules.Department/` — `Domain/Department.cs`, `Features/`, `DepartmentPolicies.cs`, `DepartmentDirectory.cs`, `Persistence/DepartmentDbContext.cs`
- `gma-api/src/GMA.Contracts/Identity/IDepartmentDirectory.cs` — the port
- `gma_mobile/docs/features/department.md` — mobile department slice

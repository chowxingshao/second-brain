---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Department

The `gma-web` side of the Department module: a Super-Admin page to create, rename and delete departments, and the `useDepartments` hook that every department picker and filter in the app reads. What the module does, its business rules, endpoints and data are in [[gma-api Module - Department]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Department]] · [[gma-mobile Feature - Department]] · [[gma-web Feature - Identity]] · [[gma-web - Architecture]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/departments/` (`api.ts`, `department-dialog.tsx`) and the page `src/app/admin/departments/page.tsx`.

### Route and who can open it

| Route | Who | Guard |
| --- | --- | --- |
| `/admin/departments` | Super-Admin | `AdminGate` → `canAccessAdminRoute`, from `minRole: 'Super-Admin'` in `nav-config.ts` |

This matches the API: create, update and delete require Super-Admin ([[gma-api Module - Department]]). The page does no role check of its own.

### Page

- Search box (350 ms debounce, server-side `search`), then a table of name and code with edit and delete icons.
- **New department** and **Edit** share `DepartmentDialog`: name (required) and code (optional). Blank code is sent as absent.
- **Delete** opens a confirmation dialog ("This can't be undone"). If the API refuses because users are assigned (`Department.InUse`), the dialog stays open and shows the message; the client does not pre-check.
- Empty state: "Create your first department", or "No departments match your search" while searching.

### Data hooks and query keys

All in `api.ts`, base key `['departments']`; every mutation invalidates it.

| Hook | Notes |
| --- | --- |
| `useDepartments(search?)` | `GET /departments`, a bare array. Key adds the search term. Open to any signed-in user |
| `useCreateDepartment`, `useUpdateDepartment`, `useDeleteDepartment` | `POST`, `PUT /departments/{id}`, `DELETE` |

### Who else reads departments

`useDepartments()` with no argument backs department pickers and filters across the app: the invite and edit user dialogs ([[gma-web Feature - Identity]]), ticket filters, the new-ticket dialog and ticket-type designer, link picker ([[gma-web Feature - Tickets]]), form audiences ([[gma-web Feature - Forms]]), event audiences ([[gma-web Feature - Events]]), the activity department picker ([[gma-web Feature - Activity]]) and leave balances ([[gma-web Feature - Leave]]). Those notes describe their own use; this one owns the list.

## Open questions

- None against [[gma-api Module - Department]] or [[gma-mobile Feature - Department]]. All three agree: Super-Admin manages, everyone reads, delete is blocked while in use. The stale policy name the mobile note flags (`Identity.ManageDepartments`) does not appear in the web code.

## Source docs

- [src/features/departments/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/departments/api.ts) - hooks and query keys
- [src/features/departments/department-dialog.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/departments/department-dialog.tsx) - create and edit form
- [src/app/admin/departments/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/departments/page.tsx) - the Departments page
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - `minRole` for the route

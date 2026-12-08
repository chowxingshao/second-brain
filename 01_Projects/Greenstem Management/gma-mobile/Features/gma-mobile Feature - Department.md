---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Department

The `gma-mobile` side of the Department module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Department]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Department]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Department]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/department/`.

- Entity `Department` (`id`, `name`, optional `code`).
- Screens: `DepartmentsScreen` (list and delete) and `DepartmentFormScreen` (shared create and edit form), routed at `/departments` and `/departments/form`.
- The drawer shows the "Departments" entry only when `Role.canManageDepartments` (Super-Admin) is true. The screen itself does no extra role check.
- `DepartmentsController` backs both the management screen and the department pickers in `identity`'s invite and edit-user forms. Create, update and delete call the repository directly and then invalidate the controller so both consumers refresh.
- A delete that fails with `Department.InUse` is shown as an error; the client does not pre-check.
- No pagination, no caching beyond the provider.

## Open questions

- `04-modules.md` (Identity section) and `05-api-reference.md` still say departments are managed in Identity, stored in `identity.departments`, under policy `Identity.ManageDepartments`. Source has a separate module, table `department.departments` and policy `Department.Manage`. [docs/features/department.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/department.md) repeats the old policy name and says the feature mirrors the Identity module.

## Source docs

- [docs/features/department.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/department.md) — mobile department slice

---
created: 2026-11-17
tags: [warehouse, warehouse-mobile, feature, dashboard]
status: active
---

# warehouse-mobile Feature - Dashboard

The module list the operator lands on after login. It shows only the warehouse modules the company subscribes to, as returned by Cloud Verification in `availableModules`, in a fixed order. Tapping one opens that module's start screen. It has no backend calls of its own and no state beyond what [[warehouse-mobile Feature - Authentication|Authentication]] stored.

Related: [[warehouse-mobile]] · [[warehouse-mobile - Architecture]] · [[warehouse-mobile Feature - Authentication]] · [[warehouse-mobile Feature - Settings]]

Last checked against source: 2026-11-17, commit `15d7a74`.

Source: [module_selection_page.dart](https://github.com/WeiYuanGreenStem/warehouse_application/blob/15d7a74/lib/features/dashboard/presentation/pages/module_selection_page.dart)

## Screen

- Header: "Select Module" and "Hello, <name>". The avatar opens [[warehouse-mobile Feature - Settings|the profile and settings page]].
- One card per available module. With none: "No modules are available for this account yet."
- Log out asks for confirmation, then clears the session.

## Modules

Codes are normalised to upper case, and a code without the `WMA-` prefix gets one. The list sorts in this order; unknown codes go last, alphabetically.

| Order | Code | Opens | Note |
| --- | --- | --- | --- |
| 1 | `WMA-PT` | Progress Tracker | [[warehouse-mobile Feature - Progress Tracker]] |
| 2 | `WMA-SP` | New picks | [[warehouse-mobile Feature - Picking and Returns]] |
| 3 | `WMA-SV` | My verifications | [[warehouse-mobile Feature - Stock Verification]] |
| 4 | `WMA-PK` | New packing jobs | [[warehouse-mobile Feature - Packing Check]] |
| 5 | `WMA-SC` | New checks | [[warehouse-mobile Feature - Stock Check]] |
| 6 | `WMA-SC-NB` | Nothing (destination commented out) | "is not available in this build yet" |
| 7 | `WMA-SM` | Log movement | [[warehouse-mobile Feature - Stock Movement]] |
| 8 | `WMA-ST` | Add stock take entry | [[warehouse-mobile Feature - Stock Take]] |
| 9 | `WMA-SI` | Stock search | [[warehouse-mobile Feature - Stock Information]] |
| 10 | `WMA-DI` | Document search | [[warehouse-mobile Feature - Document Information]] |

The tapped module code is saved as `selected_module_code` in secure storage before navigating.

## Gotchas

- Module visibility is decided entirely by the subscription data from [[Cloud Verification]]. The [[warehouse-api]] does **not** check module access on its endpoints, so hiding a module in the app is not a security boundary.
- A company subscribed to `WMA-SC-NB` sees a card that only shows a warning.

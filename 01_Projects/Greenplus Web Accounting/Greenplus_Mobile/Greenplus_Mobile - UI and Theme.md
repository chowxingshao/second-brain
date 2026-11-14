---
created: 2026-11-14
status: active
tags: [greenplus, mobile, flutter, ui]
---

# Greenplus_Mobile - UI and Theme

Source: [theme code at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared/theme), [shared widgets](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared/widgets), [UI conventions](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/11-ui-conventions.md). Related: [[Greenplus_Mobile - Architecture]].

## Visual system

[AppTheme](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/theme/app_theme.dart) assembles Material 3 `ThemeData` from semantic colors, text styles and component themes. The two shipped worlds are **Workshop Light** and **Workshop Dark**; the default light world uses green `#1CB85D` on a white surface, and the dark world keeps the green accent against charcoal chrome. Semantic success, warning and error colors retain their meanings. [AppColorScheme](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/theme/app_color_scheme.dart) owns the palette. Text and spacing come from [resource tokens](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared/theme/resources); motion has [central defaults](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/theme/app_motion.dart).

Shared component themes cover app bar, drawer, cards, buttons, inputs, chips, dialogs, bottom sheets, navigation, feedback and pickers. Business screens should use these semantic components rather than selecting raw colors or making one-off controls. [Theme controllers](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared/theme) and preferences persist the user's visual choices.

## Screen patterns

- The [drawer](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/widgets/layouts/app_drawer/app_drawer.dart) groups Workshop, Customer, Maintenance and Account destinations, with role/access gates affecting visible actions.
- [SectionedFormScaffold](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/widgets/forms/sectioned_form_scaffold/sectioned_form_scaffold.dart) gives document forms a common section, action and validation structure. Their sections still follow each document's data: job order has five, invoice four, appointment one.
- Shared [form controls](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared/widgets/forms) include text, date/time, dropdown, checkbox and media fields. Workshop-specific [stock detail](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/shared/stock_detail), [image pickers](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/shared/image_picker) and [document navigation](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/features/workshop/shared/document_navigation) sit near the business features.
- [Async and state views](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/shared/widgets/states) handle loading, empty and error states consistently; the list/card skeletons preserve layout while data loads.

## Feature-specific differences

The job order uses a plain image grid, while job sheet and invoice use before/after groups. Blueprint editors and warning-light grids belong only to documents that need them. A quote's transfer lock differs from an invoice's module lock. Shared styling should not erase these business differences; see the seven feature notes under [[Greenplus_Mobile - Workshop Features]].

The repository also contains [English, Malay and Chinese localization resources](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/l10n). When adding a control, wire its copy through localization and shared theme tokens.

## Component ownership

The [UI conventions guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/11-ui-conventions.md) distinguishes three levels. A reusable concept belongs under `shared/widgets/<component>` and gets theme tokens; a feature-only section belongs under that feature's `presentation/widgets`; a tiny one-off can remain private to a screen. List rows usually compose `AppCard` and a feature-specific child. `AppCard` offers outlined, elevated and filled surface variants; it does not impose a fixed header/slot schema on every business card.

| Need | Existing component family |
| --- | --- |
| Standard screen chrome | `AppScaffold`, `AppAppBar`, `AppDrawer` |
| Long business form | `SectionedFormScaffold`, `FormSection`, shared input/date/dropdown controls |
| Async list | `AppAsyncView`, `AppListView`, empty/error views and skeletons |
| Confirmation or selection | Shared dialog and bottom-sheet helpers |
| Document-specific media | Workshop image pickers, blueprint editor and image viewer |
| Permission-aware action | `RoleGate` and `AccessGate` around UI affordances |

Theme assembly has two layers: Material `ColorScheme`/`TextTheme` for Flutter controls, and `AppColors`/`AppTextStyles` extensions for semantic app usage. Sizing and motion tokens live in shared resources rather than a page's magic numbers. [AppTone](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/shared/theme/enums/app_tone.dart) expresses intent such as success, warning or error; it should not be reinterpreted as a document-specific status enum. Color-scheme and font controllers allow runtime changes; a new page should react to them through theme accessors.

The screen conventions also call for small named widget classes when a section is reused or grows hard to scan. That rule helps keep document forms readable despite their many fields. The current workshop forms do use private builder methods in places; follow the current component contract and improve extraction when touching a large screen, without assuming the guide is a complete description of every implementation detail.


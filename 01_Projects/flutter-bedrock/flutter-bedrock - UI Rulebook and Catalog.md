---
created: 2026-11-16
tags: [flutter-bedrock, flutter, ui, components, catalog]
---

# flutter-bedrock - UI Rulebook and Catalog

The shared widget library is a control boundary, similar in purpose to `react-bedrock/src/components/ui`, but adapted to native Flutter. I use wrappers when a Material control needs consistent labels, geometry, states, behavior or theming across screens. I leave layout and text primitives native. Product-specific compositions stay beside a feature screen rather than becoming general-purpose widgets with one product's assumptions. [UI conventions](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ui-conventions.md) · [Component inventory](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/component-inventory.md)

Related: [[flutter-bedrock - Design System]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - Testing]] · [[react-bedrock - UI Rulebook]].

## Reuse rule

Before a new screen uses a raw `TextFormField`, `DropdownMenu`, `Card`, `ListTile`, `NavigationBar`, `Dialog`, table, spinner or similar control, I check `lib/shared/widgets`. `test/tool/shared_widget_usage_test.dart` scans app/features/catalog source for a named list of raw constructors and points to the approved wrapper. The guard is source-pattern based: it enforces the listed constructor names, not every conceivable Flutter control or a semantic review. [Reuse test](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/tool/shared_widget_usage_test.dart)

| Family | Representative shared controls | What I get centrally |
| --- | --- | --- |
| Actions | `AppButton`, `AppIconButton`, `AppFloatingActionButton` | Size, state, shape and tap behavior |
| Input/selection | `AppTextField`, `AppTextArea`, `AppDropdownField`, `AppAutocomplete`, check/switch/radio/slider, date/time/calendar | External labels, validation, focus, menu geometry and input theme |
| Surfaces/rows | `AppCard`, `AppListTile`, expansion, divider, avatar, badge/chip | Consistent material surface and spacing |
| Navigation | app bar/scaffold, bottom bar, rail, drawer, tabs | Native mobile navigation with shared style |
| Overlays/feedback | menus, tooltips, dialogs, sheets, banners/snackbar, progress/loading | Standard affordances and states |
| Data/async | table/paginated table, async/list/error/empty helpers, skeletonizer | Consistent loading, empty, error and retry presentation |
| Motion/icons | `AppMotion`, press/reveal/content transition, `AppIcon` | Reduced-motion response and semantic icon names |

[Inventory with exact mappings](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/component-inventory.md) · [Shared widget tree](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/lib/shared/widgets)

`Row`, `Column`, `Text`, `Padding`, slivers, `Form`, `DataRow`, `DataCell` and `ButtonSegment` remain native. I do not wrap them just to rename Flutter. Browser breadcrumbs/popovers are not obligatory mobile controls; routes, menus, dialogs and sheets are the mobile equivalents. Rich text editors and charts remain consumer choices. The template intentionally removed prebuilt author bylines, chat composer, file cards, avatar groups, sections and prescribed counters because they encode product UI. [Inventory decisions](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/component-inventory.md)

## Native catalog

Run `flutter run -t lib/main_catalog.dart` on Android/iOS. The catalog uses the same shared widgets/themes/l10n as the app but does not boot GetIt, auth, Firebase or the app database. Its families cover actions, inputs, selection, surfaces, navigation, overlays, feedback, lists, motion and API scenarios. It is a developer inspection surface, not a separate design-system implementation. [Catalog app](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/catalog_app.dart) · [Registry](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/catalog_registry.dart)

The catalog root can switch system/light/dark, English/Malay/Chinese, radius, border, density, text scale 1–2, RTL and reduced motion. The API scenario page has its own mock adapter for latency and normal/401/403/500 responses. I use those controls to inspect every new shared widget in realistic states, then add an example in the matching family. [Catalog app](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/catalog_app.dart) · [API scenario](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/api_scenario_example.dart)

## Adding a control

1. Confirm a recurring need and map it to a Flutter control. Prefer extending a related wrapper to introducing a second style system.
2. Forward native focus, keyboard, disabled, validation and accessibility behavior; derive visual values from theme tokens.
3. Demonstrate the control in the catalog and use it in a feature when relevant.
4. Test its behavior on a narrow device, at large text, with keyboard/safe areas, and in light/dark and reduced motion.
5. Keep feature-specific cards/layouts under that feature's presentation folder.

[Conventions](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ui-conventions.md) · [Control tests](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/test/shared/widgets)

One tooling gap matters when scaffolding: `tool/generate.dart` currently emits raw `CircularProgressIndicator`, `ListTile` and a raw `Card` component. The feature output falls under the reuse test's scan and needs conversion to shared controls before the test suite is green. See [[flutter-bedrock - Tooling and Generators]] and [[flutter-bedrock - Decisions and Source Gaps]]. [Generator](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/generate.dart) · [Reuse test](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/tool/shared_widget_usage_test.dart)

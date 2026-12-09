---
created: 2026-11-16
tags: [flutter-bedrock, flutter, ui, components, catalog]
---

# flutter-bedrock - UI Rulebook and Catalog

The shared widget library is a control boundary, similar in purpose to `react-bedrock/src/components/ui`, but adapted to native Flutter. I use wrappers when a Material control needs consistent labels, geometry, states, behaviour or theming across screens. I leave layout and text primitives native. Product-specific compositions stay beside a feature screen rather than becoming general-purpose widgets with one product's assumptions. Three things keep the boundary honest: a reuse test, a written rulebook with named checks, and a native catalog where every shared widget has a story. [UI conventions](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/ui-conventions.md) · [Component inventory](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/component-inventory.md)

Related: [[flutter-bedrock - Design System]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - Testing]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - Offline and Local Database]] · [[flutter-bedrock - Localization and Formatting]] · [[react-bedrock - UI Rulebook]].

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Reuse rule

Before a new screen uses a raw `TextFormField`, `DropdownMenu`, `Card`, `ListTile`, `NavigationBar`, `Dialog`, table, spinner or similar control, I check `lib/shared/widgets`. `test/tool/shared_widget_usage_test.dart` scans `lib/app`, `lib/features` and `lib/catalog` for a named list of raw constructors (33 names, from `TextField` and `Card` to `DataTable` and `CircularProgressIndicator`) and points to the approved wrapper. The guard is source-pattern based: it enforces the listed constructor names, not every conceivable Flutter control or a semantic review. [Reuse test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/tool/shared_widget_usage_test.dart)

| Family | Representative shared controls | What I get centrally |
| --- | --- | --- |
| Actions | `AppButton`, `AppIconButton`, `AppFloatingActionButton` | Size, state, shape and tap behaviour |
| Input and selection | `AppTextField`, `AppTextArea`, `AppDropdownField`, `AppAutocomplete`, `AppSearchBar`, checkbox, switch, radio group, chips, segmented button, slider, date and time pickers, calendar | External labels, validation, focus, menu geometry and input theme |
| Surfaces and rows | `AppCard`, `AppListTile`, `AppExpansionTile`, `AppDivider`, `AppAvatar`, `AppBadge` | Consistent surface and spacing |
| Navigation | `AppScaffold`, `AppAppBar`, bottom bar, navigation bar, rail, drawer, tabs | Native mobile navigation with shared style; `AppScaffold` also carries the offline strip |
| Overlays | `AppMenu`, `AppTooltip`, `AppConfirmDialog`, `AppCustomDialog`, bottom sheet, `AppModalBlur` | Standard affordances and states |
| Feedback and states | `AppBanner`, `AppOfflineBanner`, `AppSavedDataBanner`, snack bar, progress and loading indicators, `AppEmptyState`, `AppErrorView`, skeletons | Consistent loading, empty, error and retry presentation |
| Lists and data | `AppAsyncView`, `AppListView`, `AppRefreshableCenter`, `AppTable`, `AppPaginatedTable` | Async, refresh and table presentation |
| Motion and icons | `AppMotion`, `AppPressable`, `AppReveal`, `AppContentTransition`, `AppIcon` | Reduced-motion response and semantic icon names |

[Inventory with exact mappings](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/component-inventory.md) · [Shared widget tree](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/lib/shared/widgets)

Two states are worth knowing. `AppSavedDataBanner` is the shared "Showing saved data from {time}" strip above cached data; its rules are in [[flutter-bedrock - Offline and Local Database#The saved-data banner]]. `AppStateView`, the layout inside `AppEmptyState` and `AppErrorView`, centres its content and scrolls when its slot is shorter than the content (large text, a landscape phone); in an unbounded slot such as a list row it shrink-wraps. It is internal: screens use the two public widgets.

`Row`, `Column`, `Text`, `Padding`, slivers, `Form`, `DataRow`, `DataCell` and `ButtonSegment` remain native. I do not wrap them just to rename Flutter. Browser breadcrumbs and popovers are not obligatory mobile controls; routes, menus, dialogs and sheets are the mobile equivalents. Rich text editors and charts remain consumer choices. The template intentionally leaves out prebuilt author bylines, chat composer, file cards, avatar groups, section headers and prescribed counters because they encode product UI. [Inventory decisions](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/component-inventory.md)

## The rulebook

`docs/rules/` holds six pages: styling, widgets, icons, forms, architecture and localization. Each `##` heading is one rule with an Incorrect and a Correct code block and exactly one of two lines: **Enforced by** (a named check) or **Convention** (checked in review). There are 30 rules: 18 enforced, 12 conventions.

| Page | Rules | Enforced by |
| --- | --- | --- |
| Styling | 7: spacing, radius, colour, font size, icon size, animation duration, `token-ok` needs a reason | `tool/check_design_tokens.dart` (all seven). Detail in [[flutter-bedrock - Design System#Token guard]] |
| Widgets | 6 | The reuse test (shared controls, loading and action widgets) and the story coverage test (every shared widget has a story); `AppScaffold`, `AppButton` and skeleton rules are conventions |
| Icons | 3 | `tool/check_material_icons.dart` (icons through `AppIcon`, no raw HugeIcons); illustrations through `AppImages` is a convention |
| Forms | 4 | The reuse test for shared fields; localized validators, the unsaved-changes guard and disabled-while-saving are conventions. See [[flutter-bedrock - Forms and Validation]] |
| Architecture | 7 | `tool/check_architecture.dart` (core never imports examples; features do not reach into each other) and the two drift migration tests (schema changes ship a step and a snapshot); Result, `BaseApi`, Riverpod/GetIt and auth-skips-refresh are conventions |
| Localization | 3 | `test/l10n_test.dart` (every key in every ARB; no unused keys); no hard-coded text is a convention. See [[flutter-bedrock - Localization and Formatting]] |

The rulebook checks itself. `tool/check_rulebook.dart` fails when a rule lacks either block or its enforcement line, when a path named in an **Enforced by** line does not exist, when a `(case ...)` name is not found verbatim in that file, when a rule page is not linked from `docs/README.md`, or when `CLAUDE.md` does not mention `docs/rules/`. `test/tool/docs_rulebook_test.dart` runs it as part of the test suite, so a renamed test breaks the build until the rule is updated. [Rules](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/docs/rules) · [Rulebook check](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_rulebook.dart) · [Rulebook test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/tool/docs_rulebook_test.dart)

## Native catalog

Run `flutter run --flavor dev -t lib/main_catalog.dart` on Android or iOS. The catalog uses the same shared widgets, themes and l10n as the app but does not boot GetIt, auth, Firebase or the app database. It opens on ten family tiles: actions, inputs, selection, surfaces, navigation, overlays, feedback, lists, motion and API scenarios. It is a developer inspection surface, not a separate design-system implementation. [Catalog app](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/catalog_app.dart) · [Registry](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/catalog_registry.dart) · [Catalog guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/component-catalog.md)

The root can switch system, light or dark, English, Malay or Chinese, radius, border width, density, text scale 1 to 2, RTL and reduced motion. I use those controls to inspect every new shared widget in realistic states.

### Stories and showcases

A family tile lists one tile per widget **story**, sorted by widget name. A story is a `WidgetStory` (the widget `type`, its `family`, at least one named `StoryState`, optional `covers` and `note`). A story page shows the widget name, an optional one-line note, then every state in order, each under a small heading in an `AppCard`. There is no state picker. A **showcase** is a page for a flow, not one widget; there are two, listed after their family's stories: "Motion engine" (family motion) and "API scenarios" (family API, which has no stories).

At `d2c2187` there are 58 stories in nine families, one file each under `lib/catalog/stories/<family>/<widget>_story.dart`, all registered in `story_registry.dart`:

| Family | Stories |
| --- | --- |
| Actions (3) | `AppButton`, `AppFloatingActionButton`, `AppIconButton` |
| Inputs (10) | `AppAutocomplete`, `AppCalendar`, `AppDatePicker`, `AppDateTimePicker`, `AppDropdownField`, `AppFieldLabel`, `AppSearchBar`, `AppTextArea`, `AppTextField`, `AppTimePicker` |
| Selection (8) | `AppCheckbox`, `AppChip`, `AppChoiceChips`, `AppFilterChip`, `AppRadioGroup`, `AppSegmentedButton`, `AppSlider`, `AppSwitch` |
| Surfaces (7) | `AppAvatar`, `AppBadge`, `AppCard`, `AppDivider`, `AppExpansionTile`, `AppIcon`, `AppIconWithContainer` |
| Navigation (7) | `AppAppBar`, `AppBottomNavigationBar`, `AppNavigationBar`, `AppNavigationDrawer`, `AppNavigationRail`, `AppScaffold`, `AppTabs` |
| Overlays (5) | `AppConfirmDialog`, `AppCustomDialog`, `AppMenu`, `AppModalBlur`, `AppTooltip` |
| Feedback (9) | `AppBanner`, `AppBuildErrorView`, `AppEmptyState`, `AppErrorView`, `AppListSkeleton`, `AppLoadingIndicator`, `AppOfflineBanner`, `AppProgressIndicator`, `AppSavedDataBanner` |
| Lists (6) | `AppAsyncView`, `AppListTile`, `AppListView`, `AppPaginatedTable`, `AppRefreshableCenter`, `AppTable` |
| Motion (3) | `AppContentTransition`, `AppPressable`, `AppReveal` |

[Story registry](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/stories/story_registry.dart) · [Stories](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/lib/catalog/stories) · [Story model](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/story.dart) · [Showcases](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/catalog_showcases.dart)

### Story coverage and exemptions

`test/catalog/story_coverage_test.dart` scans `lib/shared/widgets` for public widget classes and fails when one has no story, no `covers` entry and no exemption. It also fails on an empty reason, a widget that is both exempt and covered, a widget covered twice, and a story whose type is not a shared widget (feature compositions belong in features). It runs with `flutter test`, so CI and the pre-push hook enforce it. This is the "every shared widget has a story" rule in the widgets page.

- **`covers`** is for a closely related widget that is already shown inside another story. There are seven: `AppRangeSlider` on the slider story, `AppCardLeading` on the card story, `AppStateView` on the empty-state story, `AppSkeletonizerScope` on the list-skeleton story, `OnlineStatusScope` on the offline-banner story, `AppSearchAppBarBottom` on the scaffold story and `AppDialogLayout` on the custom-dialog story.
- **Exemptions** are for a widget that cannot be shown alone. `test/catalog/story_exemptions.dart` is a `Map<Type, String>` from the widget to a non-empty reason, so renaming a widget breaks compilation instead of leaving a stale entry. There are four: `AppDoubleBackToExit` (behaviour only), `AppUnsavedChangesGuard` (behaviour only; the Items form uses it), `LoadingOverlay` (driven by the app-wide loading controller, mounted once at the root) and `RoleGate` (needs the signed-in session, which the catalog does not boot). Each reason is reviewed in the pull request.

[Coverage test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/catalog/story_coverage_test.dart) · [Exemptions](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/catalog/story_exemptions.dart) · [Widget rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/widgets.md)

### Tests that come from stories

Every registered story is tested without a hand-written test:

- **Smoke test** (`story_smoke_test.dart`, every OS): each state is pumped on a 390 by 844 phone in light, in dark and in light at text scale 2. It fails on any exception, including a layout overflow.
- **Registry test** (`story_registry_test.dart`): each story has at least one state, state names are letters, digits and spaces and unique within the story, story types are unique, and golden file names are unique.
- **Goldens**: a state marked `golden: true` also gets a Linux golden in light and dark under `test/goldens/stories/`. Five states opt in today: the app bar with subtitle, the destructive confirm dialog, the field label states, the icon button variants and the icon-with-container shapes. The registry test also fails on an orphan PNG that matches no `golden: true` state.
- **Showcases** have their own smoke test.

Linux is the golden reference; regeneration is in [[flutter-bedrock - Testing]]. [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/testing.md) · [Smoke test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/catalog/story_smoke_test.dart) · [Registry test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/catalog/story_registry_test.dart)

## Adding a control

1. Confirm a recurring need and map it to a Flutter control. Prefer extending a related wrapper to introducing a second style system.
2. Forward native focus, keyboard, disabled, validation and accessibility behaviour; derive visual values from theme tokens.
3. Add its story: `dart run tool/generate.dart component <name>` writes and registers one, or I create `lib/catalog/stories/<family>/<widget>_story.dart` and add it to the registry above the `bedrock:anchor catalog-stories` line, never removing the anchor. Story labels are English literals; sample content reuses existing ARB keys rather than adding new ones. A fixed demo size takes `// token-ok: <reason>`.
4. Use it in a feature when relevant, and test it on a narrow device, at large text, with keyboard and safe areas, in light and dark and with reduced motion.
5. Keep feature-specific cards and layouts under that feature's presentation folder.

The generator's component, feature and database modes are in [[flutter-bedrock - Tooling and Generators]]; its output uses the shared controls, so its output already passes the reuse test. [Conventions](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/ui-conventions.md) · [Control tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/shared/widgets) · [Generators guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/generators.md)

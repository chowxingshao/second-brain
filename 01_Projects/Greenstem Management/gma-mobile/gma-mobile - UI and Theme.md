---
created: 2026-11-12
tags: [gma, gma-mobile, mobile, flutter]
---

# gma-mobile - UI and Theme

How the `gma-mobile` Flutter app looks and how its screens are built: the
theme and design tokens, light and dark mode, motion, the shared widget
catalogue, the rules for composing a screen, and skeleton loading. The layers
underneath are in [[gma-mobile - Architecture]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-mobile - Architecture]] · [[gma-api - Architecture]] · [[gma-api - Auth and Security]] · [[gma-mobile - Release]] · [[GMA - Glossary]] · [[Flutter]]

Last checked against source: 2026-11-12

## The core idea

- **The theme decides how widgets look.** Every Material component is themed
  centrally in `lib/shared/theme/`, so a plain `Card` or `Switch` is already on
  brand.
- **Shared widgets decide how widgets behave and compose.** A wrapper in
  `lib/shared/widgets/` exists only when it adds behaviour, composition or a
  safer API. Never wrap a Material widget just to restyle it.
- **Built-ins first.** Before adding or reworking a shared widget, check
  whether a themed Flutter built-in already does the job. Built-ins restyle
  from one place; a hand-drawn widget can only be restyled by editing it.
  Custom-build only when nothing fits, and write down why.

The tokens in `lib/shared/theme/resources/` are the source of truth. There is
no separate design-token export.

## Theme structure

The theme is built in two layers.

| Layer | What it is | Drives |
| --- | --- | --- |
| A | Material `ColorScheme` and `TextTheme`, derived from GMA tokens | All built-in Material widgets |
| B | Two `ThemeExtension`s: `AppColors` and `AppTextStyles` | Everything Material does not model: status colours, text roles, chart colours, hero gradients |

The extensions animate smoothly when the theme changes.

### `AppColors`

Semantic colours, grouped:

- Brand: `primary`, `secondary`, `tertiary`, each with `on*`, `*Container` and
  `on*Container`.
- Surfaces: `background`, `backgroundSecondary`, `surface`, `surfaceVariant`,
  `surfaceContainer`.
- Text roles, `border`, `divider`, `outline`, `shadow`, `scrim`, `disabled`.
- Status: `success`, `warning`, `info`, `error`, each with `on*`, `*Container`
  and `on*Container`.
- `barrier`: a light tint for the blurred backdrop behind dialogs.
- `shimmer`: the base colour of loading skeletons.
- `chart1` to `chart6` for charts and categorical tints.
- Home header band gradient (`heroBandStart`, `heroBandEnd`) and the handbook
  card gradient (`heroStart`, `heroEnd`), sharing `heroBlob` and `onHero`.

A `*Container` colour is a soft, low-alpha tint of its base. It pairs with the
solid `on*Container` foreground. Tinted chips, badges and banners fill from
these.

### `AppTextStyles` and fonts

- The Material 3 type scale is the only text scale: `display`, `headline`,
  `title`, `body`, `label`, each in `Large`, `Medium`, `Small` (15 styles).
- The old semantic names (`pageTitle`, `caption` and so on) were deleted.
  Always use M3 names, for example `context.appText.titleLarge`.
- Weights: 400 for body, 500 for title medium and small and for labels, 700 for
  display, headline and `titleLarge`.
- **Font on Apple platforms**: SF Pro, reached through the system font names
  (`.AppleSystemUIFont` for text, `CupertinoSystemDisplay` for display and
  headline). Apple's licence forbids bundling SF Pro, so no font file ships for
  it.
- **Font on Android**: Fredoka, bundled under `assets/fonts/fredoka/` in four
  weights. Chinese text Fredoka cannot draw falls through to the system font.
- There is no per-user font picker.

### Text scaling

The app honours the OS text size, clamped between 1x and 1.3x. Anything with a
fixed height or a fixed-width row must still fit at 1.3x:

- In a fixed-height box, give text `maxLines: 1`, or size the box with
  `MediaQuery.textScalerOf(context)`.
- Text beside a chip or icon in a row is `Flexible` with ellipsis.
- The app bar's title plus subtitle nearly fills the toolbar at 1.3x. Do not
  raise the cap without revisiting `AppAppBar`.

### Sizing tokens

These never change between light and dark. Each class has its own file;
`app_dimens.dart` re-exports them all.

| Class | Values |
| --- | --- |
| `AppSpacing` | `xs` 4, `sm` 8, `md` 16, `lg` 24, `xl` 32, `xxl` 48 |
| `AppRadius` | `sm` 4, `md` 12, `lg` 16, `xl` 32, `pill` 999 |
| `AppIconSize` | `xs` 14, `sm` 18, `md` 24, `lg` 32, `xl` 48, `xxl` 64 |
| `AppBorderWidth` | `thin` 1, `regular` 1.5, `thick` 2 |
| `AppSizes` | `controlHeight` 48, `minTapTarget` 32 |
| `AppElevation` | `none`, `low`, `medium`, `high`, `modal` |
| `AppDuration` | `micro` 100, `fast` 150, `normal` 250, `moderate` 400, `slow` 600 (ms) |
| `AppCurve` | `enter` (house default), `exit`, `swap`, `overshoot` (one celebration only) |

### Shared UI enums

Kept in `lib/shared/theme/enums/`, one per file:

- `AppTone`: `primary`, `secondary`, `tertiary`, `success`, `warning`, `info`,
  `error`. `tone.resolve(colors)` returns the four colours a component might
  need (`color`, `onColor`, `container`, `onContainer`). Every toned component
  uses it, so a tone looks the same everywhere.
- `AppShape`: `rounded` or `pill`. Each component maps it to its own radius.
- `AppSize`: `small`, `medium`, `large`, shared by `AppButton`,
  `AppIconButton` and `AppChip`.
- `AppChartColor`: categorical tints for avatars and charts.

Component-specific enums stay inside their widget. An enum moves to shared only
when a second component needs it.

## Light and dark

- Exactly two palettes, named in `AppColorScheme`: **Sage** (light) and
  **Forest Night** (dark).
- Sage is the base light palette unchanged. Forest Night is the base dark
  palette with the accent and neutral chrome overridden so its greens match
  Sage.
- `secondary` and `tertiary` keep the neutral base tone. Status colours are
  never overridden, so their meaning is the same in both modes.
- `app.dart` sets `theme: AppTheme.of()` and
  `darkTheme: AppTheme.of(AppColorScheme.forestNight)`.
- `ThemeModeController` stores the user's choice (System, Light or Dark) in
  `PrefKeys.themeMode`. Default is System, which follows the OS.
- The user changes it in Profile, Preferences, Theme.
- The older ten-palette colour picker is gone and its saved value is ignored.

Switch at runtime:

```dart
ref.read(themeModeControllerProvider.notifier).select(ThemeMode.dark);
```

To change a palette, edit `app_color_scheme.dart`. A third palette would also
need a way for the user to pick it.

## How the theme is assembled

`AppTheme.build(spec)` does four things:

1. Derives a complete `ColorScheme` from the palette's `AppColors`.
2. Projects `AppTextStyles` onto Material's `TextTheme` one to one.
3. Registers `AppColors` and `AppTextStyles` as extensions.
4. Wires every component theme from the tokens.

Each component theme is a small pure function from `(AppColors, AppTextStyles)`
to a `*ThemeData`, registered centrally in `app_theme.dart`. Where the file
lives:

| Situation | Location | Example |
| --- | --- | --- |
| Pairs one to one with an `App*` widget | That widget's folder | `app_card/app_card_theme.dart` |
| Shared by a group of widgets | The group's parent folder | `forms/app_input_theme.dart` |
| No `App*` widget owns it | `lib/shared/theme/theme_data/` | snackbar, tabs, navigation, sliders, bottom sheet |

Rules for component themes:

- If the theme can express a property, set it only in the theme. A value
  hard-coded on a widget silently overrides the theme.
- The one exception is a composition the theme cannot express. Keep it and
  comment why.
- No literals inside a theme builder either. Pull sizes and colours from the
  tokens.

## Using the theme in a screen

| Need | Use |
| --- | --- |
| Semantic colour | `context.appColors.success` |
| Text style | `context.appText.titleLarge` |
| Material colour role | `context.colors.primary` |
| Material text role | `context.textTheme.bodyLarge` |
| Spacing, radius, icon size | `AppSpacing.md`, `AppRadius.md`, `AppIconSize.sm` |
| Tone to colour | `AppTone.error.resolve(context.appColors).color` |

Use a plain `Text` with a style. There is deliberately no `AppText` widget.

## Motion

Motion follows the same chain as colour and spacing: tokens, then primitives,
then components, then features. A feature says "reveal this" rather than
"fade over 400 ms".

### Which engine

| Engine | Owns | Test |
| --- | --- | --- |
| Motor | Response motion | The animation must retarget mid-flight and keep its velocity (press, counters, progress bars) |
| flutter_animate | Reveal motion | Plays a fixed timeline once on a trigger (mount, content arriving) |
| Native Flutter | Everything tied to routes, keyed swaps, backdrop blur or intrinsic size | Dialog scale-in, shell tab fade, card expand |

`AppMotion` in `app_motion.dart` is the single vocabulary: Motor presets
(`press`, `count`), reveal timing (`revealIn`, `stagger` of 60 ms) and
resolvers that respect reduced motion. flutter_animate defaults are set to the
same tokens at startup, but the convention is `AppReveal`, never a bare
`.animate()` call.

### Primitives

| Primitive | Does | Note |
| --- | --- | --- |
| `AppPressable` (+ `.ink`) | Spring press-scale in three intensities | Hooks the child's own pressed state, not a wrapping gesture detector |
| `AppReveal` (+ `.list`, `.pop`) | Fade and small rise on mount, staggered list, or bounce-in | Never inside a `ListView.builder` row |
| `AppContentTransition` | Fade-through swap between content states (skeleton to data, loading to error) | Formerly `AppFadeSwitcher`. `AppAsyncView` uses it |
| `AppAnimatedNumber` | Counts to a new value, retargets from the current one | Never inside a `ListView.builder` row |
| `AppTypewriterText` | Types a short line out letter by letter on mount | Never inside a `ListView.builder` row |
| `AppDraggable` | Planned, no consumer yet | Will map onto Motor |

Recycled list rows reuse elements for different items, so play-once and
count-from-previous primitives misbehave there. Use them only on finite,
above-the-fold content.

### Reduced motion

`context.reduceMotion` reads the OS setting. Motor primitives fall back to no
motion, `AppReveal` returns its child untouched (flutter_animate has no
reduced-motion awareness of its own), and native transitions go through the
`AppMotion` resolvers.

### Haptics

`AppHaptics` has five methods and deliberately no `tap()`:

| Method | When |
| --- | --- |
| `selection()` | Choosing among discrete options: nav tab, filter chip, segment, pull-to-refresh start |
| `longPress()` | A long-press the app owns, double-tap to like |
| `warning()` | A destructive action armed but not committed |
| `success()` / `error()` | An action finished or failed. Always pair with a snackbar |

Shared `InkWell`s turn off platform feedback and fire `AppHaptics` instead, so
nothing buzzes twice. Haptics still fire under reduced motion.

## Shared widget catalogue

All under `lib/shared/widgets/`, one folder per component.

### Layout

| Widget | Purpose | When to use |
| --- | --- | --- |
| `AppScaffold` | Standard page: `Scaffold`, page padding, `SafeArea`, default `AppAppBar` | Every feature screen. Auth uses `AuthScaffold`. Set `padding: EdgeInsets.zero` only for a bespoke header such as Home |
| `AppAppBar` | Top bar from `title`, `actions`, `leading`, `bottom` | Through `AppScaffold`. `AppBarAction.menu` for a mode picker |
| `AppBottomNavigationBar` | Shell bottom nav with an optional raised centre action | The shell only. The centre action is Clock In or Clock Out |
| `AppDrawer` | App-wide drawer: brand header, grouped shortcuts, account footer | The shell only |

### Display and composition

| Widget | Purpose | When to use |
| --- | --- | --- |
| `AppCard` | Surface `variant` (elevated, outlined, filled) plus a composed `child` | Base of every feature `*_card.dart`. No header slots |
| `AppCardTile` | Card row: leading, title, subtitle, detail, trailing | Standard list rows. Pairs with `AppCardTileSkeleton` |
| `AppCardLeading` | Icon in a coloured box sized for a card header | Leading badge inside a composed card |
| `AppChip` | Tinted status or type pill from an `AppTone` | Status labels. `dense: true` for an inline tag beside text |
| `AppBadge` | Dot or count pill over Flutter's `Badge` | Unread counts, via `AppIcon(badge:)` |
| `AppInfoTile` | Read-only icon, value and field-name row | Rows in an info card |
| `AppInfoCard` | `AppCard` of rows separated by hairlines, optional label | Detail and settings groups |
| `AppSettingsRow` | `.info`, `.navigation`, `.action` rows | Inside an `AppInfoCard`, mainly Profile |
| `AppPhotoCard` | Identity card tinted from the person's photo | `ProfileCard`, `UserCard` |
| `AppSection` | `titleSmall` heading over free content | Grouping content on a detail screen |
| `AppSectionLabel` | Small label above list rows | Group headers in a list ("New", a date) |
| `AppAuthorByline` | Avatar, name and time in three layouts | Moments, announcements, notes, handbook |
| `AppMarkdown` | Small, safe Markdown subset | Rich text from the server |
| `AppFileCard` | Attachment tile with icon and tone by file type | Lists of attachments |

### Icons

| Widget | Purpose | When to use |
| --- | --- | --- |
| `AppIcon` | The only approved way to draw an icon, from `AppIcons` (about 145 names) or `AppImages` (illustrations) | Always. Type icon params as `AppIconData` |
| `AppIconWithContainer` | `AppIcon` inside a tinted or outlined box | Icon tiles and avatar-like icons |

Material `Icon`, raw `HugeIcons` glyphs and Font Awesome are banned.
`dart run tool/check_material_icons.dart` enforces this in CI and pre-commit.
A Flutter API that requires a Material `Icon` opts out with
`// ignore: material_icons`.

### Forms and buttons

| Widget | Purpose | When to use |
| --- | --- | --- |
| `AppTextField`, `AppTextArea` | Bordered, labelled input with validation | Standard forms |
| `AppDropdownField<T>` | Bordered select over `DropdownMenu` | Standard forms |
| `AppDatePicker`, `AppTimePicker` | Bordered fields opening platform pickers | Standard forms |
| `AppBareTextField` | Text and hint only, no box or error line | Rows the screen styles itself |
| `AppBareDatePicker`, `AppBareTimePicker` | Tap-to-pick shown as plain text | Rows the screen styles itself |
| `AppBareDropdown<T>` | Tap-to-choose opening an `AppMenu` | Rows the screen styles itself, Theme picker |
| `AppSelectRow<T>` | Whole `ListTile` row opening a choice menu | Event alerts, room picker, repeat |
| `AppRecurrenceEditor`, `AppRepeatRow` | Repeat presets and the custom repeat form | Events and reminders |
| `AppMediaPicker` | Images and video, plus documents with `allowFiles` | Any attachment field. Never call `ImagePicker` or `FilePicker` in a screen |
| `AppSwitch`, `AppCheckbox` | Themed switch, tap-anywhere checkbox row | Toggles and select-all |
| `AppButton` | `tone` x `variant` x `size` x `shape`, with `isLoading`, `icon`, `fullWidth` | Every button, including inline text links |
| `AppIconButton` | Circular icon-only button with optional badge count | Instead of a raw `IconButton` |

Bordered fields bring their own label, box and error line. When a screen styles
its own rows, use the bare inputs. Do not wrap a bordered field in containers to
restyle it.

### Lists and async state

| Widget | Purpose | When to use |
| --- | --- | --- |
| `AppListView` | `ListView` with zero padding by default | Any list inside `AppScaffold` |
| `AppAsyncView<T>` | Renders an `AsyncValue` as loading, error, empty or data | Every async screen. Pass a real skeleton as `loadingBuilder` |
| `AppPagedListView<T>` | Pull-to-refresh and infinite scroll over cursor pages | Paged backend lists |
| `AppRefreshableCenter` | Pull-to-refresh for a single centred body | Non-list screens that refresh |
| `AppEmptyState` | Nothing-here-yet placeholder | Used by `AppAsyncView` |
| `AppErrorView` | Error with retry | Used by `AppAsyncView` |

The reference screen for `AppAsyncView` with `AppPagedListView` is
`notifications_screen.dart` in [[gma-mobile Feature - Notifications]].

### Feedback and loading

| Widget | Purpose | When to use |
| --- | --- | --- |
| `AppSkeletonizerScope` | App-wide skeleton config | Already wired in `app.dart`. Do not re-wire |
| `AppCardTileSkeleton` | Real `AppCardTile` with sample text, boned | Loading state of tile-shaped rows |
| `AppListSkeleton` | Generic plain bone blocks | Fallback only when no card shape is known |
| `AppLoadingIndicator` | House spinner | Inline progress |
| `LoadingOverlay` + `LoadingController` | Full-screen blocking overlay, reference-counted | An in-flight action that must block input |

Snackbars are a context extension: `context.showSuccessSnackBar`,
`showErrorSnackBar`, `showInfoSnackBar`.

### Overlays

| Widget | Purpose | When to use |
| --- | --- | --- |
| `showAppConfirmDialog` | Centred confirm and cancel | Confirmations. `destructive: true` for error tone, `tone:` to override |
| `showAppCustomDialog<T>` | Centred dialog with custom content | Any other dialog |
| `AppDialogLayout` | Shared dialog shell with scale-in | Through the helpers. `showClose: false` for an undismissable dialog |
| `AppModalBlur` | Full-bleed blurred, tinted backdrop | Behind dialogs, set up by the helpers |
| `showAppBottomSheet<T>` | Standard bottom sheet, content-sized or `expandable` | Pickers, filters, lists, comments |
| `showAppDetailSheet<T>` | Tall Apple Calendar-style item sheet with `AppDetailHeader` | Calendar, event and reminder details |
| `showImageViewer` | Full-screen pinch-zoom viewer | Viewing photos |
| `showImageCropper` | Square crop with circular guide | Profile photo |

### Messaging, search and menus

| Widget | Purpose | When to use |
| --- | --- | --- |
| `AppMessageComposer` | Chat composer with emoji and GIF panel | [[gma-mobile Feature - Chat]] and discussion threads |
| `AppSearchBar` | Search over Material `SearchBar` with a built-in filter button | List screens with search |
| `AppFilterChip` / `AppFilterChipsBar` | Row of mode chips and removable filter chips | Directly below the search bar or app bar |
| `AppMenu` | Popup menu, `selected` marks the current choice | Overflow and mode menus |
| `AppChoiceChips<T>` | Single-select chip row | Segment-style switches. Replaced the old `AppSegmentedButton` |
| `AppDoubleBackToExit` | Press back twice to exit | App root |
| `RoleGate` | Shows a child only if the role passes | Hiding admin actions. Lives in [[gma-mobile Feature - Auth]] |

### Filter rules

- A chip's clear callback must resend every other current filter value. Route
  all removals through one local `_clear()` helper per feature, or clearing one
  chip resets its siblings.
- When a filter sheet switches between two bodies backed by different
  providers, only read or apply to the one currently shown. Touching the other
  creates it and fires its network call.

## Building a screen

### Composition

- `build` should read like a table of contents: the scaffold and a few
  well-named children.
- Split UI into widget classes, never `Widget _buildX()` methods. Classes allow
  `const` and tighter rebuilds.

Where each piece goes:

| Kind | Location | Example |
| --- | --- | --- |
| Reusable concept | `lib/shared/widgets/<component>/`, public `App*` | `AppChip` |
| Feature-specific | `features/<feature>/presentation/widgets/` | `MonthCalendar`, `*_card.dart` |
| One-off and tiny | Private `_Foo` class in the same file | A sliver delegate |

Extract to its own file when it is used by two screens, is a nameable concept,
or is longer than about 40 to 60 lines. Move to `shared/` on the second use,
not before.

### Screen rules

- Wrap feature screens in `AppScaffold`, never a bare `Scaffold`.
- Primary create and add actions go in the app bar `actions`. No
  `FloatingActionButton`. The only floating element is
  `AppScaffoldFloatingAction`, a small pill such as the calendar's "Today".
- List rows are feature `*_card.dart` widgets on `AppCard`, separated by
  `SizedBox(height: AppSpacing.sm)`, not dividers.
- Status and type pills are `AppChip`.
- A form's save or submit is an `AppButton` in `AppScaffold(bottomSheet:)`,
  never a tick in the app bar. Filled primary for a normal action, filled
  `AppTone.error` for a destructive one beside it.
- Every visible string comes from `.arb` files via `context.l10n`.
- Admin-only actions sit behind `RoleGate` or a `role.canX` check.

### Dialogs and bottom sheets

- Dialogs always go through `showAppConfirmDialog` or `showAppCustomDialog`,
  never a raw `showDialog`. They blur and tint the backdrop edge to edge.
- Bottom sheet chrome (surface, rounded top, drag handle, scrim) comes from
  `AppBottomSheetTheme`. Never pass `showDragHandle`, `backgroundColor` or
  `shape` at the call site.
- Sheets use the root navigator and are scroll-controlled. Their scrim is
  tinted like a dialog's but not blurred.

### Shared widget folder rules

1. One folder per component, flat files inside.
2. Widgets that share one Flutter theme or layout sit under a group folder
   (`forms/`, `states/`, `overlays/`) with the shared piece at the group root.
3. `<component>.dart` is the public entry and exports the widget and its enums.
   Add a `_style.dart` resolver only for complex multi-variant widgets.
4. Themes are defined in the folder but registered centrally.
5. Compose by nesting: when one `App*` widget renders another, take the inner
   widget as a parameter (`AppIcon(badge: AppBadge(...))`), never copy its
   fields.
6. During a migration, deprecate the old API and keep it working; delete it in
   a later pass. `lib/` currently has no deprecated symbols, so every past
   migration is finished.

## Skeleton loading

### The rule

Never hand-draw a skeleton. A loading placeholder renders the real widget with
hard-coded sample data under `Skeletonizer` (the `skeletonizer` package), which
paints bones over the real geometry. Hand-drawn copies drifted from the real
cards every time, which is why this rule exists.

`AppSkeletonizerScope` sets the shimmer colours from the theme, rounds text
bones with `AppRadius.sm`, and swaps to a static fill under reduced motion. A
plain `Skeletonizer(child: ...)` inherits all of it. Do not pass `effect:` or
similar per instance.

### Patterns, in order of preference

1. **Tile cards**: use `AppCardTileSkeleton` and switch on the same regions the
   real tile shows (`hasLeading`, `hasSubtitle`, `hasTrailing` and so on). No
   new file. Covers most list rows.
2. **Bespoke cards**: write `<thing>_skeleton.dart` with a sample entity and
   `Skeletonizer(child: RealCard(sample))`.
3. **Narrow fallback**: a hand-built `Bone` layout under `Skeletonizer.zone`,
   only when the real widget is private to another file or reads a Riverpod
   provider during build (rendering it would fire a real network call).

For a media or chart sub-widget, add `Skeleton.replace` inside the real widget
file rather than rewriting the skeleton. Prefer plausible sample numbers for
charts that render fine with fake data.

```dart
final _sample = Announcement(/* long enough to fill every maxLines */);

class _AnnouncementCardSkeleton extends StatelessWidget {
  const _AnnouncementCardSkeleton();
  @override
  Widget build(BuildContext context) =>
      Skeletonizer(child: AnnouncementCard(announcement: _sample));
}
```

### Sample data rules

- Text long enough to fill the real widget's `maxLines`, so the bone count
  matches.
- For a list, repeat one sample N times.
- Lay tall or list-shaped skeletons out in a non-scrolling `AppListView`, not a
  `Column`, so they clip instead of overflowing on small phones.
- Avatars get a name and no image URL, so they render initials and fetch
  nothing.
- A sample containing `DateTime` must be `final`, not `const`.
- Keep an existing skeleton's class name and constructor when touching it.

### Steps for a new feature

1. Tile-shaped card: use `AppCardTileSkeleton`.
2. Otherwise write the sample and skeleton class.
3. Apply the narrow fallback only to the piece that needs it.
4. Wire it in: `AppAsyncView(loadingBuilder: (context) => const MySkeleton())`.
5. Run `flutter analyze`, then force the loading state in the app and check the
   bones trace the real card.

Pattern 1 and 2 skeletons need no tests of their own. In widget tests, never
`pumpAndSettle()` while a skeleton is shimmering; it never settles.

## Do and don't

Do:

- Read colours, text and sizes from `context.appColors`, `context.appText`,
  `context.colors` and the `AppSpacing`, `AppRadius`, `AppIconSize` tokens.
- Use `AppTone` for any semantic colour, resolved with `tone.resolve(colors)`.
- Wrap feature screens in `AppScaffold`.
- Build screens from widget classes.
- Use `AppButton` and `AppIconButton` for every button.
- Use `AppIcon` with the semantic catalogue for every icon.
- Use the bare inputs when a screen styles its own rows.
- Use `AppReveal` for entrances, never a bare `.animate()`.
- Build skeletons from the real widget.
- Add a shared widget only when it adds behaviour, composition or a safer API,
  in its own folder with its theme beside it.

Don't:

- Hard-code colours, font sizes, radii, sizes or spacing, even in a theme
  builder.
- Set a theme-owned property on a widget instance.
- Use a text style outside the M3 scale.
- Wrap a Material widget one to one just to rename or restyle it.
- Copy a shared enum such as `AppTone` into a component.
- Add a `FloatingActionButton`, or put a form's save as a tick in the app bar.
- Call `showDialog` directly, or pass chrome properties to a bottom sheet.
- Put `AppReveal`, `AppAnimatedNumber` or `AppTypewriterText` inside a
  `ListView.builder` row.
- Hand-draw a skeleton, or give it shorter sample text than the real card
  shows.

## Open questions

- **Buttons**: [docs/09-theme-system.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/09-theme-system.md) says raw `FilledButton`, `TextButton` and
  `OutlinedButton` are fine because the theme styles them. The widget catalogue
  also defines `AppButton`. Which should new screens use?
- **Bottom sheets**: `11-ui-conventions.md` says to use stock
  `showModalBottomSheet` with specific call-site settings and an inline header.
  `10-widget-catalog.md` says `showAppBottomSheet` is the standard and raw call
  sites are being migrated. Which is current, and is the migration finished?
- **Shimmer primitives**: the folder map in doc 11 lists `AppShimmer` and
  `AppSkeletonBox` in `feedback/skeleton.dart`, and doc 08 mentions
  `AppShimmer`. Doc 14 says all skeletons now come from `skeletonizer`. Do
  these older primitives still exist, and should anything use them?
- **Theme colour leftovers**: `themeColor` is still a preference key, the
  `AppColors` file comment refers to palettes "every world builds on", and the
  haptics table mentions an accent pick, although the multi-palette picker was
  removed.
- **Segmented control**: doc 10 says `AppChoiceChips` replaced the segmented
  button everywhere, while doc 11 says stock `SegmentedButton` is still used in
  the leave form and the Reminders toggle. Is that intentional?
- **Spinner**: doc 09's raw-versus-wrapped table lists `ProgressIndicator` as
  fine to use raw, while doc 10 names `AppLoadingIndicator` as the house
  spinner. Which should new code use?
- **Missing entries**: `AppAvatar` and `AppAvatarGroup` are referenced in docs
  11 and 14 but not listed in the widget catalogue.
- **Motion presets**: doc 09 mentions `AppMotion.popFrom`, `popIn` and
  `countUp`, which do not appear in its own `AppMotion` code sketch.
- The `README.md` UI section links to `docs/09-theming-and-ui.md`, which does
  not exist. The real file is `09-theme-system.md`.

## Source docs

- [docs/09-theme-system.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/09-theme-system.md) — theme layers, colour and type tokens,
  sizing tokens, `AppTone`, light and dark, component themes, motion, haptics
- [docs/10-widget-catalog.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/10-widget-catalog.md) — every shared widget by group, filter
  rules
- [docs/11-ui-conventions.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/11-ui-conventions.md) — screen composition, shared widget
  folder rules, dialog and sheet rules, do and don't
- [docs/14-skeleton-loading.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/14-skeleton-loading.md) — skeleton rule, three patterns,
  sample data rules
- [README.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/README.md) — short UI conventions summary

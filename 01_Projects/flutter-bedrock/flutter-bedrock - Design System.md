---
created: 2026-11-16
tags: [flutter-bedrock, flutter, design-system, theme]
---

# flutter-bedrock - Design System

I separate **project branding** from **a user's appearance preference**. `BrandConfig` chooses the product's primary color, optional bundled font family, radius, border width and density. `ThemeModeController` chooses system/light/dark at runtime and persists that preference. `AppTheme.forBrightness` applies one brand to both light and dark themes. The current `App` uses default `BrandConfig`; a consumer edits composition to pass a product brand to both calls. The native catalog builds its own `BrandConfig` from its radius, border and density sliders, so I can see a brand change on the real shared widgets. [Brand config](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/brand_config.dart) · [Theme](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/app_theme.dart) · [App](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/app.dart)

Related: [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - Localization and Formatting]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - CI and Native Delivery]] · [[flutter-bedrock - Testing]] · [[react-bedrock - Design System]] · [[Design]].

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Token path

```text
BrandConfig -> Material ColorScheme + AppColors/AppTextStyles
            -> AppDesignTokens (radius, border, density)
            -> ThemeData component subthemes + shared App* controls
            -> feature screens and the native catalog
```

`AppColors`/`AppTextStyles` are ThemeExtensions exposed through `context.appColors` and `context.appText`; the same colors/type scale are projected into Material's `ColorScheme` and `TextTheme`, so built-in widgets agree with shared controls. `AppDesignTokens` carries geometry. `AppTheme` wires button, input, card, menu, sheet, dialog, navigation, picker, progress, tooltip and other subthemes. This is why a product should change the central brand/tokens instead of adding screen-specific decorations. [Theme](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/app_theme.dart) · [Geometry extension](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/app_design_tokens.dart) · [Colors](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/resources/app_colors.dart)

| Brand value | Default | Effect |
| --- | --- | --- |
| `primary` | Blue `#2563EB` | Seeds light/dark Material scheme and semantic primary controls |
| `fontFamily` | null/system | Native system typography unless a bundled family is supplied |
| `radius` | 12 | Shared/component shape geometry |
| `borderWidth` | 1 | Outlines, inputs and component borders |
| `density` | 1 | Control spacing/height while preserving minimum tap size |

The theme enforces a minimum 48 logical-pixel button target and Material padded tap targets. An explicit component shape/variant can override defaults, so changing global radius does not erase an intentional pill. `BrandConfig` asserts nonnegative radius/border and positive density. Large OS text scaling remains enabled; no runtime font download is part of the theme. [Theme code](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/app_theme.dart) · [Customization guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/customization.md)

## Token guard

Theme values are named, and a script keeps screens from bypassing them. `dart run tool/check_design_tokens.dart` scans `lib/` and fails on a literal where a token exists:

| Value | Token source | Examples of what it flags |
| --- | --- | --- |
| Spacing | `AppSpacing` (xs 4, sm 8, md 16, lg 24, xl 32, xxl 48) | A numeric `SizedBox` size, an `EdgeInsets` value off the scale |
| Radius | `AppRadius` (sm 4, md 12, lg 16, xl 32, pill 999) | `BorderRadius.circular(12)`, `Radius.circular(...)` |
| Colour | `context.appColors` | `Color(...)` and `Colors.*`; `Colors.transparent` is the one raw colour allowed |
| Font size | `AppTextStyles` or the text theme | A numeric `fontSize:` |
| Icon size | `AppIconSize` (xs 14, sm 18, md 24, lg 32, xl 48, xxl 64) | A numeric `size:` on `AppIcon`, a numeric `iconSize:` |
| Animation duration | `AppDuration` (micro 100, fast 150, normal 250, moderate 400, slow 600 ms) | A `Duration` literal passed as `duration:`, `reverseDuration:`, `transitionDuration:` or `reverseTransitionDuration:` |

The scope is every Dart file under `lib/` except `lib/shared/theme/`, generated l10n output and `*.g.dart` / `*.freezed.dart` files. `0` is allowed, and comments and string literals are blanked before matching. The duration check keys on the parameter name, so a non-animation `duration:` such as a snackbar's display time is flagged too and takes the escape. A fixed `SizedBox` dimension counts as spacing.

The escape is `// token-ok: <reason>` on the same line or the line above. A marker with no reason is itself a violation. I prefer adding a token when a value will be reused. Fixed demo sizes in catalog stories use the marker. The check runs in the pre-commit hook and in CI, and `test/tool/design_tokens_test.dart` tests the script. [Guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_design_tokens.dart) · [Styling rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/styling.md) · [Guard test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/tool/design_tokens_test.dart) · [Contributing](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/contributing.md)

## Icons as concepts

Screens use `AppIcon` with `AppIcons.*` semantic names (or `AppImages.*` for bundled illustrations), not raw Material or HugeIcons glyph identifiers or literal asset paths. `AppIcons` names concepts, not glyphs, in fixed sections: navigation and chrome, core actions, status and feedback, media, file kinds, and people and identity. If the icon pack changes, the mapping changes in one place. `tool/check_material_icons.dart` scans `lib` and rejects Material `Icon(...)` and `Icons.*`, Font Awesome's `FaIcon` and `FontAwesomeIcons.*`, HugeIcons' raw `HugeIcon(...)`, and `HugeIcons.*` anywhere outside `app_icon.dart` and `app_icons.dart`. A line takes `// ignore: material_icons` (or a file takes `ignore_for_file: material_icons`) only where a Flutter API genuinely demands a Material icon. The image rule is a review convention; the icon rules are enforced by the script. [Icon vocabulary](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/app_icon/app_icons.dart) · [Icon guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_material_icons.dart) · [Icon rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/icons.md)

## Motion vocabulary

`AppMotion` is the one motion vocabulary, over three mechanisms:

- **Motor** for response motion that may retarget mid-flight. Two presets: `AppMotion.press` (a snappy low-bounce spring) and `AppMotion.count` (a fixed timeline with no bounce, for odometer-style counting). `AppMotion.resolve(context, preset)` returns `NoMotion` when the OS asks for reduced motion.
- **`flutter_animate`** for one-time entrance effects. `bootstrap` sets its global duration (400 ms) and curve (`easeOutCubic`), and `AppReveal` and `AppReveal.list` (staggered, 60 ms apart) are the only place the effect chain is composed. They skip motion under reduced motion.
- **Native transition helpers**: `duration`, `fade`, `offset` and `curve` return zero, a 100 ms fade floor, no offset or the default curve under reduced motion. They back route and backdrop transitions.

`AppPressable` (press feedback) and `AppContentTransition` (changing content) consume this policy, as do `AppScaffold` and the loading overlay. `AppDuration` and `AppCurve` hold the shared timings (`enter`, `exit`, `swap`, `overshoot`). [Motion code](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/app_motion.dart) · [Durations](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/resources/app_duration.dart) · [Curves](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/theme/resources/app_curve.dart) · [Motion guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/motion.md)

Use `AppReveal` for an entrance rather than scattering `.animate()` calls: the wrapper knows reduced motion, and `flutter_animate` does not. Keep mount reveals out of recycled list rows unless replay is intended. The catalog's "Motion engine" page demonstrates a spring-sized element and a replayable entrance with a reduced-motion toggle; it is example code, not a prescribed product animation. [Reveal](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/app_reveal/app_reveal.dart) · [Catalog motion](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/motion_example.dart)

**A common motion library is planned, not shipped.** There is no shake, pulse, pop or flip widget, and no animated counter widget (the guide shows how to build one with `AppMotion.count`). The repo's production-readiness roadmap lists it as sub-project 9, not started; I do not rely on it. [Roadmap](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/superpowers/2026-12-07-production-readiness-roadmap.md)

## Branding review

I change brand, launcher assets and any bundled fonts together, then inspect the actual shared widgets in the catalog and the first feature in light and dark, at large text, in disabled, error, loading and focus states, in RTL and with reduced motion. The launcher images are under `assets/logo/` (`app-logo.png` plus a dev and a staging variant with their foreground layers), and each flavor has its own `flutter_launcher_icons-<flavor>.yaml`; `dart run flutter_launcher_icons` regenerates all of them. How flavors, icons and native identity fit together is in [[flutter-bedrock - CI and Native Delivery]]. A theme preview alone does not validate app identity or the native icon. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) · [Catalog](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/catalog_app.dart) · [Logo assets](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/assets/logo)

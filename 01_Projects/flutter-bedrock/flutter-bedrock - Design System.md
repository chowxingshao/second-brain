---
created: 2026-11-16
tags: [flutter-bedrock, flutter, design-system, theme]
---

# flutter-bedrock - Design System

I separate **project branding** from **a user's appearance preference**. `BrandConfig` chooses the product's primary color, optional bundled font family, radius, border width and density. `ThemeModeController` chooses system/light/dark at runtime and persists that preference. `AppTheme.forBrightness` applies one brand to both light and dark themes. The current `App` uses default `BrandConfig`; a consumer edits composition to pass a product brand to both calls. [Brand config](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/brand_config.dart) · [Theme](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/app_theme.dart) · [App](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/app.dart)

Related: [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - Localization and Formatting]] · [[flutter-bedrock - Forms and Validation]] · [[react-bedrock - Design System]] · [[Design]].

## Token path

```text
BrandConfig -> Material ColorScheme + AppColors/AppTextStyles
            -> AppDesignTokens (radius, border, density)
            -> ThemeData component subthemes + shared App* controls
            -> feature screens and the native catalog
```

`AppColors`/`AppTextStyles` are ThemeExtensions exposed through `context.appColors` and `context.appText`; the same colors/type scale are projected into Material's `ColorScheme` and `TextTheme`, so built-in widgets agree with shared controls. `AppDesignTokens` carries geometry. `AppTheme` wires button, input, card, menu, sheet, dialog, navigation, picker, progress, tooltip and other subthemes. This is why a product should change the central brand/tokens instead of adding screen-specific decorations. [Theme](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/app_theme.dart) · [Geometry extension](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/app_design_tokens.dart) · [Colors](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/resources/app_colors.dart)

| Brand value | Default | Effect |
| --- | --- | --- |
| `primary` | Blue `#2563EB` | Seeds light/dark Material scheme and semantic primary controls |
| `fontFamily` | null/system | Native system typography unless a bundled family is supplied |
| `radius` | 12 | Shared/component shape geometry |
| `borderWidth` | 1 | Outlines, inputs and component borders |
| `density` | 1 | Control spacing/height while preserving minimum tap size |

The theme enforces a minimum 48 logical-pixel button target and Material padded tap targets. An explicit component shape/variant can override defaults, so changing global radius does not erase an intentional pill. `BrandConfig` asserts nonnegative radius/border and positive density. Large OS text scaling remains enabled; no runtime font download is part of the theme. [Theme code](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/app_theme.dart) · [Customization guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/customization.md)

## Icons as concepts

Screens use `AppIcon` with `AppIcons.*` semantic names (or `AppImages.*`), not raw Material/HugeIcons glyph identifiers. `AppIcons` groups navigation, actions, status, media, file and people concepts. If the icon pack changes, mapping changes in one place. `tool/check_material_icons.dart` scans `lib` and rejects raw `Icon`, `Icons.*`, `HugeIcon`, `HugeIcons.*`, Font Awesome equivalents outside approved wrapper/catalog locations; a narrow ignore comment is available when Flutter genuinely requires a Material icon. [Icon vocabulary](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/widgets/app_icon/app_icons.dart) · [Icon guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_material_icons.dart)

## Motion vocabulary

`AppMotion` gives two complementary paths. Motor's `press` and `count` presets handle motion that may retarget mid-flight; `AppMotion.resolve(context, preset)` returns `NoMotion` when the OS requests reduced motion. `flutter_animate` handles one-time reveals through `AppReveal`/stagger helpers; `bootstrap` sets global duration/curve. Native transition helpers adjust duration, fade, offset and curve for route/backdrop transitions. `AppPressable` and `AppContentTransition` are shared consumers of this policy. [Motion code](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/theme/app_motion.dart) · [Motion guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/motion.md)

Use `AppReveal` for an entrance rather than scattering ad-hoc `.animate()` calls: the shared wrapper knows reduced motion. Avoid mount reveals in recycled list rows unless replay is intended. The catalog's Motion page demonstrates the engines and a reduced-motion toggle; it is not a prescribed product animation. [Reveal](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/shared/widgets/app_reveal/app_reveal.dart) · [Catalog motion](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/motion_example.dart)

## Branding review

I change brand, launcher asset and any bundled fonts together, then inspect the actual shared widgets in the catalog and first feature in light/dark, large text, disabled/error/loading/focus, RTL and reduced motion. The launcher source is `assets/logo/app-logo.png`; `flutter_launcher_icons` configuration is in `pubspec.yaml`. A theme preview alone does not validate app identity or the native icon. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md) · [Catalog](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/catalog_app.dart)

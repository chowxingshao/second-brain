---
created: 2026-11-14
status: active
tags: [despatch, mobile, ui, theme]
---

# despatch-mobile - UI and Theme

Related: [[despatch-mobile]] · [[despatch-mobile - Architecture]] · [[despatch-mobile Feature - Dispatch]] · [[Design]]

Last checked against source: 2026-11-17, commit `503b7f7`.

Source: [theme resources](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/shared/theme), [shared widgets](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/shared/widgets) and [feature screens](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7/lib/features) at `503b7f7`. Related: [[despatch-mobile - Architecture]] · [[despatch-mobile]].

## Theme boundary

[AppColor](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/theme/resources/app_color.dart) defines fixed light and dark palettes for surfaces, primary/secondary text, border, disabled and success/warning/error/info roles. [AppText](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/theme/resources/app_text.dart) defines role-based Fredoka styles. [AppDimens](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/theme/resources/app_dimens.dart) centralizes spacing, radii, icon sizes and page padding. [AppTheme](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/theme/theme_data/app_theme.dart) wires these extensions and component themes into Material. The profile's theme-mode controller persists a light/dark choice in preferences.

Screens read `context.color`, `context.text` and `context.l10n` through the [context extension](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/extensions/context_x.dart). User-facing strings are in English, Malay and Chinese ARB files. Avoid literal colours or untranslated strings in feature screens; a new status tone should be mapped through the consignment status extension.

## Screen composition

[AppScaffold](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/widgets/layouts/app_scaffold/app_scaffold.dart) supplies app bar, body padding, optional scroll behavior and sticky bottom actions. The four-tab bottom bar belongs to MainShell. Pushed detail screens suppress the bottom bar. [AppCard](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/shared/widgets/app_card/app_card.dart) underlies consignment rows, while shared consignment widgets render status, progress, stock lines and detail sections. Collection, dispatch and history reuse those primitives instead of owning separate card designs.

List screens explicitly branch on Riverpod loading, error, empty and data states. [DispatchScreen](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_screen.dart) shows skeleton cards while loading, a retryable error state, an empty illustration, pull-to-refresh and a tracking-blocked banner when needed. [CollectScreen](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/collect/presentation/screens/collect_screen.dart) uses standard dialog/snackbar helpers for permission and retry feedback. The [map-app picker](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/features/dispatch/presentation/screens/dispatch_detail_screen.dart) and proof form use the shared bottom sheet.

## Maintenance rules

- Add a component-level visual rule in the theme or shared widget before duplicating it across screens.
- Put action buttons in app bar or sticky footer as the existing screen requires; there is no floating action button convention.
- Show the difference between a blocked GPS permission, a failed API read and an empty work list. They require different user actions.
- Check both themes and all three languages when changing card density, chips, labels or dialog copy.

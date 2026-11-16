---
created: 2026-11-16
tags: [flutter-bedrock, flutter, localization, formatting]
---

# flutter-bedrock - Localization and Formatting

Visible application copy comes from three ARB files: English, Bahasa Malaysia and Simplified Chinese. `flutter gen-l10n` commits generated delegates; app widgets obtain strings through `context.l10n`. I add or change a key in every shipped ARB and regenerate rather than embedding one language in a screen. [English ARB](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/l10n/app_en.arb) · [Malay ARB](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/l10n/app_ms.arb) · [Chinese ARB](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/l10n/app_zh.arb)

Related: [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - Design System]] · [[react-bedrock - Translations and Formatting]].

## Locale state and fallback

`LocaleController` is a keep-alive Riverpod notifier. Its `null` state follows the device; an explicit English/Malay/Chinese choice is persisted through `KeyValueStore`. Unsupported stored values fall back to the first supported locale (English). `MaterialApp.router` supplies the generated delegates and supported locales, so native Material labels follow the chosen language too. Settings exposes system and the three explicit options. [Controller](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/localization/locale_controller.dart) · [App](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/app.dart) · [Settings](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/screens/settings_screen.dart)

| Place | Must change when adding/removing a language |
| --- | --- |
| `lib/l10n/app_<code>.arb` | Add/remove translated keys and placeholder metadata |
| `supportedLocales` in locale controller | Keep available explicit choices in sync |
| Settings and catalog language menus | Show exactly what is shipped |
| Generated l10n output | Run `flutter gen-l10n` and commit drift-free files |
| Tests | Replace assumptions about removed locales and long-label behavior |

[Localization guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/localization.md) · [Catalog locale controls](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/catalog_app.dart)

## Formatting rules

Use `intl` date/number formatting with the resolved locale. Product currency is an explicit business/configuration decision; language alone does not choose it. Put complete translated sentences and placeholders in ARB metadata instead of concatenating fragments. The built-in Items, auth and catalog examples provide keys to replace when the product removes those examples. [Localization guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/localization.md) · [ARB source](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/lib/l10n)

Test long Malay/Chinese labels, form validation, text scale 2 and keyboard-open layouts. The catalog can force RTL to expose layout assumptions, but that does not mean an untranslated RTL language is supported. Keep OS text scaling active and verify controls can grow. [Catalog](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/catalog_app.dart) · [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/testing.md)

## Product adoption

Rename the app title through the setup tool's ARB edit, then replace example-specific strings as features change. If a language is dropped, remove its menu option and generated expectations in the same change. For user-visible backend errors, map machine codes to localized messages rather than displaying raw server diagnostics. [Setup tool](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/setup_project.dart) · [Error mapper](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/error/error_mapper.dart)

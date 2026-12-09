---
created: 2026-11-16
tags: [flutter-bedrock, flutter, localization, formatting]
---

# flutter-bedrock - Localization and Formatting

Visible application copy comes from three ARB files: English, Bahasa Malaysia and Simplified Chinese. `flutter gen-l10n` writes the delegates into `lib/l10n/generated/`, which is committed; app widgets obtain strings through `context.l10n`. I add or change a key in every shipped ARB and regenerate rather than embedding one language in a screen. English (`app_en.arb`) is the template file. [English ARB](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/l10n/app_en.arb) · [Malay ARB](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/l10n/app_ms.arb) · [Chinese ARB](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/l10n/app_zh.arb) · [l10n.yaml](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/l10n.yaml)

Related: [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Forms and Validation]] · [[flutter-bedrock - Design System]] · [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - Testing]] · [[flutter-bedrock - CI and Native Delivery]] · [[react-bedrock - Translations and Formatting]].

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Locale state and fallback

`LocaleController` is a keep-alive Riverpod notifier. Its `null` state follows the device; an explicit English, Malay or Chinese choice is persisted through `KeyValueStore` under `PrefKeys.localeCode`. A stored code that is no longer supported falls back to the first supported locale (English). When the device language is unsupported, Flutter's locale resolution does the same. `MaterialApp.router` supplies the generated delegates and supported locales, so native Material labels follow the chosen language too. Settings offers system default plus the three explicit options. [Controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/localization/locale_controller.dart) · [App](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/app.dart) · [Settings](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/screens/settings_screen.dart)

| Place | Must change when adding or removing a language |
| --- | --- |
| `lib/l10n/app_<code>.arb` | Add or remove the file with all translated keys and placeholder metadata |
| `supportedLocales` in the locale controller | Keep the explicit choices in sync |
| Settings and catalog language menus | Show exactly what is shipped |
| Generated l10n output | Run `flutter gen-l10n` and commit the result |
| Tests | Replace assumptions about removed locales and long-label behaviour, including the `ms` and `zh` golden variants |

[Localization guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/localization.md) · [Catalog locale controls](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/catalog_app.dart)

## Tests that guard the ARB files

The repo's localization rules page has three rules. Two are enforced by `test/l10n_test.dart`; the third, no hard-coded user-facing text, is a review convention. [Localization rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/rules/localization.md)

- **Key parity.** Every ARB file must have exactly the message keys of `app_en.arb` (metadata `@` keys are ignored). It reports missing keys and extra keys per file. Without it, `gen-l10n` falls back to English silently.
- **No unused keys.** Every `app_en.arb` key must be read somewhere under `lib/` as `.<key>`, outside the generated folder. An unused key fails the test: I delete it from all three ARB files, with its `@` metadata, and regenerate. A set of `_dynamicKeys` exists for keys reached only indirectly; each entry needs a comment naming where it is used, and the set is expected to stay empty. When a product removes Items, the auth screens or the catalog, the keys they owned become unused and this test lists them.
- **Locale smoke tests.** The same file checks that `AppLocalizations.supportedLocales` matches the controller's `supportedLocales` and that the `ms` and `zh` locales render their own strings.

CI also runs `flutter gen-l10n` and fails if regenerating produces a diff, so stale generated output cannot be merged. [L10n test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/l10n_test.dart) · [CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/ci.yml)

## Malay and Chinese goldens

The screen goldens render real screens through the real app, router and mock backend on a 390 by 844 phone in five variants: `light`, `dark`, `text2x` (text scale 2), `ms` and `zh`. The ten screens are login, the Items list, empty and error states, the new-item form, the form with validation errors, item detail, settings and the two blocking gate screens (force update, maintenance), which gives 50 images in `test/goldens/screens/goldens/`. The test font draws every glyph as a box, so the locale variants catch label length and overflow, not translation quality. A second test pumps the same 50 cases without comparing images, so overflow and exceptions fail on every OS. Image comparison runs on Linux only; see [[flutter-bedrock - Testing]]. [Screen cases](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/goldens/screens/screen_cases.dart) · [Screen goldens](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/goldens/screens/screens_golden_test.dart) · [Screen cases test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/goldens/screens/screen_cases_test.dart)

## Formatting rules

Use `intl` date and number formatting with the resolved locale. `AppSavedDataBanner` is the worked example: it formats a clock time for today and a short date plus time for earlier days with `DateFormat` and the current locale's language tag. Product currency is an explicit business or configuration decision; language alone does not choose it. Put complete translated sentences and placeholders in ARB metadata instead of concatenating fragments (`cachedDataNotice` takes a `{time}` placeholder). The built-in Items, auth and catalog examples provide keys to replace when the product removes those examples. [Localization guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/localization.md) · [Saved-data banner](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/feedback/app_saved_data_banner.dart) · [ARB source](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/lib/l10n)

Catalog story labels are English literals and sample content reuses existing keys, so stories add no ARB keys. A generated feature writes its new keys, in English, into every ARB file; I translate them in `app_ms.arb` and `app_zh.arb` afterwards (the generator prints a next step naming the untranslated files). See [[flutter-bedrock - Tooling and Generators]].

Test long Malay and Chinese labels, form validation, text scale 2 and keyboard-open layouts. The catalog can force RTL to expose layout assumptions, but that does not mean an untranslated RTL language is supported. Keep OS text scaling active and verify controls can grow. [Catalog](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/catalog_app.dart) · [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/testing.md)

## Product adoption

Rename the app title through the setup tool's ARB edit, which rewrites `appTitle` in every ARB file, then replace example-specific strings as features change. If a language is dropped, remove its menu option, its ARB file and the generated expectations in the same change. For user-visible backend errors, map machine codes to localized messages rather than displaying raw server diagnostics. [Setup tool](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/setup_project.dart) · [Error mapper](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/error/error_mapper.dart)

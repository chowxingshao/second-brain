---
created: 2026-11-16
tags: [flutter-bedrock, flutter, testing, quality]
---

# flutter-bedrock - Testing

I treat this template's tests as contracts for its reusable boundaries, not just an Items demo. Unit tests cover Result, error mapping, configuration, session and tools; transport tests exercise both hand-written and generated clients through the mock adapter; widget tests cover controls, Items, routing and catalog isolation; native integration cases exercise an installed mobile app. [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/testing.md) · [Test tree](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/test)

Related: [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - CI and Native Delivery]] · [[flutter-bedrock - Example Feature and Mocks]].

## Layers of evidence

| Layer | Important examples | What it can prove |
| --- | --- | --- |
| Pure unit | Env parse/validation, Result helpers, error mapper, session manager | Failure rules and state transitions without a device |
| Transport integration | BaseApi, generated client, mock Dio adapter/backend | JSON mapping, auth/error interceptors, cancellation and API shape |
| Widget | Items list/form/detail, guards/shell, shared controls, catalog | Loading/empty/error, input, route and component behavior |
| Tool tests | rename plan, generator preflight, architecture and UI reuse checks | Template adoption tooling and source policies |
| Native integration | `integration_test/bedrock_test.dart` | CRUD/validation/appearance/locale and optional demo auth on a device/simulator |

[Core tests](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/test/core) · [Items tests](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/test/features/items) · [Tool tests](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c/test/tool) · [Native tests](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/integration_test/bedrock_test.dart)

## Checks to run

```sh
dart run build_runner build --delete-conflicting-outputs
flutter gen-l10n
dart run tool/api_codegen.dart --check
dart format --output=none --set-exit-if-changed lib test tool integration_test test_driver
flutter analyze --fatal-infos --fatal-warnings
flutter test
dart run tool/check_architecture.dart
dart run tool/check_material_icons.dart
dart run tool/check_native_config.dart
```

The OpenAPI check needs Java. CI regenerates committed Riverpod/Drift/freezed/l10n output, requires a clean diff, analyzes with fatal info/warnings and runs coverage. Separate guard jobs check icons, native pins, doctor and release readiness. A PR also needs a `CHANGELOG.md` change. [CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml)

For an installed app, run `flutter test integration_test/bedrock_test.dart -d <device-id>` on a disposable development installation. The two cases cover CRUD with invalid submission/edit/delete plus appearance/locale, and demo auth with viewer/admin write protection and navigation restoration. Windows can exercise Android but cannot prove iOS compilation, signing or device behavior. [Integration test](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/integration_test/bedrock_test.dart) · [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/testing.md)

## UI and accessibility review

Check a narrow phone, keyboard avoidance, safe areas, text scale 2, RTL test direction, reduced motion, screen-reader labels, slow/offline/error states, permission denial and platform back. Flutter accessibility guideline assertions and real visual/device checks complement each other; a golden image does not prove the control is usable. The catalog's root controls make many of these states reproducible. [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/testing.md) · [Catalog](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/catalog/catalog_app.dart) · [Accessibility tests](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/shared/widgets/accessibility_test.dart)

## What was and was not verified for these notes

The repository's [2026-11-06 validation ledger](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/superpowers/validation.md) records 126 passing tests after the shared-control correction, strict analysis, architecture/icon/native checks and physical Android cases. It explicitly leaves iOS and pinned-toolchain execution unresolved at that point. I read that evidence and the current source, but did not rerun Flutter tests, build an APK/IPA or claim a current CI pass while writing these vault notes. The current source snapshot is `82dce9c`.

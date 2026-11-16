---
created: 2026-11-16
tags: [flutter-bedrock, flutter, tooling, generators]
---

# flutter-bedrock - Tooling and Generators

The template has executable helpers for renaming, scaffolding, API generation and rule checks. I use them to keep a new product coherent, then review what they generated: the scripts cover known template surfaces, not every registration, backend mapping or UI decision. [Developer guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/developer-guide.md) · [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

Related: [[flutter-bedrock - Starting a New Project]] · [[flutter-bedrock - Architecture]] · [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - Testing]].

## Toolchain and ordinary checks

`.flutter-version` pins Flutter `3.44.6`; `tool/native_contract.json` records Dart `3.12.2`, JDK 17, Android Gradle/AGP/Kotlin/minSdk/desugar and iOS deployment/Swift/CocoaPods targets. `tool/doctor.dart` checks the machine, while `check_native_config.dart` checks the repository's declared native files against the matrix. A deliberate native upgrade changes the contract and its native declaration in one commit. [Flutter pin](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.flutter-version) · [Native contract](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/native_contract.json) · [Native check](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_native_config.dart)

```sh
flutter pub get
dart run build_runner build --delete-conflicting-outputs
flutter gen-l10n
flutter analyze
flutter test
dart run tool/check_architecture.dart
dart run tool/check_native_config.dart
dart run tool/check_material_icons.dart
```

The order matters because analyzer and tests read generated output. CI also checks formatting and generated drift, including the OpenAPI package. [CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml)

## Safe project rename

`tool/setup_project.dart` accepts Dart package name, display name, Android ID and iOS ID. Without `--apply` it prints a dry-run plan. It validates lower_snake_case and reverse-domain identifiers, refuses symbolic links/conflicting target paths, then edits imports, native identifiers/displays, `pubspec.yaml`, ARB app titles and package-prefixed preference literals. It does not replace launcher artwork, remote API config, signing, backend registrations or arbitrary documentation; those still need review. [Setup tool](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/setup_project.dart) · [Name rules](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/name_validation.dart)

```sh
dart run tool/setup_project.dart --name my_app --display-name "My App" --android-id com.example.myapp --ios-id com.example.myapp
dart run tool/setup_project.dart --name my_app --display-name "My App" --android-id com.example.myapp --ios-id com.example.myapp --apply
```

I keep the rename in its own commit when preserving upstream history, regenerate imports/l10n/code and verify Android/iOS identity afterwards. Changing the app ID creates another installed app and does not migrate existing user storage. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

## Feature and component scaffolders

`dart run tool/generate.dart feature notes note` creates a domain entity/repository contract, sample empty repository, Riverpod controller, screen and repository test. It prints follow-up work: localize labels, register route/navigation, replace sample repository, format and test. `component status_indicator` creates a thin shared-widget composition. The script validates names, rejects linked targets and refuses overwrites; it writes files directly after preflight rather than offering a dry run. [Generator](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/generate.dart) · [Generator tests](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/tool/generate_test.dart)

**Current guard mismatch:** a generated feature screen contains raw `CircularProgressIndicator` and `ListTile`, while `shared_widget_usage_test.dart` bans those constructors under `lib/features`. The generated component uses raw `Card` inside `lib/shared/widgets`, outside that test's scan, but it still needs theme/reuse review. I replace the feature's raw controls with `AppLoadingIndicator`/`AppListTile` before expecting the whole suite to pass. This is a source-based finding; I did not run the generator in the template checkout. [Generator source](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/generate.dart) · [Reuse guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/tool/shared_widget_usage_test.dart)

## Generation and policy checks

| Command | Purpose | Important limit |
| --- | --- | --- |
| `dart run tool/api_codegen.dart --check` | Compare committed generated Dio client with pinned OpenAPI spec/tool | Needs Java; normal app run uses committed output |
| `dart run tool/check_architecture.dart` | Reject core → example imports and cross-feature data/domain imports | Not a complete architecture linter |
| `dart run tool/check_material_icons.dart` | Require semantic `AppIcon`/`AppIcons` route | Narrow ignore escape hatch exists |
| `dart run tool/find_unused_dart.dart` | Report unreachable Dart files | CI is report-only because many catalog controls are intentionally unused by demo |
| `dart run tool/check_release_readiness.dart` | Report signing/config file presence | `--strict` turns blocking omissions into release failure |

[API generation](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/openapi-generation.md) · [Architecture guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_architecture.dart) · [Icon guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_material_icons.dart) · [CI](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml)

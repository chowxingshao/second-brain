---
created: 2026-11-16
tags: [flutter-bedrock, flutter, tooling, generators]
---

# flutter-bedrock - Tooling and Generators

The template ships executable helpers for renaming, scaffolding, API generation and rule checks. I use them to keep a new product coherent, then review what they wrote: the scripts cover known template surfaces, not every backend mapping or UI decision. [Developer guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/developer-guide.md) · [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/starting-a-project.md) · [Generators guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/generators.md)

Related: [[flutter-bedrock - Starting a New Project]] · [[flutter-bedrock - Architecture]] · [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - Offline and Local Database]] · [[flutter-bedrock - Testing]] · [[flutter-bedrock - CI and Native Delivery]].

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Toolchain and local checks

`.flutter-version` pins Flutter `3.44.6`. `tool/native_contract.json` records Dart `3.12.2`, JDK 17, the Android Gradle wrapper, AGP, Kotlin, minSdk and desugar versions, the iOS deployment target and Swift version, and the identity of each flavor (id suffix, display name, icon set, deep-link scheme, link host). There is no CocoaPods target in the contract any more: iOS plugins come in as Swift packages (see [[flutter-bedrock - CI and Native Delivery]]). [Flutter pin](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.flutter-version) · [Native contract](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/native_contract.json)

Two scripts read the contract from different sides:

- `tool/check_native_config.dart` checks the repository's native files against it: Gradle wrapper, AGP and Kotlin plugins, minSdk, Java target and desugar, the iOS deployment target and Swift version, each Android `productFlavors` entry, the manifest placeholders, the nine iOS flavor configurations with their xcconfigs and app icons, one shared scheme per flavor, and the `Info.plist` display name and URL scheme.
- `tool/doctor.dart` checks the machine: Flutter and Dart versions, the JDK major version, `pub get`, generated code and l10n output, installed git hooks, and Xcode on macOS only. Off macOS the Xcode check reports "skipped". `--strict` makes warnings fail.

A deliberate native upgrade changes the contract and the native file in one commit. [Native check](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_native_config.dart) · [Doctor](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/doctor.dart)

```sh
flutter pub get
dart run build_runner build --delete-conflicting-outputs
flutter gen-l10n
flutter analyze --fatal-infos --fatal-warnings
flutter test --coverage
dart run tool/check_coverage.dart --min 75
dart run tool/check_architecture.dart
dart run tool/check_design_tokens.dart
dart run tool/check_material_icons.dart
dart run tool/check_native_config.dart
```

The order matters because the analyzer reads generated output. The pipeline in [[flutter-bedrock - CI and Native Delivery]] runs the same steps. [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/ci-cd.md)

## Guards in `tool/`

These are the guard and report scripts at `d2c2187`. The first four run in the pre-commit hook as well as in CI.

| Script | What it enforces | Limit |
| --- | --- | --- |
| `check_architecture.dart` | `lib/core` must not import features, demo or catalog; a feature's data and domain layers must not import another feature's | Import-path rule only, not a full architecture linter |
| `check_native_config.dart` | Native files match `native_contract.json`, flavor identities included | Checks declared values, not that a build succeeds |
| `check_design_tokens.dart` | Spacing, radius, colours, font and icon sizes and durations in `lib/` come from the token classes; a line opts out with `// token-ok: <reason>` | Literal-pattern scan |
| `check_material_icons.dart` | Icons go through `AppIcon` and the `AppIcons`/`AppImages` catalog; bans `Icon`, `Icons.*`, `FaIcon`, raw `HugeIcon` | `// ignore: material_icons` escape hatch, per line or per file |
| `check_rulebook.dart` | Every rule in `docs/rules/` has `Incorrect:` and `Correct:` blocks and one enforcement line whose paths and case names exist | Run through `test/tool/docs_rulebook_test.dart`; see [[flutter-bedrock - UI Rulebook and Catalog]] |
| `check_coverage.dart` | Line coverage of handwritten code (generated code excluded) from an lcov report, with a floor | CI uses `--min 75` |
| `check_commits.dart` | Every non-merge commit in a range is a Conventional Commit; `fixup!`, `squash!`, `amend!` fail | CI runs it on pull requests only |
| `check_release_readiness.dart` | Which signing and push files exist; never reads their contents | Report-only by default, `--strict` fails on blocking gaps, `--platform=` narrows it |
| `find_unused_dart.dart` | Dart files under `lib/` unreachable from the entry points | Report-only in CI: the shared catalog is intentionally unused by the demo |
| `api_codegen.dart --check` | Committed generated Dio client matches the pinned OpenAPI spec | Needs Java |

Two more tools support the rest: `verify_generators.dart` (below) and `extract_changelog.dart`, which the release workflow uses for release notes. [Architecture guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_architecture.dart) · [Token guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_design_tokens.dart) · [Icon guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_material_icons.dart) · [Rulebook check](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_rulebook.dart) · [Coverage check](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_coverage.dart) · [Commit check](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_commits.dart) · [Release readiness](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_release_readiness.dart) · [Unused files](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/find_unused_dart.dart) · [API generation](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/openapi-generation.md)

## Git hooks

`dart run tool/install_hooks.dart` sets `core.hooksPath` to the committed `.githooks/` folder, so hook updates arrive with `git pull`. Each shim calls `tool/hooks.dart`. `--uninstall` removes the setting.

- **pre-commit**: when code is staged, format-check the staged Dart files, run `dart analyze --fatal-infos --fatal-warnings`, then the four guards (architecture, native config, design tokens, icons). Docs-only commits skip everything.
- **commit-msg**: the first line must be a Conventional Commit. It is lenient about `fixup!`/`squash!`, which CI is not.
- **pre-push**: when the pushed commits change code, run `flutter test`. Branch deletions and docs-only pushes skip it.

`git commit --no-verify`, `git push --no-verify` or `BEDROCK_SKIP_HOOKS=1` skips a hook once. CI repeats the checks, so skipping never lets a violation merge. `doctor` checks that the hooks are installed. [Hooks](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/hooks.dart) · [Installer](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/install_hooks.dart) · [Contributing](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/contributing.md)

## Safe project rename

`tool/setup_project.dart` takes the Dart package name, display name, Android ID and iOS ID. Without `--apply` it prints a dry-run plan. It validates lower_snake_case and reverse-domain identifiers, refuses symbolic links and conflicting target paths, then edits imports, native identifiers and display names, `pubspec.yaml`, ARB app titles and package-prefixed preference literals.

Flavors follow the rename. The base IDs change and the flavor suffixes follow. The display names become `<Name>`, `<Name> Dev` and `<Name> Stg`, and the deep-link schemes get the same `dev` and `stg` suffixes. The tool rewrites each flavor's Gradle block and xcconfig and the matching entries in `native_contract.json`. `flavorIdentity` hard-codes `dev`, `staging` and `prod`, so a fourth flavor needs that map extended or the rename skips it.

It does not touch launcher artwork, each flavor's link host, remote API config, signing, backend registrations or arbitrary documentation. Those still need review. [Setup tool](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/setup_project.dart) · [Name rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/name_validation.dart) · [Deployment guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deployment.md)

```sh
dart run tool/setup_project.dart --name my_app --display-name "My App" --android-id com.example.myapp --ios-id com.example.myapp
dart run tool/setup_project.dart --name my_app --display-name "My App" --android-id com.example.myapp --ios-id com.example.myapp --apply
```

I keep the rename in its own commit when preserving upstream history, regenerate imports and l10n, and verify Android and iOS identity afterwards. Changing the app ID creates a different installed app and does not migrate existing user storage.

## Feature and component generators

```sh
dart run tool/generate.dart feature <plural> <singular>
dart run tool/generate.dart feature <plural> <singular> --cached
dart run tool/generate.dart feature <plural> <singular> --local
dart run tool/generate.dart component <name> [--family <family>]
```

Names are `lower_snake_case`, reserved Dart words are refused and the plural must differ from the singular. A name whose class would clash with a Flutter or template type (`Notification`, `Page`, `Result`, `Card` and others in a fixed list) is refused with advice to use a prefixed name. The generator computes every file and edit first and writes nothing when a target exists, goes through a symlink, an anchor is missing or duplicated, or a route constant, path or l10n key already exists. There is no dry-run flag. A usage error exits 64; a refusal, or a failed `dart format` or `flutter gen-l10n`, exits 1. [Generator](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/generate.dart) · [Name rules](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/generator/names.dart)

### What a plain feature emits

A list slice in the standard shape from [[flutter-bedrock - State and Routing]]:

- **Domain**: an entity with `id` and `name`, a query class with `search` and a `UrlQueryCodec` for `?q=`, and a repository interface `list(query, page:, pageSize:)` returning `Result<PageSlice<...>>`.
- **Data**: a sample repository with three in-memory records.
- **Presentation**: a Riverpod list provider family and a controller that extends `PagedListController`, and a screen built from `AppScaffold`, `AppSearchBar` (writes `?q=` with `replace`), `AppAsyncView` (loading, error with retry, empty), `AppCard` and `AppListTile` rows, a load-more footer with its own error and retry, and pull-to-refresh.
- **Tests**: a repository contract test and a screen test for loading, data, empty and error-retry.
- **Edits to existing files**: a route constant and name in `routes.dart`, a `GoRoute` in `app_router.dart` that reads the query from the URL, a `RoutePolicy` entry in `route_policy.dart` and four ARB keys (title, empty, search, more) in every locale, with English text in all of them.

Then it runs `dart format` on the touched Dart files and `flutter gen-l10n`, and prints next steps: translate the new keys in the Malay and Chinese ARB files, link to the screen, optionally move it into a shell tab, replace the sample repository with a `BaseApi` one, and give the route policy a permission or `signedIn: true` if it should be protected. A generated route is public by default.

The templates use the shared widgets (`AppLoadingIndicator` in the local form screen, `AppListTile`, `AppCard`, `AppAsyncView`), so the generated screen passes the reuse test that bans raw Material controls under `lib/features`. I read the templates, not a run. [Templates](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/tool/templates) · [Feature screen template](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/templates/feature/lib/features/__plural__/presentation/__plural___screen.dart.tmpl) · [Reuse guard](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/tool/shared_widget_usage_test.dart)

### `--cached` and `--local`

Both flags need the local database and cannot be combined. The data-side behaviour is in [[flutter-bedrock - Offline and Local Database]]; this note covers what the generator writes.

- **`--cached`** keeps the plain feature and adds Drift tables, a DAO that implements `ReadCacheStore`, a `CachedRepository` over the sample remote and a screen with `AppSavedDataBanner`. Templates in `feature_cached/` replace the plain controller and screen.
- **`--local`** writes a device-only CRUD feature: no remote, a create and edit form, delete, a repository that validates and maps storage errors, and an `Unavailable` repository for when the database flag is off. It adds three routes and their policies, and drops the base repository and its test. The generated routes are public, so I mark them `signedIn: true` when auth is on.

Both edit `lib/app/database/app_database.dart` at its anchors (tables, DAOs, migration steps), raise `schemaVersion` by one and write a `fromNToN+1` step that creates the tables. They then run `build_runner`, `drift_dev make-migrations`, `build_runner` again, `dart format` and `flutter gen-l10n`, in that order. I commit the output: the new `drift_schemas/` snapshot, the steps file, the generated schema test files and the `*.g.dart` files. If a command fails or is missing, the files stay written, the remaining commands are skipped and the exit code is 1, because the code does not compile without the generated parts. The generator prints what to run. Two branches that each generate a database feature both claim the next schema version, so I regenerate the second one after merging the first. [Database generator](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/generator/database.dart) · [Cached templates](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/tool/templates/feature_cached) · [Local templates](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/tool/templates/feature_local)

### Component

`component status_pill [--family <family>]` writes a `StatelessWidget` in `lib/shared/widgets/status_pill/` that wraps `AppCard`, a catalog `WidgetStory` with a working `Default` state and commented `Disabled`, `Loading` and `Error` placeholders, and a starter widget test. It registers the story above the `catalog-stories` anchor in `story_registry.dart`. `--family` is a catalog section (`actions`, `inputs`, `selection`, `surfaces`, `navigation`, `overlays`, `feedback`, `lists`, `motion` or `api`) and defaults to `surfaces`. The story and test rules are in [[flutter-bedrock - UI Rulebook and Catalog]].

### Anchors

The generator inserts code above `// bedrock:anchor` markers in `routes.dart`, `app_router.dart`, `route_policy.dart`, `app_database.dart` (tables, DAOs, migration steps) and `story_registry.dart`. I never delete, rename or duplicate them; `test/tool/generator_anchors_test.dart` fails if one goes missing.

## `verify_generators`

`dart run tool/verify_generators.dart` copies the project to a temp directory, generates a plain, a `--cached` and a `--local` feature plus `status_pill`, then runs format, `flutter analyze --fatal-infos --fatal-warnings`, the architecture and design-token checks and the full test suite on the copy. The working tree is untouched; `--keep` leaves the copy for inspection. CI runs it as the "Generators produce clean code" job. The docs give two durations, about 2 minutes in the CI guide and 6 to 8 in the generators guide; the job's timeout is 30 minutes. I treat the timing as unknown. [Verifier](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/verify_generators.dart) · [Generator unit tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/tool/generate_test.dart) · [CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/ci.yml)

Generator unit tests use `bedrock_probe_*` names against copies of the real routes and ARB files, so I never use that prefix for real features.

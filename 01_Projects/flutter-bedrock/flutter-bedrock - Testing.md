---
created: 2026-11-16
tags: [flutter-bedrock, flutter, testing, quality]
---

# flutter-bedrock - Testing

I treat this template's tests as contracts for its reusable boundaries, not as an Items demo. Unit tests cover Result, error mapping, configuration, session and the tools. Transport tests run the hand-written and generated clients against the mock adapter. Widget tests cover controls, Items, routing and the catalog. Golden tests pin whole screens and a few widgets. Eight integration flows run the real app on an Android emulator. [Testing guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/testing.md) · [Test tree](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test)

Related: [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - UI Rulebook and Catalog]] · [[flutter-bedrock - CI and Native Delivery]] · [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - Offline and Local Database]] · [[flutter-bedrock - Localization and Formatting]].

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Layers of evidence

There are 142 `*_test.dart` files under `test/` at `d2c2187` (counted from the file list, not from a test run).

| Layer | Where | What it can prove |
| --- | --- | --- |
| Pure unit | `test/core/` (config, result, error, session, network, security, storage, notifications and more) | Failure rules and state transitions without a device |
| Transport | `test/demo/` (mock backend and adapter), `test/core/network/`, TLS tests | JSON mapping, auth and error interceptors, cancellation, pinning against a real local HTTPS server |
| Composition and lifecycle | `test/app/` (composition, database, router, shell, reachability and product-service lifecycles) | Startup wiring and what the app does when connectivity or services change |
| Widget | `test/features/` (auth, items, app gate), `test/shared/`, `test/app/screens/` | Loading, empty and error states, input, routing, shared controls |
| Catalog | `test/catalog/` | Every story state renders; every shared widget has a story |
| Golden | `test/goldens/` | Pixel stability of screens and chosen widgets (Linux only) |
| Drift | `test/drift/` and the DAO and repository tests under features | Migrations between schema versions, DAO and cache behaviour on in-memory SQLite |
| Tool | `test/tool/` | Generators, rename plan, hooks, commit rule, coverage check, architecture and reuse guards, rulebook |
| Native integration | `integration_test/bedrock_test.dart` | The app on an Android emulator or a device |

[Core tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/core) · [App tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/app) · [Items tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/features/items) · [Tool tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/tool) · [Support fakes](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/support)

## Goldens

Golden tests compare rendered pixels with committed PNGs and run on Linux only. Wrapped text renders differently on Windows, so on any other OS every golden test reports as skipped with a stated reason. Linux CI with the Flutter version in `.flutter-version` is the reference. Files are named `*_golden_test.dart`, carry the `golden` tag and wrap their tests in a group that takes the skip reason; `golden_gate_test.dart` fails when one does not. The comparison tolerates 0.5 percent of pixels, and I do not raise it to make a failure pass. [Harness](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/goldens/golden_harness.dart) · [Golden gate](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/tool/golden_gate_test.dart) · [Tag config](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/dart_test.yaml)

- **Shared widgets**: a few widgets in light and dark (`shared_widgets_golden_test.dart`), 10 images.
- **Whole screens**: real app, router and mock backend on a 390 by 844 phone. Ten `ScreenCase` entries (login, Items list, empty and error, new item form, form with validation errors, item detail, settings, and the force-update and maintenance gate screens), each in five variants (`light`, `dark`, `text2x`, `ms`, `zh`), which is 50 PNGs. A second test pumps the same cases without comparing images, so overflow and exceptions fail on every OS. The locale variants and the test font are covered in [[flutter-bedrock - Localization and Formatting]]. The testing guide still says eight screens and 40 images; the code has ten and 50, and I follow the code. [Screen cases](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/goldens/screens/screen_cases.dart) · [Screen goldens](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/goldens/screens/screens_golden_test.dart)
- **Story goldens**: states marked `golden: true` get light and dark images, 10 PNGs today. Story smoke, registry and coverage tests are in [[flutter-bedrock - UI Rulebook and Catalog]].

I regenerate after an intended visual change on Linux, never by hand. The "Update goldens" workflow runs when a pull request gets the `update-goldens` label, or from the Actions tab. It runs `flutter test --no-pub --update-goldens --tags golden` and uploads an `updated-goldens` artifact with every golden. It never commits: I unpack it into `test/goldens/`, review the diff and commit the images. A CI mismatch uploads a `golden-failures` artifact with diff images. [Update goldens workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/update-goldens.yml)

## Drift tests

Host tests open an in-memory database through `package:sqlite3`. Windows uses the built-in library, Linux needs `libsqlite3.so`, and the CI jobs install it when it is missing. Migration tests live in `test/drift/`: one loops over every snapshot version pair and the other checks that the newest snapshot equals `schemaVersion`. `drift_dev make-migrations` generates the schema helpers they use. What the migrations contain is in [[flutter-bedrock - Offline and Local Database]]. [Drift tests](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/test/drift)

## Integration flows

`integration_test/bedrock_test.dart` holds eight `testWidgets` flows, counted from the file:

1. Mobile CRUD with validation, appearance and locale.
2. Optional demo auth protects writes and restores navigation.
3. An expired access token is renewed without leaving the page.
4. A refused renewal lands on login with the notice.
5. Cached Items open offline with the saved-data notice.
6. App gates: maintenance covers the app; Later dismisses.
7. An unreachable backend shows the offline banner.
8. Remote config hides New item until the dev switch is turned off.

The flows set `ENABLE_AUTH` and `ENABLE_DATABASE` per case through `Env.load` overrides; defaults per flavor are in [[flutter-bedrock - Optional Capabilities#Flags]]. They run with the mock transport, so pinning stays off. [Integration test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/integration_test/bedrock_test.dart) · [Driver](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test_driver/integration_test.dart)

```sh
flutter test integration_test/bedrock_test.dart --flavor dev -d <device-id>
```

The flavor is required. I use a disposable development install; the guide says to clear a previous install first (`adb shell pm clear` on the dev id) because a leftover newer database fails the offline flow, and to keep the screen on.

What this proves, from GitHub Actions:

- **Android emulator, every PR and every push to main.** The "Integration flows (Android emulator)" job passed on the push run for `d2c2187` ([run 48085444558](https://github.com/chowxingshao/flutter-bedrock/actions/runs/48085444558), 2026-12-08) and on the pull request run for PR 16 ([run 48080438275](https://github.com/chowxingshao/flutter-bedrock/actions/runs/48080438275), 2026-12-08). The job uses an API 35 Google APIs x86_64 emulator with a Pixel 6 profile. I read the job results through the public GitHub API on 2026-12-09.
- **iOS: no flow runs.** The integration job is Android only. iOS has a compile and a native `RunnerTests` simulator run on pull requests, described in [[flutter-bedrock - CI and Native Delivery]]. No integration flow has run on an iOS simulator or on a physical device of either platform, as far as the workflows show.

## Coverage

CI fails when line coverage of handwritten code drops below 75 percent; generated `*.g.dart`, `*.freezed.dart` and `lib/l10n/generated/` files are excluded so codegen cannot move the number. Locally:

```sh
flutter test --no-pub --coverage
dart run tool/check_coverage.dart --min 75
```

## What else CI runs

The "Analyze & test" job regenerates code and l10n, requires a clean diff, checks formatting and the API client, analyzes with fatal infos and warnings, runs `flutter test --coverage` (goldens and migrations included, on Linux) and then the coverage floor. The "Golden-rule guards" job runs the guards listed in [[flutter-bedrock - Tooling and Generators]]. Both passed on the push run for `d2c2187` (run 48085444558 above). Pull requests add the commit and changelog checks. The full job list is in [[flutter-bedrock - CI and Native Delivery]]. [CI workflow](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.github/workflows/ci.yml)

## Manual review the suite does not do

Check a narrow phone, keyboard avoidance, safe areas, text scale 2, RTL direction, reduced motion, screen-reader labels, slow and offline states, permission denial and platform back. Accessibility guideline assertions and real device checks complement each other; a golden image does not prove a control is usable. The catalog's root controls make many of these states reproducible. [Catalog](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/catalog/catalog_app.dart) · [Accessibility tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/shared/widgets/accessibility_test.dart)

## Platform checks still missing

- Goldens are not compared off Linux, so a Windows or macOS run proves nothing about pixels.
- No test runs on an iOS device or in an iOS integration flow.
- No test covers signing, store upload or a real push token; the release workflow runs only on a tag, and I have no release run to cite.
- Nothing here exercises a real backend; the mock backend is the only server.
- I did not run any of this while writing these notes. The only evidence is the source and the GitHub Actions results cited above.

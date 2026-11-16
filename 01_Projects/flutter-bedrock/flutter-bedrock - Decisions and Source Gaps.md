---
created: 2026-11-16
tags: [flutter-bedrock, flutter, decisions, documentation]
---

# flutter-bedrock - Decisions and Source Gaps

I keep the durable “why” separate from the adoption checklist. The decisions below are visible in source and repository guides at commit `82dce9c`; the gaps are things to confirm or fix in the template before treating a guide as an executable contract. These are read-only findings from this documentation pass, not results of a new build. [Repository snapshot](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c)

Related: [[flutter-bedrock]] · [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Tooling and Generators]] · [[flutter-bedrock - CI and Native Delivery]] · [[react-bedrock - Decisions]].

## Decisions worth preserving

| Decision | Reason and consequence | Source |
| --- | --- | --- |
| Keep Flutter Bedrock Android/iOS only | Mobile controls, native catalog, signing and device tests replace browser Storybook/MSW/Docker assumptions | [Parity guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/react-bedrock-parity.md) |
| Keep core free of demo/feature imports | A product can replace Items and mocks without untangling the shared infrastructure | [Architecture guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/check_architecture.dart) |
| Own services in GetIt, expose them through Riverpod | Long-lived native/network objects have one composition point; widgets remain provider-overridable | [Injector](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/injector.dart) · [Providers](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/providers.dart) |
| Use in-process Dio mock transport | Fresh development works offline while exercising the real API/interceptor boundary | [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart) |
| Disable optional integrations by default | No Firebase/backend/permission setup is needed to inspect the template | [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart) |
| Commit generated client/l10n and check drift | Normal consumers do not need generator infrastructure to run; CI detects stale output | [CI](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml) |
| Use one shared control library and semantic icons | App screens and catalog can change style/behavior centrally; product compositions stay in features | [UI conventions](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ui-conventions.md) |
| Keep zero-secret CI but strict tag release | Forks can verify immediately, while a publishable artifact needs real signing | [CI guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/ci-cd.md) |

## Source gaps found on 2026-11-16

1. **The deployment guide describes an older environment.** It says all three `.env` files point to `http://localhost:8080`; current dev/staging are explicit offline mocks and prod is remote with an empty URL. It also says Firebase initialization errors are caught and ignored and that push service registration is unconditional; current bootstrap/injector initialize/register only when enabled and do not swallow a misconfigured enabled push. Use [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart), [bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart) and [injector](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/injector.dart) over the older [deployment guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/deployment.md).
2. **The feature generator and shared-widget rule disagree.** `generateFeature` emits raw `CircularProgressIndicator` and `ListTile` inside `lib/features`, while `shared_widget_usage_test.dart` bans both there. A new generated feature needs manual conversion before the full suite is green. The component scaffold emits raw `Card` under `lib/shared/widgets`, which that particular test does not scan but still needs review against UI conventions. [Generator](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/generate.dart) · [Guard](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/test/tool/shared_widget_usage_test.dart)
3. **Route constants are broader than registered routes.** Password recovery, OTP, reset and example constants exist without corresponding registered screens. Do not describe them as shipped flows. [Route constants](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/routes.dart) · [Router](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/app/router/app_router.dart)
4. **No template release tag exists at this snapshot.** `pubspec.yaml` says `0.1.0+1`, but the local Git history at `82dce9c` has no tags. Decide whether template releases will be tagged and how downstream users identify a tested update. [pubspec](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/pubspec.yaml) · [Changelog](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/CHANGELOG.md)
5. **iOS and the pinned toolchain need external confirmation.** The repo's 2026-11-06 validation ledger records passing Android/device work under a different locally installed Flutter/JDK and says iOS was not verified there. CI has an iOS PR job, but this note pass did not inspect a run result. `ios/Podfile.lock` is absent in the checked source. [Validation ledger](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/superpowers/validation.md) · [CI](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/ci.yml)
6. **GitHub Release does not require iOS success.** `publish` waits for Android and iOS but runs when Android succeeds even if iOS fails, intentionally accommodating Android-only products. A product that promises both platforms should change that release policy. Play upload is still a notice-only placeholder even when enabled. [Release workflow](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.github/workflows/release.yml)

## Product decisions not made by this template

- What auth/refresh/permission response does the product backend expose? If it uses [[Cloud Verification Ecosystem]], the Flutter app calls its own backend, and that backend contacts Cloud Verification.
- Which data is cached or available offline, and how are conflicts resolved? The generic Drift cache alone is not a sync design.
- Which locales/currency/brand/navigation and native capabilities belong to the product?
- Does the product require Android only, iOS only, or a release gate that requires both?
- How will a downstream product receive template updates: shared Git history or manual ports?

I record those decisions in the consuming product's notes once its backend, users and release channels are known. [Starting guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md)

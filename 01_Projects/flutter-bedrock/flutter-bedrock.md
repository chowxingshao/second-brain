---
created: 2026-11-11
status: active
tags: [project, flutter-bedrock, flutter, mobile, template]
---

# flutter-bedrock

Flutter Bedrock is my neutral Android/iOS application template. I can start a new app with a working offline Items example, a mobile component catalog, Riverpod and GetIt boundaries, one Dio transport, typed errors, localization, optional native integrations, and build/release checks. It has no product backend, Firebase project, production credentials, web target, or desktop target. A real product replaces the sample contract, branding, identifiers, and delivery configuration. [Repository](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c) · [README](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/README.md)

Related: [[react-bedrock]] · [[modulith-backend]] · [[Flutter]] · [[Mobile Release]] · [[Design]] · [[Cloud Verification Ecosystem]]. The React template is a completeness reference, not a browser architecture copied into Flutter: the mobile catalog stands in for Storybook, an in-process Dio adapter stands in for MSW, and native signing replaces Docker/nginx deployment. [Parity guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/react-bedrock-parity.md)

## Project overview

| Field | Detail |
| --- | --- |
| Repository | [chowxingshao/flutter-bedrock](https://github.com/chowxingshao/flutter-bedrock/tree/82dce9c) |
| Source snapshot | `82dce9c` on `main`, 2026-11-06 |
| History | First commit 2026-09-09; 20 commits at this snapshot; no Git tags yet |
| Package version | `0.1.0+1` in `pubspec.yaml`; this is an application version, not a released template tag |
| Platforms | Android and iOS only |
| SDK pin | Flutter `3.44.6`; native matrix lives in `tool/native_contract.json` |
| Status | Active template; downstream products must supply their own backend, identity, assets and signing |

The repository deliberately pins some package versions exactly, commits generated Dart/l10n/client output, and checks that generation has not drifted. The existing source is more useful as a starting contract than as a finished app. [pubspec](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/pubspec.yaml) · [Toolchain contract](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/tool/native_contract.json)

## Notes in this project

**How it is built**

- [[flutter-bedrock - Architecture]] — layers, dependency direction, bootstrap, environment modes and composition.
- [[flutter-bedrock - State and Routing]] — Riverpod state, GetIt bridge, GoRouter, shell tabs and guards.
- [[flutter-bedrock - Networking and API Codegen]] — shared Dio, BaseApi, generated transport and mock replacement.
- [[flutter-bedrock - Auth and Security]] — optional demo auth, secure session, permissions and real-backend work.
- [[flutter-bedrock - Errors Logging and Persistence]] — Result, typed failures, redacted logs and storage.
- [[flutter-bedrock - Optional Capabilities]] — push, biometrics, Drift and media without default initialization.

**What users see and how I extend it**

- [[flutter-bedrock - Example Feature and Mocks]] — Items CRUD from screen to in-process backend.
- [[flutter-bedrock - Forms and Validation]] — shared fields, local rules and server field errors.
- [[flutter-bedrock - Design System]] — brand configuration, semantic themes, icons and motion.
- [[flutter-bedrock - UI Rulebook and Catalog]] — wrapper boundary, component inventory and mobile catalog.
- [[flutter-bedrock - Localization and Formatting]] — ARB files, locale persistence and international formatting.

**How I use and ship the template**

- [[flutter-bedrock - Tooling and Generators]] — project rename, scaffolding, codegen and architecture guards.
- [[flutter-bedrock - Testing]] — unit/widget/transport/native coverage and missing platform checks.
- [[flutter-bedrock - CI and Native Delivery]] — zero-secret CI, SDK pins, signing, release gates and store uploads.
- [[flutter-bedrock - Starting a New Project]] — ordered adoption and template-update checklist.
- [[flutter-bedrock - Decisions and Source Gaps]] — dated decisions, documentation drift and things to confirm.

## Stack and default behavior

| Concern | What the template uses |
| --- | --- |
| Language and app | Flutter/Dart, Material 3, Android/iOS entry points for dev/staging/prod |
| State and navigation | Riverpod providers/notifiers; GoRouter with a two-branch stateful shell |
| Infrastructure | GetIt singleton composition; Dio plus BaseApi/Result; typed AppException mapping |
| Development data | `MockDioAdapter` and session-only `MockBackend`; Items works offline in dev/staging |
| UI | Semantic `AppColors`/`AppTextStyles`, `BrandConfig`, shared `App*` controls and semantic icons |
| Language | Flutter `gen-l10n` with English, Malay and Simplified Chinese ARBs |
| Optional | Demo auth, Firebase push, biometrics, Drift cache and caller-triggered media helpers |
| Quality | `very_good_analysis`, architecture/icon/native guards, unit/widget/transport tests, native integration cases |
| Delivery | GitHub Actions, Android build/signing, macOS iOS compilation, strict tag release gate |

The **default** development app uses mocks, has auth and optional services disabled, and opens Items. Production selects remote mode and an HTTPS URL; the committed production URL is blank, so a product must configure it before it can run. This is a useful fail-fast boundary, not a preconfigured production environment. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart) · [dev config](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.env.dev) · [production config](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/.env.prod)

## The rules I carry into a product

1. Keep business code in feature domain/data/presentation layers; keep `core` independent of demo/catalog/features. Run the architecture guard.
2. Expose long-lived GetIt services through Riverpod providers; widgets consume providers.
3. Send network traffic through the configured Dio and return `Result` from repositories. Map generated transport models before presentation.
4. Localize visible text in every shipped ARB; use shared controls and semantic tokens/icons in app screens.
5. Treat `.env` files as public app configuration. Keep tokens in secure storage and signing material outside Git.
6. Initialize optional integrations only after their flag and native setup are ready. Production must never use mocks.
7. Commit generated output; check analysis, tests, codegen drift, architecture, icons and native configuration before release.

These rules come from [the repository agent guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/CLAUDE.md), [architecture guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/architecture.md) and the corresponding source checks; the topic notes explain where each is enforced and where it is still convention.

## What may surprise a new consumer

- `API_MODE=mock` is explicit in dev/staging and uses no socket. `.env.prod` sets `remote` with an empty API URL, so launching prod before configuration fails validation.
- Auth is **off** by default. The built-in admin/viewer login works only with mock mode. `Env` deliberately refuses remote auth until I replace the demo adapter and restoration policy.
- Flavor means a Dart entry point (`-t lib/main_prod.dart`), not an Android Gradle product flavor or separate iOS scheme. App IDs and icons are not split by environment.
- Optional flags suppress initialization; they do not remove plugin dependencies or native binaries.
- Items currently uses hand-written `BaseApi`; the generated OpenAPI package demonstrates an alternative transport against the same Dio.
- The catalog is a standalone app entry point and does not bootstrap product services. Its controls are the same shared widgets used by the example screens.
- The release workflow needs signing files before a publishable tag build. A non-release Android build may fall back to a debug signature and labels that artifact unreleasable.

## Progress log

### 2026-11-11 — Added to vault

- The setup wizard created the project folder and a placeholder note.

### 2026-11-16 — Source-based note set

- Decision: record the template as one repository with separate topic notes, following [[react-bedrock]]. Reason: architecture, UI, tooling and delivery each have enough code and distinct adoption decisions to warrant a durable note.
- Decision: pin source links to `82dce9c`. Reason: code and docs can change while these notes remain interpretable.
- Read the repository docs and implementation paths. Did not modify the template checkout or run Flutter/native builds for this documentation pass.

## Next actions

- [ ] Decide when to tag the first template release; `pubspec.yaml` has a version but the repository has no Git tag.
- [ ] Reconcile the older deployment guide and the scaffolder with current source; see [[flutter-bedrock - Decisions and Source Gaps]].
- [ ] When adopting the first product, rehearse the real backend/auth/CI path on supported devices and update these notes with what changed.

---
created: 2026-11-11
status: active
tags: [project, flutter-bedrock, flutter, mobile, template]
---

# flutter-bedrock

Flutter Bedrock is my neutral Android/iOS application template. I can start a new app with a working Items example that shows saved data offline, a mobile component catalog, Riverpod and GetIt boundaries, one Dio transport with token refresh and retry, typed errors, localization, native dev/staging/prod flavors, optional native integrations, and build/release checks. It has no product backend, Firebase project, production credentials, web target, or desktop target. A real product replaces the sample contract, branding, identifiers, and delivery configuration. [Repository](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187) · [README](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/README.md)

Related: [[react-bedrock]] · [[modulith-backend]] · [[Flutter]] · [[Mobile Release]] · [[Design]] · [[Cloud Verification Ecosystem]]. The React template is a completeness reference, not a browser architecture copied into Flutter: the mobile catalog stands in for Storybook, an in-process Dio adapter stands in for MSW, and native signing replaces Docker/nginx deployment. [Parity guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/react-bedrock-parity.md)

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Project overview

| Field | Detail |
| --- | --- |
| Repository | [chowxingshao/flutter-bedrock](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187) |
| Source snapshot | `d2c2187` on `main`, 2026-12-08 |
| History | First commit 2026-09-09; 278 commits at this snapshot; no Git tags yet |
| Package version | `0.1.0+1` in `pubspec.yaml`; this is an application version, not a released template tag |
| Platforms | Android and iOS only |
| SDK pin | Flutter `3.44.6` in `.flutter-version`; Dart `3.12.2`, JDK 17 and the rest of the native matrix in `tool/native_contract.json` |
| Status | Active template; downstream products must supply their own backend, identity, assets and signing |

The repository deliberately pins some package versions exactly, commits generated Dart/l10n/client output, and checks that generation has not drifted. The existing source is more useful as a starting contract than as a finished app. [pubspec](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/pubspec.yaml) · [Toolchain contract](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/native_contract.json) · [Flutter pin](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.flutter-version)

Two roadmap items are planned and not in the code at this snapshot: the debug drawer (roadmap sub-project 7, dev and staging only) and the common motion library (sub-project 9). I have no notes for them; see [[flutter-bedrock - Decisions and Source Gaps]]. [Roadmap](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/superpowers/2026-12-07-production-readiness-roadmap.md)

## Notes in this project

**How it is built**

- [[flutter-bedrock - Architecture]] — layers, native flavors, bootstrap, service graph, validated configuration and the data path.
- [[flutter-bedrock - State and Routing]] — Riverpod state, GetIt bridge, paged lists, URL filters, the route-policy table and shell tabs.
- [[flutter-bedrock - Networking and API Codegen]] — shared Dio, the interceptor order, BaseApi, generated transport and mock replacement.
- [[flutter-bedrock - Auth and Security]] — optional demo auth, token refresh, session end, privacy screen and certificate pinning.
- [[flutter-bedrock - Resilience and Connectivity]] — online status, backend probe, offline banner, retry, and how retry meets refresh and pinning.
- [[flutter-bedrock - Offline and Local Database]] — the optional Drift read cache, migrations, saved-data banner and the wipe on session end.
- [[flutter-bedrock - Deep Links and Notifications]] — custom scheme, Android App Links, opt-in iOS Universal Links and notification taps.
- [[flutter-bedrock - App Gates and Product Services]] — force-update and maintenance gates, analytics, remote config and in-app review.
- [[flutter-bedrock - Errors Logging and Persistence]] — Result, typed failures, redacted logs, crash-reporting seam, secure storage and preferences.
- [[flutter-bedrock - Optional Capabilities]] — the one flag table with defaults per flavor, and what each capability still needs.

**What users see and how I extend it**

- [[flutter-bedrock - Example Feature and Mocks]] — Items from screen to in-process backend, with cached reads and routed detail.
- [[flutter-bedrock - Forms and Validation]] — shared fields, local rules, server field errors and the unsaved-changes guard.
- [[flutter-bedrock - Design System]] — brand configuration, semantic themes, icons, token guard and motion.
- [[flutter-bedrock - UI Rulebook and Catalog]] — wrapper boundary, component inventory, stories and the mobile catalog.
- [[flutter-bedrock - Localization and Formatting]] — ARB files, locale persistence and international formatting.

**How I use and ship the template**

- [[flutter-bedrock - Tooling and Generators]] — project rename, scaffolding, codegen, architecture and token guards, hooks.
- [[flutter-bedrock - Testing]] — unit/widget/transport/golden/native coverage and missing platform checks.
- [[flutter-bedrock - CI and Native Delivery]] — zero-secret CI, SDK pins, flavors, signing, release gates and store uploads.
- [[flutter-bedrock - Starting a New Project]] — ordered adoption, and the upgrade list for a copy taken before December 2026.
- [[flutter-bedrock - Decisions and Source Gaps]] — dated decisions, documentation drift and things to confirm.

## Stack and default behavior

| Concern | What the template uses |
| --- | --- |
| Language and app | Flutter/Dart, Material 3, one `lib/main.dart` entry with native dev/staging/prod flavors |
| State and navigation | Riverpod providers/notifiers, `PagedListController` for lists; GoRouter with a two-branch stateful shell and a route-policy table |
| Infrastructure | GetIt singleton composition; one Dio with reachability, auth, refresh, retry, error and logging interceptors; BaseApi/Result; typed AppException mapping |
| Development data | `MockDioAdapter` and session-only `MockBackend`; Items works offline in dev/staging |
| Local data | Optional Drift read cache (on in dev and staging, off in prod); secure storage for tokens |
| UI | Semantic `AppColors`/`AppTextStyles`, `BrandConfig`, shared `App*` controls, semantic icons, a story per shared widget |
| Language | Flutter `gen-l10n` with English, Malay and Simplified Chinese ARBs |
| Core, on by default | App gates, backend reachability probe, native flavors, notification-tap routing |
| Optional | Demo auth, Firebase push, biometrics, Drift cache, analytics, remote config, in-app review, privacy screen, certificate pinning, caller-triggered media helpers; defaults in [[flutter-bedrock - Optional Capabilities#Flags]] |
| Quality | `very_good_analysis`, architecture/icon/design-token/native guards, unit/widget/transport/golden tests, eight Android integration flows |
| Delivery | GitHub Actions (8 CI jobs), Android build/signing, macOS iOS compilation on pull requests, strict tag release gate |

The **default** development app uses mocks, has demo auth and the push, biometrics and media seams disabled, and opens Items. Production selects remote mode and an HTTPS URL; the committed production URL is blank, so a product must configure it before it can run. This is a useful fail-fast boundary, not a preconfigured production environment. [Env](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/config/env.dart) · [dev config](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.env.dev) · [production config](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/.env.prod)

## The rules I carry into a product

1. Keep business code in feature domain/data/presentation layers; keep `core` independent of features, demo and catalog; one feature never imports another's data or domain. Run the architecture guard.
2. Expose long-lived GetIt services through Riverpod providers; widgets consume providers.
3. Send network traffic through the configured Dio and return `Result` from repositories. Map generated transport models before presentation.
4. Localize visible text in every shipped ARB; use shared controls from `lib/shared/widgets`, semantic tokens and `AppIcons` in app screens, and extend a shared control instead of bypassing it with a raw Material one. Every public shared widget needs a catalog story.
5. Treat `.env` files as public app configuration. Keep tokens in secure storage, never persist account passwords or log secrets, and keep signing material outside Git.
6. Initialize optional integrations only after their flag and native setup are ready. Development mocks are explicit; production rejects them.
7. Commit generated output and never hand-edit it; check analysis, tests, codegen drift, architecture, icons, design tokens and native configuration before release. Keep `tool/native_contract.json` and version pins coherent, and keep the `// bedrock:anchor` markers the generator inserts above.

These rules come from [the repository agent guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/CLAUDE.md), [architecture guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/architecture.md) and the [rulebook in `docs/rules/`](https://github.com/chowxingshao/flutter-bedrock/tree/d2c2187/docs/rules), which pairs each rule with its enforcing check; the topic notes explain where each is enforced and where it is still convention.

## What may surprise a new consumer

- `API_MODE=mock` is explicit in dev/staging and uses no socket. `.env.prod` sets `remote` with an empty API URL, so launching prod before configuration fails validation. The prod artifacts CI builds on `main` cannot start for the same reason.
- Flavors are native now: `lib/main.dart` is the only entry, `--flavor dev|staging|prod` picks the settings, a plain `flutter run` is dev, and a missing flavor throws at startup. The three install side by side with their own ID suffix, name, icon and link scheme. [[flutter-bedrock - Architecture#Flavors and entry points]]
- Auth is **off** by default. The built-in admin/viewer login works only with mock mode, and `Env` refuses remote auth until I replace the demo adapter and restoration policy. With it on, expired access tokens refresh once and replay; the rules are in [[flutter-bedrock - Auth and Security#Token refresh]].
- Two features are on unless a key says otherwise: app gates and the reachability probe. With the probe on, an empty or unanswering API URL makes the app report offline.
- The database is on in dev and staging and off in prod. It is a read cache with a wipe at session end, not a sync engine, and the file is not encrypted. [[flutter-bedrock - Offline and Local Database]]
- Optional flags suppress initialization; they do not remove plugin dependencies or native binaries.
- iOS plugins come in as Swift packages. A leftover `ios/Podfile` breaks the build.
- iOS Universal Links are opt-in and the template ships no entitlement; Android App Links and the custom scheme work out of the box. Certificate pinning is off and needs two pins.
- Items uses hand-written `BaseApi`; the generated OpenAPI package demonstrates an alternative transport against the same Dio.
- The catalog is a standalone entry point (`lib/main_catalog.dart`) and does not bootstrap product services. Its stories use the same shared widgets as the example screens.
- Pixel goldens compare on Linux CI only; they skip on other systems.
- CI compiles iOS on pull requests only, with no signing, and no release workflow run backs the release path. The release workflow needs signing files before a publishable tag build; a non-release Android build may fall back to a debug signature and labels that artifact unreleasable. [[flutter-bedrock - CI and Native Delivery]]

## Progress log

### 2026-11-11 — Added to vault

- The setup wizard created the project folder and a placeholder note.

### 2026-11-16 — Source-based note set

- Decision: record the template as one repository with separate topic notes, following [[react-bedrock]]. Reason: architecture, UI, tooling and delivery each have enough code and distinct adoption decisions to warrant a durable note.
- Decision: pin source links to `82dce9c`. Reason: code and docs can change while these notes remain interpretable.
- Read the repository docs and implementation paths. Did not modify the template checkout or run Flutter/native builds for this documentation pass.

### 2026-12-09 — Notes refreshed to d2c2187

- Refreshed all 17 existing notes and added four: [[flutter-bedrock - Resilience and Connectivity]], [[flutter-bedrock - Offline and Local Database]], [[flutter-bedrock - Deep Links and Notifications]] and [[flutter-bedrock - App Gates and Product Services]]. Every source link is re-pinned from `82dce9c` to `d2c2187` (2026-12-08, 278 commits). Design and plan are in `Research/`.
- What changed in the template since November: native dev/staging/prod flavors and a single entry point; Swift Package Manager only on iOS; token refresh with session generations and an offline cold start; a route-policy table, `PagedListController` and URL-backed filters; the optional Drift read cache; reachability probe, retry and offline banner; deep links and notification taps; app gates, analytics, remote config and review; privacy screen and certificate pinning; a story per shared widget and a design-token guard; generators that write stories, tests and cached features. The breaking items are in [[flutter-bedrock - Starting a New Project#Upgrading a copy taken before December 2026]].
- Decision: keep the topic notes flat in one folder and keep existing names, so links hold. Reason: the design chose update-in-place plus four new notes over a "changes since November" note. [[flutter-bedrock - Errors Logging and Persistence]] keeps its name although the database moved out.
- Decision: pin to `d2c2187` and do not chase `main`. `main` was still at `d2c2187` when I listed its head at the end of the pass (2026-12-09).
- CI evidence: read only through the public GitHub API on 2026-12-09, runs cited in the notes. The push run for `d2c2187` passed its five non-skipped jobs ([run 48085444558](https://github.com/chowxingshao/flutter-bedrock/actions/runs/48085444558)); iOS compilation is evidenced by the pull request run [48080438275](https://github.com/chowxingshao/flutter-bedrock/actions/runs/48080438275), which built the PR merge, not `d2c2187`. No release run was read.
- Nothing was built or run. The notes are written from the code and the repo's docs at the pinned commit.
- Not covered by design: the debug drawer and the motion library (planned, not merged), and the repo's `docs/superpowers/` plans, which are linked as sources and not mirrored.
- Candidates for [[Flutter]] resource notes, not written: the token-refresh replay rules (one shared refresh, replay once, session generations so a request is never replayed as the next user); a single route-policy table that deep links also pass through; build-time capability flags with a no-op default; read-cache-plus-wipe as a smaller step than offline sync; why a leftover Podfile breaks a Swift-package iOS build.

## Next actions

- [ ] Decide when to tag the first template release. At `d2c2187` `pubspec.yaml` says `0.1.0+1`, the changelog has dated sections only and the repository has no Git tag (gap 4 in [[flutter-bedrock - Decisions and Source Gaps]]).
- [ ] Reconcile `docs/deployment.md` with the current `.env` files and bootstrap: it still describes an older environment, and the gap is wider than in November (gap 1 there).
- [ ] Decide whether a GitHub Release should require iOS success; `publish` still depends on Android only (gap 6).
- [ ] Run the tag release path once, or read a real release run, so signing, AAB/IPA builds and the Release step are checked rather than inferred.
- [ ] When adopting the first product, rehearse the real backend/auth/CI path on supported devices, and update these notes with what changed.
- [ ] When the debug drawer or the motion library merges, add or extend notes; today they are planned only.

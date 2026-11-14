---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, configuration, release]
---

# Greenplus_Mobile - Configuration and Release

Source: [repository at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873), reviewed 2026-11-14. Related: [[Greenplus_Mobile]] · [[Greenplus_Mobile - Architecture]].

## Flavors and app identity

The [flavor enum](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/config/flavor.dart) and entry points select dev, staging or production. [main.dart](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/main.dart) defaults to dev. [Env](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/config/env.dart) reads API and report hosts, timeouts and logging from the selected environment. The [example environment file](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/.env.example) documents configuration names; actual values are not recorded in this vault.

The user-facing app is **Gplus Workshop**. [pubspec.yaml](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/pubspec.yaml) currently declares version `1.8.6+36`. The [deployment guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/13-deployment.md) covers Android and iOS identity, signing and build targets. Firebase push is guarded at bootstrap and optional; backend device-token registration is not yet wired, according to the repository guide.

## Verification and release

The [CI workflow](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/.github/workflows/ci.yml) checks code generation drift, formatting, analysis, tests, coverage, icon and native configuration guards, and platform builds. The [test tree](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/test) includes auth, session, network-related models, shared widgets and workshop feature tests. [Toolchain contract](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/tool/native_contract.json) pins native build versions.

The [release workflow](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/.github/workflows/release.yml) is tag-driven. It checks release readiness, builds platform artifacts and creates a GitHub Release; store upload requires explicit repository configuration. See [CI/CD guide](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/docs/16-ci-cd.md) for the exact jobs and signing conditions.

No build, test suite or release was run while writing this note.

## Change and release checklist

1. Pick the intended flavor entry point and its API/report hosts; the default main entry is development.
2. For a changed DTO or multipart request, check the matching backend controller and the [workshop field audit](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/docs/workshop_field_audit). A successful build cannot detect a server-side field wipe.
3. Run code generation, formatting, analysis and relevant feature tests as CI does. Native dependency and icon guards are also part of the pipeline.
4. Confirm Android/iOS signing and store-specific settings in the deployment guide before making a release tag. The tag workflow creates artifacts and a GitHub Release; actual store upload depends on explicit configuration.

Push notification bootstrap is guarded so the app can start without Firebase configuration, but this should not be interpreted as proof that backend device-token registration or delivered push notifications work end to end. The repository guide describes that registration as unwired.

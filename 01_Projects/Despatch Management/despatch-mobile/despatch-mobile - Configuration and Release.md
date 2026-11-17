---
created: 2026-11-14
status: active
tags: [despatch, mobile, configuration, release]
---

# despatch-mobile - Configuration and Release

Source: [repository at `503b7f7`](https://github.com/greenstem-web/Despatch_Mobile/tree/503b7f7), reviewed 2026-11-14. Related: [[despatch-mobile]] · [[despatch-mobile - Architecture]].

## App startup

[main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/main.dart) starts the dev flavor by default; [main_dev.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/main_dev.dart) and [main_prod.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/main_prod.dart) select flavors explicitly. [bootstrap.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/bootstrap.dart) initializes Firebase before loading environment configuration and restoring the session. A missing Firebase setup stops startup rather than merely disabling push.

The [environment loader](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/core/config/env.dart) reads the API base URL, MQTT connection settings, network timeouts and tracking thresholds for each flavor. Keep actual credentials out of notes; the [example configuration](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/.env.example) documents the keys. Despatch's map calculations run in Backend using a key obtained from authenticated claims; Mobile sends route requests to Backend.

## Checks and release path

The repository pins Flutter through [`.flutter-version`](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/.flutter-version). [Deployment docs](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/docs/13-deployment.md) describe Android and iOS app configuration, push setup and production build targets. [Release workflow](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/.github/workflows/release.yml) runs on version tags and prepares Android and iOS artifacts; store upload is opt-in. The repository docs say there is no PR-gate CI workflow.

The [README](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/README.md) and [deployment docs](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/docs/13-deployment.md) disagree about the default Flutter entry point. The docs also mention an older version and an older `core/consignment` layout. For current code shape and version, check [main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/lib/main.dart), [pubspec.yaml](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/pubspec.yaml) and [[despatch-mobile - Architecture]].

No build or release was run while writing this note.

## Release gates and current limits

The [CI/CD guide](https://github.com/greenstem-web/Despatch_Mobile/blob/503b7f7/docs/15-ci-cd.md) describes a tag-triggered release workflow, with no PR-gate `ci.yml`. Its preparation job derives build name from a `v*` tag, extracts the latest dated changelog entry and runs strict readiness checks before Android/iOS builds. The native contract file is checked against Gradle and iOS project settings. Store uploads are opt-in and should not be inferred from a GitHub Release.

The repo has prior Android version-code history. The guide says the `VERSION_CODE_OFFSET` repository variable must exceed the prior published code before the first new tagged release; otherwise the workflow's run-number-based build code can collide with an existing store build. Android signing is described as configured; iOS signing and store-upload setup are documented as incomplete in the guide. These are repository-documentation claims, not a verified current GitHub settings audit.

## Maintenance checks

| Change | Verify |
| --- | --- |
| Flavor or endpoint | Correct dev/prod entry point, environment file, API/MQTT hosts and no production values in the vault |
| Firebase | Native config present for both platforms; mandatory initialization succeeds before app start |
| Location permissions | Android foreground service/notification and iOS location declarations match tracking behavior |
| Release | Version and changelog, native contract, strict readiness gate, signing, build number and tagged artifacts |
| Store deployment | Explicit opt-in variable and actual upload job behavior; a created GitHub Release alone is not store publication |

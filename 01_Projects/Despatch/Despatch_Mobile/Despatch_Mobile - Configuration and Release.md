---
created: 2026-11-14
status: active
tags: [despatch, mobile, configuration, release]
---

# Despatch_Mobile - Configuration and Release

Source: [repository at `5bff3be`](https://github.com/greenstem-web/Despatch_Mobile/tree/5bff3be), reviewed 2026-11-14. Related: [[Despatch_Mobile]] · [[Despatch_Mobile - Architecture]].

## App startup

[main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/main.dart) starts the dev flavor by default; [main_dev.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/main_dev.dart) and [main_prod.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/main_prod.dart) select flavors explicitly. [bootstrap.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/bootstrap.dart) initializes Firebase before loading environment configuration and restoring the session. A missing Firebase setup stops startup rather than merely disabling push.

The [environment loader](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/core/config/env.dart) reads the API base URL, MQTT connection settings, network timeouts and tracking thresholds for each flavor. Keep actual credentials out of notes; the [example configuration](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/.env.example) documents the keys. Despatch's map calculations run in Backend using a key obtained from authenticated claims; Mobile sends route requests to Backend.

## Checks and release path

The repository pins Flutter through [`.flutter-version`](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/.flutter-version). [Deployment docs](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/docs/13-deployment.md) describe Android and iOS app configuration, push setup and production build targets. [Release workflow](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/.github/workflows/release.yml) runs on version tags and prepares Android and iOS artifacts; store upload is opt-in. The repository docs say there is no PR-gate CI workflow.

The [README](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/README.md) and [deployment docs](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/docs/13-deployment.md) disagree about the default Flutter entry point. The docs also mention an older version and an older `core/consignment` layout. For current code shape and version, check [main.dart](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/lib/main.dart), [pubspec.yaml](https://github.com/greenstem-web/Despatch_Mobile/blob/5bff3be/pubspec.yaml) and [[Despatch_Mobile - Architecture]].

No build or release was run while writing this note.

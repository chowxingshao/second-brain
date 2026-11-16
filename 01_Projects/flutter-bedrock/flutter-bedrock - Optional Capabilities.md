---
created: 2026-11-16
tags: [flutter-bedrock, flutter, native, capabilities]
---

# flutter-bedrock - Optional Capabilities

The template includes integration seams for auth, push, biometrics, Drift and media, but turns each capability off in the committed flavor files. `Env` parses the flags before bootstrap, and the injector registers native services only when enabled. A disabled feature does not silently initialize Firebase or request device permissions. Flags do not remove package dependencies or native binary weight. [Capabilities](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/app_capabilities.dart) · [Env](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/config/env.dart) · [Injector](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/di/injector.dart)

Related: [[flutter-bedrock - Architecture]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - CI and Native Delivery]].

| Flag | What enabling it reaches | Work still required before a product uses it |
| --- | --- | --- |
| `ENABLE_AUTH` | Demo auth in mock mode, login action, session restoration | Real `AuthRepository`, token lifecycle, backend authorization and tests for remote mode |
| `ENABLE_PUSH` | Firebase initialization/background handler and push service registration | Platform Firebase files, permissions/APNs, device registration API, notification behavior |
| `ENABLE_BIOMETRICS` | `BiometricService` registration | Credential-unlock design and platform permission descriptions |
| `ENABLE_DATABASE` | Drift `AppDatabase` singleton | Product tables, migrations, cache/offline policy and tests |
| `ENABLE_MEDIA` | Marks project intent; picker/share helpers remain caller-triggered | Upload/storage contract, permission messaging and UI owned by a feature |

[Optional capability guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/optional-capabilities.md) · [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart)

## Push is not a complete feature

If `ENABLE_PUSH` is true, `bootstrap` calls `Firebase.initializeApp()` before building dependencies, installs a background message handler and registers the service. The checked code does **not** swallow a Firebase configuration error and continue silently. I must provide the platform configuration and backend device-registration contract before enabling it. The default app and standalone catalog do not initialize Firebase. [Bootstrap](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/bootstrap.dart) · [Push service](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/notifications/push_notification_service.dart)

The notification code includes action/catalog/executor and background-isolate plumbing. That is infrastructure, not a product's notification payload contract or permission strategy. I define actions, routes, delivery, deduplication and user-visible copy for the actual product. [Notification actions](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/notifications/notification_action_catalog.dart) · [Action executor](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/notifications/notification_action_executor.dart)

## Database and media boundaries

The optional Drift database currently has one generic cache table. It does not make Items offline-first: the reference feature reads the mock/remote API and has no reconciliation process. A real feature decides TTL, invalidation, conflicts, migrations and whether its data may be stored on device. [Database](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/core/storage/app_database.dart) · [Items repository](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/lib/features/items/data/item_repository_impl.dart)

Media utilities for picking, opening and sharing files are available, but `ENABLE_MEDIA` does not auto-prompt or launch a picker. The product owns file limits, upload endpoint, cancellation, permission explanations and secure handling of local files. This is why the shared library does not prescribe a product-specific chat composer or attachment card. [Optional guide](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/optional-capabilities.md) · [Component inventory](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/component-inventory.md)

## Removing an integration

When slimming a downstream app, I remove its provider/call sites, plugin dependency, platform permissions/resources and tests together; leaving the flag false only stops registration. Auth removal also affects the login route, Settings action and bootstrap restoration. Push removal affects Firebase and local-notification packages plus Android/iOS setup. The checklist in [starting a project](https://github.com/chowxingshao/flutter-bedrock/blob/82dce9c/docs/starting-a-project.md) prevents a partial removal.

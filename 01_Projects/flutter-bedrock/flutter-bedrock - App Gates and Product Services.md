---
created: 2026-12-09
tags: [flutter-bedrock, flutter, product-services]
---

# flutter-bedrock - App Gates and Product Services

Two groups of features that most production apps add, both switched by flags. App gates let the backend steer the installed app: block old builds, nudge users to update, announce maintenance. Product services are analytics, remote config and in-app review. Defaults for every flag are in [[flutter-bedrock - Optional Capabilities#Flags]]; I do not restate them here. [App gates guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/app-gates.md) · [Product services guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/product-services.md)

Related: [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - Resilience and Connectivity]] · [[flutter-bedrock - Networking and API Codegen]] · [[flutter-bedrock - Errors Logging and Persistence]] · [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Example Feature and Mocks]] · [[flutter-bedrock - Deep Links and Notifications]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## App gates

The code is in `lib/features/app_gate`. `AppGate` wraps the router inside `MaterialApp.router`'s builder in `App`.

| Gate | When | What the user sees |
| --- | --- | --- |
| Force update | Installed version below `minimumVersion` | Full-screen "Update required" with an Update button |
| Update available | Installed below `recommendedVersion` and that version not dismissed | A one-time dialog with Update and Later |
| Maintenance | `maintenance: true` | Full-screen "Under maintenance" with a Retry button |
| Mid-session 503 | A 503 from any other request | Stays on the screen that made the request; `AppErrorView` shows localized maintenance text |

Force update and maintenance paint a screen over the router. The router stays mounted but offstage, so its pages and any pending navigation survive and the user returns to the same route; the gate covers the login screen too. While blocked, Android Back exits the app rather than popping hidden pages. Settings shows `Version x.y.z (build)` on its last line, or "Version unavailable", even with gates off.

The 503 case is the error mapper's `MaintenanceException`. `RetryInterceptor` retries 502, 503 and 504 first ([[flutter-bedrock - Resilience and Connectivity#Retry]]). Planned maintenance for the whole app goes through the policy endpoint, not through 503. [Gate widget](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/presentation/app_gate.dart) · [Error view](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/shared/widgets/states/app_error_view.dart) · [Error mapper](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/error/error_mapper.dart)

### The version-policy endpoint

`GET /app/version-policy?platform=android` (or `ios`). It is public: it sends no token and never starts a session refresh ([[flutter-bedrock - Networking and API Codegen]] covers the skip markers). The route is hand-written through `BaseApi` and is not in `openapi/openapi.yaml`.

```json
{
  "minimumVersion": "1.4.0",
  "recommendedVersion": "1.6.2",
  "maintenance": false,
  "storeUrl": "https://play.google.com/store/apps/details?id=com.example.app"
}
```

- Versions are `major.minor.patch`. A suffix such as `-beta` or `+5` is stripped, and parts compare as numbers, so `1.2.10` is newer than `1.2.9`.
- `maintenance` is a required boolean. `storeUrl` is optional and must be an absolute URL.
- Any missing or malformed field fails the whole response: a policy is used whole or not at all.
- A `recommendedVersion` below `minimumVersion` counts as the minimum.
- The backend keeps this route up during planned maintenance and answers `maintenance: true`. A 503 from this route counts as a failed check, not as maintenance.

[Repository](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/data/version_policy_repository_impl.dart) · [Policy model](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/domain/version_policy.dart) · [Version](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/domain/app_version.dart)

### Decision order

`evaluateGate` decides in this order:

1. No policy: open.
2. `maintenance` is true: maintenance.
3. Installed version unknown: open.
4. Installed below minimum: force update.
5. Installed below recommended, and that recommended version was not dismissed: update available.
6. Otherwise open.

An installed version that cannot be parsed never blocks on version; maintenance still applies. [Gate state](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/domain/gate_state.dart)

### When it checks

- Cold start: the stored policy applies at once, so nothing waits for the network. A check runs in the background and replaces the state when it answers.
- Resume: while open or update-available, it checks only if the last check was 5 minutes ago or more. While blocked it always checks.
- Retry on the maintenance screen checks immediately and shows loading while any check runs.
- No polling and no timers. A resume or the startup check joins a check already running; Retry starts a new one whose answer supersedes the older one.

[Controller](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/presentation/app_gate_controller.dart)

### Offline policy cache

`VersionPolicyStore` keeps the last policy and the dismissed recommended version in the key-value store.

- A failed check keeps the last known policy. With none stored, the user gets in. A blocked build stays blocked offline.
- A failure logs a warning with the error type and, for a server error, the status. Store URLs, messages and response bodies are never logged.
- A policy that cannot be stored still applies for this run. A stored policy that does not parse is removed and treated as absent.

[Store](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/data/version_policy_store.dart)

### Store URLs

The Update button opens, in order, `storeUrl` from the policy, then `STORE_URL_ANDROID` or `STORE_URL_IOS` from the flavor's `.env` file (placeholders in dev and staging, empty in prod; see the flag table). Allowed schemes are `https`, `market` and `itms-apps`; anything else is dropped. With no link, the force-update screen hides its button and tells the user to update from their app store, and the update prompt offers Later only. `storeLauncherProvider` opens the link and logs a failure without the URL. [Launcher](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/store/store_launcher.dart)

### Update prompt

- Shown at most once per process, on the router's navigator.
- Later stores the recommended version as dismissed. The prompt returns only when the backend raises `recommendedVersion`. The corner close and Back count as Later.
- Update opens the store link and does not dismiss, so the next cold start can show the prompt again.
- If a blocking state arrives while the prompt is open, the prompt closes without storing a dismissal. Only the prompt is removed, never a page above it.

### Turning it off and replacing the source

`ENABLE_APP_GATES=false` means the app requests nothing, stores nothing and `AppGate` returns its child. To drive gates from another source, such as remote config, I implement `VersionPolicyRepository` (`FutureResult<VersionPolicy> fetch()`) and override `versionPolicyRepositoryProvider`; the rest stays. [Providers](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/app_gate/data/app_gate_providers.dart) · [Gate tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/features/app_gate/domain/gate_state_test.dart)

## Product services

Analytics, remote config and in-app review each sit behind their own flag, and nothing is built, stored or called while a flag is off. None ships an SDK. Each has a factory slot in `lib/app/composition/product_services.dart` where a backend goes: `buildAnalyticsSinks` returns an empty list, `buildRemoteConfigSource` returns the mock source in mock mode and `null` otherwise, and review uses the `in_app_review` platform. A factory that throws is logged and leaves its service off; startup continues.

| Service | Read it with | Code |
| --- | --- | --- |
| Analytics | `ref.read(analyticsProvider)` | `lib/core/analytics/` |
| Remote config | `ref.watchConfig(key)` | `lib/core/remote_config/` |
| In-app review | `ref.read(reviewPrompterProvider)` | `lib/core/review/` |

`App` starts analytics and remote config after the first frame, like push, so the router has its first location and startup never waits on a fetch. Items is the worked example: it logs `item_created`, reads `items_create_enabled` and may ask for a review after a new item is saved. [Composition](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/composition/product_services.dart) · [App](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/app.dart)

### Analytics

Features declare their events as named constructors in their own folder (`ItemsEvents.created(status:)`), so one file shows what a feature tracks. `log` returns at once and never throws. An event name and each param key must match `^[a-z][a-z0-9_]{0,39}$` and must not start with `firebase_`, `google_` or `ga_`. An event has at most 25 params, each a `String`, `num` or `bool`. A violating event is dropped with a warning.

Screen views are automatic. `ScreenViewTracker` listens to the router delegate, so tab switches count, and reports the route pattern (`/items/:id`), never the filled-in path or query. A query change alone is not a new view.

**Privacy pass.** Before any sink sees an event, `AnalyticsScrubber`:

1. drops a param whose key, with underscores removed, contains `email`, `phone`, `mobile`, `name`, `address`, `birth`, `dob`, `nric`, `passport`, `ssn` or `postcode`, or is exactly `ic`;
2. replaces a string that contains an email address, or that as a whole looks like a phone number (9 or more digits), with `[REDACTED]`;
3. runs `Redactor` over the remaining strings (tokens, Bearer credentials, JWTs);
4. cuts strings to 100 characters;
5. logs a warning naming the keys it changed, never their values.

The key rule is a substring match, so `file_name` or `microphone_on` are dropped too; I rename such params. It cannot catch personal data under an innocent key, ids that identify a person, or free text. I send categories and counts, not content, and I send ids as numbers or not at all, since a long numeric string reads as a phone number.

**Consent.** Settings shows "Share usage data" while analytics is on. Before the user chooses, `ANALYTICS_CONSENT_DEFAULT` decides (default and prod value false: users opt in). Each sink is told the starting consent at startup with `setCollectionEnabled` and again on every change; while consent is off nothing reaches a sink. With auth on, `AnalyticsUserBinding` sets the opaque `CurrentUser.id` on sign-in and clears it on sign-out, never the email or name. Granting consent re-sends the current id to every sink, so a sign-out that happened while consent was off is not lost.

**Adding a backend.** I add the SDK pinned to an exact version, add its per-flavor files, and return a sink from `buildAnalyticsSinks`. For Firebase Analytics the repo's guide has a copy-paste sink. It needs collection set to off natively (so nothing is collected before consent) and Firebase's automatic screen reporting turned off, because `ScreenViewTracker` already reports patterns. Outside prod, a `DebugAnalyticsSink` also writes each event to the app log, so I can see what would be sent. With the flag on in prod and no sink registered, the app logs an info line. [Service](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/analytics/analytics_service.dart) · [Scrubber](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/analytics/analytics_scrubber.dart) · [Event](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/analytics/analytics_event.dart) · [User binding](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/analytics/analytics_user_binding.dart) · [Screen tracker](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/screen_view_tracker.dart) · [Items events](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/analytics/items_events.dart)

### Remote config

A feature declares its keys with a local default: `ConfigKey<bool>('items_create_enabled', true)` in `ItemsConfig`. Keys are `bool`, `int`, `double` or `String`, snake_case, 64 characters at most, and unique across the app because the value provider is keyed by name. A widget reads one with `ref.watchConfig(key)` and rebuilds only when that key changes. A fetched value of the wrong type reads the default and logs a warning; an `int` is accepted for a `double` key. Remote config carries feature values only: `AppCapabilities` flags stay build-time, because they decide what starts before any fetch could finish.

**When values change.**

- Startup: the last fetched values are read synchronously, so the first frame uses them. After the first frame one fetch runs in the background.
- Resume: it fetches again when `REMOTE_CONFIG_REFRESH_MINUTES` have passed since the last success, or when the last fetch failed.
- A fetch times out after 10 seconds. On failure the cached values stay and an info line is logged. On success the cache is replaced as a whole, so a key missing from the reply goes back to its default. A result from an older fetch that finishes after a newer one is dropped.

With no source (the non-mock default), `CachedRemoteConfig` serves cached values and defaults only. **Adding a backend:** I return a `RemoteConfigSource` from `buildRemoteConfigSource`; the guide shows a Firebase Remote Config source that owns the refresh interval itself. To drive app gates from remote config, I implement `VersionPolicyRepository` over three keys, as the guide shows. [Remote config](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/remote_config/remote_config.dart) · [Config key](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/remote_config/config_key.dart) · [Value provider](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/remote_config/config_value_provider.dart) · [Items keys](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/config/items_config.dart)

### In-app review

I call `recordSignificantEvent()` when the user finishes something worthwhile, then `maybeRequestReview()` at a happy point. The Items form does this after a new item is saved. The prompter asks only when all of these hold:

- the app has been installed for `REVIEW_MIN_DAYS` (counted from the first launch with review on);
- `REVIEW_MIN_EVENTS` significant events happened since the last ask;
- `REVIEW_COOLDOWN_DAYS` passed since the last ask;
- it has not asked in this session, the app is in the foreground and the platform says review is available.

Then the OS decides whether to show anything: Apple shows the prompt at most three times in 365 days and Google applies an undisclosed quota. The OS never says whether the prompt showed, so the cooldown counts attempts. `maybeRequestReview()` never goes behind a button. For a permanent "Rate this app" entry, Settings opens the store listing from `STORE_URL_*`, and shows the row only while review is on and the platform has a link.

Testing: on Android the prompt needs the Play Store and an app installed from Play (internal app sharing or the internal test track). On iOS it shows in development builds, with a disabled Submit button, and never through TestFlight. The tests cover the policy and the prompter with a fake platform; the real prompt is not verified in CI. [Policy](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/review/review_policy.dart) · [Prompter](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/review/review_prompter.dart) · [Item form](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/features/items/presentation/screens/item_form_screen.dart)

## Settings dev switches in mock mode

When the mock backend is active, Settings shows "Dev:" controls for the services in this note. They exist only when \`API_MODE\` is mock, because bootstrap registers the mock backend only then; the prod flavor defaults to remote. The unreachable-backend switch is described in [[flutter-bedrock - Resilience and Connectivity#Offline banner]], and the rest of the mock controls in [[flutter-bedrock - Example Feature and Mocks]].

**Simulate app gate** (shown when gates are on) picks what the mock answers and re-checks at once:

| Scenario | Minimum | Recommended | Maintenance |
| --- | --- | --- | --- |
| Normal | 0.0.0 | 0.0.0 | no |
| Update available | 0.0.0 | 999.0.0 | no |
| Force update | 999.0.0 | 999.0.0 | no |
| Maintenance | 0.0.0 | 0.0.0 | yes |

The mock sends no `storeUrl`, so the `.env` fallback is used. Both blocking screens show "Dev: reset demo" (mock only), which resets the gate scenario, remote config and the unreachable switch, so the demo cannot lock itself.

**Remote config hides New item** (shown when remote config is on) flips `items_create_enabled` in the mock's `/app/config` reply and forces a refresh, so the Items list's New item button disappears and returns without a restart.

[Settings screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/screens/settings_screen.dart) · [Mock backend](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_backend.dart) · [Mock remote config source](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/demo/mock_remote_config_source.dart) · [App reset callback](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/app.dart)

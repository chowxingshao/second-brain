---
created: 2026-12-09
tags: [flutter-bedrock, flutter, deep-links]
---

# flutter-bedrock - Deep Links and Notifications

A link or a tapped notification can open the app on a specific screen. Two link forms work out of the box and a third is opt-in. Every link goes through the same router and the same [[flutter-bedrock - State and Routing#Route policy]], so a deep link never skips sign-in or a permission check. [Deep links guide](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/docs/deep-links.md) · [Router](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/app_router.dart)

Related: [[flutter-bedrock - State and Routing]] · [[flutter-bedrock - Auth and Security]] · [[flutter-bedrock - Optional Capabilities]] · [[flutter-bedrock - CI and Native Delivery]] · [[flutter-bedrock - App Gates and Product Services]] · [[flutter-bedrock - Testing]]

Last checked against source: 2026-12-09, commit `d2c2187`. Written from the code and the repo's docs. Nothing was built or run.

## Link formats

| Form | Example | Status |
| --- | --- | --- |
| Custom scheme | `bedrock://app/items/1` | Works out of the box |
| https, Android App Links | `https://links.example.com/items/1` | Works; verification needs a hosted file ([[#Android App Links]]) |
| https, iOS Universal Links | same URL | Opt-in; the template ships no entitlement ([[#iOS Universal Links (opt-in)]]) |

Each flavor has its own scheme and host, so a link opens exactly one install. The values come from `tool/native_contract.json`:

| Flavor | Scheme | App Links host |
| --- | --- | --- |
| dev | `bedrockdev` | `dev.links.example.com` |
| staging | `bedrockstg` | `stg.links.example.com` |
| prod | `bedrock` | `links.example.com` |

The hosts are `example.com` placeholders; a product sets its real ones. The custom scheme needs the fixed `app` host: with `bedrock://items/1` the platform treats `items` as the host and the router would see only `/1`. [Native contract](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/native_contract.json)

## Where the values live

The contract is the single source. The same values are repeated in the native flavor settings, and `tool/check_native_config.dart` fails, in CI too, if any drifts:

- Android: each `productFlavors` block's `manifestPlaceholders` (`deepLinkScheme`, `linkHost`). `AndroidManifest.xml` uses `${deepLinkScheme}` and `${linkHost}` in its `VIEW` filter and in the `autoVerify` https filter, and sets `flutter_deeplinking_enabled`.
- iOS: `DEEP_LINK_SCHEME` and `LINK_HOST` in the per-flavor xcconfig files. `Info.plist` sets `CFBundleURLSchemes` to `$(DEEP_LINK_SCHEME)` and `FlutterDeepLinkingEnabled`.

`tool/setup_project.dart` rewrites every flavor's scheme when I rename a project. I set the real hosts in the contract, the Gradle blocks and the xcconfig files together. [Android manifest](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/android/app/src/main/AndroidManifest.xml) · [Info.plist](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/ios/Runner/Info.plist) · [Native config check](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/tool/check_native_config.dart) · [[flutter-bedrock - CI and Native Delivery]]

## Path normalisation

The router's top-level `redirect` handles a link that arrives with a scheme or host. It rebuilds the location from the path and query only, so the scheme and host never reach routing. Leading slashes collapse to one: `bedrock://app//evil.com/x` becomes `/evil.com/x`, a path, never a location with an `evil.com` host. Everything else then goes through `bedrockRedirect` as for any navigation.

## Security

Any app can register the same custom scheme, so another app may receive a `bedrock://` link instead of this one. I never put tokens, one-time codes or other secrets in a custom-scheme link. A verified https link is the way to carry those, because the OS hands it only to the app the domain vouches for. I treat every link as untrusted input: routing uses the path and query alone, and the route policy still asks for sign-in or a permission before a protected page opens.

## Not found

`errorBuilder` shows `RouteNotFoundScreen` for a location no route matches, such as a stale link: a title, an empty state and one button that goes Home. [Screen](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/screens/route_not_found_screen.dart)

## Deep-linked pages and popOrGoHome

A deep link replaces the navigation stack, so the linked page (`/items/1`, `/items/1/edit`, `/items/new`, a generated feature page) opens alone with nothing beneath it. The template handles that in three ways:

- `AppScaffold(onBack: () => context.go(Routes.home))` shows an app-bar back button when the route cannot pop. It runs only then; a page pushed normally pops as usual. An unsaved-changes guard still asks first.
- `context.popOrGoHome()` pops when a page is beneath and goes Home when it is not. Save, delete and Discard use it.
- Android system Back on a lone page closes the app, as on any root page. iOS has no system back, so the app-bar button is the way out.

I use `onBack` and `popOrGoHome()` on any new page that can be linked to, or nest the routes when a product needs a real parent beneath. [Navigation extension](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/navigation.dart) · [Deep-linked page tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/app/router/deep_linked_page_test.dart) · [Deep link tests](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/app/router/deep_link_test.dart)

## Android App Links

The https filter is `autoVerify`. For Android to open links without a chooser, I host `https://<host>/.well-known/assetlinks.json` listing the package name and the SHA-256 fingerprint of the release signing certificate. An unverified link opens a chooser; it never breaks the build.

## iOS Universal Links (opt-in)

The template ships no entitlements file. Associated Domains needs a paid developer team and would break device builds for a free personal team. The custom scheme works without it. To enable Universal Links:

1. Create `ios/Runner/Runner.entitlements` with `com.apple.developer.associated-domains` set to `applinks:$(LINK_HOST)`.
2. Set `CODE_SIGN_ENTITLEMENTS = Runner/Runner.entitlements` in all nine Runner build configurations.
3. Host `https://<host>/.well-known/apple-app-site-association` on each flavor's host, for that flavor's bundle id.

`check_native_config` checks the entitlements only when `Runner.entitlements` exists and declares `applinks:`; the value must be `applinks:$(LINK_HOST)`. Verifying App Links and Universal Links on a real domain and device is not covered by the template's CI.

## Notification taps

With `ENABLE_PUSH` on ([[flutter-bedrock - Optional Capabilities#Flags]]), tapping a notification opens the page its data payload names in `deepLink`. Setting up push itself (Firebase files, APNs, the registration endpoint) is in [[flutter-bedrock - Optional Capabilities#Push setup]].

**When push starts.** `App` starts push after the first frame, so the permission prompt shows over the first screen. It creates `PushTapRouter`, calls `start()` and only then calls `PushNotificationService.init()`. The router is listening before `init()` can fire a cold-start tap. A failure in `init()` is logged and the app keeps running without push. To show an explanation screen first, move the call.

**Cold-start taps.** `init()` reads the tap that launched the app, from FCM's initial message or the local-notification launch details. `PendingTapStream` keeps the latest tap while nothing listens, and `PushTapRouter.start()` takes it. A tap that arrives before the router has parsed its first route waits for it, then opens over Home.

**Format.** `pushTapLocation` accepts only an app-relative path whose route has a `RoutePolicy` entry (`/items/42`, query kept). A missing or malformed `deepLink`, any absolute URL (this app's own scheme and host included) and a path with no entry all return null. The sender gives a path, not a URL. To open pages from entity ids instead, I extend `pushTapLocation`.

**Navigation.** A tab (`shellTab`) opens with `go`. Any other route is pushed over the current page, so Back returns there and an open form stays.

**Sign-in and permissions.** The router's redirect applies as for any link. A signed-out user goes to login and comes back after signing in if the route is `returnable`; a missing permission shows the forbidden page.

**Ignored taps.** A refused link does nothing beyond opening the app. The log shows `Push tap ignored: <deepLink>`, cut to 200 characters with control and line-separator characters shown as `?`, so a payload cannot forge log lines.

[Push tap router](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/push_tap_router.dart) · [Tap location](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/router/push_tap_location.dart) · [Tap source](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/notifications/push_tap_source.dart) · [Push service](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/core/notifications/push_notification_service.dart) · [App](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/lib/app/app.dart) · [Routing test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/app/router/push_tap_routing_test.dart) · [Cold-start test](https://github.com/chowxingshao/flutter-bedrock/blob/d2c2187/test/app/router/push_tap_router_test.dart)

## Checking by hand

The tests cover routing: a link maps to the right screen and keeps its query, and a tap is routed through a fake `PushTapSource`. No flavor ships Firebase files, so real pushes are not tested on an emulator. To check the platform wiring, I run a flavor and open a link with `adb shell am start` or `xcrun simctl openurl`. Only the staging install opens a `bedrockstg://` link; dev uses `bedrockdev://` and prod `bedrock://`.

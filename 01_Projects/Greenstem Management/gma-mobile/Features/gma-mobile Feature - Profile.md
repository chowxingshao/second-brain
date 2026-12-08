---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Profile

Profile is a mobile-only screen in `gma-mobile` that combines the signed-in employee's identity card with account links and app settings (language, theme, version, sign out). It has **no backend module of its own** and no data or domain layer: it shows data owned by [[gma-mobile Feature - Auth]], routes into screens owned by [[gma-mobile Feature - Identity]], and changes settings held in shared app controllers. Every signed-in user sees it.

Related: [[Greenstem Management]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-mobile Feature - Auth]] · [[gma-mobile Feature - Identity]] · [[gma-mobile Feature - Notifications]] · [[gma-mobile Feature - Media]] · [[gma-mobile]] · [[gma-web Feature - Profile]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Where it is really handled |
| --- | --- | --- |
| See my name, department, role, email, phone and photo | Any signed-in user | `currentUserProvider` from `features/auth` (`GET /auth/me`) |
| Open Edit profile | Any signed-in user | Route into `identity`'s `EditProfileScreen` |
| Change email | Any signed-in user | Route into `identity`'s `ChangeEmailScreen` |
| Change password | Any signed-in user | Route into `identity`'s `ChangePasswordScreen` |
| Open notifications | Any signed-in user | Route into `features/notification` |
| Pick language (System default, English, Bahasa, Chinese) | Any signed-in user | `LocaleController` in `lib/core/localization/` |
| Pick theme (System, Light, Dark) | Any signed-in user | `ThemeModeController` in `lib/shared/theme/` |
| See installed app version and build | Any signed-in user | `appVersionProvider` (`package_info_plus`) |
| Sign out | Any signed-in user | `authControllerProvider.notifier.logout()` behind a confirm dialog |

## Domain rules

- Profile owns no rules of its own. It is a presentation-only aggregator, one of two such exceptions to the "one backend module = one feature folder" rule (the other is `dashboard`).
- "Profile" in this codebase means **account + settings**. There is no separate `settings` feature; an older `ProfileSettingScreen` route was removed and its content folded into `ProfileScreen`.
- Language and theme apply and persist **on pick**. There is no save button.
- Light theme is "Sage" and dark is "Forest Night" (see [[gma-mobile - UI and Theme]]).
- Sign out always asks for confirmation (destructive dialog). The drawer footer's red sign-out button does the same thing.
- Rules for the actions it links to (who can change what, validation limits, session effects of a password change) live in [[gma-mobile Feature - Identity]] and [[gma-mobile Feature - Auth]].

## Backend endpoints it relies on

None documented. Profile calls no endpoints directly.

Indirectly, the screen relies on:

- `GET /auth/me` (through the auth controller) for the header card.
- Identity's self-service routes (`PUT /auth/me`, `POST /auth/change-password`, `POST /auth/email/change-request`, `PUT /auth/me/profile-picture`) through the pushed identity screens.
- `POST /auth/logout` and the FCM unregister call through `logout()`.

The backend also stores a synced UI-preferences blob (`GET/PUT /auth/me/preferences`). The mobile docs do not say Profile uses it; language and theme appear to be stored on the device only.

## Data

- No database schema and no server-side entity. The user data shown belongs to `identity.users`.
- Locally, the language and theme choices are persisted by their shared controllers through `KeyValueStore` (`shared_preferences`) under `PrefKeys.localeCode` and `PrefKeys.themeMode` (per [docs/05-local-persistence.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/05-local-persistence.md) and `09-theme-system.md`). Theme defaults to System.

## Implementation

Slice `lib/features/profile/`, presentation layer only.

- **Route**: `/profile`, pushed over the shell from the drawer footer. Back button, no bottom navigation. Implemented as a `SwipeBackRoute`.
- **Screen**: `ProfileScreen`. Under the header card the settings are open lists (private `_SettingsGroup`): a muted group label over rows split by hairlines, no card box.
  - **Account** group: edit profile, change email, change password, notifications (all `context.push` into other features' routes).
  - **Preferences** group: Language and Theme as whole-row `AppBareDropdown`s built by a private `_DropdownRow<T>`.
  - **App** group: installed version as "version (build)", "—" until resolved; sign out as an error-toned action row.
- **Header card**: `ProfileCard`, a thin wrapper over the shared `AppPhotoCard` (also used by `identity`'s `UserCard`).
  - Details sit top-left (display name, department, role chip, email, phone) and set the card height.
  - The photo fills the bottom-right corner and fades into the card.
  - The card is tinted with the photo's dominant **edge** colour, sampled from a 32×32 downscale and cached per URL. Text flips to the inverse colour when the tint's brightness fights the theme.
  - With no photo, or a failed load, it falls back to the `AppAvatar` name colour with initials.
  - Tapping the card opens Edit profile.
  - It takes plain strings, not the `CurrentUser` entity.
- **Cross-feature rules**: it reads `features/auth` providers and pushes `features/identity` and `features/notification` routes, but never imports another slice's `data/` or `domain/`.
- No real-time channel, no offline cache of its own.
- Do not confuse `ProfileScreen` (account + settings) with `identity`'s `EditProfileScreen` (the edit form).

## Status and gaps

- **Implemented** (mobile). No backend counterpart by design.
- The profile doc's example version string ("2.2.4 (56)") is older than the current app version (2.2.6+66 as of 2026-11-11). It is an example, not a contract.
- Figma references in the doc: frames 302-69 and 534-76.

## Open questions

- Does the mobile app use the backend's synced preferences (`/auth/me/preferences`) at all, or are language and theme device-only? The profile doc names only local controllers; the backend says the web app owns the preference schema.
- [docs/07-features.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/07-features.md) names `dashboard` and `profile` as the presentation-only aggregators but also says there are 24 features, while the hub note counts 23 slices. The exact count was not reconciled.

## Source docs

- [docs/features/profile.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/profile.md) — the profile slice: screen layout, header card, settings rows
- [docs/features/identity.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/identity.md) — the edit, change-email and change-password screens Profile routes into
- [docs/features/auth.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/auth.md) — `currentUserProvider` and logout
- [docs/07-features.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/07-features.md) — the presentation-only aggregator exception
- [docs/05-local-persistence.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/05-local-persistence.md), `09-theme-system.md` — where locale and theme are stored
- `gma-api/src/Modules/GMA.Modules.Identity/Features/UserPreferences.cs` — the unused-by-Profile preferences endpoint

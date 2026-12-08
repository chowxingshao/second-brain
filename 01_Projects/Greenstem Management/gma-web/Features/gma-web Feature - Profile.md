---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Profile

The `gma-web` side of self-service Identity: `/profile` is where staff edit their personal details, photo, email and password, and `/settings` is where they set how the app looks (theme, backgrounds, chat bubbles and wallpaper, sidebar order). Preferences sync to the server so they follow the user across browsers. What the module does, its business rules, endpoints and data are in [[gma-api Module - Identity]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Identity]] · [[gma-mobile Feature - Profile]] · [[gma-web Feature - Identity]] · [[gma-web Feature - People]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/profile/api.ts`, `src/features/preferences/` (`api.ts`, `preferences-provider.tsx`, `sidebar-order-editor.tsx`, `settings-nav-badge.tsx`) and the pages `src/app/(app)/profile/page.tsx` and `src/app/(app)/settings/page.tsx`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/profile` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Profile is in `EMPLOYEE_NAV_ITEMS` for everyone |
| `/settings` | Any signed-in user | Same. Settings is in `EMPLOYEE_NAV_ITEMS` too |

Both pages edit only the caller's own data, so the API needs no role either. Managers reach them from the workspace; they are not in `ADMIN_NAV`.

### `/profile`

Data: `useMyProfile` (`GET /auth/me`, key `['profile']`). This is a second read of the user, beside the shell's `['me']` (`/api/bff/me`). It is the unredacted copy, so it carries NRIC, birthday, TIN and EPF.

Four cards:

- **Identity card**: avatar, name, role and status badges, email, department, office, joined date.
  - Click the avatar or **Change photo** to pick an image, crop it in `ImageCropper`, and upload with `PUT /auth/me/profile-picture` (multipart `file`).
  - The trash button deletes the picture, with no confirmation.
  - Both invalidate `['profile']` and `['me']` so the shell avatar updates.
- **Personal information**: name, NRIC, date of birth, contact, TIN, EPF in one `PUT /auth/me`.
  - Name, NRIC, birthday and contact are required in the form; Save stays disabled until they are filled. The API requires the same four ([[gma-api Module - Identity]]).
  - The form seeds its state once from the loaded profile. A success alert shows after save.
- **Change email**: `POST /auth/email/change-request` with the new address (`useRequestEmailChange` in `features/auth`). The form checks shape and difference from the current address. Nothing changes until the user opens the link sent to the **new** address; the API handles that landing page ([[gma-web - Auth and Session]]).
- **Change password**: current, new (at least 8) and confirm, then `POST /auth/change-password`.
  - The API ends all sessions on success. The page then calls `POST /api/bff/logout` itself and goes to `/login`.
  - An info alert warns beforehand that the user will be signed out.

### `/settings`

Preferences are one JSON blob owned entirely by the web app. The API stores it verbatim.

- **Schema** (`AppPreferences`, defaults in `DEFAULT_PREFERENCES`): `themeMode`, `appBackground` and `appBackgroundColor`, `bubbleColor` and `bubbleCustomColor`, `wallpaper`, `wallpaperColor` and `wallpaperImageUrl`, `messageTextSize`, `enterToSend`, `sidebarCollapsed`, `sidebarOrder`. Presets live in `BUBBLE_COLORS`, `WALLPAPERS`, `APP_BACKGROUNDS` and `TEXT_SIZES`. The look each one produces is in [[gma-web - UI and Theme#Per-user appearance]].
- **Cards**: Appearance (theme, app background, message text size), Sidebar (drag-and-drop order with up and down buttons, and collapse to icons), Chat appearance (bubble colour, wallpaper), Chat behaviour (Enter to send), and a sticky live preview that follows the draft.
- **Wallpaper**: presets, a solid colour, or an uploaded photo. The upload uses `useUploadMedia` with folder `chat-wallpapers` ([[gma-web Feature - Forms]] documents `features/media`) and stores the returned URL in `wallpaperImageUrl`.
- **Sidebar order** stores nav `href`s. `applyNavOrder` drops stale entries and appends new modules at the end, so a saved order never hides a module shipped later. `SidebarOrderEditor` always emits a complete list.

#### Draft, save and apply

- The page edits a **draft**, not the live values. Nothing applies until **Save changes**; **Reset** discards.
- Every edit parks the draft in `localStorage` (`gma-preferences-draft:{userId}`), so leaving the page keeps it. On return a banner says the edits are carried over and not applied yet. `SettingsNavBadge` puts a warning dot on the Settings sidebar item while a draft exists (it also listens for `storage` events from other tabs).
- `pending === null` means "mirror the live preferences". This avoids a false "Unsaved changes" when the background refetch changes `prefs` after mount.
- Save calls `update(draft)`, which `PUT`s `/auth/me/preferences` with `{ preferences: JSON.stringify(prefs) }`, then discards the draft.

#### `PreferencesProvider`

Mounted in the authenticated shell.

- `useMyPreferences` (key `['preferences']`, `GET /auth/me/preferences`) seeds from the user's own cache `gma-preferences:{userId}` so the first paint has no flash, and refetches on every mount so a switched-to account loads its own values.
- `applyToDom` toggles the `.dark` class, writes `gma-theme` for the pre-paint script, and sets `--chat-bubble`, `--chat-bubble-fg`, `--chat-wallpaper`, `--chat-font-size` and `--background` on `<html>`. In `system` mode it follows the OS theme live.
- `mergePreferences` layers a stored blob (partial, malformed or from an older build) onto the defaults and guarantees `sidebarOrder` is a string array.
- `useUpdatePreferences` is optimistic: it sets the cache and the local mirror in `onMutate`.
- `resetAppearance()` runs at sign-in and sign-out ([[gma-web - Auth and Session]]) so one account's look never carries into the next. Per-user caches are kept.
- The header sun and moon button (`ThemeModeToggle`) and the sidebar collapse button call `update` directly, outside the draft.

### Gotchas

- **Save writes the whole draft.** A theme or collapse change made through the header or sidebar button while a draft is parked is overwritten by the draft's older value on the next Save.
- **Profile and Settings do not share a save model.** Profile saves each card on its own; Settings saves one batch.
- **`useChangePassword` bypasses `signOut()`.** See Open questions.

## Open questions

- **Possible issue:** `useUpdatePreferences` has no `onError` and no rollback. If `PUT /auth/me/preferences` fails (offline, 401, or the blob passes the 8,000-character cap in [[gma-api Module - Identity]]), the cache and local mirror already hold the new values and the Settings page has discarded the draft and shows "All changes saved". The look then reverts on the next fetch, with no message.
- **Possible issue:** after a password change the page calls `/api/bff/logout` directly rather than `signOut()` in `app-shell.tsx`. [[gma-web - Auth and Session#Sign-out]] lists four steps, and this path skips the push unregister (`DELETE /notifications/devices`), `queryClient.clear()`, `resetAppearance()` and, per [[gma-web Feature - Chat]], the chat-device revoke. The next sign-in clears the query cache and appearance, so only the push and chat-device steps remain. Whether the API drops this browser's push token on a password change is not stated in [[gma-api Module - Identity]]; confirm.
- [[gma-mobile Feature - Profile]] says the mobile app appears to keep language and theme on the device only, and that the synced preferences blob is not documented as used by mobile. The web uses it for everything on Settings. Nothing in either note says mobile reads the blob, so web preferences are web-only in practice. The API note says only that the web app owns the schema.
- [[gma-mobile Feature - Profile]] has a language picker (English, Bahasa, Chinese); the web has none.

## Source docs

- [src/features/profile/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/profile/api.ts) - profile, photo and password hooks
- [src/app/(app)/profile/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/profile/page.tsx) - the Profile page
- [src/features/preferences/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/preferences/api.ts) - schema, presets, draft storage, hooks
- [src/features/preferences/preferences-provider.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/preferences/preferences-provider.tsx) - apply to DOM, update
- [src/features/preferences/sidebar-order-editor.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/preferences/sidebar-order-editor.tsx) - sidebar reorder control
- [src/features/preferences/settings-nav-badge.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/preferences/settings-nav-badge.tsx) - unsaved-draft marker
- [src/app/(app)/settings/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/settings/page.tsx) - the Settings page

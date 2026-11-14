---
created: 2026-11-14
status: active
tags: [greenplus, greenplus-mobile, storage, state]
---

# Greenplus_Mobile - Storage and State

Source: [core code at `a9d3873`](https://github.com/greenstem-web/Greenplus_Mobile/tree/a9d3873/lib/core), reviewed 2026-11-14. Related: [[Greenplus_Mobile - Architecture]] · [[Greenplus_Mobile - Auth and Company Switching]].

## What persists

| Store | Current use |
| --- | --- |
| [SecureStorage](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/storage/secure_storage.dart) | Access and refresh tokens, token metadata, remembered email and password for quick re-login. iOS Keychain uses `first_unlock` compatibility with earlier installs. |
| [KeyValueStore](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/storage/key_value_store.dart) | `SharedPreferences` for locale, theme, app UI configuration, cached display identity, selected company ID/name, remember-me flag and the API URL used by notification background work. Identity key strings preserve older install data. The selected company in the JWT is authoritative; preference values are for display and convenience. |
| [AppDatabase](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/storage/app_database.dart) | Drift/SQLite `CacheEntries` table with key, raw value and timestamp; registered in DI. Current feature code does not call its `putCache` or `readCache` methods, so this is a cache scaffold rather than an offline workshop-data flow. |

[SessionManager](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/session/session_manager.dart) restores a session when either an access or refresh token is present and lets the network layer refresh on the first request. It caches tokens in memory for request interceptors, stores the current user and company, and clears session tokens and cached identity on sign-out. Remembered credentials are managed separately by [CredentialStore](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/core/session/credential_store.dart) according to the login/sign-out flow.

## Company-safe UI state

Sign-in, company switching and sign-out increment `sessionEpoch`. [SessionEpochScope](https://github.com/greenstem-web/Greenplus_Mobile/blob/a9d3873/lib/app/session_epoch_scope.dart) keys a `ProviderScope` to that number, rebuilding Riverpod providers after a session or tenant change. This matters because document lists and other providers can outlive their screens; keeping the previous company's provider data would show stale tenant data. The company switch also replaces the token set, where the active company context lives.

For a new feature, use secure storage for secrets, preferences for small nonsecret settings, and a feature-specific persistence design if true offline records are required. Registering a Drift table alone does not make a repository offline capable.

## What a restart or switch changes

On process restart, the session manager reads tokens, the preference store restores display/settings values, and the first protected request may refresh the access token. `CacheEntries` exists but does not repopulate workshop document providers, so list/form data should be treated as server-backed. On company switch, a new token pair and session epoch discard old provider state. On sign-out, token/identity cleanup and provider rebuild prevent a previous user's records remaining in view.

Remembered credentials are a deliberate separate path from session restoration. They sit in secure storage, not SharedPreferences, and only support the login experience. The preference-store company label should never be used as a request authority or substituted for the token's company scope.

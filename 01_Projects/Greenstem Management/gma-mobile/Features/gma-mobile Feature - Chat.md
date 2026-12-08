---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Chat

The `gma-mobile` side of the Chat module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Chat]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Chat]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[GMA - Chat End-to-End Encryption]] · [[gma-web Feature - Chat]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/chat`, the deepest slice in the app.

- Screens: `ChatScreen` (list), `ChatConversationScreen`, `ChatGroupInfoScreen`, `NewChatScreen`,
  `NewGroupScreen`, `ForwardMessageScreen`, `ChatLinkedDevicesScreen`, the transfer screens
  (`ChatTransferChoiceScreen`, `ChatTransferOutScreen`, `ChatTransferScanScreen`) and
  `LinkScanScreen` ("Link chat on web").
- Crypto lives in `data/crypto/`: libsignal for the protocol, pointycastle for AES-GCM and Argon2id.
  Private keys and decrypted messages sit in a separate Drift database (`ChatCryptoDatabase`), every
  value envelope-encrypted with a root key held in the OS keychain. Scoped per user so two accounts on
  one phone never share keys.
- `ChatDeviceRegistrar` drives a status banner (`registering`, `ready`, `inactive`, `failed`); the
  `inactive` banner offers use-this-phone, migrate, restore or start fresh. Signing in on a phone
  activates it automatically, so switching phones revokes linked web sessions each time.
- One SSE connection (`ChatStream`), foreground only; backgrounding cancels the request so pushes
  arrive. Reconnects with backoff and refetches after a gap.
- Optimistic send by `clientMessageId` with "Tap to retry" on failure; retries re-post the cached
  ciphertext and never re-encrypt. Pending bubbles are in memory only.
- Delivered acks batch about once a second. Undecryptable runs collapse into one "history gap"
  marker. Background push decryption is best effort, falling back to "New message".
- GIFs come from the API's `/gif` proxy. Group roles are local; the app's global role grants nothing.

## Status and gaps

Implemented on API and mobile; web is a companion client, covered in [[gma-web Feature - Chat]]. Timeline:

## Open questions

- `10 — Chat (Realtime Messaging).md` says offline members get "an in-app notification + FCM push"
  (push-only since 2026-07-28); its SSE table omits `message.reaction`, `message.pinned` and the two
  device events.
- `E2EE_IMPLEMENTATION.md` still describes `LastMessagePreviewCipher` (removed 2026-08-20) and a stored
  `SenderName` (removed 2026-09-09). Cross-links are broken both ways: it points to
  `docs/e2ee/README.md` and `docs/12-chat-e2ee.md` (neither exists), and the mobile doc
  points to `gma-api/docs/e2ee/E2EE_IMPLEMENTATION.md` (the file is one folder up).
- Mobile `chat.md` says push suppression uses `IsConnected(recipientId)`; the server switched to
  foreground presence on 2026-10-22 (mobile does call `/chat/presence`). It also calls chat "the one
  feature" consuming SSE, which the announcement doc contradicts.
- The mobile doc says activation is automatic on every phone login; the web handoff and server docs
  describe activation as an explicit user choice. Both are true of their clients, but automatic
  activation revokes web on each phone switch, which the server docs call deliberate and disruptive.
  Is that intended for users with two phones?
- Backup KDF parameters differ: the server doc's example shows parallelism 1, the mobile doc says 4.
  The server stores whatever the client sends, so this is likely only a stale example.

## Source docs

- [docs/features/chat.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/chat.md) — mobile slice
- [docs/features/chat-e2ee.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/chat-e2ee.md) — client cryptography, storage, weaknesses

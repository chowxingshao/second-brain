---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Chat

In-app messaging for all employees: group chats and one-to-one direct messages, delivered live over
SSE with FCM push for anyone not looking at the conversation. Every message and attachment is
end-to-end encrypted with the Signal Protocol, so the server stores and relays only ciphertext and
public keys. Platform roles (Admin, Super-Admin) give no special power inside chat; a group's own
owner manages it, WhatsApp-style.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA - Auth and Security]] · [[GMA Module - Notifications]] · [[GMA Module - Media]] · [[GMA Module - Identity]] · [[GMA - Mobile Architecture]]

Last checked against source: 2026-11-12

## What it does

### Conversations and messages

| Use case | Who |
| --- | --- |
| List my conversations (pinned first, then most recent) | Any user |
| Create a group with members (creator becomes `Owner`) | Any user |
| Start or reopen a DM with someone (get-or-create) | Any user |
| View a conversation and its members with read and delivered marks | Member |
| Rename or describe a group, set its icon | Group owner |
| Add members, remove members | Group owner |
| Leave a group | Any member |
| Delete a group | Group owner |
| Send a message (encrypted text, attachments, reply, forward) | Member |
| Edit or delete my message | Sender only |
| React to a message (toggle an emoji) | Member |
| Pin or unpin a message (shared, everyone sees it) | Any member |
| List pinned messages | Member |
| Mark read, acknowledge delivered, send typing | Member |
| Pin or mute a conversation for myself | Member |
| Clear a conversation for myself only | Member |
| Report which conversation I am viewing (presence) | Any user |

### Device and key management (E2EE)

Each user manages only their own devices: register and rotate public keys, activate, list, revoke,
back up keys, link a web companion (approved only from the active phone), and move chat to a new phone
by QR. Any user may fetch a colleague's key bundle; members fetch a group's device roster. See
"End-to-end encryption" and the keys table under "API".

## Domain rules

### Groups and DMs

- A DM is a `ChatGroup` with `IsDirect = true`, so it reuses all message, attachment and SSE plumbing.
  `DirectKey` (the two user ids sorted) has a filtered unique index, so each pair maps to exactly one
  conversation. A DM has no stored name; each viewer sees the other person.
- Group management (rename, icon, add, kick, delete) is owner-only. Management on a DM fails with
  `409 Chat.DirectImmutable`.
- When the owner leaves, ownership passes to the earliest-joined member; when the last member leaves,
  the group is purged. Name required, ≤ 200 characters; description ≤ 1000.
- `IsAdminManaged` only records whether the creator held an admin role (for the admin console).

### Messages

- No plaintext body column exists. Content is an opaque `Ciphertext` (base64 on the wire, at most
  64 KiB) plus `SenderDeviceId` and `EnvelopeVersion` (currently 1).
- A message needs ciphertext or at least one attachment (`Chat.EmptyMessage`). At most 10 attachments
  per message.
- `senderDeviceId` must belong to the caller. A dormant device can still send.
- **Idempotent send** (2026-10-27): an optional `clientMessageId` is unique per group and sender. A
  retry with the same id returns `200` with the original `{ id, createdOn, clientMessageId }` and
  creates nothing new. A concurrent duplicate loses the unique-index race and its uploads are deleted.
- **Delete** is sender-only. The message row stays as a tombstone (`isDeleted: true`) for stable
  paging, but its ciphertext and sender device are nulled, and its attachments, reactions and blobs
  are hard-deleted.
- **Edit** is sender-only and sends new ciphertext under the existing Sender Key.
- **Reactions** are plaintext and toggle. **Pinned messages** are shared; any member may pin.
  **Clear conversation** hides earlier messages for that member only (`ClearedAt`).
- Sender name is resolved live (renames propagate). No server-side search; clients search locally.

### Read, delivered and ticks

- Each membership holds read and delivered watermarks (time and message id) that only move forward.
  `POST /delivered` takes 1–100 items and skips unknown groups silently; the `delivered` SSE event
  fires only when a mark advanced. Ticks: sent → delivered (every other member's delivered mark ≥ the
  message time) → read (same with read marks). Read implies delivered.

### Push and presence

- `chat.message` pushes are push-only (no feed row since 2026-07-28), content-free, High priority
  (since 2026-10-19, so iOS wakes the decrypting extension), deep link `/chat/{groupId}`. Muted
  members get none.
- Since 2026-10-22 a push is skipped only when the recipient is **foreground-present** in that
  conversation on that platform (`POST /presence`, 45-second expiry). An open SSE socket no longer
  counts, because a backgrounded phone keeps its socket half-alive.

## End-to-end encryption

### Key model

- Signal Protocol via libsignal on the clients: X3DH to set up a pairwise session between two devices,
  the Double Ratchet for those sessions, and **Sender Keys** for message content.
- Every conversation, DMs included, is a Sender-Key group. Each message is encrypted **once** for the
  whole group, not per recipient.
- Pairwise sessions carry only Sender-Key distribution messages, never message text. When a member
  first sends into a group, or after membership changes, the client fetches the group roster, sets up
  sessions with devices that lack its Sender Key, and attaches encrypted key deliveries to the send.
- **Removal triggers rotation**: when a device drops out of the roster (left, removed, revoked or gone
  dormant), the sender discards its Sender Key and distributes a fresh one, so the departed device
  cannot read later messages.
- Attachments: each file gets its own random AES-256-GCM key. The key travels inside the encrypted
  message envelope; the uploaded file is ciphertext stored under media category
  `EncryptedChatAttachment` (no type sniffing, no thumbnails, not publicly served).
- A sender cannot decrypt its own Sender-Key ciphertext, and each message key is single-use. Clients
  therefore keep a local plaintext cache of every message they sent or first decrypted.
- One-time pre-keys: the server hands out one per bundle request and marks it consumed. When a pool is
  empty the client falls back to the signed pre-key.

### What the server can and cannot see

| Server can see | Server cannot see |
| --- | --- |
| Who is in which group, and each device's public keys | Message text |
| Group names and descriptions (plaintext) | Attachment contents |
| Sender, timestamps, sending device, reply and forward flags | Conversation previews |
| Ciphertext size; whether attachments exist; file name, type, size | Key backup contents |
| Emoji reactions and who reacted | Sender Keys or any private key |
| Read and delivered receipts, mute and pin state | |

Conversation-list previews come from each device's local plaintext cache, keyed by the
`lastMessageId` the server reports (2026-08-20). When a device has no cached copy it shows
"Attachment" or "Encrypted message".

### Multi-device model

- Each install is a device with its own keys. A device's `Role` is derived from its platform and also
  acts as its **bucket**: phones (Android, iOS) are `Primary`, web is `Companion`.
- **One active device per bucket** (2026-09-15). Many devices may be registered; registering
  auto-activates only into an empty bucket, otherwise the device lands **dormant** with no error.
  `POST /devices/{id}/activate` switches the live device. Filtered unique indexes enforce at most one
  active Primary and one active Companion per user.
- **Activating a phone hard-revokes every web companion**; web must re-scan and re-link. Activating a
  companion only stands down the previous companion.
- Dormant devices are excluded from rosters, so they stop receiving Sender Keys and cannot read new
  messages until reactivated, though they can still send.
- A revoked device can never be reactivated (`409 Chat.DeviceRevoked`); only a fresh registration
  works. Revoking burns the device's unused pre-keys, consumes in-flight key deliveries and history
  transfers addressed to it, and denies any approved link for it.

**Linking a web companion**: the browser registers its own keys and requests a link; it shows a QR
holding the link id and a match code. The active phone scans it and approves; the server checks the
match code (`Chat.LinkCodeMismatch` otherwise). Requests expire after 5 minutes. Until approved, the
companion is excluded from every roster. After approval the phone uploads encrypted history (chunks of
at most 512 KiB, at most 2000 per upload) wrapped for the new device; the companion drains and
acknowledges it. Only the active Primary may approve or upload (`Chat.NotPrimary`).

**Moving to a new phone by QR** (2026-08-14): the old phone encrypts its decrypted message history
under a fresh random secret, uploads only the ciphertext (one pending transfer per user, 10-minute
TTL), and shows the transfer id and secret as a QR code. The new phone signs in normally, scans,
downloads, decrypts the history into its own store, takes over with a **fresh identity**, and deletes
the transfer. The secret never reaches the server. Peers see a one-time "safety number changed".

**Passphrase backup**: the phone can upload an encrypted snapshot of its key store. The key is derived
from a user passphrase with Argon2id and the server stores only ciphertext, salt and KDF parameters.
Restoring reconstitutes the same device identity on a new install. Web never offers backup; it
recovers by re-linking.

### Known weaknesses (documented)

1. **Trust on first use, no verification UI** (the main gap). Clients never block on a changed identity
   key and there is no safety-number screen; the server does not verify pre-key signatures. Since the
   server also controls the roster, a compromised server could add a "ghost device" and get Sender Keys.
2. **Metadata exposure** as in the table above; **pre-key drain** (no rate limiting on bundle requests).
3. **Soft revocation**: peers stop encrypting to a revoked device only after refreshing the roster.
4. **Backup strength equals passphrase strength**; the backup includes the local database root key.
5. **Device theft** relies on the OS keychain; no remote wipe.
6. **Rollback risk**: the E2EE migration's `Down()` restores plaintext columns, so pre-E2EE database
   backups are sensitive.

## API

Base route: `/api/v1/chat`. Every endpoint needs authentication; membership and ownership are checked
in the handlers (`ChatAccess`), not by policy.

### Conversations and messages

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/groups` | Any user | My conversations with unread counts, `isPinned`, `mutedUntil`, `lastMessageId`, `lastMessageHasAttachments` |
| POST | `/groups` | Any user | Create a group: `name`, `description?`, `memberUserIds?` |
| POST | `/direct/{userId}` | Any user | Get-or-create a DM |
| GET | `/groups/{groupId}` | Member | Detail and members with read and delivered marks |
| PUT | `/groups/{groupId}` | Owner | Rename or describe |
| PUT | `/groups/{groupId}/icon` | Owner | Multipart icon; replaced in place |
| DELETE | `/groups/{groupId}` | Owner | Delete and purge |
| POST | `/groups/{groupId}/members` | Owner | Add members |
| DELETE | `/groups/{groupId}/members/{userId}` | Owner, or self to leave | Remove or leave |
| GET | `/groups/{groupId}/messages` | Member | Cursor page, newest first |
| POST | `/groups/{groupId}/messages` | Member | Multipart send: `ciphertext`, `senderDeviceId`, `envelopeVersion`, `keyDeliveries?`, `replyToMessageId?`, `forwarded?`, `clientMessageId?`, `files` |
| PUT | `/messages/{messageId}` | Sender | Edit: new ciphertext |
| DELETE | `/messages/{messageId}` | Sender | Tombstone and purge content |
| POST | `/messages/{messageId}/reactions` | Member | Toggle `{ emoji }` |
| POST · DELETE | `/messages/{messageId}/pin` | Member | Pin or unpin a message |
| GET | `/groups/{groupId}/pinned` | Member | Pinned messages |
| POST | `/groups/{groupId}/read` | Member | Advance my read mark |
| POST | `/delivered` | Any user | Batch delivered acks |
| POST | `/groups/{groupId}/typing` | Member | Typing signal (SSE only) |
| POST · DELETE | `/groups/{groupId}/pin` | Member | Pin or unpin the conversation for me |
| POST · DELETE | `/groups/{groupId}/mute` | Member | Mute (`until?`, null = until unmuted) or unmute |
| POST | `/groups/{groupId}/clear` | Member | Clear history for me |
| POST | `/presence` | Any user | `{ groupId }` while viewing, `{ groupId: null }` on leaving |
| GET | `/stream` | Any user | SSE stream; accepts `?access_token=` |

### Keys and devices

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/devices` | Own | Register or rotate public keys; seeds up to 200 one-time pre-keys |
| POST | `/devices/{deviceId}/activate` | Own | Make this the active device of its bucket |
| GET | `/devices` | Own | My non-revoked devices with role, `isActive`, `activatedOn`, last seen |
| POST | `/devices/{deviceId}/prekeys` | Own | Top up one-time pre-keys (1–200) |
| POST | `/devices/{deviceId}/revoke` | Own | Revoke |
| GET | `/users/{userId}/keybundle?deviceId=` | Any user | Key bundle; consumes one one-time pre-key per device |
| GET | `/groups/{groupId}/devices` | Member | Active, approved devices of every member |
| GET | `/devices/{deviceId}/key-deliveries` | Own | Drain up to 500 pending Sender-Key deliveries |
| POST | `/key-deliveries/ack` | Own | Mark up to 500 consumed |
| PUT · GET | `/backup` | Own | Store or fetch the encrypted key backup |
| POST | `/devices/{deviceId}/link-request` | Own (new device) | Start a companion link → `{ id, matchCode, status }` |
| GET | `/link-requests/{linkId}` | Own | Poll link status |
| POST | `/link-requests/{linkId}/approve` | Active phone | `{ approverDeviceId, matchCode }` |
| POST | `/link-requests/{linkId}/history` | Active phone | Upload encrypted history chunks |
| GET | `/devices/{deviceId}/history-transfers` | Own | Drain history chunks |
| POST | `/history-transfers/ack` | Own | Acknowledge chunks |
| PUT | `/qr-transfer` | Own (old phone) | Upload history ciphertext → `{ transferId }` |
| GET | `/qr-transfer/{id}` | Own (new phone) | Download; `404 Chat.QrTransferExpired` / `Chat.QrTransferNotFound` |
| DELETE | `/qr-transfer/{id}` | Own (new phone) | Acknowledge and drop |

### SSE events

One stream per user carries every conversation. Frame data is `{ groupId, payload }`; the SSE event
name is the type. A keep-alive comment goes out about every 25 seconds; the stream disables proxy
buffering and compression. The server does not replay missed events, so clients refetch on reconnect.

| Event | Sent to |
| --- | --- |
| `message.created`, `message.edited`, `message.deleted` | All members |
| `message.reaction`, `message.pinned` | All members |
| `typing` | Other members |
| `read`, `delivered` | All members |
| `membership.changed` | Affected users |
| `group.updated`, `group.deleted` | Members (pin changes go to the caller only) |
| `device-deactivated`, `device-revoked` | The device's own user |

## Data

Schema `chat` (own migration history; about 20 migrations).

| Table | Entity | Notable fields |
| --- | --- | --- |
| `chat_groups` | `ChatGroup` | `Name`, `Description`, `IconMediaId`, `CreatedByUserId`, `IsAdminManaged`, `IsDirect`, `DirectKey`, `LastMessageAt`, `LastMessageId`, `LastMessageHasAttachments` |
| `chat_memberships` | `ChatMembership` | Unique `(GroupId, UserId)`, `Role`, read and delivered marks, `MutedUntil`, `PinnedOn`, `ClearedAt` |
| `chat_messages` | `ChatMessage` | `Ciphertext`, `SenderDeviceId`, `EnvelopeVersion`, `Type`, `ReplyToMessageId`, `EditedOn`, `DeletedOn`, `ClientMessageId` (filtered unique with group and sender) |
| `chat_attachments` | `ChatAttachment` | Message, media id, order |
| `chat_reactions` | `ChatReaction` | Unique `(MessageId, UserId, Emoji)` |
| `chat_user_devices` | `UserDevice` | Public identity and signed pre-key, `RegistrationId`, `Role`, `ActivatedOn`, `RevokedOn` |
| `chat_one_time_prekeys` | `OneTimePreKey` | Public key, `ConsumedOn` |
| `chat_key_deliveries` | `ChatKeyDelivery` | Opaque ciphertext, from and to user and device, `ConsumedOn` |
| `chat_key_backups` | `EncryptedKeyBackup` | One per user: ciphertext, salt, KDF parameters |
| `chat_device_links` | `ChatDeviceLink` | `Pending`/`Approved`/`Denied`/`Expired`, match code, approver device |
| `chat_history_transfers` | `ChatHistoryTransfer` | Opaque chunks for a linked device |
| `chat_qr_transfers` | `ChatQrTransfer` | One per user, opaque ciphertext, `ExpiresOn` |

Live delivery (`InMemoryChatStream`) and presence (`InMemoryChatPresence`) are in memory, so they work
for a single API instance only. Redis pub/sub is the documented scale-out path.

## Mobile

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

Implemented on API and mobile; web is a companion client (out of scope for this vault). Timeline:
2026-07 created (plaintext) · 07-28 reactions, pin, mute, read receipts, push-only · 07-31 E2EE
cutover, server search removed · 08-04 companion linking and history transfer, per-user clear ·
08-13 device roles · 08-14 QR phone move · 08-18 QR companion linking with match code · 08-20
previews via `lastMessageId` · 09-09 hard-delete of media, stored sender name dropped · 09-14
revoked-phone reactivation hole closed · 09-15 one active device per bucket (`ReplacePrimary`,
`Chat.PrimaryExists` removed) · 10-19 High-priority pushes · 10-22 foreground presence · 10-27
idempotent send and delivered receipts · 10-29 stream anti-buffering.

Not built: identity verification (safety numbers), rate limiting on link approval and key bundles,
multi-instance realtime.

## Open questions

- `10 — Chat (Realtime Messaging).md` says offline members get "an in-app notification + FCM push"
  (push-only since 2026-07-28); its SSE table omits `message.reaction`, `message.pinned` and the two
  device events.
- `E2EE_IMPLEMENTATION.md` still describes `LastMessagePreviewCipher` (removed 2026-08-20) and a stored
  `SenderName` (removed 2026-09-09). Cross-links are broken both ways: it points to
  `docs/e2ee/README.md` and `gma_mobile/docs/12-chat-e2ee.md` (neither exists), and the mobile doc
  points to `gma-api/docs/e2ee/E2EE_IMPLEMENTATION.md` (the file is one folder up).
- `HYBRID_MULTI_DEVICE_PLAN.md` and the QR flow describe `replacePrimary` and `Chat.PrimaryExists`,
  both removed on 2026-09-15. The plan marks itself partly superseded but its QR steps were not
  rewritten, and it references `MULTI_DEVICE_PLAN.md`, `WEB_E2EE_PROMPT.md` and a
  `chat-single-active-device-design` plan that are not in `docs/e2ee/`.
- The 2026-08-04 changelog lists `GET /devices/link-requests` (approver list) and a `deny` endpoint.
  Neither route exists in source today; the web handoff still lists `Denied` as a link status.
- Mobile `chat.md` says push suppression uses `IsConnected(recipientId)`; the server switched to
  foreground presence on 2026-10-22 (mobile does call `/chat/presence`). It also calls chat "the one
  feature" consuming SSE, which the announcement doc contradicts.
- The mobile doc says activation is automatic on every phone login; the web handoff and server docs
  describe activation as an explicit user choice. Both are true of their clients, but automatic
  activation revokes web on each phone switch, which the server docs call deliberate and disruptive.
  Is that intended for users with two phones?
- Message pinning (`/messages/{id}/pin`, `/groups/{id}/pinned`, `message.pinned`) appears in no doc
  or changelog entry.
- Backup KDF parameters differ: the server doc's example shows parallelism 1, the mobile doc says 4.
  The server stores whatever the client sends, so this is likely only a stale example.

## Source docs

- `gma-api/docs/10 — Chat (Realtime Messaging).md` — model, endpoints, SSE, notifications, client checklist
- `gma-api/docs/E2EE_IMPLEMENTATION.md` — server side of E2EE: tables, endpoints, weaknesses
- `gma-api/docs/e2ee/HYBRID_MULTI_DEVICE_PLAN.md` — device roles, companion linking, QR phone move
- `gma-api/docs/e2ee/WEB_E2EE_HANDOFF.md` — web companion contract and error codes
- `gma-api/docs/chat/chat-e2ee-device-management-fix-plan.md` — 2026-09-14 revocation fixes (partly superseded)
- `gma-api/docs/CHANGELOG.md` — chat entries from 2026-07 to 2026-10-29
- `gma-api/src/Modules/GMA.Modules.Chat/` — `Domain/`, `Features/`, `Realtime/`, `ChatPolicies.cs`
- `gma_mobile/docs/features/chat.md` — mobile slice
- `gma_mobile/docs/features/chat-e2ee.md` — client cryptography, storage, weaknesses

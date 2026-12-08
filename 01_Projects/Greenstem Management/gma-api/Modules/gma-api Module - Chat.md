---
created: 2026-11-12
tags: [gma, gma-api, module]
---

# gma-api Module - Chat

In-app messaging for all employees: group chats and one-to-one direct messages, delivered live over
SSE with FCM push for anyone not looking at the conversation. Every message and attachment is
end-to-end encrypted with the Signal Protocol, so the server stores and relays only ciphertext and
public keys. Platform roles (Admin, Super-Admin) give no special power inside chat; a group's own
owner manages it, WhatsApp-style.

Related: [[Greenstem Management]] · [[gma-api - Architecture]] · [[gma-api - Auth and Security]] · [[gma-api Module - Notifications]] · [[gma-api Module - Media]] · [[gma-api Module - Identity]] · [[gma-mobile - Architecture]] · [[gma-api]] · [[gma-mobile Feature - Chat]] · [[gma-web Feature - Chat]]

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

The protocol is shared by the server and every client. It has its own note: [[GMA - Chat End-to-End Encryption]].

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

## Mobile app

The `gma-mobile` side of this module is in [[gma-mobile Feature - Chat]].

## Status and gaps

Implemented on API and mobile; web is a companion client, covered in [[gma-web Feature - Chat]]. Timeline:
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
  `docs/e2ee/README.md` and `docs/12-chat-e2ee.md` (neither exists), and the mobile doc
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

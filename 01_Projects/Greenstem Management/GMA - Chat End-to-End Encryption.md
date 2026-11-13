---
created: 2026-11-12
tags: [gma, chat, security]
---

# GMA - Chat End-to-End Encryption

The chat encryption protocol of [[Greenstem Management]]. It spans every repo: the API is a blind relay, and the mobile and web clients do the cryptography. The chat module itself is in [[gma-api Module - Chat]] and [[gma-mobile Feature - Chat]].

Related: [[Greenstem Management]] · [[gma-api Module - Chat]] · [[gma-mobile Feature - Chat]] · [[gma-api - Auth and Security]] · [[GMA - Decisions]]

Last checked against source: 2026-11-12

## Key model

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

## What the server can and cannot see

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

## Multi-device model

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

## Known weaknesses (documented)

1. **Trust on first use, no verification UI** (the main gap). Clients never block on a changed identity
   key and there is no safety-number screen; the server does not verify pre-key signatures. Since the
   server also controls the roster, a compromised server could add a "ghost device" and get Sender Keys.
2. **Metadata exposure** as in the table above; **pre-key drain** (no rate limiting on bundle requests).
3. **Soft revocation**: peers stop encrypting to a revoked device only after refreshing the roster.
4. **Backup strength equals passphrase strength**; the backup includes the local database root key.
5. **Device theft** relies on the OS keychain; no remote wipe.
6. **Rollback risk**: the E2EE migration's `Down()` restores plaintext columns, so pre-E2EE database
   backups are sensitive.

## Source docs

Listed in [[gma-api Module - Chat]] and [[gma-mobile Feature - Chat]].

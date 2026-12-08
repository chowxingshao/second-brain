---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Chat

The `gma-web` side of the Chat module: staff message each other in groups and direct conversations from the employee workspace, with every message end-to-end encrypted in the browser, which acts as a companion of the user's phone. The pinned "GMA" bot conversation also lives here and shows the user's notifications. What the module does, its business rules, endpoints and data are in [[gma-api Module - Chat]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Chat]] · [[gma-mobile Feature - Chat]] · [[GMA - Chat End-to-End Encryption]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-api Module - Media]] · [[gma-api Module - Notifications]] · [[gma-api Module - Identity]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/chat/` (`api.ts`, `components/`, `crypto/`, `stream/`, `decrypt.ts`, `gma-bot.tsx`) and `src/features/gif/api.ts`. `features/media` is not folded here: chat only borrows its `mediaContentUrl()` helper.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/chat`, `/chat/[groupId]` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; the Chat item is in `EMPLOYEE_NAV_ITEMS` for everyone |
| `/admin/chat`, `/admin/chat/[groupId]` | Nobody; route files exist but never render | `AdminGate` sends non-managers to `/dashboard` and managers to `/chat` (`isAdminChatPath`). Chat is not in `ADMIN_NAV` |

- Nothing in `features/chat` reads the platform role. The only in-chat gate is the group's own role: `GroupInfoDialog` shows rename, photo, add, remove and delete only when `myRole === 'Owner'`; everyone sees Leave. The API enforces the real rules.
- Message actions: edit only on your own text-only messages; delete only on your own (`MessageBubble`: `canEdit`, `canDelete`).
- The whole surface sits behind `ChatCompanionGate` (see [[#End-to-end encryption in the browser]]). That gate depends on this browser's device state, not on role.

### Screens and components

- **Frame**: both `chat/layout.tsx` files render `ChatLayoutShell`: `ConversationList` on the left (`lg:w-80`), the thread on the right. Below `lg` only one pane shows, chosen by `useSelectedLayoutSegment()`. `/chat` shows `ChatPlaceholder`.
- **Switching conversations**: `[groupId]/page.tsx` wraps the thread in `<ViewTransition key={groupId} name="gma-chat-thread">`, and `PageTransition` treats `/chat/*` as one surface, so only the thread cross-fades.
- **`ConversationList`**:
  - Pinned GMA bot row first, then groups and DMs.
  - Search filters by conversation **name** only, because the server cannot search encrypted content.
  - Right-click menu: pin or unpin, mute or unmute (always indefinite; the hook accepts `until` but no UI passes it), "Clear for you" behind a `window.confirm`.
  - "+" menu: `NewDirectDialog` (get-or-create a DM) and `GroupCreateDialog` (name, description, members).
  - An "@" badge appears when an unread row's cached preview contains `@<my display name>`.
  - The shield button opens `ChatEncryptionDialog`.
- **`ChatThreadScreen`**: on open it sets the active group, zeroes the unread count, posts `read`, and starts presence. The reserved id `gma-bot` renders `GmaBotScreen` instead.
- **`MessageThread`**:
  - Header: a group opens `GroupInfoDialog`; a DM opens a person peek ([[gma-web Feature - People]]).
  - `PinnedBar` shows the count and jumps to the newest pin. `E2eeBar` shows only while keys are being set up or have failed.
  - Day dividers, a "New messages" divider latched from the unread count on open, and a jump-to-latest button with a count of arrivals.
  - Each message shows the avatars of members whose read mark is on it (five, then "+N"). Ticks are worked out in the browser from the other members' read and delivered marks.
  - Six quick reactions plus `EmojiPicker`. Action menu: Reply, Forward, Pin, Copy, Edit, Delete.
  - Inline `**bold**`, `~~strike~~`, `*italic*`/`_italic_` and links; incoming messages that @mention you are highlighted; emoji-only messages render large.
  - A run of messages this browser cannot decrypt collapses into one chip, "Messages here aren't available on this device".
- **`MessageComposer`**:
  - Auto-grow textarea, emoji picker, GIF picker, pasted images, @mention autocomplete from the member list, and a reply bar.
  - With `prefs.enterToSend` on, Enter sends; with it off, Ctrl+Enter or ⌘+Enter sends.
  - Typing signal at most once every 2.5 s. Send is disabled until the E2EE status is `ready`.
- **`ForwardDialog`**: multiple targets, existing chats or people. A person target is resolved with `POST /chat/direct/{id}` first. Attachments are downloaded, decrypted and re-encrypted for each destination, because each conversation has its own Sender Key.
- **GIFs** (`features/gif`): `useGifSearch` calls `GET /gif?q=` (empty query means trending; 350 ms debounce, 5-minute `staleTime`). The chosen GIF is fetched through `/api/proxy/gif/download?url=` and added as a pending file, so it is sent as an ordinary encrypted attachment.
- **Reused elsewhere**: `GifPicker` in ticket comments; `MemberPicker` (over `useAllUsers()`, `GET /users?status=Active`) in the event and reminder dialogs.
- **Look**: own bubble colour, text size and wallpaper come from preferences as CSS variables (`--chat-wallpaper`, `--chat-font-size`), set on `/settings` ([[gma-web Feature - Profile]], [[gma-web - UI and Theme#Per-user appearance]]).
- **Tour**: `web.chat.encryption.v4` points at the shield button and the link gate ([[gma-web Feature - Walkthrough]]).

### Data hooks and query keys

All in `src/features/chat/api.ts`. Keys: `['chat','groups']`, `['chat','group',id]`, `['chat','messages',id]`, `['chat','pinned',id]`.

| Hook | Notes |
| --- | --- |
| `useGroups`, `useChatUnreadTotal` | One key, polled every 30 s as the SSE fallback. `ChatNavBadge` uses the total, so this query runs on every page. Each fetch acks `delivered` and fills previews from the local plaintext cache (`hydratePreviews`) |
| `useGroup(id)` | Detail and members with read and delivered marks |
| `useMessages(id)` | Infinite, cursor pages newest first. Each page is decrypted one message at a time before caching. `refetchOnWindowFocus: false` |
| `useSendMessage(id)` | Encrypts, then multipart `POST`. Optimistic bubble whose `clientId` doubles as `clientMessageId`; local `blob:` previews for files |
| `useEditMessage`, `useDeleteMessage` | Edit re-encrypts with the existing Sender Key; delete is optimistic and drops the cached plaintext |
| `usePinnedMessages`, `usePinMessage`, `usePinGroup`, `useMuteGroup`, `useReactToMessage`, `useMarkRead` | Optimistic cache patches |
| `useClearConversation` | Posts `clear`, forgets every cached plaintext of the loaded thread, drops its messages query |
| `useCreateGroup`, `useStartDirect`, `useUpdateGroup`, `useUpdateGroupIcon`, `useAddMembers`, `useRemoveMember`, `useDeleteGroup` | Invalidate the groups list, plus the group detail where one exists |
| `useSendTyping` | Fire and forget |

Calls outside hooks:

- `stream/delivery.ts`: `POST /chat/delivered`, batched every 750 ms, latest id per group, at most 100 items per call, never re-sending an acked id.
- `stream/presence.ts`: `POST /chat/presence` with `{ groupId }` while a thread is open and the tab visible, refreshed every 30 s, `{ groupId: null }` on hide or leave.
- `decrypt.ts`: rewrites attachment URLs to `/api/proxy/media/{id}/content` ([[gma-api Module - Media]]).

### Realtime and push

`ChatStreamProvider` is mounted in `AppShell`, so one `EventSource('/api/proxy/chat/stream')` runs on every signed-in page. Frames are decrypted before they touch the cache.

| Event | Web action |
| --- | --- |
| `message.created` | Own echo: merged into the optimistic bubble (it never decrypts; local plaintext is kept). Others: upserted, `delivered` acked; if the thread is open and visible, marked read, else unread +1 |
| `message.edited` | Decrypted when the sender is known this session, else only flagged edited |
| `message.deleted` | Tombstone plus cached plaintext dropped |
| `message.pinned`, `message.reaction` | Patched; a pin also invalidates the pinned list |
| `read`, `delivered` | Member marks patched (drives "seen by" and ticks) |
| `typing` | Module-level store, entries expire after 4 s |
| `membership.changed` | Invalidate; if someone was removed, rotate our Sender Key; if it was me in the open thread, go back to `/chat` |
| `group.updated`, `group.deleted` | Invalidate; a deleted open group sends you back |
| `device-deactivated`, `device-revoked` | Forwarded to `ChatE2eeProvider` |

- On every connect: invalidate groups and drain pending key deliveries. On a reconnect, the open thread runs `catchUpThread`, which merges the newest page, or refetches the thread when nothing overlaps.
- Reconnect is the browser's built-in `EventSource` retry; there is no custom backoff.
- Push ([[gma-web Feature - Notifications]]): `use-push.ts` drops the foreground toast for the group being viewed.
- The service worker shows the content-free notification, then asks an open tab over a `MessageChannel` (`GMA_DECRYPT_CHAT`, 3-second timeout). `stream/push-decrypt.ts` decrypts the message through the page's own orchestrator and replies "Sender: text". With no tab open, the generic text stands.

### End-to-end encryption in the browser

The protocol is in [[GMA - Chat End-to-End Encryption]]; the repo's own write-up is `docs/05-chat-e2ee.md`. What is specific to the web:

- **Lazy and client-only.** `chatCrypto()` dynamic-imports the orchestrator, which pulls in the emscripten curve25519 build. Previews read `crypto/plaintext-cache.ts` directly so the sidebar badge never loads libsignal.
- **Sender Keys are home-made.** `@privacyresearch/libsignal-protocol-typescript` covers only pairwise X3DH and Double Ratchet. `sender-key-*.ts` and `group-cipher.ts` reimplement the group half against libsignal-java's wire format.
- **Contracts with gma-mobile**: the FNV-1a device-id codec (`device-id.ts`), the plaintext envelope (`envelope.ts`) and the link QR payload (`linkQrPayload`). `npm run verify:e2ee` self-checks them but does not test against the Flutter app.
- **Registration** (`ChatE2eeProvider` in `AppShell`, `DeviceIdentityService`):
  - Registers the browser as platform `Web` on sign-in.
  - 100 one-time pre-keys, topped up when fewer than 20 remain; the signed pre-key rotates every 7 days.
  - Drains key deliveries and any pending history transfer on start.
- **At rest**:
  - IndexedDB database `gma-chat-crypto`. Every secret is sealed with AES-256-GCM under a non-extractable root `CryptoKey`.
  - Decrypted plaintexts are cached by message id, because your own messages never decrypt and anyone else's decrypt only once.
  - Keys are stamped with the owning user id; a different account signing in on the same browser wipes them.
- **`ChatCompanionGate`**, in order:
  1. Setup error: retry button.
  2. Not ready: "Setting up encrypted messaging…".
  3. Linked but dormant: "Chat is active in another browser" with **Use chat here** (`POST /chat/devices/{id}/activate`).
  4. Otherwise: the link gate with a QR code.
- **Linking** (`LinkFlow.tsx`, `device-link.ts`):
  - `POST /chat/devices/{id}/link-request`, then a QR of `{ v: 1, kind: 'chat-link', linkId, code, deviceId }` that the phone scans.
  - Polls `GET /chat/link-requests/{id}` every 2 s and stops at 5 minutes.
  - On `Approved`: stores a local `companionLinked` flag (no server query for it exists), activates this browser at once, then looks for history up to 30 times (about a minute) and clears the query cache after an import.
  - A browser without `CompressionStream` is warned that it cannot receive history.
- **Revocation**: any `Chat.DeviceNotRegistered` (through `onApiError`), a `device-revoked` frame for this device, or this device missing from `GET /chat/devices` all trigger a reset. The browser lists its devices every 30 s, and again on focus or visibility change, while it is linked. The reset wipes keys and the link flag, re-registers a fresh device and shows the QR again. `device-deactivated` only flips the gate to standing by; keys stay.
- **`ChatEncryptionDialog`** (shield button): status, own devices (phone or browser, active or standing by, last seen), **Re-link this browser**, **Use chat here** when dormant, and **Unlink this browser** (revoke, wipe, re-register).
- **Sign-out** (`signOut()` in `app-shell.tsx`): calls `POST /chat/devices/{id}/revoke` and `resetChatCrypto()` but keeps the keys and the local link flag on disk. See Open questions.
- **Not on web**: approving links, uploading history, QR phone moves and passphrase backup are phone-only; `key-directory-api.ts` has no wrappers for them.

### GMA bot

- `gma-bot.tsx` and `GmaBotScreen` make the notifications feed (`useNotifications`) look like a pinned conversation. They show no `chat.*` or `moment.*` items, and only the items for the current workspace.
- Opening the bot marks the shown items read one by one (`POST /notifications/{id}/read`). It also offers quick links to Leave, Attendance, Forms and Announcements.

### Gotchas

- **The admin branches are dead code.** `useChatBasePath`, the stream's `chatBase()`, `PageTransition`'s `/admin/chat` prefix and the bot's admin workspace all handle `/admin/chat`, which `AdminGate` never renders. Managers therefore never see admin-only notifications in the bot.
- **The bot sits behind the companion gate.** A user who cannot link a phone cannot see their notifications in chat either.
- **"Admin" badge means group owner.** `GroupInfoDialog` labels `Owner` members "Admin", which is easy to confuse with the platform role.
- **Retry is narrower than on mobile.** Only text-only failed messages offer retry, and the retry re-encrypts, whereas mobile re-posts the cached ciphertext. The retry also omits `replyPreview`, so a retried reply loses its quoted text inside the envelope.
- **Delete has no confirmation and no rollback.** A failed `DELETE` leaves the message looking deleted until a reload.
- **Mentions are client-side text.** The "@" badge and highlight only match `@Full Name` in text this browser has decrypted.
- **`hash-wasm` is unused.** It is in `package.json` and `docs/05-chat-e2ee.md` lists it for the backup KDF, but nothing in `src/` imports it since the web backup was removed.
- **Repo docs drift.** `docs/04-chat.md` still says `/admin/chat` renders the same UI inside the admin shell. `DeviceLinkDialogs.tsx` still describes a Settings card, but nothing chat-related is on Settings now.

## Open questions

- **Possible issue:** Sign-out revokes this browser's chat device but keeps the keys and the local `companionLinked` flag, expecting that "signing back in re-registers the same device", which keeps it linked (comments in `orchestrator.ts`, `app-shell.tsx` and `docs/05-chat-e2ee.md`). [[GMA - Chat End-to-End Encryption]] says revoking a device denies its approved link, and that a companion without an approved link is excluded from every roster. If both hold, after sign-out and sign-in the gate opens chat, but the browser gets no new Sender Keys. Others' new messages then show as unreadable, and nothing on the web detects it, because the device is back in `GET /chat/devices`. Confirm with a sign-out and sign-in test.
- **Possible issue:** [[gma-api Module - Chat]] caps a message at 10 attachments. `MessageComposer` puts no limit on files, and a failed message with attachments offers no retry, so an 11-file send fails with nothing for the user to do but resend by hand.
- [[gma-api Module - Chat]] says neither a `deny` route nor an approver list exists. `key-directory-api.ts` still names `.../deny` among the phone-only endpoints, and `LinkFlow` handles a `Denied` status. Per [[GMA - Chat End-to-End Encryption]], a link becomes `Denied` only when an approved device is revoked, so the web's `Denied` branch for a pending request looks unreachable.
- [[gma-api Module - Chat]] and [[gma-mobile Feature - Chat]] both say under Status and gaps that web is a companion client "out of scope for this vault". This note now covers it; both lines are stale.
- [[gma-web - Auth and Session#Sign-out]] lists four sign-out steps. The code also revokes the chat device and resets the crypto layer between `unregisterPush()` and the BFF logout. [[gma-web - Architecture]] lists `hash-wasm` under chat crypto, which `src/` never imports. Both topic notes were left unchanged here.

## Source docs

- [src/features/chat/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/api.ts) - wire types, hooks, query keys, cache patches
- [src/features/chat/stream/chat-stream-provider.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/stream/chat-stream-provider.tsx) - SSE dispatch
- [src/features/chat/stream/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/features/chat/stream) - delivered acks, presence, typing, push decryption
- [src/features/chat/crypto/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/features/chat/crypto) - E2EE: [e2ee-provider.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/crypto/e2ee-provider.tsx), [orchestrator.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/crypto/orchestrator.ts), [device-link.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/crypto/device-link.ts), [key-directory-api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/crypto/key-directory-api.ts)
- [src/features/chat/components/ChatCompanionGate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/components/ChatCompanionGate.tsx) and [LinkFlow.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/components/LinkFlow.tsx) - companion gate and QR linking
- [src/features/chat/components/MessageThread.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/components/MessageThread.tsx), [ConversationList.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/components/ConversationList.tsx), [MessageComposer.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/components/MessageComposer.tsx) - main screens
- [src/features/chat/gma-bot.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/chat/gma-bot.tsx) - GMA bot
- [src/features/gif/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/gif/api.ts) - GIF search and download
- [src/app/(app)/chat/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/app/%28app%29/chat) and [src/app/admin/chat/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/app/admin/chat) - route files
- [src/components/layout/admin-gate.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/admin-gate.tsx) - `/admin/chat*` redirect
- [public/firebase-messaging-sw.js](https://github.com/greenstem-web/gma-web/blob/22dbccf/public/firebase-messaging-sw.js) - chat push decryption request
- [docs/04-chat.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/docs/04-chat.md) and [docs/05-chat-e2ee.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/docs/05-chat-e2ee.md) - the repo's chat and E2EE docs (partly stale, see Gotchas)

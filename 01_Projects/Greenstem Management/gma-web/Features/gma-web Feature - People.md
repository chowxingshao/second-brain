---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - People

The web-only colleague view: click a name anywhere in the app and a small profile peek opens; from there a full page at `/people/{userId}` shows who the person is, how to reach them, their open tickets and their moments. It has no backend module and no mobile counterpart. It reads colleagues through the user directory in [[gma-api Module - Identity]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Identity]] · [[gma-web Feature - Identity]] · [[gma-web Feature - Profile]] · [[gma-web Feature - Chat]] · [[gma-web Feature - Moments]] · [[gma-web Feature - Tickets]] · [[gma-web - Architecture]] · [[gma-web - UI and Theme]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/people/` (`api.ts`, `person-link.tsx`, `profile-peek.tsx`) and the page `src/app/(app)/people/[userId]/page.tsx`. [[gma-mobile Feature - Identity]] and [[gma-mobile Feature - Profile]] have no equivalent: the phone shows a colleague only inside other screens.

### Route and who can open it

| Route | Who | Guard |
| --- | --- | --- |
| `/people/[userId]` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; the page is not in any nav list |

What a viewer sees is decided by the API, not the page. `GET /users` redacts NRIC, TIN, EPF and birthday for non-managers, and the page shows none of them anyway. It shows name, role badge, email, phone, department and office.

### Data: composed from existing endpoints

| Section | Endpoint |
| --- | --- |
| Identity card | `GET /users?status=Active`, see below |
| Open work | `GET /tickets/general?assigneeUserId=` through `useGeneralTickets`, resolved tickets filtered out, first 8 |
| Moments | `GET /moments?authorId=` through `useMoments`, first 8, cover thumbnail or caption |
| Message | `POST /chat/direct/{userId}` (idempotent), then `/chat/{groupId}` |

- **There is no read-one-user endpoint.** `usePerson(userId)` loads the active directory with `useUsers({ status: 'Active' })` plus `useLoadAll` and picks the row out. It shares the cache key with other `useUsers` callers, so it usually resolves without a request. "Still draining" counts as pending so "no such colleague" never flashes early.
- **Active only.** A disabled or invited account resolves to "No such colleague" on the page and "This account is no longer active" in the peek.
- `useColleagues` (everyone except one person) exists but nothing calls it.
- Ticket and moment data are the other notes' concern: [[gma-web Feature - Tickets]], [[gma-web Feature - Moments]].

### `PersonLink` and the peek

`person-link.tsx` is the one component for "a name that can be clicked", used in roughly 30 files (chat, tickets, leave, attendance, events, the Users table and more). `PersonAvatarLink` is the avatar-only form.

- **No id, no link.** A name with no `userId` renders as plain text.
- **Own name goes to `/profile`**, and the peek offers "Edit your profile" instead of Message ([[gma-web Feature - Profile]]).
- **The link is a real `<a href="/people/{id}">`.** Only an unmodified left click is intercepted to open the peek; Cmd, Ctrl, Shift, Alt and middle clicks open the full page. The click also stops propagating, so a link inside a clickable row or card does not trigger the host.
- **`onNavigate`** fires when the peek navigates away (to a chat or the full page), so a host dialog can close then, not when the peek opens.

`profile-peek.tsx` (`usePersonPeek`, `ProfilePeekCard`):

- Contents: avatar, name, department and office, a role badge **only for Admin and Super-Admin** (`isManager`), email and phone as `mailto:` and `tel:` rows, then **Message** and **Full profile**.
- The name and avatar paint from what the caller already has; only the details wait on the directory.
- Desktop: a 320 px glass card in a portal, fixed-positioned beside the trigger, flipped above when there is no room, tracking scroll and resize, closed when the anchor leaves the viewport. Below 640 px it becomes a bottom sheet with a backdrop and locked body scroll.
- Escape closes only the peek, not a host dialog under it (capture-phase handler). Clicking dead space dismisses it and swallows that click; clicking a real control passes through. Tab cycles inside the card.
- The avatar shares a `ViewTransition` name (`gma-person-{id}`, share `gma-morph`) with the big avatar on the full page, so "Full profile" morphs one avatar. See [[gma-web - UI and Theme]].

### Page

- Header back link falls back to `/chat`; real history is what normally returns you.
- Identity card, **Message** (hidden on your own page), **Open work**, **Moments** with a link to `/moments`.
- A failed Message call shows an error alert. Errors loading the directory show an alert; a miss shows the empty state with "Back to Chat".
- Walkthrough: tour `web.people.v2` targets `person-identity` and `person-page` ([[gma-web Feature - Walkthrough]]).

## Open questions

- None against [[gma-api Module - Identity]]. It names colleague profiles as a reason \`GET /users\` has no admin policy and says the same fields are redacted. The \`assigneeUserId\` filter on general tickets and the \`authorId\` filter on moments both exist in gma-api.
- No gma-mobile note exists for this feature, so there is nothing to compare.

## Source docs

- [src/features/people/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/people/api.ts) - `usePerson`, `useStartDirectChat`, unused `useColleagues`
- [src/features/people/person-link.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/people/person-link.tsx) - `PersonLink`, `PersonAvatarLink`
- [src/features/people/profile-peek.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/people/profile-peek.tsx) - peek card and sheet
- [src/app/(app)/people/[userId]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/people/%5BuserId%5D/page.tsx) - the full page
- [src/features/walkthrough/tours/people.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/walkthrough/tours/people.ts) - the page tour

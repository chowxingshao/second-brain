---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Handbook

The `gma-web` side of the Handbook module: staff browse the company handbook by category, search it and read articles written in Markdown, and Admins and Super-Admins manage categories (create, edit, reorder, delete) and write articles with attachments. What the module does, its business rules, endpoints and data are in [[gma-api Module - Handbook]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Handbook]] · [[gma-mobile Feature - Handbook]] · [[gma-api Module - Dashboard]] · [[gma-api Module - Media]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-web Feature - Notifications]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/handbook/` (`api.ts`, `markdown.tsx`) and the pages under `(app)/handbook` and `admin/handbook`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/handbook`, `/handbook/[contentId]` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Handbook is in `EMPLOYEE_NAV_ITEMS` |
| `/admin/handbook`, `/admin/handbook/[categoryId]`, `/admin/handbook/[categoryId]/[contentId]` | Admin, Super-Admin | `AdminGate`. `ADMIN_NAV` has `/admin/handbook` with `minRole: 'Admin'`, and `adminRouteMinRole` matches the longest href, so the nested routes inherit it |

- The API's write policy is `Handbook.Manage` (Admin and Super-Admin), so the gate and the API agree.
- Nothing in the feature reads the role. Whether drafts show is decided by the server (see Gotchas).

### Reader (`/handbook`, `/handbook/[contentId]`)

- **`/handbook`**: `useHandbookTree()` loads the whole handbook in one call (`GET /handbook/tree`). Categories appear as cards in a one, two or three column grid, each listing its articles with an unread dot, a paperclip when it has attachments and a body excerpt (Markdown punctuation stripped).
- **Search is local**: a case-insensitive match on title and body across the loaded tree. Categories with no match disappear.
- **Header**: "N articles in M categories", a spinner while the tree revalidates, and an "N unread" badge from `useHandbookUnreadCount()`.
- **`/handbook/[contentId]`**:
  - `useContent(id)` loads the article, `useCategories()` supplies the category badge.
  - The author byline (`PersonLink`) appears when the API resolved one, else only "Published {date}".
  - The body goes through the in-house `Markdown` component. Attachments are cards: images show a thumbnail, other files a download icon, all opening in a new tab through `resolveMediaUrl`.
  - On load, if `isRead` is false, it calls `POST /handbook/contents/{id}/read` once per article id.
- **Freshness**: the reader hooks set `staleTime: 0` and `refetchOnMount: 'always'` (`READER_FRESHNESS`), so every visit refetches. The unread count also refetches on window focus; it is the one value another person can change while the page is open.

### Markdown (`markdown.tsx`)

A small parser written for this repo, not a library. Used by the reader and the editor's live preview.

- Blocks: fenced code, headings 1 to 6, horizontal rules, block quotes, bullet lists (`-` or `*`) and numbered lists, paragraphs (single newlines become line breaks).
- Inline: `` `code` ``, `**bold**`, `*italic*` or `_italic_`, and `[text](url)`.
- Links open in a new tab and only `http(s):`, `mailto:` or a path starting with `/` keep their target; anything else becomes `#`.
- Not supported: images, tables, nested lists, strikethrough. Raw HTML is shown as text, never rendered.
- An empty source renders "Nothing to preview yet."

### Admin (`/admin/handbook/…`)

- **Categories** (`/admin/handbook`): two stat tiles (categories, articles), then a list sorted by `sortOrder`. Reorder by drag and drop or the up and down arrows; each move sends the full ordered id list through `useReorderCategories` (`PUT /handbook/categories/reorder`). **New category** and **Edit** open `CategoryDialog` (name, description, sort order as a free number, "lower numbers appear first"). Delete asks first and says how many articles go with it. Clicking a row opens its articles.
- **Articles** (`/admin/handbook/[categoryId]`): search (350 ms), cursor pages, **New article**, per-row edit and delete (confirmation). Rows show the title, a paperclip and the created date, not read state.
- **Editor** (`/admin/handbook/[categoryId]/[contentId]`, where `contentId` is `new` to create): title (max 256), a Markdown textarea with a live preview beside it from `lg` (Write and Preview tabs below), existing attachments with a remove toggle (sent as `removeMediaIds`), new files, and the author shown when editing. Valid means a non-empty title and body; files are optional. Saving returns to the category list. There is no category picker, so an article cannot move to another category.

### Data hooks and query keys

All in `api.ts`. Most mutations invalidate the whole `['handbook']` prefix.

| Hook | Key | Call |
| --- | --- | --- |
| `useCategories` | `['handbook','categories']` | `GET /handbook/categories` (with `contentCount`, `unreadCount`) |
| `useCreateCategory`, `useUpdateCategory`, `useDeleteCategory`, `useReorderCategories` | invalidate prefix | `POST`, `PUT`, `DELETE /handbook/categories[/{id}]`, `PUT /handbook/categories/reorder` |
| `useCategoryContents(id, search)` | `['handbook','contents',id,search]` | `GET /handbook/categories/{id}/contents`, cursor pages |
| `useCreateContent(categoryId)` | invalidate prefix | `POST /handbook/categories/{id}/contents`, multipart `title`, `body`, `files` |
| `useContent(id)` | `['handbook','content',id]` | `GET /handbook/contents/{id}`; disabled for `new` |
| `useUpdateContent`, `useDeleteContent` | invalidate prefix | `PUT /handbook/contents/{id}` multipart, `DELETE` |
| `useHandbookTree` | `['handbook','tree']` | `GET /handbook/tree` |
| `useHandbookUnreadCount` | `['handbook','unread-count']` | `GET /handbook/unread-count` |
| `useMarkContentRead` | invalidate prefix | `POST /handbook/contents/{id}/read`; the prefix includes the article's own query, so the reader does not re-post the receipt on reopen |

### Gotchas

- **Drafts: the web can neither make nor hide one.** Create sends no `isPublished` (the API default is true). Update always sends `isPublished=true`, so saving a draft written elsewhere publishes it. The reader never checks `isPublished`; [[gma-api Module - Handbook]] says `/tree` includes drafts for managers, so an Admin browsing `/handbook` can see a draft that staff cannot.
- **Reorder does not roll back.** `useReorderCategories` invalidates only on success. If the call fails, an alert shows and the list keeps the new order until a refetch.
- **Sort order drives mobile Home.** The Dashboard Home section shows categories whose `sortOrder` is exactly 0 or 1 ([[gma-api Module - Dashboard]]). The web page says nothing of this, and reordering rewrites `sortOrder` to the list position, so whichever two categories end up first land on phones' Home.
- **Links from notifications** land on the list, not the article. See Open questions.

## Open questions

- **Possible issue:** editing on web forces `isPublished=true` and the editor has no draft toggle, while [[gma-api Module - Handbook]] and [[gma-mobile Feature - Handbook]] treat drafts as a real state hidden from staff. Confirm whether any client creates drafts; if one does, web edits will publish them unintentionally.
- **Possible issue:** `handbook.content` notifications carry `/handbook/contents/{id}` ([[gma-api Module - Handbook]]). `resolveDeepLink` in the app and `mapDeepLink` in the service worker collapse every path with a second segment to `/handbook`. A tap on a new-article notification therefore opens the list, not the article, and so would even the page-shaped `/handbook/{id}`, although `/handbook/[contentId]` is a real route. Map the id through, or have the API emit a form the web can read ([[gma-web Feature - Notifications]]).
- [[gma-api Module - Handbook]] calls the article body "rich text". The web stores and renders a Markdown subset (see above) and its editor hint says Markdown. [[gma-mobile Feature - Handbook]] does not say how the phone renders it; if the phone shows the raw text, Markdown written on web will not look the same there.
- [[gma-mobile Feature - Handbook]] says the backend needs at least one attachment on create. The web editor creates articles with none (title and body are the only requirements), which agrees with the API note's reading of the validator. Not run.
- [[gma-mobile Feature - Handbook]] says reorder is `POST /handbook/categories/reorder`. The web uses `PUT`, matching [[gma-api Module - Handbook]].

## Source docs

- [src/features/handbook/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/handbook/api.ts) - types, hooks, freshness rules
- [src/features/handbook/markdown.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/handbook/markdown.tsx) - Markdown renderer
- [src/app/(app)/handbook/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/handbook/page.tsx) and [[contentId]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/handbook/%5BcontentId%5D/page.tsx) - reader list and article
- [src/app/admin/handbook/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/handbook/page.tsx) - category management
- [src/app/admin/handbook/[categoryId]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/handbook/%5BcategoryId%5D/page.tsx) - category article list
- [src/app/admin/handbook/[categoryId]/[contentId]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/handbook/%5BcategoryId%5D/%5BcontentId%5D/page.tsx) - article editor
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - Admin `minRole`

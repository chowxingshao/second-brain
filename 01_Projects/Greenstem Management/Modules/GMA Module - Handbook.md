---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Handbook

The employee handbook: articles grouped into categories, each article a rich-text body with optional
attachments, plus per-user read tracking. Every signed-in employee reads it; Admins and Super-Admins
write it.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Media]] · [[GMA Module - Notifications]] · [[GMA Module - Dashboard]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who |
| --- | --- |
| List categories with content and unread counts | Any user |
| Browse a category's articles (cursor paged, with `isRead`) | Any user |
| Load the whole handbook in one call (`/tree`) | Any user (managers also see drafts) |
| Read an article with its attachments | Any user (drafts only for managers) |
| Mark an article read | Any user |
| Global unread count (badge) | Any user |
| Create, update, delete a category | Admin, Super-Admin |
| Reorder categories (drag and drop) | Admin, Super-Admin |
| Create an article with files in one request | Admin, Super-Admin |
| Update an article's text, add files, detach files | Admin, Super-Admin |
| Delete an article | Admin, Super-Admin |

## Domain rules

- Plain CRUD module, no state machine.
- An article has `IsPublished`. Drafts are hidden from ordinary users everywhere: category counts,
  category article lists, unread counts and the tree all filter on published. `GetContent` returns
  `404` for a draft unless the caller is Admin or Super-Admin.
- Unread = a published article with no `content_reads` row for the caller. Reading is never automatic:
  the client must call `POST /contents/{id}/read`, which is idempotent.
- Category `SortOrder` drives display order. Reorder takes the full ordered id list and sets each
  category's `SortOrder` to its position; a stale list (unknown id) fails with
  `Handbook.CategoryNotFound`.
- Deleting a category deletes its articles, media links and read rows, and removes the media files
  through the Media port so nothing is orphaned.
- Article title: required, at most 256 characters. Body: required.
- Attachments upload in the same multipart request as the write, into the media folder
  `handbook/{categoryId}`. Media category `HandbookContent`; video is accepted.
- `AuthorId` is stamped from the current user on create (added 2026-07-22; legacy rows were
  back-filled at startup from the audit stamp). Author name, avatar and department are resolved at
  read time through the shared user directory.
- Creating a published article broadcasts a `handbook.content` notification to everyone (best effort,
  deep link `/handbook/contents/{id}`).
- Dashboard section: categories whose `SortOrder` is exactly 0 or 1 appear on Home through the
  `IHandbookSectionReader` port. Drafts never appear there, whatever the role.

## API

Base route: `/api/v1/handbook`. Reads need authentication; writes need policy `Handbook.Manage`
(Admin or Super-Admin).

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/categories` | Any user | Categories with `contentCount` and per-caller `unreadCount` |
| POST | `/categories` | Manage | Create (`name`, `description?`, `sortOrder?`); `409 Handbook.CategoryExists` on duplicate |
| PUT | `/categories/{id}` | Manage | Rename, describe, set sort order |
| DELETE | `/categories/{id}` | Manage | Delete with all its content |
| PUT | `/categories/reorder` | Manage | Body `{ categoryIds: [...] }` in display order |
| GET | `/categories/{categoryId}/contents` | Any user | Cursor page of `{ id, title, isRead, hasAttachments, createdOn }` |
| POST | `/categories/{categoryId}/contents` | Manage | Multipart: `title`, `body`, `isPublished?` (default true), repeated `files` |
| GET | `/tree` | Any user | Every category with its full articles inlined |
| GET | `/contents/{id}` | Any user | Full article: body, attachments, author, `authorDepartmentName` |
| PUT | `/contents/{id}` | Manage | Multipart: `title`, `body`, `isPublished`, `removeMediaIds` (CSV), new `files` |
| DELETE | `/contents/{id}` | Manage | Delete an article |
| POST | `/contents/{id}/read` | Any user | Mark read, idempotent |
| GET | `/unread-count` | Any user | `{ count }` across all published content |

The Dashboard also serves `GET /api/v1/dashboard/handbook` (the Home section, published content only).

## Data

Schema `handbook`.

| Table | Entity | Notable fields |
| --- | --- | --- |
| `categories` | `HandbookCategory` | `Name`, `Description`, `SortOrder` |
| `contents` | `HandbookContent` | `CategoryId`, `Title`, `Body`, `IsPublished`, `AuthorId` |
| `content_media` | `HandbookContentMedia` | `ContentId`, `MediaId`, `SortOrder` |
| `content_reads` | `HandbookContentRead` | Composite key `UserId + ContentId`, `ReadOn` |

File bytes live in the Media module, never in this schema.

## Mobile

Slice `lib/features/handbook`.

- Screens: `HandbookCategoriesScreen` (swipeable category card stack), `HandbookCategoryContentScreen`
  (a category's article feed), `HandbookCategoryFormScreen` and `HandbookContentFormScreen` (admin
  create and edit).
- Controllers: `HandbookTreeController` (whole handbook in one call, backs the card stacks),
  `HandbookCategoriesController`, `HandbookContentsController(categoryId)` (cursor paging with
  `loadMore`), `handbookContent(id)`, `handbookUnreadCount` (swallows errors to 0 because it only
  feeds a badge).
- The detail screen calls `markContentRead` explicitly. A list built from an old provider snapshot
  can still show an article as unread until it is refetched.
- Article create and update are multipart; update sends `removeMediaIds` to detach files.
- `Routes.handbookArticle` (`/handbook/article?categoryId=&contentId=`) loads the tree and opens the
  reader at that article. Home's handbook carousel uses it.
- The app drawer shows the unread badge from `handbookUnreadCount`.
- Role gating: authoring controls appear only for `Role.canManageHandbook` (Admin or Super-Admin).
  The handbook itself is visible to everyone.
- No offline cache documented.

## Status and gaps

- Implemented on both API and mobile.
- 2026-07-22: category reorder endpoint and `AuthorId` on content.
- 2026-09-04: article detail gained `authorDepartmentName`.
- 2026-11-06: Home handbook section (`/dashboard/handbook`) for categories with sort order 0 or 1.
- Known gap: read state in a cached list goes stale after reading an article.

## Open questions

- `04-modules.md` and `05-api-reference.md` list `AddContentMedia` / `RemoveContentMedia` slices and
  the routes `POST /contents/{id}/media` and `DELETE /contents/{id}/media/{mediaId}`. No such files
  or routes exist in source; attachments are added and removed through the multipart `PUT
  /contents/{id}`. The docs also describe that `PUT` as text-only JSON, which is stale.
- Neither backend doc lists `GET /tree` or `PUT /categories/reorder`; both exist in source.
- The mobile feature doc says the backend requires at least one attachment on create. The
  `CreateContent` validator only requires title and body, so files look optional. Unconfirmed.
- The mobile feature doc says reorder is `POST /handbook/categories/reorder`. Backend and the mobile
  data source both use `PUT`; the doc is stale.

## Source docs

- `gma-api/docs/04-modules.md` — Handbook section: use cases, entities, routes
- `gma-api/docs/05-api-reference.md` — Handbook endpoints and the `/dashboard/handbook` section
- `gma-api/docs/CHANGELOG.md` — 2026-07-22, 2026-09-04, 2026-11-06 entries
- `gma-api/src/Modules/GMA.Modules.Handbook/` — `Domain/`, `Features/`, `HandbookPolicies.cs`, `HandbookSectionReader.cs`
- `gma_mobile/docs/features/handbook.md` — mobile slice

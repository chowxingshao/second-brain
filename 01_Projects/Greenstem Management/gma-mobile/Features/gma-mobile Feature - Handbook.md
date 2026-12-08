---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Handbook

The `gma-mobile` side of the Handbook module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Handbook]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Handbook]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Handbook]]

Last checked against source: 2026-11-12

## Implementation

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

## Open questions

- The mobile feature doc says the backend requires at least one attachment on create. The
  `CreateContent` validator only requires title and body, so files look optional. Unconfirmed.
- The mobile feature doc says reorder is `POST /handbook/categories/reorder`. Backend and the mobile
  data source both use `PUT`; the doc is stale.

## Source docs

- [docs/features/handbook.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/handbook.md) — mobile slice

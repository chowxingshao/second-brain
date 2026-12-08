---
created: 2026-11-12
tags: [gma, gma-api, module]
---

# gma-api Module - Moments

An internal social feed in the style of RedNote (Xiaohongshu): employees post photos and videos with a
caption, and colleagues like and comment. Any signed-in employee can post and read; authors edit their
own posts and Super-Admins can moderate.

Related: [[Greenstem Management]] · [[gma-api - Architecture]] · [[gma-api Module - Media]] · [[gma-api Module - Notifications]] · [[gma-api Module - Notes]] · [[gma-api]] · [[gma-mobile Feature - Moments]] · [[gma-web Feature - Moments]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who |
| --- | --- |
| Create a moment with 1–20 media files | Any user |
| Browse the feed, optionally one author's posts | Any user |
| List my own moments and count them | Any user |
| View one moment | Any user |
| Edit title and caption | Author only |
| Delete a moment | Author or Super-Admin |
| Like and unlike | Any user |
| Comment, list comments | Any user |
| Delete a comment | Comment author or Super-Admin |

## Domain rules

- `Moment` is the aggregate: `AuthorId`, optional `Title` (≤ 256), required `Caption` (≤ 4000),
  denormalized `LikeCount` and `CommentCount` kept in step by the aggregate so the feed needs no
  per-row counting.
- Media is fixed at creation: 1–20 files (raised from 9 on 2026-07-29). Edit changes only title and
  caption.
- Likes are unique per moment and user. Like and unlike are idempotent.
- Comment body required, at most 2000 characters. Comments list newest first.
- Delete of a moment removes its likes, comments and media links.
- Author identity: only `AuthorId` is stored; the display name is resolved at read time through the
  shared user directory (the stored `AuthorName` was dropped 2026-07-22, so renames show the current
  name).
- The feed resolves media URLs in one batched `IMediaService.GetManyAsync` call and batches the
  caller's likes to set `liked`, avoiding N+1 queries.
- Videos get a `thumbnailUrl` poster generated at upload with ffmpeg (best effort; null for images
  or when ffmpeg is not configured).
- Notifications (best effort): `moment.created` broadcast to everyone, `moment.liked` and
  `moment.commented` sent to the author.
- Authorization is enforced in the handlers through `ICurrentUser`, not by policy.

## API

Base route: `/api/v1/moments`. All endpoints need authentication.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/` | Any user | Multipart create: `caption`, `title?`, 1–20 `files` → `{ id }` |
| GET | `/` | Any user | Feed, newest first; `cursor`, `limit`, `authorId`, `search`, date filters |
| GET | `/me` | Any user | My moments, cursor paged |
| GET | `/me/count` | Any user | `{ count }` of my moments |
| GET | `/{id}` | Any user | One `MomentDto` |
| PUT | `/{id}` | Author | JSON `{ title?, caption }` |
| DELETE | `/{id}` | Author, Super-Admin | Delete |
| POST | `/{id}/likes` | Any user | Like |
| DELETE | `/{id}/likes` | Any user | Unlike |
| POST | `/{id}/comments` | Any user | `{ body }` → `CommentDto` |
| GET | `/{id}/comments` | Any user | Cursor page of comments |
| DELETE | `/{id}/comments/{commentId}` | Comment author, Super-Admin | Delete a comment |

`MomentDto` carries `id`, `authorId`, `authorName`, `title`, `caption`, `likeCount`, `commentCount`,
per-caller `liked`, `media[]` (`mediaId`, `kind`, `contentType`, `url`, `thumbnailUrl`) and `createdOn`.

## Data

Schema `moment` (renamed from `moments` on 2026-08-29).

| Table | Entity | Notable fields |
| --- | --- | --- |
| `moments` | `Moment` | `AuthorId`, `Title`, `Caption`, `LikeCount`, `CommentCount` |
| `moment_media` | `MomentMedia` | Moment id, media id, order |
| `moment_likes` | `MomentLike` | Unique per moment and user |
| `moment_comments` | `MomentComment` | Moment id, author id, body |

Files live in the Media module under `moments/{momentId}`.

## Mobile app

The `gma-mobile` side of this module is in [[gma-mobile Feature - Moments]].

## Status and gaps

- Implemented on API and mobile.
- 2026-07-22: stored author names dropped from moments and comments.
- 2026-07-29: file cap raised from 9 to 20.
- 2026-08-29: module renamed to singular `Moment`; routes unchanged.

## Open questions

- `05-api-reference.md` and the mobile feature doc both still say 1–9 files. Source (`MaxFiles = 20`)
  and the mobile composer use 20; the docs are stale.
- `04-modules.md` still describes a denormalized `AuthorName` on posts and comments, dropped on
  2026-07-22.
- `05-api-reference.md` uses pre-rename error codes (`Moments.NotFound`, `Moments.NotAuthor`,
  `Moments.EmptyCaption`); source raises `Moment.*`.
- `05-api-reference.md` does not list `GET /me` or `GET /me/count`.
- Note notifications deep-link to `/moments`, which suggests notes were meant to show on the Moments
  screen, but the mobile notes rail is not mounted anywhere (see [[gma-api Module - Notes]]).

## Source docs

- `gma-api/docs/04-modules.md` — Moments section
- `gma-api/docs/05-api-reference.md` — Moments endpoints and `MomentDto`
- `gma-api/docs/CHANGELOG.md` — 2026-07-22, 2026-07-29, 2026-08-29 entries
- `gma-api/src/Modules/GMA.Modules.Moment/` — `Domain/`, `Features/` (incl. `Me.cs`, `MyMomentsCount.cs`)

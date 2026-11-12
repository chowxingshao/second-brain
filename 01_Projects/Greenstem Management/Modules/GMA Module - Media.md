---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Media

Media is the platform module that stores every uploaded file in `gma-api`: images, videos and documents, with metadata in the database and the bytes on disk (later a bucket or CDN). Feature modules such as Leave, Handbook, Moments, Events and Chat upload through the shared `IMediaService` port in the same request as their own write, so clients rarely call the media endpoints directly. Any signed-in user can upload; deletion is limited to the owner or a Super-Admin.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA - Database and Migrations]] · [[GMA - Deployment and Release]] · [[GMA Module - Leave]] · [[GMA Module - Identity]] · [[GMA Module - Handbook]] · [[GMA Module - Moments]] · [[GMA Module - Events]] · [[GMA Module - Announcements]] · [[GMA Module - Chat]] · [[GMA Module - Dashboard]] · [[GMA Module - Notifications]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who | Slice (`Features/`) |
| --- | --- | --- |
| Upload one file (multipart), optional folder and category | Any signed-in user | `UploadMedia` |
| Get metadata for one file | Any signed-in user | `GetMedia` |
| Stream the bytes through the API (authenticated) | Any signed-in user | `DownloadMedia` |
| List my own uploads (cursor) | Any signed-in user | `ListMyMedia` |
| Delete a file and its row | Owner or Super-Admin | `DeleteMedia` |
| Upload, replace, resolve and delete on behalf of other modules | System | `MediaService` (implements `IMediaService`) |

The `IMediaService` port offers `UploadAsync`, `UpdateAsync`, `UploadOrReplaceAsync`, `ExistsAsync`, `GetAsync`, `GetManyAsync` (batch, so feeds avoid N+1 lookups), `DeleteAsync` and `DeleteManyAsync`. Other modules store only a `MediaId` and resolve it to a public URL through this port.

## Domain rules

### Storage model

- **Bytes never go in the database.** `IFileStorage` abstracts the backend; `LocalFileStorage` writes under `wwwroot/{prefix}` (default `wwwroot/uploads`) and the host serves those files as static files.
- The public URL is a host-relative path such as `/uploads/...` today. Setting `Media:Storage:PublicBaseUrl` to a CDN or S3 origin makes URLs absolute with no slice changes.
- Static files are served **without authentication**, like a public S3 object. `GET /media/{id}/content` is the authenticated alternative, useful for a private bucket.
- Storage key: `{folder}/{guid}{ext}`. The folder must be a safe relative path; without one the key defaults to `{kind}/{yyyy}/{MM}`. Features use folders such as `leave/{requestId}`, `handbook/{categoryId}`, `moments/{momentId}`, `avatars` and `dashboard`.
- `MediaKind` (`Image`, `Video`, `File`) is inferred from the MIME type.

### Video posters

- For a video, Media tries to generate a poster image with ffmpeg: one frame at 1 second, 720 px wide, stored next to the video with a `-poster.jpg` suffix.
- Best-effort: `thumbnailUrl` is `null` for images and files, and for videos when ffmpeg is missing or fails. Controlled by `Media:GenerateVideoPosters` and `Media:FfmpegPath`.

### Upload policy by category

Each calling feature passes a `MediaCategory`. The category decides allowed kinds or content types and a size cap. The global `Media` options then apply as an outer bound (code defaults: images 10 MB, videos 200 MB, other files 25 MB, plus an optional content-type allow-list).

| Category | Allows | Category cap |
| --- | --- | --- |
| `General` (default) | Anything | No category cap |
| `Avatar`, `AttendanceSelfie` | Images | 5 MB |
| `HomeHeroImage` | Images | 10 MB |
| `LeaveAttachment`, `FormAttachment`, `TicketAttachment`, `EventAttachment` | Images + documents | 25 MB |
| `HandbookContent` | Images, video + documents | 200 MB |
| `AnnouncementMedia` | Images + documents (no video since 2026-07-28) | 200 MB |
| `EventMedia`, `MomentMedia` | Images + video | 200 MB |
| `ChatAttachment` | Images, video + documents | 50 MB |
| `EncryptedChatAttachment` | Opaque ciphertext; no type check, no poster | Global file cap only |

"Documents" means PDF, Word, Excel, PowerPoint (old and new formats), plain text and CSV.

Because the global caps still apply, a 200 MB category cap is only reachable by video; an image is still capped at 10 MB and a document at 25 MB unless the global options are raised in configuration.

### Ownership and replacement

- Every object records its `OwnerId` (the uploader).
- Delete: owner or Super-Admin, else `403 Media.Forbidden`.
- Replace in place (`UpdateAsync`, `UploadOrReplaceAsync`): owner only, else `403 Media.NotOwner`. The profile picture uses this so a new avatar keeps the same id. The Dashboard hero image deliberately uploads a new object and deletes the old one instead, because that slot is shared by all admins.

### Errors

`400 Media.Invalid` (no name or type), `400 Media.Empty`, `400 Media.CategoryTypeNotAllowed`, `400 Media.ContentTypeNotAllowed`, `400 Media.TooLarge`, `403 Media.Forbidden`, `403 Media.NotOwner`, `404` when the id is unknown.

## API

Base route: `/api/v1/media`. All routes require a bearer token except the static file URL.

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/media` | Signed-in | Multipart: `file` (required), `folder?`, `category?` (a `MediaCategory` name, default `General`). `201` with `MediaInfo` and `Location` = public URL |
| GET | `/media/{id}` | Signed-in | `MediaInfo` metadata |
| GET | `/media/{id}/content?download=` | Signed-in | Streams the bytes; `download=true` forces a save-as |
| GET | `/media/mine?cursor=&limit=` | Signed-in | Cursor page of my uploads |
| DELETE | `/media/{id}` | Owner or Super-Admin | Removes the file and the row, `204` |
| GET | `{url}` such as `/uploads/...` | Anonymous | The file itself, served statically |

`MediaInfo` is `{ id, kind, contentType, fileName, sizeBytes, url, thumbnailUrl }`.

Most uploads do not use `POST /media`. They go through a feature endpoint that accepts multipart files and calls the port, for example `POST /leave` (attachments), `POST /moments`, `POST /handbook/categories/{id}/contents`, `PUT /auth/me/profile-picture` and `PUT /dashboard/hero-image/{light|dark}`.

## Data

- Schema `media`, `MediaDbContext`.
- Table `media_objects` (`MediaObject` aggregate): `Id`, `OwnerId`, `Kind`, `ContentType`, `FileName`, `SizeBytes`, `StorageKey`, `ThumbnailStorageKey` (nullable, video posters), audit columns.
- Other modules keep their own link tables holding media ids (for example `leave.leave_request_media`, Handbook and Moments link tables). There are no foreign keys across schemas.
- Files on disk live under the API's `wwwroot/uploads`, on the on-prem server (see [[GMA - Deployment and Release]]).

## Mobile

There is no `media` feature slice in `gma_mobile`. Media is handled by shared networking and widgets:

- **Uploading**: data sources call `BaseApi.postMultipart` (or `putMultipart` for `PUT` endpoints such as the avatar) with scalar `fields` and a `files` map of field name to local paths. Building `FormData` by hand in a data source is not allowed. Dio infers each part's content type from the file extension, which the backend's category policy then checks.
- **Picking**: forms use the shared `AppMediaPicker` (`shared/widgets/forms/app_media_picker.dart`). It picks images and videos through `image_picker` and, with `allowFiles`, documents through `file_picker`, narrowed by `fileExtensions` to what the backend category accepts. Screens never call the pickers directly.
- **Displaying**: the API returns host-relative URLs, so DTOs call `resolveMediaUrl` in `toEntity()` to turn `/uploads/...` into an absolute URL against `API_BASE_URL` (dropping the `/api/v1` suffix). Absolute URLs pass through unchanged, so a future CDN needs no client change. Do not resolve URLs in a Dio interceptor: images load through Flutter's image pipeline, not Dio.
- Leave attachments on mobile accept images and documents, never video, matching `LeaveAttachment`.
- Authenticated downloads of reports use `BaseApi.getBytes` and the OS share sheet; `GET /media/{id}/content` is not needed to display public media.

## Status and gaps

- **Implemented.**
- Only `LocalFileStorage` exists. An S3 or CDN backend is planned through `IFileStorage` but not built.
- Static file URLs are public to anyone who has the link.
- Recent changes:
  - 2026-11-11: new `HomeHeroImage` category (images, 10 MB) for the Dashboard header image.
  - 2026-09-09: Chat hard-deletes media when a message or group is deleted.
  - 2026-08-18: `ClaimAttachment` category removed with the Claims module (enum value 10 kept unused).
  - 2026-07-28: Announcements no longer accept video.

## Open questions

- `04-modules.md` names the entity `MediaObject` and says limits come from config `Media`, but does not mention per-category policies. `05-api-reference.md` does not document the `category` form field on `POST /media` or the `download` query on `/content`.
- Effective size limits depend on the global `Media` options in configuration, which were not read. With code defaults the 200 MB category caps apply only to video.
- `EncryptedChatAttachment` has no entry in `MediaCategoryPolicies`; it is handled as a special case before the policy lookup. Intentional per source comments, but the policy table alone looks incomplete.
- `gma_mobile/docs/04-networking-and-api.md` lists only "Leave submit and Moments create" as multipart callers, and its Leave example posts `type`, `startDate`, `endDate`. The current Leave API takes a `days` JSON array and the mobile app uses `POST /leave/batch`. The networking doc example is stale.
- Orphan cleanup: when a feature deletes its own record, whether it always deletes the linked media objects was not checked for every module.

## Source docs

- `gma-api/docs/04-modules.md` — Media section
- `gma-api/docs/05-api-reference.md` — "Media" section
- `gma-api/docs/01-overview.md` — platform module table
- `gma-api/docs/03-shared-kernel.md` — `IMediaService` port
- `gma-api/docs/CHANGELOG.md` — entries dated 2026-11-11, 2026-09-09, 2026-08-18, 2026-07-28
- `gma-api/src/Modules/GMA.Modules.Media/` — `MediaService.cs`, `MediaCategoryPolicies.cs`, `MediaOptions.cs`, `Storage/`, `Domain/MediaObject.cs`, `Features/`
- `gma-api/src/GMA.Contracts/Media/IMediaService.cs` — port and `MediaCategory` enum
- `gma_mobile/docs/04-networking-and-api.md` — multipart uploads and media URL resolution

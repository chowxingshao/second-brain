---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Media

The `gma-mobile` side of the Media module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Media]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Media]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]]

Last checked against source: 2026-11-12

## Implementation

There is no `media` feature slice in `gma-mobile`. Media is handled by shared networking and widgets:

- **Uploading**: data sources call `BaseApi.postMultipart` (or `putMultipart` for `PUT` endpoints such as the avatar) with scalar `fields` and a `files` map of field name to local paths. Building `FormData` by hand in a data source is not allowed. Dio infers each part's content type from the file extension, which the backend's category policy then checks.
- **Picking**: forms use the shared `AppMediaPicker` (`shared/widgets/forms/app_media_picker.dart`). It picks images and videos through `image_picker` and, with `allowFiles`, documents through `file_picker`, narrowed by `fileExtensions` to what the backend category accepts. Screens never call the pickers directly.
- **Displaying**: the API returns host-relative URLs, so DTOs call `resolveMediaUrl` in `toEntity()` to turn `/uploads/...` into an absolute URL against `API_BASE_URL` (dropping the `/api/v1` suffix). Absolute URLs pass through unchanged, so a future CDN needs no client change. Do not resolve URLs in a Dio interceptor: images load through Flutter's image pipeline, not Dio.
- Leave attachments on mobile accept images and documents, never video, matching `LeaveAttachment`.
- Authenticated downloads of reports use `BaseApi.getBytes` and the OS share sheet; `GET /media/{id}/content` is not needed to display public media.

## Open questions

- [docs/04-networking-and-api.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/04-networking-and-api.md) lists only "Leave submit and Moments create" as multipart callers, and its Leave example posts `type`, `startDate`, `endDate`. The current Leave API takes a `days` JSON array and the mobile app uses `POST /leave/batch`. The networking doc example is stale.

## Source docs

- [docs/04-networking-and-api.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/04-networking-and-api.md) — multipart uploads and media URL resolution

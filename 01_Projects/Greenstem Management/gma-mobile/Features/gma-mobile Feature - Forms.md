---
created: 2026-11-12
tags: [gma, gma-mobile, feature]
---

# gma-mobile Feature - Forms

The `gma-mobile` side of the Forms module: the feature slice, its screens, state and gotchas. What the module does, its business rules, endpoints and data are in [[gma-api Module - Forms]].

Related: [[Greenstem Management]] · [[gma-mobile]] · [[gma-api Module - Forms]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[gma-web Feature - Forms]]

Last checked against source: 2026-11-12

## Implementation

Slice `lib/features/form`.

- Screens: `FormsScreen` (two bodies, **Assigned** and **Responses**, switched by
  `FormsViewController`), `FormFillScreen`, `FormResponseViewScreen`.
- One generic renderer (`FormRenderer`, `DynamicFormField`, `FormRendererController`) draws any
  server-defined schema. Unknown field types render an "unsupported" placeholder.
- `signature` fields are not supported yet on mobile (`isSupported` is false).
- Drafts are saved on the server as the user fills the form; submit is multipart with
  `filesByFieldKey`. File fields use the shared `AppMediaPicker`; `fileUpload` allows documents,
  `imageUpload` images only, neither allows video.
- Admin repository methods exist (`formTemplates`, `templateResponses`, `responseDetailAdmin`,
  `formSummary`, `responsePdf`) but no mobile screen uses them. Authoring and response review are
  web-only in practice.
- No realtime channel and no offline cache documented.

## Status and gaps

- Implemented on the API. Mobile covers filling and own responses only.

## Open questions

- The mobile doc says `FormFieldType` covers "16 kinds"; the backend enum has 17 values.

## Source docs

- [docs/features/form.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/form.md) — mobile slice

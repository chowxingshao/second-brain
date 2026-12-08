---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - Forms

The `gma-web` side of the Forms module: staff open the forms assigned to them, fill them in and submit; admins build form templates (three kinds), choose the audience, publish, and read, summarise and export responses. This note also covers `features/media`, the small shared upload and download layer that Forms uses most. What the module does, its business rules, endpoints and data are in [[gma-api Module - Forms]] and [[gma-api Module - Media]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - Forms]] · [[gma-api Module - Media]] · [[gma-mobile Feature - Forms]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-web - UI and Theme]] · [[gma-api Module - Department]] · [[gma-api Module - Identity]] · [[gma-api Module - Payroll]]

Last checked against source: 2026-12-08, commit `22dbccf`. Written from the code. Nothing was built or run.

## Implementation

Code: `src/features/forms/` (`api.ts`, three builders, `audience-panel.tsx`, `availability-panel.tsx`, `field-control.tsx`, `form-window.ts`, `form-kind.tsx`, `response-dialog.tsx`, `response-paper.tsx`, `doc-preview.tsx`, `date-range-filter.tsx`, `status-badge.tsx`), `src/features/media/api.ts`, and the route files under `src/app/(app)/forms/` and `src/app/admin/forms/`.

### Routes and who can open them

| Route | Who | Guard |
| --- | --- | --- |
| `/forms`, `/forms/[id]` | Any signed-in user | `src/proxy.ts` (cookie) → `(app)/layout.tsx` → `AppGate`. No role check; Forms is in `EMPLOYEE_NAV_ITEMS` with no `minRole`. The audience is enforced by the API: `GET /forms/assigned` returns only forms the user may fill, and a direct link to another form returns an error the page shows in an alert |
| `/admin/forms`, `/admin/forms/new`, `/admin/forms/[id]`, `/admin/forms/[id]/responses` | Admin and Super-Admin | `AdminGate` → `adminRouteMinRole()`. The nav item "Forms" in `ADMIN_NAV` has `minRole: 'Admin'` and all four routes inherit it by longest-prefix match |

This matches `Form.CanManage` in [[gma-api Module - Forms]] (Admin or Super-Admin).

Tours: `web.forms.availability.v1` (both builders), `web.admin.forms.dates.v1` and `web.forms.dates.v1` (the date filters) ([[gma-web Feature - Walkthrough]]).

### Employee side

**`/forms`**: three stat cards (assigned, submitted, in progress), then two tabs.

- **Assigned to me** (`GET /forms/assigned`): one card per form with a status badge (Not started, Submitted ×n, Closed, Limit reached), the availability window and limit as text, and a button (Fill in, Open, or Closed when `canSubmit` is false). A "Created" date range filters the list.
- **My responses** (`GET /forms/responses/mine`): title, version, status, started or submitted time. The date range defaults to the current month. Rows are not links: the web has no screen for reading your own submitted response.
- The stat cards count only the pages loaded so far and add "+" when more exist.

**`/forms/[id]`** (`FillFormPage`):

- Loads `GET /forms/assigned/{id}`. The overview card shows a kind badge, "Multiple responses" or "Submit once", the version, and the user's own submission history, built from the `useMyResponses()` feed filtered to this form.
- **Three renderings**, chosen by `formKind()` from the template: `document` (a `templateFileMediaId` is set), `paper` (a `layoutJson` is set), otherwise `standard`.
  - **Standard**: fields stacked in section and field order by `FieldControl`.
  - **Paper**: an A4 or A3 page. Each field sits in its stored `FieldBox` (percentages of the page); tables render as CSS grids with text, field and empty cells.
  - **Document**: step 1 downloads the template (`mediaContentUrl(…, { download: true })`), step 2 uploads the completed file under the file key `document`.
- **`FieldControl`** covers all 17 field types: text, paragraph, number, email, phone, date, time, dropdown, multi-select, radio, checkbox, yes/no, file, image and signature, with section header and static text as display only. Signature is an ordinary image upload on the web (`accept="image/*"`); there is no drawing pad.
- **Validation** is required fields only (`isAnswered`): Submit is disabled while any required field is empty. Beyond the HTML `min`, `max` and `maxLength` attributes on the inputs, nothing else is checked in the browser (regex is not); the API validates the whole answer set on submit.
- **Availability and limit.** The page computes `isOpenOn()` (a copy of the server's window rule, using the browser's clock) and reads `canSubmit` and `submissionsUsed` from the assigned-list cache; `GET /forms/assigned/{id}` does not return them. A direct link with a cold cache reads as allowed and the server decides. On `Form.NotOpen` or `Form.LimitReached` the page refreshes the assigned list and shows a plain message.
- **Submit = create a draft, then submit, in one click** (`onSubmit`): `POST /forms/responses` with `{ formId }`, then `POST /forms/responses/{id}/submit` as multipart (`answers` as JSON plus one file part per file field key). The web never calls `PUT /forms/responses/{id}`, so it has no draft saving. The browser holds all answers until Submit.
- Submit-once forms already answered, a closed window and a reached limit all disable Submit and show a banner.

### Admin side

**`/admin/forms`**: stat cards (total, published, drafts, archived; from the unfiltered first pages, with "+"), status tabs, debounced search (350 ms), a created-date filter, and a table.

- Row menu by status: View responses (always), Edit and Publish (Draft), "Unpublish (edit)" (Published), Archive (not Archived). The title links to the responses page.
- **Publish happens only here.** The builders save a template and return to this list.
- A published form outside its window shows a "Closed now" badge.
- Publish errors (for example no input field, duplicate key, no audience) show in an alert above the table.

**`/admin/forms/new`**: with no `?mode=` it shows three cards; `?mode=simple|paper|document` renders the matching builder.

| Builder | Component | What it makes |
| --- | --- | --- |
| Simple form | `form-builder-simple.tsx` | A stacked list of questions: add by type, drag to reorder, duplicate, per-field options (required, width, placeholder, help text, min, max, length, regex, choice options). No `layoutJson` |
| Paper form | `form-builder.tsx` | An A4 or A3 page: drag and resize fields on a 0.5 percent snap grid, add tables with text, field and empty cells. Saves `layoutJson` (`paperSize`, `positions` by field key, `tables`) and one section of fields |
| Document form | `form-builder-document.tsx` | One required `FileUpload` field with key `document`, plus an uploaded `.doc` or `.docx` template (`templateFileMediaId`, `templateFileName`) |

- All three share the audience panel (Everyone, Specific departments, Specific people), the availability panel (Always, monthly day range, fixed date range, plus a submission limit per day, week, month or year) and an "allow multiple responses" switch (default on). Availability mistakes show inline and disable Save (`availabilityHasErrors`).
- `AudiencePanel` searches people server-side (`useUsers`, `status: 'Active'`, 250 ms debounce) and keeps selections while the search narrows the list. It shows "You don't have permission to list users" if that call fails.
- Field keys are random ids made on the client (`uid()`). Choice options are saved with `value` equal to `label`, so renaming an option label changes its stored value.
- **`/admin/forms/[id]`** picks the builder from the template: a template file means Document, a `layoutJson` means Paper, else Simple. A non-Draft template shows a warning instead, with "Unpublish to edit" for Published ones. Only a Draft's fields are editable ([[gma-api Module - Forms]]).
- **`/admin/forms/[id]/responses`**: tabs **Responses** and **Summary**.
  - Responses (`GET /forms/templates/{id}/responses`): status tabs Submitted (default), Drafts, All; a submitted-date filter (drafts have no submitted date, so a range hides them). The list polls every 20 s with focus refetch on, so new submissions appear on their own. **View** opens `ResponseDialog`; submitted rows also link to the PDF (`/api/proxy/forms/responses/{id}/pdf`).
  - Summary (`GET /forms/templates/{id}/summary`): total submitted, and per question the answered count with option tallies and percentages; free-text fields only say to open responses.
  - A wrong template id still returns an empty list, so the page treats the summary's `Form.NotFound` as "Form not found".
- **`ResponseDialog`** shows the submitter (with a person link), department, time and status, then the answers: a paper layout renders through `ResponsePaper`, other forms as label and value rows. Files render through `DocPreview`. The payroll report reuses this dialog ([[gma-web Feature - Payroll]]), and the pay-rule editor lists published templates through `usePublishedTemplateOptions` (a loop over every page of `GET /forms/templates?status=Published`).
- **`DocPreview`** previews a PDF in an iframe, an image inline, and a `.docx` client-side with `docx-preview`; it offers Print and Download. A legacy `.doc` falls back to download only.

### Data hooks and query keys

All in `src/features/forms/api.ts`.

| Hook | Key | Notes |
| --- | --- | --- |
| `useAssignedForms(range)` | `['forms','assigned','list',from,to]` | Infinite, cursor |
| `useFormToFill(id)` | `['forms','assigned',id]` | |
| `useMyResponses(range)` | `['forms','responses','mine',from,to]` | Infinite. Invalidated after a submit |
| `useCreateResponseDraft`, `useSubmitResponse` | none | Fill-page mutations; the page invalidates the keys above itself |
| `useFormTemplates(status, search, created)` | `['forms','templates',status,search,from,to]` | Infinite |
| `useFormTemplate(id)` | `['forms','templates',id]` | |
| `useCreateTemplate`, `useUpdateTemplate`, publish, unpublish, archive | invalidate `['forms','templates']` | |
| `useFormResponses(templateId, filters)` | `['forms','templates',id,'responses',…]` | Polls every 20 s |
| `useResponseAdmin(id)` | `['forms','responses',id,'admin']` | |
| `useFormSummary(templateId)` | `['forms','templates',id,'summary']` | |
| `usePublishedTemplateOptions` | `['forms','templates','published-options']` | Drains all pages; used by pay rules |

Date filters send `createdOn.gte` and `.lte` (end of day as `T23:59:59.999`), `submittedOn.…` for responses. The tickets feature uses a half-open upper bound instead.

### Media

`src/features/media/api.ts` is the web wrapper over [[gma-api Module - Media]]. Most uploads on the web go through a feature endpoint, so it is small.

| Export | Calls | Used by |
| --- | --- | --- |
| `mediaContentUrl(id, { download? })` | builds `/api/proxy/media/{id}/content` (`?download=true` to force save-as); the BFF forwards it with the user's token | Forms (`DocPreview`, `ResponsePaper`, document builder and fill page), chat attachments ([[gma-web Feature - Chat]]) |
| `useUploadMedia()` | `POST /media` (multipart `file`, optional `folder`, `category`) | The document form builder, the ticket-type designer (`category: 'TicketAttachment'`), the settings page ([[gma-web Feature - Profile]]) |
| `useMediaInfo(id)` | `GET /media/{id}`, key `['media', id]` | `DocPreview`, `ResponsePaper` (file name, content type) |
| `useMediaMine(search)` | `GET /media/mine` | Nothing in `src/` calls it |

Handbook imports only the `MediaInfo` type ([[gma-web Feature - Handbook]]). Tickets keep their own identical helper `ticketAttachmentUrl()`.

### Gotchas

- **A failed submit leaves a draft behind.** The page creates the draft first, so an error after that (validation, file too large, the window closing) leaves a `Draft` response. A retry creates another. These show in the user's "In progress" count and the admin's Drafts tab.
- **No draft saving.** Closing the tab loses every answer. [[gma-mobile Feature - Forms]] saves drafts as the user fills.
- **Admin list column "Responses" is not a count.** It shows "Multiple" or "Once" (`allowMultipleResponses`).
- **Renaming a choice option changes its stored value** (value equals label in all builders), so old answers no longer match the new label in the summary.
- **The window check uses the browser's clock**, while the server uses its own date. Near midnight or across time zones the two can disagree; the server wins and the page shows the message.
- **Signature is a file upload**, not a drawn signature.

## Open questions

- **Possible issue:** The document form builder uploads the template with `category: 'Document'` (`form-builder-document.tsx`). The API's `MediaCategory` has no `Document` value, and its upload endpoint falls back to `General` on an unknown name, so the template skips the 25 MB images-and-documents limit that `FormAttachment` or `TicketAttachment` would give it. The file picker's `accept` attribute is the only type check. [[gma-api Module - Media]] lists the categories and has no `Document`. Confirm whether a category such as `FormAttachment` was intended.
- **Possible issue:** The web creates a draft and submits it in one action and never calls `PUT /forms/responses/{id}`, so a failed submit leaves orphan drafts (see Gotchas). [[gma-api Module - Forms]] describes drafts as saved on the server while the user fills, and [[gma-mobile Feature - Forms]] does that. The API creates a new draft on every `POST /forms/responses`; it does not reuse an open one. Either the web should save drafts, or it should delete or reuse the draft it made.
- [[gma-mobile Feature - Forms]] says signature fields are unsupported on mobile and that authoring and response review are web-only. The web renders `Signature` as an image upload, so a signature answered on the web will not be fillable on a phone, and a form with a required signature cannot be completed on mobile.
- [[gma-api Module - Forms]] says a response's owner can read their own response (`GET /responses/{id}`) and [[gma-mobile Feature - Forms]] has a screen for it. The web has no such screen: "My responses" rows are not links. Confirm whether web should add one.
- [[gma-api Module - Forms]] and [[gma-mobile Feature - Forms]] both say the field-type count differs (16 versus 17). The web's `FieldType` lists 17 values (the same as the API enum), so the web agrees with the API.
- The web never calls `PUT /forms/templates/{id}/assignment`; it sends the audience inside the template `PUT`. No conflict, only an unused endpoint.

## Source docs

- [src/features/forms/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/api.ts) - types, hooks, query keys, layout model
- [src/features/forms/form-builder-simple.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/form-builder-simple.tsx), [form-builder.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/form-builder.tsx), [form-builder-document.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/form-builder-document.tsx) - the three builders
- [src/features/forms/audience-panel.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/audience-panel.tsx) and [availability-panel.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/availability-panel.tsx) - audience and availability settings
- [src/features/forms/field-control.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/field-control.tsx) and [form-window.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/form-window.ts) - field rendering, window and limit rules
- [src/features/forms/response-dialog.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/response-dialog.tsx), [response-paper.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/response-paper.tsx), [doc-preview.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/forms/doc-preview.tsx) - response viewing
- [src/features/media/api.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/features/media/api.ts) - media upload, info and content URL
- [src/app/(app)/forms/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/forms/page.tsx) and [[id]/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/%28app%29/forms/%5Bid%5D/page.tsx) - assigned list and fill page
- [src/app/admin/forms/](https://github.com/greenstem-web/gma-web/tree/22dbccf/src/app/admin/forms) - admin list, builder routes, [responses/page.tsx](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/app/admin/forms/%5Bid%5D/responses/page.tsx)
- [src/components/layout/nav-config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/components/layout/nav-config.ts) - nav items and admin route roles

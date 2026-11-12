---
created: 2026-11-12
tags: [gma, module]
---

# GMA Module - Forms

Admin-built dynamic forms (sections, typed fields, validation) that employees fill in and submit.
Admins and Super-Admins design templates, choose the audience and read or export responses; any
employee in a form's audience fills it, with drafts saved on the server.

Related: [[Greenstem Management]] · [[GMA - API Architecture]] · [[GMA Module - Payroll]] · [[GMA Module - Media]] · [[GMA Module - Notifications]] · [[GMA Module - Department]]

Last checked against source: 2026-11-12

## What it does

| Use case | Who |
| --- | --- |
| Create, edit, publish, unpublish, archive a template | Admin, Super-Admin (`Form.CanManage`) |
| Set a template's audience (everyone, departments, users) | Admin, Super-Admin |
| List templates, view one template | Admin, Super-Admin |
| List a template's responses, view one response, per-field summary | Admin, Super-Admin |
| Export one response to an A4 PDF | Admin, Super-Admin |
| List forms assigned to me (with open/limit state) | Any user in the audience |
| Load a form to fill | Any user in the audience |
| Start a draft response, save draft answers, submit | Any user in the audience |
| List my responses, view my response | The response owner |

## Domain rules

**Template lifecycle** (`FormStatus`): `Draft` → `Published` → `Archived`.

- Only a `Draft` template's sections and fields can be edited (`Form.NotDraft`).
- Publish requires at least one input field (`Form.Empty`), unique field keys (`Form.DuplicateKey`)
  and, unless the audience is `Everyone`, at least one assignment (`Form.NoAudience`). An archived
  template cannot be published (`Form.Archived`).
- Unpublish moves a published template back to `Draft` for editing. Re-publishing increments
  `Version`. Already-submitted responses keep rendering from their own snapshot.

**Field types** (`FieldType`): `Text`, `TextArea`, `Number`, `Email`, `Phone`, `Date`, `Time`,
`Select`, `MultiSelect`, `Checkbox`, `Radio`, `YesNo`, `SectionHeader`, `StaticText`, `FileUpload`,
`ImageUpload`, `Signature`.

- `SectionHeader` and `StaticText` are display-only and never carry an answer.
- `FileUpload`, `ImageUpload`, `Signature` answers are media ids.
- `Select`, `MultiSelect`, `Radio` answers must be one of the field's options; only `MultiSelect` is
  multi-valued (stored as a JSON array).
- Per-field options: required, width (`Full`/`Half`), placeholder, help text, min/max value, max
  length, regex.

**Audience** (`FormAudienceMode`): `Everyone`, `Departments`, `Users`, stored as `FormAssignment` rows
(`AssignmentTargetType` `Department` or `User`).

**Responses** (`ResponseStatus`): `Draft` → `Submitted`. Submitting locks the response
(`Form.ResponseLocked`, `Form.AlreadySubmitted`).

- Starting a draft snapshots the published definition (`TemplateSnapshotJson`) and title, so a later
  template edit never changes how an old response renders.
- Drafts accept partial answers. On submit, `FormAnswerValidator` checks the whole answer set against
  the snapshot (`Form.InvalidAnswers`).
- `AllowMultipleResponses = false` blocks a second response once the user has submitted (checked when
  a draft is created).
- The submitter's department is captured as `DepartmentIdSnapshot`.

**Availability window and submission limit** (added 2026-09-09):

- `AvailabilityMode`: `Always`, `MonthlyDayRange` (day-of-month 1–31, from ≤ to) or `FixedDateRange`
  (dates, from ≤ to). Bad values give `Form.BadWindow`.
- `SubmissionLimitPeriod`: `None`, `Day`, `Week` (starts Monday), `Month`, `Year`, with a
  `SubmissionLimit` ≥ 1 (`Form.BadLimit`).
- Both are enforced on draft creation and again on submit (`Form.NotOpen`, `Form.LimitReached`,
  both `409`). A closed form still appears in the assigned list; only submission is blocked.

**Notifications**: publishing sends `form.published` ("New form to fill") to the audience; each
submission sends `form.submitted` to every Admin and Super-Admin. Both best effort.

**Cross-module**: the `IFormDirectory` shared port lets Payroll attach a form template to a pay rule
(for example an overtime claim form) and report each employee's submission per month.

## API

Base route: `/api/v1/forms`. Manage routes need policy `Form.CanManage` (Admin or Super-Admin).

| Method | Route | Who | Purpose |
| --- | --- | --- | --- |
| GET | `/templates` | Manage | List templates |
| POST | `/templates` | Manage | Create a draft template |
| GET | `/templates/{id}` | Manage | Template with sections, fields, audience |
| PUT | `/templates/{id}` | Manage | Update details, definition, audience, window, limit |
| POST | `/templates/{id}/publish` | Manage | Publish |
| POST | `/templates/{id}/unpublish` | Manage | Back to draft |
| POST | `/templates/{id}/archive` | Manage | Archive |
| PUT | `/templates/{id}/assignment` | Manage | Replace the audience |
| GET | `/templates/{templateId}/responses` | Manage | Responses to one template |
| GET | `/templates/{templateId}/summary` | Manage | Per-field answered counts and option tallies |
| GET | `/responses/{id}/admin` | Manage | Any response, admin view |
| GET | `/responses/{id}/pdf` | Manage | A4 PDF export (QuestPDF) |
| GET | `/assigned` | Any user | Forms available to me, with `isOpen`, `submissionsUsed`, `canSubmit` |
| GET | `/assigned/{id}` | Any user | The form to fill |
| POST | `/responses` | Any user | Start a draft response |
| PUT | `/responses/{id}` | Owner | Save draft answers |
| POST | `/responses/{id}/submit` | Owner | Multipart submit; each file part is named after its field key |
| GET | `/responses/mine` | Any user | My responses |
| GET | `/responses/{id}` | Owner | One of my responses |

Create and update bodies carry `title`, `description?`, `sections[]`, `audience`,
`allowMultipleResponses?`, `layoutJson?` (opaque visual layout for the web designer),
`templateFileMediaId?` / `templateFileName?` (a downloadable document for "fill offline and re-upload"
forms), `availability`, `submissionLimitPeriod`, `submissionLimit`. Omitting availability and limit
means unrestricted.

The four list endpoints accept the shared `?field.op=value` filters on `createdOn`, `submittedOn`,
`availableFrom`, `availableTo` (added 2026-09-11; not shown in Swagger).

## Data

Schema `form`.

| Table | Entity | Notable fields |
| --- | --- | --- |
| `form_templates` | `FormTemplate` | `Title`, `Status`, `Version`, `AudienceMode`, `AllowMultipleResponses`, `LayoutJson`, `TemplateFileMediaId`, availability and limit columns |
| `form_sections` | `FormSection` | Section title, order |
| `form_fields` | `FormField` | Key, label, type, validation settings |
| `form_field_options` | `FormFieldOption` | Value, label |
| `form_assignments` | `FormAssignment` | Target type and id |
| `form_responses` | `FormResponse` | `FormVersion`, `FormTitle`, `SubmittedByUserId`, `DepartmentIdSnapshot`, `Status`, `SubmittedOn`, `TemplateSnapshotJson`, `AnswersJson` |
| `form_response_media` | `FormResponseMedia` | Field key, media id, order |

All Guid keys are generated by the domain (`ValueGeneratedNever`, fixed 2026-09-11 after a 500 on
template edits).

## Mobile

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
- 2026-09-09: availability windows, submission limits, pay-rule form attachment.
- 2026-09-11: date-range filters on list endpoints; fix for the 500 on template edits.
- Payroll limitation: an employee appears in `GET /payroll` (and so in its form report) only with
  closed attendance days in the range.

## Open questions

- Neither `04-modules.md` nor `05-api-reference.md` has a Forms section; `04-modules.md` lists Forms
  only in its status table, and `01-overview.md` calls it plain "CRUD". The routes above come from
  source. Is a Forms API reference planned?
- The mobile doc says `FormFieldType` covers "16 kinds"; the backend enum has 17 values.
- The error code for a second response when `AllowMultipleResponses` is false was not identified;
  the check exists in `CreateResponseDraft` but the code name was not confirmed.

## Source docs

- `gma-api/docs/04-modules.md` — status table row only
- `gma-api/docs/CHANGELOG.md` — 2026-09-09 and 2026-09-11 entries; 2026-08-29 module rename
- `gma-api/src/Modules/GMA.Modules.Form/` — `Domain/Enums.cs`, `Domain/FormTemplate.cs`, `Domain/FormResponse.cs`, `Features/`, `FormPolicies.cs`, `FormAnswerValidator.cs`, `SubmissionPeriod.cs`
- `gma_mobile/docs/features/form.md` — mobile slice

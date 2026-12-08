---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-25-form-fields-design.md
---

> [!info] Mirrored from [docs/superpowers/specs/2026-11-25-form-fields-design.md](https://github.com/greenstem-web/cloudverification-web/blob/aeeeece24e3d47ea934d2e72e1cf3c0ad916188d/docs/superpowers/specs/2026-11-25-form-fields-design.md) at `aeeeece`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Form fields: steady height and required marks: design

Sub-project B of the November 2026 polish round (`docs/superpowers/polish-roadmap.md`). A (colour
tokens) is done; C-H get their own specs.

## Goal

The user asked for two things:

1. Helper or error text under an input changes that field's height, so two inputs in a row end up
   different heights. Make the heights consistent.
2. A required input shows `*` on its label.

## Why heights drift today

`FormItem` is `grid gap-2`. Inside a two-column row (`grid gap-4 sm:grid-cols-2`), a field with
a hint (Subscription "Seats") is taller than its neighbour without one ("Status"). CSS grid
stretches the shorter item to the row's height, and its implicit auto rows share the extra space,
so the neighbour's label, control and message drift apart. Any validation error does the same
when it appears, and also pushes every row below it down.

## Decisions

- **Reserved slot.** Every field reserves one line under its control. That line shows the hint
  (muted) or, while the field has an error, the error (red) in its place. Fields are the same
  height whether or not they have a hint, and nothing below moves when validation runs. A message
  long enough to wrap still adds a line; that is accepted.
- **One slot, owned by `FormMessage`.** `FormMessage` already shows its children when there is no
  error. It becomes the field's only line: hint as children, error from the form state.
  `FormDescription` is removed and its call sites move their text into `FormMessage`.
- **Required is an explicit prop.** `<FormItem required>` marks the field. It is not derived from
  the Zod schema, because several rules are conditional (`superRefine`, a password required only
  on create) and `z.string()` accepts `''`.
- **No legend.** No "* Required" line and no "(optional)" marks. `*` is a well understood
  convention, and screen readers get `aria-required`.
- **No `*` on the public sign-in and forgot-password screens.** Every field there is required, so
  the marks would be noise (and E redesigns the sign-in page).

## 1. The primitives (`src/components/ui/form.tsx`)

### `FormItem`

- New prop `required?: boolean`, carried in `FormItemContext` next to `id`.
- Adds `content-start` to its classes (`grid content-start gap-2`), so a stretched item keeps its
  label, control and slot packed at the top instead of spreading them.

### `FormLabel`

- When the item is required, renders a mark beside the label:
  `<span aria-hidden="true" className="text-destructive">*</span>`, as a sibling of the
  `<label>` in a small flex row (exact markup in the plan). Not inside it: Testing Library's
  `getByLabelText('Name')` matches label text content (aria-hidden included), so a `*` inside
  would break every existing label query.
- The mark is hidden from assistive technology: the control already reports "required".
- Keeps today's red label on error.

### `FormControl`

- Sets `aria-required` when the item is required (omitted otherwise, not `false`).
- `aria-describedby` always points at the slot (`formMessageId`) alone. `formDescriptionId` goes
  away.

### `FormMessage` (the slot)

- Always renders its `<p data-slot="form-message" id={formMessageId}>`, also when empty.
- Height: at least one line of `text-sm` (`min-h-lh`, Tailwind v4's line-height unit; no arbitrary
  value).
- No error: renders its children (the hint) in `text-muted-foreground`, or nothing.
- Error: renders `error.message` in `text-destructive`, replacing the hint.
- No `role="alert"` (unchanged from today): the error is reached through `aria-describedby` and
  the label turns red. Form-level errors keep using `Alert` (from A).
- A field rendered without a `FormMessage` (the inline "Remember me" checkbox on sign-in) gets no
  slot. That is intended.

### `FormDescription`

- Deleted, and dropped from the module's exports.

### `ImageUpload` (`src/components/ui/image-upload.tsx`)

Not a `FormItem`, but it has the same hint-then-error pair. It gets the same treatment: one line
(`min-h-lh`) that shows the size/type hint, or the local error in its place. The error keeps
`role="alert"`, because it comes from picking a file, not from submitting a form.

## 2. Which fields get `*`

**Rule:** a field gets `*` when the user can leave it empty and the form then refuses it. A select
that always holds a value (every Status field) gets none: there is nothing to forget.

| Form | File(s) | `*` | No `*` |
| --- | --- | --- | --- |
| Application (new and edit) | `applications/components/application-form.tsx` | Code, Name | Description, Parent |
| Company profile (create and edit) | `companies/components/company-fields.tsx` (`ProfileFields`) | Name, Email | Contact no., Address, Reference |
| Company database | `company-fields.tsx` (`DatabaseFields`), `company-database-section.tsx`, `company-create-form.tsx` | Server, Database, Username, Port; Password **on create only** | Password on edit (empty keeps the saved one) |
| Company create, rest | `company-create-form.tsx` | Sign-in password | Status |
| Company maps | `company-maps-form.tsx` (and the maps fields on create) | | API key, Map ID |
| New staff | `staff/components/new-staff-form.tsx`, `password-field.tsx` | Name, Email, Password | |
| Staff profile | `staff-profile-form.tsx` | Name, Email | Status |
| Staff password reset | `staff-password-form.tsx`, `password-field.tsx` | Password | |
| New subscriptions | `subscriptions/components/new-subscriptions-form.tsx`, `terms-fields.tsx` | Company, Application (each row), Seats | Status, Expires on |
| Subscription terms (edit) | `subscription-terms-form.tsx`, `terms-fields.tsx` | Seats | Status, Expires on |
| New user | `users/components/new-user-form.tsx` | Company, Email; Name, Contact no., Password **only while creating a new account** (`hasAccount` false) | Subscriptions |
| User profile | `user-profile-form.tsx` | Name, Contact no. | Status |
| Change password | `account/components/change-password-form.tsx` | Current, New, Confirm | |
| Sign-in | `src/app/routes/login.tsx` | | every field |
| Forgot password | `account/components/forgot-password-page.tsx` | | every field |

Shared field components gain a prop where the answer depends on the caller:
`DatabaseFields` (password required on create, not on edit) and `PasswordField` (required in both
current callers, but it should say so through a prop rather than assume).

Expires on (the only `DatePicker` field) is never required. The `DatePicker` trigger is a `Button`,
and `aria-required` is not allowed on the `button` role, so a required date field would fail axe.
That is a known limit, recorded in the roadmap; solve it if a required date field ever appears.

## 3. Call-site migration

- The 13 `<FormDescription>…</FormDescription>` call sites (in `change-password-form.tsx`,
  `forgot-password-page.tsx`, `application-form.tsx` ×2, `company-create-form.tsx`,
  `company-fields.tsx` ×2, `password-field.tsx`, `staff-profile-form.tsx`, `terms-fields.tsx` ×2,
  `new-user-form.tsx`, `user-profile-form.tsx`) become `<FormMessage>…</FormMessage>`, replacing
  the empty `<FormMessage />` that follows each one.
- Conditional hints (`passwordHint ? <FormDescription>… : null`) become
  `<FormMessage>{passwordHint}</FormMessage>`.
- Every form in section 2 gets its `required` props.
- `form.stories.tsx` and `date-picker.test.tsx` drop any `FormDescription` use.

## 4. Tests

- **`src/components/ui/form.test.tsx`** (the primitives):
  - `required` shows the `*`, hidden from assistive technology, and sets `aria-required`; without
    it, neither appears.
  - The slot is in the DOM with no hint and no error.
  - A hint shows in the slot; an error replaces it; clearing the error brings the hint back.
  - `aria-describedby` on the control points at the slot.
  - `FormItem` carries `content-start`, and the slot carries `min-h-lh` (the steady-height
    contract; jsdom has no layout to measure).
- **The field map:** each feature test that already renders its form gets one assertion listing
  the controls with `aria-required` and expecting no others: `application-pages`,
  `company-new-page`, `company-profile-page` / `company-record-page`, `staff-pages`,
  `subscription-pages`, `user-new-page` (both modes: new account and existing account),
  `user-record-page`, `account-page`.
- **`image-upload.test.tsx`:** the hint shows; a rejected file replaces it with the error.
- Existing tests that find hint text by `FormDescription` are updated to the slot.
- `pnpm lint && pnpm typecheck && pnpm test`, then `pnpm test:e2e` (axe in light and dark).
- A look in the `web-mocks` preview, light and dark: the New subscriptions row (Status beside Seats
  with its hint), the same row with a Seats error, and the New user form switching between new and
  existing account.

## 5. Docs

- `docs/forms.md`: the field anatomy (label, control, one slot), the `required` prop and the rule
  from section 2.
- `docs/rules/forms.md`: Incorrect/Correct examples: `FormDescription` → a `FormMessage` hint;
  a required field without `required` → with it.
- `docs/design-system.md`: update its form-field mention.
- `docs/superpowers/polish-roadmap.md`: tick B off and record the `DatePicker` limit.
- Older plans and specs under `docs/superpowers/` that mention `FormDescription` stay as they are:
  they are history.

## Out of scope

- The sign-in page layout (E) and the page header (D).
- Live announcement of field errors.
- Deriving `required` from schemas.

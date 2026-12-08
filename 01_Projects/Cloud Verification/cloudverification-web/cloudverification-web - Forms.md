---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/b63ffbac417b5d9ee021a05112f9cb5d839021db/docs/forms.md
---

> [!info] Mirrored from [docs/forms.md](https://github.com/greenstem-web/cloudverification-web/blob/b63ffbac417b5d9ee021a05112f9cb5d839021db/docs/forms.md) at `b63ffba`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Forms

Pattern: a Zod schema in the feature's `schemas/` folder → `useForm` with `zodResolver` → the shadcn `Form` components.

```tsx
const schema = z.object({ name: z.string().min(1).max(80), email: z.email() });
type Values = z.infer<typeof schema>;

const form = useForm<z.input<typeof schema>, unknown, z.output<typeof schema>>({
  resolver: zodResolver(schema),
  defaultValues: { name: '', email: '' },
});
```

## Validation messages are translated automatically

A global Zod error map (`src/core/i18n/zod-error-map.ts`) translates the common issues (required, too short or long, too small or big, email, URL, enum, …) into the current language. So schemas usually need no messages at all.

When you do need a specific message, pass a function so it is translated at parse time:

```ts
z.string().refine(isSlug, { error: () => i18n.t('items:form.slugInvalid') });
```

A message written in the schema always wins over the global map. Field errors appear under each input via `<FormMessage />`.

## Field anatomy

A field is a label, its control and one message line:

- `FormMessage` always renders, one line tall. Its children are the hint; a field error replaces the hint while it lasts. Every field keeps the same height, so two fields in a row line up and nothing below moves when validation runs. A message long enough to wrap still adds a line.
- `<FormItem required>` marks a required field: a red `*` beside the label (hidden from screen readers, and outside the `<label>` so label queries stay plain) and `aria-required` on the control.
- **When is a field required?** When the user can leave it empty and the form then refuses it. A select that always holds a value (a Status field) is not marked. The public sign-in and forgot-password screens mark nothing: every field there is required.
- `required` is written per field, not derived from the schema: rules such as "required only for a new account" live in `superRefine`, and `z.string()` accepts `''`. Keep the prop in step with the schema; each page test lists its required fields with `requiredFieldNames()` from `@/test/required-fields`.
- `DatePicker`'s trigger is a `Button`, where `aria-required` is not allowed (axe fails). No date field is required today; if one becomes required, solve that first.

The message is translated when the field is validated. An error already on screen therefore keeps its old language after the user switches language, until that field is validated again (on its next change or on the next submit).

### What the map does not cover

- Every other issue is not translated, for example `custom` (a bare `refine`), `invalid_union`, `not_multiple_of` and `unrecognized_keys` (an unknown key in a `z.strictObject`): they fall back to Zod's own English text, also in `es`. Give them a message of your own, as above.
- A count of one reads in the plural (`Select at least 1 items`, `Use at most 1 characters`; in `es`, `Selecciona al menos 1 elementos`). This is a known gap, left as it is.
- `z.string().length(5)` reads as a minimum ("Use at least 5 characters") when the input is too short, and `z.literal(true)` (the usual consent checkbox) gets the generic "Choose one of the available options". Give those schemas their own message.
- Bounds on numbers read "Must be at least 3", or "Must be greater than 0" for an exclusive bound such as `.positive()`. Date bounds are shown as medium dates in the current language.

## Server errors, submitting, and leaving with unsaved changes

The reference form (`src/features/example/components/item-form.tsx`) shows the whole pattern:

```tsx
const submit = form.handleSubmit(async (values) => {
  try {
    await onSubmit(values); // e.g. createItem.mutateAsync(values)
    form.reset(values);
  } catch (error) {
    // field errors for fields this form has go under the inputs; anything else is a toast
    const unknownField = Object.keys(getFieldErrors(error)).some(
      (name) => !(name in ITEM_FORM_DEFAULTS),
    );
    if (!applyServerErrors(form, error) || unknownField) notify.error(getErrorMessage(error));
  }
});
useUnsavedChangesWarning(form.formState.isDirty && !form.formState.isSubmitting);
```

- **Server validation:** a 422 whose `details.fields` looks like `{ name: 'ALREADY_EXISTS' }` becomes a field error under the input, and the first bad field gets focus. Messages that match `validation:server.<CODE>` are translated; others are shown as the server sent them. Adapt the parsing in `getFieldErrors` (`src/core/api/errors.ts`) if your backend's shape differs.
- **Fields the form does not have:** `applyServerErrors` returns `true` for any field error, but an error for a field with no input would show nowhere, so the form also toasts when one of the fields is not its own.
- **The mutation opts out of the global toast** (`meta: { silent: true }`), because the form decides: field errors, or a toast.
- **Submitting:** the submit button disables itself and shows a spinner while `isSubmitting`.
- **Unsaved changes:** leaving the page (links, back button) asks for confirmation; closing the tab triggers the browser's own prompt. Signing out does not ask: it unmounts the page before any navigation, so unsaved changes are lost.
- **Number inputs:** bind with `valueAsNumber` so form state holds numbers. An empty field becomes `NaN`, which fails `z.number()` with a translated message.

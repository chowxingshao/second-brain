---
created: 2026-11-13
tags: [react-bedrock, frontend, react, forms]
---

# react-bedrock - Forms and Validation

How forms are built: a Zod schema, React Hook Form and the shadcn `Form`
components, with translated validation messages and server errors mapped
onto fields. The layout and accessibility rules for forms are in
[[react-bedrock - UI Rulebook]]; the reference form is described in
[[react-bedrock - Example Feature]].

Related: [[react-bedrock]] · [[react-bedrock - UI Rulebook]] · [[react-bedrock - Example Feature]] · [[react-bedrock - Translations and Formatting]] · [[react-bedrock - Data Fetching and API Codegen]] · [[react-bedrock - State and Routing]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## The pattern

1. A Zod schema in the feature's `schemas/` folder.
2. `useForm` with `zodResolver`.
3. The shadcn `Form` components from `src/components/ui`.

```tsx
const schema = z.object({ name: z.string().min(1).max(80), email: z.email() });

const form = useForm<z.input<typeof schema>, unknown, z.output<typeof schema>>({
  resolver: zodResolver(schema),
  defaultValues: { name: '', email: '' },
});
```

The three type arguments matter: the form holds the schema's input type and
submits its output type, so transforms and coercions are typed correctly.

## Zod at the boundaries

Rule 6 of the template: validate where data enters the app.

| Boundary | Where |
| --- | --- |
| API responses | The feature's `api/` service parses each response with its schema |
| Forms | `zodResolver(schema)` |
| Environment | `src/config/env.ts` |
| Browser storage | `localStore.get(key, { schema })`, and each persisted store's `merge` |
| URL search params | `useUrlState(shape)`, one schema per parameter |

## Validation messages translate themselves

A global Zod error map (`src/core/i18n/zod-error-map.ts`) translates the
common issues into the current language: required, too short or long, too
small or big, email, URL, enum. Most schemas need no messages at all.

For a specific message, pass a function so it is translated at parse time:

```ts
z.string().refine(isSlug, { error: () => i18n.t('items:form.slugInvalid') });
```

- A message written in the schema always wins over the global map.
- Field errors render under each input through `<FormMessage />`.
- A message is translated when the field is validated. An error already on
  screen keeps its old language after a language switch, until the field is
  validated again.

### Gaps in the error map

| Case | What happens | Fix |
| --- | --- | --- |
| `custom` (a bare `refine`), `invalid_union`, `not_multiple_of`, `unrecognized_keys` | Zod's English text, in every language | Give the schema its own message |
| A count of one | Reads in the plural: "Select at least 1 items" | Known gap, left as is |
| `z.string().length(5)` when too short | Reads as a minimum: "Use at least 5 characters" | Own message |
| `z.literal(true)` (a consent checkbox) | Generic "Choose one of the available options" | Own message |

Number bounds read "Must be at least 3", or "Must be greater than 0" for an
exclusive bound such as `.positive()`. Date bounds are shown as medium dates
in the current language.

## Server errors

The reference form, `src/features/example/components/item-form.tsx`, shows
the whole pattern.

```tsx
const submit = form.handleSubmit(async (values) => {
  try {
    await onSubmit(values);
    form.reset(values);
  } catch (error) {
    const unknownField = Object.keys(getFieldErrors(error)).some(
      (name) => !(name in ITEM_FORM_DEFAULTS),
    );
    if (!applyServerErrors(form, error) || unknownField) notify.error(getErrorMessage(error));
  }
});
```

How it works:

- A 422 whose `details.fields` looks like `{ name: 'ALREADY_EXISTS' }`
  becomes a field error under the input. The first bad field gets focus.
- A code that matches `validation:server.<CODE>` is translated. Others are
  shown as the server sent them.
- `applyServerErrors` returns `true` for any field error. An error for a
  field the form does not have would show nowhere, so the form also toasts
  in that case.
- The mutation opts out of the global toast with `meta: { silent: true }`,
  because the form decides between field errors and a toast.
- `form.reset(values)` after a successful save clears the dirty state.

If a backend's error shape differs, adapt `getFieldErrors` in
`src/core/api/errors.ts`. That is the one place that knows the shape.

## Submitting and leaving

- The submit button disables itself and shows a spinner while
  `isSubmitting`.
- `useUnsavedChangesWarning(isDirty && !isSubmitting)` asks before the user
  leaves a dirty form. The `!isSubmitting` part lets the save navigate away
  without the dialog. The full explanation is in
  [[react-bedrock - State and Routing]].
- Signing out does not ask. Unsaved changes are lost.

## Number inputs

Bind with `valueAsNumber` so the form state holds numbers. An empty field
becomes `NaN`, which fails `z.number()` with a translated message.

## Dates

Send a date-only value, such as a DatePicker's, with `formatISODate(date)`.
`toISOString()` gives the previous day east of UTC. See
[[react-bedrock - Translations and Formatting]].

## Open questions

- The singular/plural gap in the error map ("at least 1 items") is
  documented and left open. i18next plurals would fix it.
- Server field errors rely on one response shape (`details.fields`). The
  shape is not part of the OpenAPI fixture's contract tests.

## Source docs

- `react-bedrock/docs/forms.md` — the pattern, translated messages, server
  errors
- `react-bedrock/docs/rules/forms.md` — layout and accessibility rules
- `react-bedrock/src/core/i18n/zod-error-map.ts`
- `react-bedrock/src/core/api/form-errors.ts`, `errors.ts`
- `react-bedrock/src/features/example/components/item-form.tsx`

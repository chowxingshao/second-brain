---
created: 2026-11-13
tags: [react-bedrock, frontend, react, i18n]
---

# react-bedrock - Translations and Formatting

How text is translated (i18next with typed keys, English and Spanish
bundled), how the language is detected and switched, the locale-aware
formatters, and the steps to add or remove a language. Translated validation
messages are in [[react-bedrock - Forms and Validation]].

Related: [[react-bedrock]] · [[react-bedrock - Forms and Validation]] · [[react-bedrock - Architecture]] · [[react-bedrock - Tooling and Generators]] · [[react-bedrock - Testing]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## Where things live

| Path | What |
| --- | --- |
| `src/locales/<locale>/<file>.json` | Translations, one file per namespace. `en` defines the keys |
| `src/core/i18n/resources.ts` | Registers every locale and namespace |
| `src/core/i18n/i18next.d.ts` | Typed keys |
| `src/core/i18n/i18n.ts` | Initialisation, `changeLocale`, `<html>` and formatter sync |
| `src/core/i18n/detect.ts` | Language detection |
| `src/core/i18n/zod-error-map.ts` | Translated Zod messages |
| `src/core/i18n/translate-key.ts` | `translateKey` for keys built at runtime |
| `src/lib/format.ts` | Date, currency and number formatting |
| `src/lib/format-locale.ts` | The language the formatters use, kept apart so date-fns stays out of the eager bundle |
| `src/components/layout/language-switcher.tsx` | The language menu |

File naming: a kebab-case file is the camelCase namespace.
`purchase-orders.json` holds the namespace `purchaseOrders`.

## Namespaces

| Namespace | Holds |
| --- | --- |
| `common` | Shared UI text: actions, status, pagination, theme, nav, page titles |
| `errors` | User-facing error messages, one per backend code under `errors:codes.<CODE>` |
| `validation` | Form messages and `validation:server.<CODE>` |
| one per feature | `items` for the reference feature |

## Using translations

```tsx
const { t } = useTranslation();          // default namespace: common
t('actions.close');

const { t: tItems } = useTranslation('items');
tItems('list.title');
t('items:list.title');                   // or a namespace prefix
```

## What is enforced and what is not

| Check | Enforced by |
| --- | --- |
| A key used in code exists | `pnpm typecheck`, through the typed keys |
| Every locale has every key | `pnpm typecheck` (each locale is typed as `typeof en`) |
| Locales have the same keys and no empty values | `src/core/i18n/resources.test.ts` |
| No text as a JSX child (`<p>Save</p>`) | ESLint `react/jsx-no-literals` |
| A string in braces (`{'Save'}`) | Nothing |
| Attribute strings: `aria-label`, `title`, `placeholder`, `alt` | Nothing |
| A string in a call: `notify.success('Saved')` | Nothing |

The last three are conventions. Translate them by hand.

## Adding a key

1. Add it to the namespace file in `src/locales/en/`.
2. Add it to every other locale. Typecheck fails while one is missing.

## Detection and switching

Detected once, when the app loads, in this order:

1. The saved choice: key `locale` under the storage prefix
   (`react-bedrock:locale` by default; the prefix comes from
   `VITE_APP_NAME`).
2. The first of `navigator.languages` that matches a bundled language. A
   regional tag such as `es-MX` matches `es`.
3. `VITE_DEFAULT_LOCALE`.

`<LanguageSwitcher />` calls `changeLocale(locale)` from `@/core/i18n`,
which switches and saves. `Header` and the login page mount it. Calling
`i18n.changeLanguage` directly switches without saving.

On every change:

- `<html lang>` and `dir` update.
- The formatters follow.
- The HTTP client sends the new `Accept-Language` on later requests. Data a
  backend already localised stays in the old language until refetched, so
  invalidate those queries if the backend localises content.

## Formatters

All in `@/lib/format`. Importing `date-fns` anywhere else fails lint.

| Helper | Example (en) |
| --- | --- |
| `formatDate(iso)` | Jan 5, 2026 |
| `formatDateTime(iso)` | Jan 5, 2026, 10:00 AM |
| `formatISODate(date)` | 2026-01-05, the local calendar day, for APIs |
| `formatRelative(iso)` | 3 days ago |
| `formatCurrency(1234.5)` | $1,234.50, currency from `VITE_DEFAULT_CURRENCY` |
| `formatNumber(1234567.8)` | 1,234,567.8 |
| `formatPercent(0.256)` | 25.6% |

- Every helper follows the UI language, or takes `{ locale }`.
- `formatCurrency` takes `{ currency }`; `formatNumber` takes any
  `Intl.NumberFormat` option.
- Date helpers return an empty string for an invalid date.
- Dates show in the browser's time zone.
- Call formatters in components that use `useTranslation()`, so they
  re-render when the language changes.

### The date-only trap

A DatePicker returns local midnight. `toISOString()` of that is the previous
day east of UTC: `2026-01-04T16:00:00.000Z` for UTC+8, which is my time
zone. Always send a date-only value with `formatISODate(date)`, never with
`toISOString()` or `JSON.stringify`.

`parseISO` reads a date-only string as local midnight, but a string with `Z`
as UTC.

## Keys built at runtime

Typed `t()` covers keys written in code. For keys that come from data, such
as backend error codes, use `translateKey(key)`, which returns `undefined`
when there is no translation.

Never pass it raw server text. Only codes matching `UPPER_SNAKE_CASE` are
safe: a key such as `constructor` would otherwise resolve to something that
is not a string. `getErrorMessage` and `applyServerErrors` already apply
that filter.

## Missing keys

In development, a key with no translation even in the `en` fallback logs
`Missing translation: <ns>:<key>` once. `translateKey` never logs.

## Adding a language

1. Add the code to `SUPPORTED_LOCALES` in `src/config/constants.ts`. Use a
   base code such as `pt`. Detection compares only the part before the `-`,
   so a regional code such as `pt-BR` would never be matched or restored.
2. Create `src/locales/<code>/` as a copy of every `en/*.json`, then
   translate.
3. Register it in `src/core/i18n/resources.ts`: import the JSON files, add
   `const xx: typeof en = { … }`, add it to `resources`.
4. End that block with `// plop:resources-xx`. Without it
   `pnpm gen feature` refuses to run and
   `src/test/plop-anchors.guard.test.ts` fails.
5. In `src/lib/format.ts`, import the locale from `date-fns/locale/<code>`
   and add it to `DATE_FNS_LOCALES`.
6. Add its endonym to `language.names` in every locale's `common.json`.
7. Add its endonym to `NAMES` in
   `src/components/layout/language-switcher.test.tsx`.
8. Run `pnpm typecheck && pnpm test`.

`VITE_DEFAULT_LOCALE`, the switcher and Storybook's Locale toolbar read
`SUPPORTED_LOCALES`, so they pick the language up automatically. Generator
output for the new language starts as a copy of the English text unless a
`plop/templates/feature/locale.<code>.json.hbs` exists.

### Right-to-left

`<html dir>` follows `i18n.dir()`. The layout then depends on the utilities
used: prefer logical ones (`ms-*`, `ps-*`, `text-start`). Some components
still use physical utilities. `SheetContent side="left"`, the mobile
navigation, stays on the left in an RTL language. Check the layout before
shipping one.

## Removing a language

Undo the steps: delete the folder, its block and imports in `resources.ts`,
its entries in `SUPPORTED_LOCALES` and `DATE_FNS_LOCALES`, its endonym in
the other locales, and its generator template if any. `pnpm typecheck`
lists what is left. At least one locale must stay.

## Open questions

- Malay and Chinese are not bundled. A Greenstem project built on the
  template needs both, plus English, so "adding a language" will run twice
  on day one. Worth shipping `ms` and `zh` in the template?
- Untranslated attribute strings and strings in calls are not linted. A
  custom ESLint rule or an i18n lint plugin could close that gap.
- RTL is only partly supported. Not a need today.

## Source docs

- `react-bedrock/docs/i18n.md` — files, namespaces, detection, formatters,
  adding and removing a language
- `react-bedrock/src/core/i18n/`, `src/lib/format.ts`, `src/locales/`
- `react-bedrock/e2e/i18n.spec.ts` — the language switch end to end

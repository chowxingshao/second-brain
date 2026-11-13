---
created: 2026-11-13
tags: [react-bedrock, frontend, react, decisions]
---

# react-bedrock - Decisions

Why the template is the way it is: the principles it was built from, the
choices fixed before the build, the rulings made during it, and the Design
System v2 decisions. Each entry gives the decision, the reason, and the
cost or the rejected alternative where the source records one.

Related: [[react-bedrock]] · [[react-bedrock - Architecture]] · [[react-bedrock - Auth and Security]] · [[react-bedrock - Design System]] · [[react-bedrock - Docker and Deployment]] · [[react-bedrock - Starting a New Project]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## Timeline

| Date | Event |
| --- | --- |
| 2026-09-30 | Build spec and plan written; first commit; phases 0 to 2 start |
| 2026-10-01 to 2026-10-02 | Feedback components, logger, errors, mocks, query client, formatters, auth, routing, the Items feature |
| 2026-10-07 to 2026-10-09 | Orval codegen, generators, Playwright, Docker, CI |
| 2026-10-13 | New-project guide, build record, `v0.1.0` tagged |
| 2026-10-15 | Design System v2 spec; phases 1 to 3 merged (pull requests 5 to 7) |
| 2026-10-16 | Phases 4 to 6 merged (pull requests 9 to 11); Dependabot bump of 29 packages |

## How it was built

The template was built by AI agents working from a written specification
and a phase-by-phase plan, with a ledger of rulings for every point where
the plan and reality disagreed.

- `docs/superpowers/TEMPLATE_BUILD_SPEC.md` is the specification.
- `docs/superpowers/plans/2026-09-30-react-bedrock-template.md` is the
  plan, 22,000 lines with full code.
- `docs/superpowers/plans/2026-09-30-react-bedrock-template-rulings.md`
  records each ruling with its reason and its cost if wrong.

Standing rulings for the whole build:

- **The spec is binding; the plan is its argument.** Where the plan's code
  failed a check or missed the spec, the fix followed the spec.
- **A pre-flight scan before each phase** graded problems as BLOCK, FAIL
  or WRONG before any task started.
- **Docs must match the code at every commit.** A doc that described
  something not yet built was marked "(planned)".
- **Tests must not depend on the developer's settings.** The suite was
  run under `VITE_DEFAULT_LOCALE=es` and a custom app name, and
  `vite.config.ts` pins `TZ`, the API base and the log level.

A new project deletes `docs/superpowers/`.

## The eight principles

From section 2 of the spec, marked non-negotiable.

| # | Principle | How it shows up |
| --- | --- | --- |
| 1 | One source of truth for design | `tokens.css` and the token guard |
| 2 | Wrap third-party libraries | The wrappers and `no-restricted-imports` |
| 3 | Server state is not client state | TanStack Query for data, Zustand for UI and session only |
| 4 | Every async view handles all states | `QueryState`, `AsyncBoundary`, the skeleton presets |
| 5 | Feature-based structure | `src/features/<name>` behind an `index.ts` |
| 6 | Validate at the boundaries | Zod on env, forms, responses, storage, URL |
| 7 | Fail loudly in dev, gracefully in prod | `ErrorState`, the logger |
| 8 | Accessible by default | `jsx-a11y`, axe in E2E, one `h1` per page |

## Decisions fixed before the build

Section 13 of the spec listed ten open decisions with a default for each.
The template shipped with the defaults.

| Decision | Chosen | Reason or consequence |
| --- | --- | --- |
| Auth strategy | httpOnly cookie session | No token is ever readable by JavaScript, so XSS cannot steal one. Bearer tokens stay possible behind `AuthStrategy` |
| Backend error shape | `{ code, message, details? }` | An assumption. One file, `src/core/api/errors.ts`, adapts it |
| Sample OpenAPI spec | A local fixture that mirrors the mocks | CI can regenerate the client without a reachable backend |
| CI | GitHub Actions | |
| Deployment target | Docker and nginx, deploy step left as a placeholder | The target differs per project |
| Bundled locales | `en` and `es` | Two languages prove the mechanism |
| Default look | Neutral, unbranded tokens | A template should not carry a brand |
| Error monitoring | Sentry adapter, off unless a DSN is set | No dependency on a service by default |
| Kind of app | Internal dashboards: a SPA, no SEO | No server rendering |
| Shared core package | Keep `src/core` in the template, but extractable | Hence the rule that `core` never imports features, layout or app |

## Architecture decisions

### Layers enforced by lint, not by convention

Rules that only live in a document are broken within weeks. Every layer
direction, wrapper and index rule is an ESLint zone or restricted import,
so a violation fails `pnpm lint`. See [[react-bedrock - Architecture]].

### Runtime configuration, one image for every environment

Configuration is read at container start from `config.js`, not baked in at
build time. The image that passed QA is the image that runs in production.

Cost: everything in `config.js` is public, and the entrypoint must be able
to write the file.

### The mock API is on by default

Ruling 70 kept `VITE_ENABLE_MOCKS` defaulting to `true`, so `pnpm dev`,
`docker compose up` and the demo all work with no backend and no `.env`.

Cost, accepted and documented: an unconfigured real deployment serves the
mocks and accepts the demo accounts. The docs state it prominently and the
app logs a warning.

### Do not fetch in route loaders

The router is created at import time, before the mock worker and the auth
adapter exist. Data is fetched in components through TanStack Query.

### Mock handlers read `schemas/` and `types/` directly

The test setup loads every handler. Importing a feature's index would load
its whole UI into every test file. One narrow ESLint exception allows the
deep import under `src/mocks` only.

### The secure cookie flag follows the protocol

Ruling 10 kept the `Secure` flag tied to HTTPS, against the spec's "Secure
in production". A production build served over plain HTTP, such as the
Docker demo on `localhost:8080`, could otherwise never set the cookie.

## Data and error decisions

| Decision | Reason |
| --- | --- |
| A transient refresh failure does not end the session (ruling 80) | A network blip would otherwise sign the user out |
| `allowAbsoluteUrls: false` on the HTTP client (rulings 81, 83) | Credentials and headers never reach another origin. An absolute URL is rebased onto the API base instead of rejected, which is accepted |
| Only `UPPER_SNAKE_CASE` server codes are used as translation keys (ruling 62) | Codes such as `constructor` or `__proto__` returned functions or garbage as translations |
| An error's `cause` is logged as a summary only (rulings 54, 59) | An Axios-shaped cause carries the request body, URL query and headers, which key-based redaction cannot see inside |
| Logged URLs are cut at the first `?` or `#` with `indexOf`, not a regex (ruling 71) | The regex failed to strip a query containing a line break |
| Logger de-duplication is severity-aware (ruling 46) | A `warn` for a failed query would otherwise swallow the later `error` that becomes a Sentry exception |
| An unexpected failure is logged at `error`, an `AppError` at `warn` (ruling 77) | A `TypeError` or `ZodError` was invisible in production at `warn` |
| Cancelled requests are neither toasted, logged nor retried (ruling 75) | They are not failures |
| `toAppError` and `describeError` never throw (ruling 79) | An odd thrown value made them throw while rendering the root fallback: a blank page and no log entry |
| Sentry gets its own thin re-export file (ruling 53) | The lazy chunk dropped from 446 kB to 88 kB |
| Sentry strips URL queries and drops console breadcrumbs (ruling 51) | Sentry 11 sent page URLs with queries and raw console arguments |

## UI decisions

| Decision | Reason |
| --- | --- |
| The Tooltip provides its own `TooltipProvider` (ruling 22) | A provider in `AppProviders` would have been dropped by later rewrites of that file |
| Overlay durations map to tokens; a `duration-\d+` guard rule (ruling 23) | Animation durations were not token-backed. The Sheet now opens in 300 ms instead of 500 ms |
| `aria-invalid:focus-visible:ring-destructive` (ruling 24) | A focused invalid control lost its visible focus ring |
| Persisted stores validate what they read through `merge` (rulings 25, 63) | A bad stored theme value crashed `ThemeToggle` |
| The Suspense fallback waits 350 ms; `QueryState` keeps 200 ms (ruling 39) | React holds a Suspense reveal about 300 ms after the fallback mounts |
| `placeholderData: keepPreviousData` in the DataTable pattern (ruling 41) | Without it the table unmounts on every page change and focus falls to the body |
| `DataTable` adds the current page size to its options (ruling 37, reversing 32) | URL-synced state makes an unlisted page size realistic, and the select was blank |
| `Button` has no default `type`; buttons inside forms set `type="button"` (rulings 38, 40) | A primitive-wide default would change every consumer. Left as an owner decision |
| `useConfirm` restores focus to the element that opened it (ruling 52) | Focus dropped to the body on Escape, Cancel and Confirm |
| The DatePicker exposes its value as an accessible description (ruling 101) | A labelled picker announced only its label, never the date |
| date-fns is imported by subpath (ruling 100) | The barrels loaded in every test file and slowed the suite |
| Date bounds in validation messages use `Intl.DateTimeFormat` (ruling 92) | Pulling date-fns into the error map would push the main chunk past 500 kB |
| `formatISODate` for date-only values (ruling 102) | `toISOString()` gives the previous day east of UTC |

## Design System v2 decisions

From the spec of 2026-10-15, section 3.

| # | Decision | Reason |
| --- | --- | --- |
| D1 | Identity is baked per project. No runtime presets | Matches the clone-and-customise model; least complexity |
| D2 | Motion is token CSS plus optional GSAP | The token layer is the reusable part. GSAP stays optional and reduced-motion-guarded |
| D3 | Icons are a barrel of component objects with a typed `<Icon>` wrapper | Follows shadcn's "component objects, not string keys" and gives a one-file set swap |
| D4 | Geometry is global knobs plus per-component shape variants | Covers "all borders thicker" and "these buttons are pills" |
| D5 | Token foundations expanded: type scale, density, focus, elevation, extra colour roles | They define identity as much as colour and radius do |
| D6 | Variant axes added: `tone`, Card `elevation`, `size` on inputs | Emphasis and density are core customisation axes |
| D7 | Phased delivery, rules enforced like the rest | Low risk for projects pulling updates |
| D8 | Docs are a multi-file rulebook, a customization page and a showcase | The rules-driven experience wanted |
| D9 | The showcase lives in Storybook, not in an app route | Keeps it out of every shipped bundle |

Non-goals, stated in the same spec:

- No runtime theme switching beyond light and dark.
- No new component library. shadcn's newer primitives (`Field`,
  `InputGroup`, `ToggleGroup`, `Alert`, `Drawer`) are not ported.
- No visual redesign of the default theme.
- No breaking change to the import surface beyond the icon migration.

The problem v2 solved: the first version was token-driven for colour and
radius only, so two projects built on it looked the same.

## Template lifecycle decisions

| Decision | Reason |
| --- | --- |
| The template is versioned by git tags, not `package.json` | `version` in `package.json` belongs to the app built from it |
| Projects keep the template as an `upstream` remote and merge | Shared history lets git merge each new version. "Use this template" cuts that link |
| Merge, never rebase, when pulling an update | After a merge git knows which template commits are in, so each conflict is resolved once |
| `CHANGELOG.md` is the template's record and is not edited downstream | An edited changelog conflicts on every update |
| "Action needed" marks changes that need work after a merge | The reader can scan for what to do |
| Generated API code is committed, with a CI drift check | The build needs no codegen step, and a stale client fails the pull request |
| Plop anchors are protected by a guard test | A deleted anchor would break every generator silently |

## Deferred or accepted as is

Recorded in the rulings as known gaps.

- A raw Axios error handed straight to the logger still dumps its config
  (ruling 67). Everything goes through `http`, which normalises it.
- Singular and plural in validation messages ("at least 1 items").
- Right-to-left layouts are only partly supported.
- No vendor chunk splitting; the bundle sizes are documented instead.
- `import-x/no-cycle` is not enabled; one cycle is avoided by a deep
  import.

## Open questions

- The rulings ledger starts at Phase 2. Phases 0 and 1 "ran before the
  ledger was started", so their decisions are not recorded.
- I read rulings 1 to 110 (phases 2 to 7). The ledger continues through
  phases 8 to 11 (codegen, generators, quality, Docker, docs), which this
  note covers only through the resulting docs.
- None of the ten pre-build defaults was confirmed against a real
  Greenstem backend. The error shape and the cookie session are the two
  most likely to need adapting.
- Will `src/core` be extracted into a shared package once two projects use
  the template? The structure allows it; nothing schedules it.

## Source docs

- `react-bedrock/docs/superpowers/TEMPLATE_BUILD_SPEC.md` — principles
  (section 2) and open decisions (section 13)
- `react-bedrock/docs/superpowers/plans/2026-09-30-react-bedrock-template-rulings.md`
  — the numbered rulings
- `react-bedrock/docs/superpowers/specs/2026-10-15-design-system-v2-design.md`
  — goals, non-goals and decisions D1 to D9
- `react-bedrock/docs/security.md`, `docs/state-management.md`,
  `CHANGELOG.md`
- `git log` of the repo, 2026-09-30 to 2026-10-16

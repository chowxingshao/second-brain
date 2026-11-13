---
created: 2026-11-11
status: active
tags: [project, react-bedrock, frontend, react, template]
---

# react-bedrock

React Bedrock is my starter template for React + TypeScript single-page apps.
Design tokens, a component library, data fetching, cookie-session auth,
translations, error handling, logging, tests, code generators, Docker and CI
are already wired up. A new project clones it, rebrands it, connects its API
and deletes the example feature.

Related: [[Work]] · [[React]] · [[Frontend]] · [[Design]] · [[Full Stack]]

## Project Overview

**Added to vault**: 2026-11-11 (as `Frontend-Template`; renamed after the repo
on 2026-11-13)
**Started**: 2026-09-30 (first commit)
**Target Completion**:
**Status**: Active. `v0.1.0` tagged 2026-10-13; Design System v2 is merged but
unreleased
**Repository**: https://github.com/chowxingshao/react-bedrock
**Local folder**: `../Frontend-Template/react-bedrock`, relative to the vault
(not in git)
**Scope of this note set**: `react-bedrock` only. `canvas-base`, the Astro
static-site starter in the same local folder
(https://github.com/chowxingshao/canvas-base), is not covered.

## Notes in this project

**How it is built**

- [[react-bedrock - Architecture]] - layers, folder map, import rules, config
  and env
- [[react-bedrock - State and Routing]] - where state lives, router, guards,
  shared hooks
- [[react-bedrock - Data Fetching and API Codegen]] - the HTTP client, TanStack
  Query, Orval, MSW mocks
- [[react-bedrock - Auth and Security]] - cookie sessions, permissions, CSP,
  headers
- [[react-bedrock - Forms and Validation]] - React Hook Form, Zod, server
  errors on fields
- [[react-bedrock - Translations and Formatting]] - i18next, typed keys,
  locale-aware formatters
- [[react-bedrock - Errors and Logging]] - error boundaries, the redacting
  logger, notifications, storage wrappers

**How it looks**

- [[react-bedrock - Design System]] - tokens, components, variants, icons,
  motion, Storybook
- [[react-bedrock - UI Rulebook]] - the styling, composition, forms and icon
  rules and what enforces each

**How it is used and shipped**

- [[react-bedrock - Example Feature]] - the reference "Items" feature, end to
  end
- [[react-bedrock - Tooling and Generators]] - Plop generators, lint, hooks,
  scripts, contributing
- [[react-bedrock - Testing]] - Vitest, guard tests, MSW, Playwright and axe
- [[react-bedrock - Docker and Deployment]] - the image, runtime config, CI/CD
- [[react-bedrock - Starting a New Project]] - the new-project checklist and
  pulling template updates

**Why it is the way it is**

- [[react-bedrock - Decisions]] - dated log of design decisions and their
  reasons

## Context

- **Problem**: every new React app repeated the same setup: tokens, an HTTP
  client, auth, translations, tests, CI. The template does it once, with the
  conventions enforced by lint and tests instead of by memory.
- **Neutral by design**: no brand, no product. The look is changed in one
  token file, the icon set in one barrel file.
- **Built for AI agents as well as people**: `CLAUDE.md` in the repo is a
  short map plus ten rules, and most of those rules fail `pnpm lint`,
  `pnpm typecheck` or `pnpm test` when broken.
- **Sibling templates**: [[flutter-bedrock]] and
  [[modulith-backend]].

## Stack

| Area | Choice |
| --- | --- |
| Language and build | TypeScript 6 (strict), React 19, Vite 8, pnpm 12, Node 24 LTS |
| UI | Tailwind CSS v4, shadcn/ui on Radix, lucide icons, Sonner toasts, Storybook 10 |
| Data | TanStack Query v5, one Axios client, Zod 4, Orval codegen, MSW mocks |
| State | TanStack Query for server data, Zustand for UI and session, the URL for filters and pages |
| App | React Router v8 (lazy routes, guards), cookie-session auth with permissions, i18next (en, es), error boundaries, a redacting logger with optional Sentry |
| Quality | ESLint (type-aware, with architecture rules), Prettier, Vitest + Testing Library, Playwright + axe, Husky + commitlint |
| Delivery | Docker with nginx and runtime configuration, GitHub Actions, Dependabot |

## Structure

| Path | Holds |
| --- | --- |
| `src/app/` | Composition root: providers, router, thin route pages, navigation |
| `src/config/` | Validated env, constants, typed paths, permissions, feature flags |
| `src/core/` | Infrastructure: api, auth, errors, i18n, logger, notify, storage |
| `src/components/` | `ui/` design system, `feedback/` async states, `layout/` app shell, `showcase/` Storybook helpers |
| `src/features/` | Business features. `example/` is the reference "Items" feature |
| `src/api/generated/` | Orval output. Never edited by hand |
| `src/hooks/`, `src/lib/`, `src/stores/` | Shared hooks, pure utilities, Zustand stores |
| `src/locales/`, `src/mocks/`, `src/styles/`, `src/test/` | Translations, MSW handlers, tokens and globals, test setup and guard tests |
| `docs/` | One page per topic, plus `docs/rules/` (the rulebook) |
| `e2e/`, `plop/`, `docker/`, `openapi/`, `scripts/` | Playwright tests, generator templates, container files, the API spec, repo tooling |

Detail: [[react-bedrock - Architecture]].

## The ten rules

From the repo's `CLAUDE.md`. Each links to the note that explains it.

| # | Rule | Enforced by |
| --- | --- | --- |
| 1 | Design values come only from `src/styles/tokens.css` | Guard test ([[react-bedrock - UI Rulebook]]) |
| 2 | Use the wrappers (`http`, `notify`, `logger`, storage, formatters, `env`), never the raw library | ESLint ([[react-bedrock - Architecture]]) |
| 3 | Server data stays in TanStack Query; filters and pages go in the URL | Convention ([[react-bedrock - State and Routing]]) |
| 4 | Async views handle loading, empty, error and success | Convention ([[react-bedrock - Design System]]) |
| 5 | Import features and core modules only through their index; respect the layers | ESLint |
| 6 | Zod at the boundaries: API responses, forms, env | Convention ([[react-bedrock - Forms and Validation]]) |
| 7 | User-facing text goes through `t()` with the key in every locale | Typecheck and test for keys, ESLint for JSX text only ([[react-bedrock - Translations and Formatting]]) |
| 8 | Links use `paths.*`; permissions use `<Can>` or `RequirePermission` | Convention ([[react-bedrock - Auth and Security]]) |
| 9 | Labelled controls, keyboard support, one `h1` per page | Partly: `jsx-a11y` and E2E axe ([[react-bedrock - Testing]]) |
| 10 | Errors fail loudly in development, gracefully in production | Convention ([[react-bedrock - Errors and Logging]]) |

Before finishing any change: `pnpm lint && pnpm typecheck && pnpm test`.

## Things that surprise

- **The mock API is on unless switched off.** An unset `VITE_ENABLE_MOCKS`
  means mocks are on in `pnpm dev`, in the production build and in the Docker
  image. Every real deployment must set it to `false`. See
  [[react-bedrock - Docker and Deployment]].
- **One image for every environment.** Configuration is read at container
  start, not baked in at build time.
- **Permission checks in the UI are cosmetic.** They decide what is shown; the
  API is the authority.
- **The template is versioned by git tags**, not by `package.json`. The
  `version` there belongs to the app built from it.
- **Projects keep the template as a git remote** (`git clone -o upstream`) so
  they can pull later versions. "Use this template" on GitHub breaks that. See
  [[react-bedrock - Starting a New Project]].

## Versions

| Version | Date | What |
| --- | --- | --- |
| `v0.1.0` | 2026-10-13 | First version: the full template |
| Unreleased | 2026-10-15 to 2026-10-16 | Design System v2, phases 1 to 6: new tokens, variant axes, the icon barrel, the motion layer, the rulebook, the Storybook showcase |

The unreleased work carries five "Action needed" changes for projects already
built on `v0.1.0`: the `SelectTrigger` size scale, `Input` losing the native
`size` attribute, `lucide-react` allowed only in the icon barrel, GSAP allowed
only in `useGsap`, and ad-hoc `@keyframes` now failing the token guard.

## Repo facts

- Branch `main`, 210 commits from 2026-09-30 to 2026-10-16, 11 pull requests.
- Authors: `chowxingshao` (202), `chowxingshao-greenstem` (6), Dependabot (2).
- MIT licence.
- Docs: `docs/` has 19 topic pages, 4 rulebook pages in `docs/rules/`, and
  `docs/superpowers/` with the build spec, the rulings and the phase plans the
  template was built from.
- Local checkout on 2026-11-12: an untracked `AGENTS.md`, a copy of
  `CLAUDE.md` with only the heading changed.
- Open Dependabot branches on the remote, including a major bump of
  `@hookform/resolvers` to 6.0.0.

## Objectives

<!-- Yours to fill in: what does done look like for this project? -->

- [ ]

## Success Criteria

<!-- How will we know this is complete? -->

## Progress Log

### 2026-11-11 - Added to vault

- Project note created by the setup wizard as `Frontend-Template`.

### 2026-11-12 - Hub note written

- Decision: the vault project is the repo, not `Frontend-Template`. Reason:
  `Frontend-Template` is only a local folder holding two unrelated repos, and
  the project I work on is `react-bedrock`.
- Decision: project notes record the GitHub URL and a vault-relative local
  folder, never an absolute path. Reason: the vault is pulled on other
  computers where the absolute path is wrong.

### 2026-11-13 - Folder renamed to `react-bedrock`

- Decision: a single-repo project folder is named after its repo. Reason: one
  naming rule for every project, so a note is found by the repo it describes.
- Added 15 topic notes. They are written from the repo's own docs, with the
  facts that matter checked against the code: env variables, routes,
  permissions, lint zones, workflows, guard tests, Docker and pnpm settings.
- Nothing was run. No build, no tests, no container.

## Possible issues found while writing the notes

Found by reading code and docs, not by running anything. Confirm before
acting.

- **Release-age delay is documented but not configured.** `docs/security.md`
  says pnpm waits a day before installing a new release
  (`minimumReleaseAge`). `pnpm-workspace.yaml` does not set it. See
  [[react-bedrock - Auth and Security]].
- **Design System v2 has no version tag.** Six phases merged by 2026-10-16
  with five "Action needed" changes, all still under "Unreleased". A project
  on `v0.1.0` has nothing to merge to.
- **`docs/design-system.md` is behind the code.** Its token table still says
  the density tokens have no utilities "yet" and that no component uses the
  type scale, although Phase 2 shipped sizes on the density tokens. See
  [[react-bedrock - Design System]].
- **An unconfigured deployment serves the mock API** and accepts the demo
  accounts. By design, but the only visible sign is the login page. See
  [[react-bedrock - Docker and Deployment]].
- **The shipped workflows rebuild per environment**, against the "one build,
  every environment" principle. Promotion must be wired by hand.
- **Three manual lists have no guard test**: the store reset list in
  `src/test/setup.ts`, `BUILD_ENV` in `playwright.config.ts`, and the
  variable table in `docs/docker.md`. See [[react-bedrock - Testing]].
- **Four Dependabot branches are open**, one a major bump of
  `@hookform/resolvers` to 6.0.0.
- **`AGENTS.md` is untracked** in the local checkout: a copy of `CLAUDE.md`
  with only the heading changed.

## Open Questions

- Should `canvas-base` get its own project note?
- When does the Design System v2 work get a version tag?
- Which Greenstem project is built on the template first? Its backend decides
  whether the cookie session, the `/api` proxy and the error shape fit. See
  [[react-bedrock - Starting a New Project]].
- Should Malay and Chinese ship in the template beside English and Spanish?
- The template only ships a Linux nginx image. Is an IIS recipe needed for
  on-prem Windows servers?

## Next Actions

- [ ] Fill in Objectives, Success Criteria and Target Completion
- [ ] Tag the Design System v2 work as a release
- [ ] Triage the possible issues above
- [ ] Review the open Dependabot pull requests
- [ ] Decide whether `AGENTS.md` should be committed

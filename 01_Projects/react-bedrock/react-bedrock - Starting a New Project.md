---
created: 2026-11-13
tags: [react-bedrock, frontend, react, checklist]
---

# react-bedrock - Starting a New Project

The checklist for turning the template into a real app, and for pulling
later template versions into that app. Condensed from the repo's
`docs/starting-a-new-project.md`. Steps 1 to 10 are for the first day;
step 11 repeats for every template release.

Related: [[react-bedrock]] · [[react-bedrock - Design System]] · [[react-bedrock - Example Feature]] · [[react-bedrock - Translations and Formatting]] · [[react-bedrock - Docker and Deployment]] · [[react-bedrock - Tooling and Generators]] · [[react-bedrock - Decisions]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## Before starting

- The commands are for a POSIX shell. On Windows use Git Bash.
- Step 1 decides whether template updates can ever be pulled. It cannot be
  changed afterwards without conflicts in nearly every file.

## 1. Create the repository

**Keep the link to the template (recommended):**

```bash
git clone -o upstream <template-url> my-app
cd my-app
git remote add origin <your-repo-url>
git remote set-url --push upstream DISABLE
```

The last line makes sure a push can never reach the template.

**Or start clean, with no link**: "Use this template" on GitHub, or a
`--depth 1` clone with `.git` removed. The history then shares nothing
with the template and updates cannot be merged.

Then, either way:

- [ ] Delete `docs/superpowers/` (the plan the template was built from).
- [ ] `pnpm install`, then `pnpm lint && pnpm typecheck && pnpm test`.
- [ ] Commit: `chore: start from the template`. Later steps use
      `git grep`, which only searches tracked files.

## 2. Name the app

Make the rename one commit of its own, so later update conflicts are easy
to read.

- [ ] `package.json`: set `name`. `version` starts at `0.1.0`.
- [ ] Set `VITE_APP_NAME` in `.env` files and each environment. That alone
      changes the tab title, sidebar, login page and storage prefix.
- [ ] To change the built-in default, find every occurrence:

```bash
git grep -n -i -e "react bedrock" -e "react-bedrock" -- . ":!src/api/generated" ":!docs"
```

- [ ] Replace `public/favicon.svg`.

Where the matches are: `src/config/env.ts`, `index.html`, `.env.example`,
`docker-compose.yml`, `Dockerfile`, `package.json`,
`openapi/openapi.yaml`, `.github/workflows/ci.yml`,
`playwright.config.ts`, `scripts/docker-smoke-test.sh` and a few tests.

Traps:

- `src/stores/theme-bootstrap.test.ts` fails until `index.html` and
  `src/config/env.ts` agree on the name.
- The title in `openapi/openapi.yaml` is copied into the generated client.
  Run `pnpm codegen:api` after changing it.
- Renaming changes the storage prefix, so saved preferences reset.

Check: `pnpm dev` shows the name in the tab and sidebar; `pnpm test`
passes.

## 3. Brand it

- [ ] Edit `src/styles/tokens.css` only: `--primary` and
      `--primary-foreground` in the light, dark and fallback blocks;
      `--radius`; the font.
- [ ] Keep text contrast at 4.5:1 and `--ring` at 3:1.
- [ ] Run `pnpm format`.
- [ ] For more than colour, radius and font, follow the customization
      checklist in [[react-bedrock - Design System]].

Check: `pnpm storybook` shows every component in the new look, light and
dark. `pnpm test` and `pnpm test:e2e` pass; the axe checks catch contrast
problems.

## 4. Languages and currency

- [ ] Set `VITE_DEFAULT_LOCALE` and `VITE_DEFAULT_CURRENCY`.
- [ ] Add or remove languages by the steps in
      [[react-bedrock - Translations and Formatting]].

Removing `es` breaks tests that use Spanish as their second language:
thirteen unit test files and two E2E specs. Find them:

```bash
git grep -l -E "'es'|\"es\"|Español" -- src e2e ":!src/locales" ":!src/api/generated"
```

Point each at the new second language, or drop its Spanish cases.

Check: the switcher lists exactly the project's languages.

## 5. Connect the API

- [ ] **Development**: in `.env.local` set
      `API_PROXY_TARGET=http://localhost:<port>` and
      `VITE_ENABLE_MOCKS=false`. Leave `VITE_API_BASE_URL=/api`. Restart
      `pnpm dev`.
- [ ] **Error format**: the template expects
      `{ code, message, details? }` with field errors in `details.fields`.
      If the backend differs, adapt `errorBodySchema` and `getFieldErrors`
      in `src/core/api/errors.ts`. Nothing else parses error bodies.
- [ ] Translate backend error codes under `errors:codes.<CODE>`.
- [ ] **Auth**: adjust the four paths in
      `src/core/auth/cookie-strategy.ts`, or write another `AuthStrategy`.
- [ ] **Typed client**: replace `openapi/openapi.yaml` with the real spec,
      run `pnpm codegen:api`, commit `src/api/generated`.
- [ ] Give the spec's auth operations the `override.operations` entries in
      `orval.config.ts`.
- [ ] **Mocks**: replace the demo handlers with ones shaped like the real
      API as features are built.

Notes:

- The proxy forwards the path unchanged, so the backend receives
  `/api/auth/login`. Serve it under `/api`, or add a `rewrite` to the
  proxy in `vite.config.ts` and to the nginx template.
- If the spec lives at a URL, commit a copy and point Orval at the copy.
  CI regenerates the client on every pull request and should not depend
  on the backend being reachable.

Check: with mocks off, sign-in works against the backend.

## 6. Remove the example feature

Generate the first real feature before deleting Items:

```bash
pnpm gen feature <plural> <singular> y
```

Delete:

- [ ] `src/features/example/`
- [ ] `src/app/routes/items/`
- [ ] `src/locales/en/items.json`, `src/locales/es/items.json`
- [ ] `src/mocks/handlers/items.ts`, `items.test.ts`,
      `src/mocks/fixtures/items.ts`
- [ ] `e2e/items.spec.ts`

Remove the registrations:

- [ ] `src/core/i18n/resources.ts`: the `items` imports and entries
- [ ] `src/mocks/handlers.ts`: `itemHandlers`
- [ ] `src/mocks/db.ts`: `items` and `createItemFixtures`
- [ ] `src/config/paths.ts`: `items`
- [ ] `src/config/features.ts`: `itemsExport`. Put another flag in its
      place, because two tests need one
- [ ] `src/app/router.tsx`: the four items routes
- [ ] `src/app/navigation.ts`: the Items entry and its icon import
- [ ] `src/app/routes/dashboard.tsx`: the "Browse items" link
- [ ] `openapi/openapi.yaml`: the `items` tag, paths and schemas, then
      `pnpm codegen:api`

Permissions:

- [ ] Replace `items.*` in `src/config/permissions.ts`.
- [ ] Give the demo users in `src/mocks/fixtures/users.ts` the new ones.
- [ ] Guard the generated route and add `permission` to its sidebar entry.

Let the tools list the rest:

```bash
pnpm typecheck
pnpm lint
pnpm test
git grep -n -e "'items\." -e "features/example" -e "item-0" -- src e2e ":!src/api/generated"
git grep -n -i "items" -- e2e
```

What they turn up:

- Tests that use `items.*` as sample permissions: `src/core/auth/`,
  `session-store.test.ts`, `app-shell.test.tsx` and its story.
- `src/config/paths.test.ts`, `src/app/router.test.tsx`.
- `src/api/generated-client.test.tsx`: five tests use the items hooks.
  Keep the `useLogin` test.
- `e2e/auth.spec.ts`, `navigation.spec.ts`, `a11y.spec.ts`.
- Locale keys `nav.items`, `dashboard.goToItems`,
  `errors:codes.ITEM_LOCKED`.

Check:
`pnpm lint && pnpm typecheck && pnpm test && pnpm build && pnpm test:e2e`.

## 7. Error monitoring (optional)

- [ ] Set `VITE_SENTRY_DSN` per environment. The Docker image adds the
      DSN's origin to its CSP by itself.

## 8. Repository, CI and deployment

- [ ] `git push -u origin main`; check CI passes.
- [ ] Set up branch protection.
- [ ] Fill in the deploy step in `.github/workflows/deploy.yml`, then set
      `DEPLOY_ENABLED=true`.
- [ ] Optional: `DOCKER_PUBLISH=false` to publish no image;
      `STORYBOOK_PAGES=true` to publish Storybook.
- [ ] **Set `VITE_ENABLE_MOCKS=false` in every real environment.**

Detail in [[react-bedrock - Docker and Deployment]].

## 9. Documentation

- [ ] Update `README.md` and `CLAUDE.md`.
- [ ] Rewrite the passages in `docs/` that describe the example feature,
      and replace the template's name in examples.
- [ ] Run `pnpm format`.
- [ ] Replace the licence, or put your own name in the MIT copyright line.
- [ ] `CHANGELOG.md`: leave it untouched if the link was kept, so it never
      conflicts. Keep release notes elsewhere. After a clean start, delete
      it.

## 10. Final check

```bash
pnpm lint && pnpm typecheck && pnpm test && pnpm build && pnpm test:e2e
docker compose up --build
```

Open `http://localhost:8080`, sign in, click through the first feature.

## 11. Later: pull template updates

Works only if the link was kept in step 1. `git remote -v` should list
`upstream`. Without it, compare two tags on GitHub and copy changes by
hand.

How versions work:

- The template tags every version `vX.Y.Z` and describes it in
  `CHANGELOG.md`.
- The `version` in `package.json` belongs to the app, not the template.
- A changelog entry marked **Action needed** requires something after the
  merge: a command, a variable, a file to adjust.

Each update:

```bash
git fetch upstream --tags
git show upstream/main:CHANGELOG.md
git switch -c update-template
git merge upstream/main
```

- To stop at one version, merge its tag: `git merge v0.2.0`.
- Merge, do not rebase. After a merge git knows which template commits are
  already in, so each conflict is resolved once.

Usual conflicts:

| File | Resolution |
| --- | --- |
| `package.json`, `pnpm-workspace.yaml` | Keep your name and version; take the template's dependency and script changes |
| `pnpm-lock.yaml` | `git checkout --theirs pnpm-lock.yaml`, then `pnpm install` |
| `openapi/openapi.yaml`, `src/api/generated` | Keep yours, run `pnpm codegen:api`, commit |
| Files where the app was renamed | Keep your name; take the other changes |
| Files with `// plop:` anchors, `common.json` | Keep both sides' lines and the anchor comments |
| `docs/superpowers/` | Keep it deleted: `git rm -r docs/superpowers` |
| `README.md`, `CLAUDE.md`, `docs/` | Keep yours, then read the template's change and port what applies |
| `CHANGELOG.md` | Take the template's: `git checkout --theirs CHANGELOG.md` |

Then:

```bash
pnpm install && pnpm lint && pnpm typecheck && pnpm test && pnpm build
```

Commit the merge with `git commit --no-edit`, push the branch, and merge
it through a pull request.

### Keeping updates small

- Put code in generated features and new files. New files never conflict.
- Change the look in `src/styles/tokens.css` only.
- Do not move, rename or reformat template files without a reason.
- Pull every version when it comes out.
- Never push to `upstream`.

## Open questions

- No project has been started from the template yet as far as these notes
  know, so the checklist is untested outside the template's own CI.
- The first update a project on `v0.1.0` will pull is Design System v2,
  with five "Action needed" entries. It needs a version tag first.
- Removing `es` touches fifteen test files. Making the tests'
  second language a single constant would cut that to one edit.
- Step 5 assumes a backend that serves under `/api`. Greenstem's .NET APIs
  use `/api/v1`. Confirm whether `VITE_API_BASE_URL=/api/v1` with the
  proxy is enough.

## Source docs

- `react-bedrock/docs/starting-a-new-project.md` — all eleven steps
- `react-bedrock/docs/customization.md` — the look
- `react-bedrock/docs/i18n.md` — adding and removing a language
- `react-bedrock/CHANGELOG.md` — versions and "Action needed" entries

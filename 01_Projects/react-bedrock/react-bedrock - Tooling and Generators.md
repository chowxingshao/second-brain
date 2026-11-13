---
created: 2026-11-13
tags: [react-bedrock, frontend, react, tooling]
---

# react-bedrock - Tooling and Generators

The Plop generators, every script, the lint and format setup, git hooks,
and the contribution workflow. What the lint rules enforce architecturally
is in [[react-bedrock - Architecture]]; CI is in
[[react-bedrock - Docker and Deployment]].

Related: [[react-bedrock]] · [[react-bedrock - Architecture]] · [[react-bedrock - Example Feature]] · [[react-bedrock - Testing]] · [[react-bedrock - Docker and Deployment]] · [[react-bedrock - Translations and Formatting]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## Scripts

| Script | Does |
| --- | --- |
| `pnpm dev` | Dev server with hot reload at `http://localhost:5173` |
| `pnpm build` | Type-check, then build to `dist/` |
| `pnpm preview` | Serve the production build at `http://localhost:4173` |
| `pnpm typecheck` | `tsc -b` over the app, tooling and E2E projects |
| `pnpm lint` | ESLint with zero warnings, then `prettier --check` |
| `pnpm lint:fix` | Auto-fix ESLint and Prettier issues |
| `pnpm format` | Prettier over everything |
| `pnpm test`, `test:watch`, `test:coverage` | Vitest |
| `pnpm test:e2e`, `test:e2e:ui` | Playwright |
| `pnpm storybook`, `storybook:build` | Component catalogue at port 6006, or a static build |
| `pnpm analyze` | Build and open a bundle treemap |
| `pnpm codegen:api` | Orval: typed API hooks from `openapi/openapi.yaml` |
| `pnpm gen` | The Plop generators |
| `pnpm ui:add <name>` | Add a shadcn/ui component, adjusted to the repo's rules |
| `pnpm docker:up`, `docker:dev`, `docker:down` | Docker shortcuts |

Requirements: Node.js 24 LTS (24.15 or newer; `.nvmrc` says `24`) and
pnpm 12, pinned in `package.json#packageManager`.

## Generators

`pnpm gen` opens a menu. Passing every answer skips the prompts, which is
required where there is no terminal (a script, CI, an AI agent).

| Command | Creates |
| --- | --- |
| `pnpm gen feature <plural> <singular> <y\|n>` | `src/features/<plural>/` with types, schema, API service, keys, hook, list page and test, index; a locale file per language; a mock handlers file. With `y`: a route, a `paths` entry and a sidebar link |
| `pnpm gen component <name> <ui\|feedback\|feature:<feature>>` | Component, story and test |
| `pnpm gen page <name> "<Title>"` | `src/app/routes/<name>.tsx`, registered in `paths.ts` and `router.tsx`, title in every locale |
| `pnpm gen hook <name>` | `src/hooks/use-<name>.ts` and a test |
| `pnpm gen store <name>` | `src/stores/<name>-store.ts` with selector hooks and a test |

### How they behave

- **Names** are lower-case words joined by single dashes
  (`purchase-orders`). A word after a dash must start with a letter, so
  `order-v2` works and `top-10-items` is refused.
- **Nothing is overwritten and nothing is half-written.** Before the first
  write a generator checks that none of its files exist, that every anchor
  is in place exactly once, and that its names are free. On a failure it
  lists every problem and writes nothing.
- **Naming in the output**: files and folders use kebab-case, identifiers
  use the other cases. `purchase-orders` gives `purchase-orders.json` and
  `handlers/purchase-orders.ts`, but the namespace `purchaseOrders`,
  `paths.purchaseOrders` and `usePurchaseOrders`.
- **Output is lint-clean.** Every generator ends by running `eslint --fix`
  and Prettier on the files it touched.
- **Languages are the folders in `src/locales`.** Adding or removing a
  language needs no change to the generators.

### Anchors

Generators insert code at `// plop:…` comment lines.

| Anchor | File |
| --- | --- |
| `resources-imports`, `resources-<code>` (one per locale) | `src/core/i18n/resources.ts` |
| `handlers-imports`, `handlers` | `src/mocks/handlers.ts` |
| `paths` | `src/config/paths.ts` |
| `routes` | `src/app/router.tsx` |
| `nav-imports`, `nav` | `src/app/navigation.ts` |
| The `"nav"` and `"pages"` objects | Each locale's `common.json` |

Do not delete or rename an anchor. `src/test/plop-anchors.guard.test.ts`
fails when one is missing or appears twice.

### After generating a feature

- Translate the non-English locale files. They start as copies of the
  English text.
- Add permissions in four places: `src/config/permissions.ts`, a
  `<RequirePermission>` in the route module, the demo users' lists in
  `src/mocks/fixtures/users.ts`, and `permission` on the sidebar entry.
  Without the fixtures step both demo accounts see "Access denied".
- Replace the demo mock data.
- Swap the placeholder `Package` sidebar icon for a fitting alias from the
  icon barrel.
- For a new store, add it to the reset list in `src/test/setup.ts`.

### Templates

`plop/templates/<generator>/*.hbs`. To change what is generated, change
the template. A `locale.<code>.json.hbs` next to `locale.json.hbs` gives
one language its own starting text; `locale.es.json.hbs` is the example.

CI runs every generator and then the full gate, so a template that
produces failing code is caught.

## Adding a shadcn component

`pnpm ui:add <name>` runs the shadcn CLI and then `scripts/ui-add.mjs`,
which rewrites the fetched file to the repo's rules. Details and the
rewrite table are in [[react-bedrock - Design System]].

## ESLint

`eslint.config.js`, flat config, type-aware, zero warnings allowed.

| Plugin | For |
| --- | --- |
| `typescript-eslint` | Type-aware TypeScript rules |
| `eslint-plugin-react`, `react-hooks`, `react-refresh` | React |
| `eslint-plugin-jsx-a11y` | Accessibility |
| `eslint-plugin-import-x` | Import order and the layer zones |
| `@tanstack/eslint-plugin-query` | TanStack Query usage |
| `eslint-plugin-storybook` | Stories |
| `eslint-config-prettier` | Turns off rules that clash with Prettier |

The custom restrictions (layers, wrappers, feature and core indexes,
browser globals, JSX text) are described in
[[react-bedrock - Architecture]]. Import order is auto-fixable with
`pnpm lint:fix`. Generated API code is excluded.

## Prettier

`.prettierrc.json`: print width 100, single quotes, trailing commas
everywhere, and `prettier-plugin-tailwindcss`, which sorts class names
inside `cn`, `cva` and `clsx` calls too.

`pnpm lint` includes `prettier --check`, so a formatting slip fails lint.
Run `pnpm format` after editing `tokens.css`, docs or anything with wide
tables.

## TypeScript

TypeScript 6, strict. Three projects referenced from `tsconfig.json`:
`tsconfig.app.json`, `tsconfig.node.json` and `tsconfig.e2e.json`.

## Git hooks

Installed by `pnpm install` through Husky.

| Hook | Runs |
| --- | --- |
| `pre-commit` | `lint-staged`: ESLint `--fix` and Prettier on staged files only |
| `commit-msg` | `commitlint`: rejects messages that are not Conventional Commits |

Set `HUSKY=0` to skip installing hooks in CI images and Docker builds.

Other repo files: `.editorconfig` (UTF-8, LF, two-space indent),
`.gitattributes`, `components.json` (shadcn config).

## pnpm settings

`pnpm-workspace.yaml` holds the package-manager settings: the install
scripts that are allowed to run, two version overrides and one ignored
audit advisory. The reasons are in [[react-bedrock - Auth and Security]].

## Bundle analysis

`pnpm analyze` builds in `analyze` mode and opens `stats.html`, a treemap
with gzip and brotli sizes. With `CI=true` it writes the file without
opening a browser. Check it before and after adding a dependency.

## Contributing

1. Branch from `main`: `feat/<name>`, `fix/<name>`, `chore/<name>`.
2. Small commits in Conventional Commits form:
   `type(optional-scope): summary`. Types: `feat`, `fix`, `docs`, `style`,
   `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
3. Before pushing: `pnpm lint && pnpm typecheck && pnpm test`.
4. Open a pull request and fill in the checklist.

Pull request checklist, from `.github/pull_request_template.md`:

- Lint, typecheck and tests pass locally.
- New UI text exists in every locale.
- Async views handle loading, empty, error and success.
- No new direct imports of wrapped libraries.
- Docs in `docs/` updated for any new module or convention.

Recommended branch protection for `main`:

- Require a pull request with one approval, stale approvals dismissed.
- Require the four CI jobs and an up-to-date branch.
- Block force pushes and deletions; require linear history.
- Allow only squash merging, with the pull-request title, written as a
  Conventional Commit, as the commit message.

## Dependency updates

Dependabot opens weekly pull requests:

- One grouped pull request for npm minor and patch updates.
- One per npm major.
- One for GitHub Actions.
- None for the Docker base images until they are pinned by digest.

Held back on purpose:

- ESLint majors and TypeScript minor and major releases, until
  `eslint-plugin-react`, `eslint-plugin-jsx-a11y` and `typescript-eslint`
  support them.
- Node.js majors. Move `.nvmrc`, `engines`, `@types/node` and both
  Dockerfiles together, by hand.

An Orval update changes `src/api/generated`, so that pull request fails CI
until `pnpm codegen:api` is run and committed.

## Open questions

- Four Dependabot branches are open on the remote, including a major bump
  of `@hookform/resolvers` to 6.0.0. Not reviewed yet.
- The feature generator creates a read-only list only. See
  [[react-bedrock - Example Feature]].
- The store generator does not add the store to the test reset list.
- The repo has `CLAUDE.md` tracked and an untracked `AGENTS.md` copy.
  Decide whether both should be committed, and how they stay in step.

## Source docs

- `react-bedrock/docs/generators.md` — the generators, anchors, the
  "After generating" list
- `react-bedrock/docs/contributing.md` — workflow, hooks, CI, branch
  protection, dependency updates
- `react-bedrock/plopfile.js`, `plop/templates/`
- `react-bedrock/eslint.config.js`, `.prettierrc.json`,
  `lint-staged.config.js`, `commitlint.config.js`, `.husky/`
- `react-bedrock/package.json`, `pnpm-workspace.yaml`

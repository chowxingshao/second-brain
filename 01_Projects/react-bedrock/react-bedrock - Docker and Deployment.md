---
created: 2026-11-13
tags: [react-bedrock, frontend, react, docker, deployment]
---

# react-bedrock - Docker and Deployment

The production image, runtime configuration, the API proxy, the dev
container, the GitHub Actions workflows, releasing, and what a real
deployment must set. The security side of the image (headers, CSP, upstream
TLS) is in [[react-bedrock - Auth and Security]].

Related: [[react-bedrock]] · [[react-bedrock - Auth and Security]] · [[react-bedrock - Architecture]] · [[react-bedrock - Testing]] · [[react-bedrock - Starting a New Project]] · [[react-bedrock - Decisions]] · [[React]] · [[Frontend]]

Last checked against source: 2026-11-13

## The one thing to remember

**Set `VITE_ENABLE_MOCKS=false` on every real deployment.**

Unset means `true`. The image always contains the mock worker and the demo
accounts, so with the variable unset the app answers from the built-in
mocks and accepts the demo logins. It is easy to miss:

- The app logs a warning, but a production console prints errors only.
- The only visible sign is the login page, which lists the demo accounts.

## Run with only Docker

No Node.js, no pnpm, no `.env` file.

| Command | Result |
| --- | --- |
| `docker compose up` | Production build on nginx at `http://localhost:8080`, mock API on |
| `VITE_API_BASE_URL=http://my-api:3000 VITE_ENABLE_MOCKS=false docker compose up` | The same image against a real API |
| `docker compose --profile dev up` | Production service plus the Vite dev server with hot reload at `http://localhost:5173` |
| `docker compose down` | Stops the production service only |
| `docker compose --profile dev down` | Stops everything |

- `pnpm docker:up`, `pnpm docker:dev` and `pnpm docker:down` are
  shortcuts.
- After changing code, add `--build`. Configuration changes never need a
  rebuild.
- Compose reads an optional `.env` next to `docker-compose.yml`, not
  `.env.local`.

On Windows PowerShell, set the variable first and clear it afterwards:

```powershell
$env:VITE_ENABLE_MOCKS = 'false'; docker compose up
Remove-Item Env:VITE_ENABLE_MOCKS
```

## The image

`Dockerfile` has three stages.

| Stage | Base | Does |
| --- | --- | --- |
| `deps` | `node:24-alpine` | Installs dependencies with the pnpm version pinned in `package.json` |
| `build` | `deps` | Builds the app; takes `APP_VERSION` and `GIT_SHA` |
| `runtime` | `nginxinc/nginx-unprivileged:stable-alpine-slim` | nginx plus the static files only |

Facts about the runtime image:

- About 30 MB. No Node.js, no source, no dependencies.
- Runs as UID 101 on port 8080.
- `HEALTHCHECK` probes `/healthz`.
- Listens on IPv4 only. An IPv6-only cluster needs `listen [::]:8080;` in
  the nginx template.
- Base images are floating tags, so builds are not byte-for-byte
  reproducible. Pin them as `image:tag@sha256:…` if that matters;
  Dependabot then proposes digest updates.

## Runtime configuration

The image is built once, with no environment-specific values. At every
container start `docker/docker-entrypoint.sh`:

1. Writes `/config.js` with the `VITE_*` variables that are set.
   Whitelisted names only (`CONFIG_KEYS`), values JSON-escaped.
2. Renders the nginx config: the `/api` proxy when `API_PROXY_TARGET` is
   set, plus the Content Security Policy.
3. Starts nginx.

`index.html` loads `/config.js` before the app bundle. `src/config/env.ts`
merges it over the built-in defaults and validates the result. Both files
are served with `Cache-Control: no-store`, so a changed setting applies on
the next page load.

The payoff: the exact image that passed QA runs in staging and production.

Everything in `config.js` is public. A container that cannot write
`config.js` (read-only file system) stops with a `cannot write` message
instead of silently serving the built-in settings.

### Variables

| Variable | Default | Used by | Notes |
| --- | --- | --- | --- |
| `VITE_APP_NAME` | `React Bedrock` | browser | Also namespaces browser storage keys. Renaming the app resets every user's saved preferences |
| `VITE_API_BASE_URL` | `/api` | browser | The URL the browser calls |
| `VITE_APP_ENV` | `production` | browser | `development`, `staging` or `production` |
| `VITE_DEFAULT_LOCALE` | `en` | browser | `en` or `es` |
| `VITE_DEFAULT_CURRENCY` | `USD` | browser | ISO 4217 code |
| `VITE_ENABLE_MOCKS` | `true` | browser | Set `false` for real deployments |
| `VITE_SENTRY_DSN` | empty | browser | Turns on Sentry |
| `VITE_LOG_LEVEL` | `warn` | browser | `debug`, `info`, `warn`, `error` |
| `VITE_FEATURE_FLAGS` | empty | browser | Comma-separated flags |
| `API_PROXY_TARGET` | empty | nginx | Backend that `/api/*` is forwarded to, as reachable from the container |
| `CONTENT_SECURITY_POLICY` | built-in | nginx | Replaces the whole CSP header |
| `WEB_PORT`, `DEV_PORT` | `8080`, `5173` | Compose | Host ports |
| `CHOKIDAR_USEPOLLING` | `true` in the dev container | Vite | Needed for Windows bind mounts |
| `APP_VERSION`, `GIT_SHA` | empty | image build | Shown in the footer and written to image labels |

### Adding a variable

Guard tests list what is missing (`src/config/env.test.ts`,
`src/test/docker-config.guard.test.ts`).

| Place | Checked |
| --- | --- |
| The schema in `src/config/env.ts` | Yes |
| `.env.example` | Yes |
| `CONFIG_KEYS` in `docker/docker-entrypoint.sh` | Yes |
| Both services in `docker-compose.yml` (`web` with a default, `web-dev` as a pass-through) | Yes |
| `BUILD_ENV` in `playwright.config.ts` | No |
| The table in `docs/docker.md` | No |
| `ImportMetaEnv` in `src/vite-env.d.ts` (optional typing) | No |

## The API proxy

Recommended for real backends.

```bash
API_PROXY_TARGET=http://backend:3000 VITE_ENABLE_MOCKS=false docker compose up
```

- The browser calls `/api/*` on the frontend's own origin and nginx
  forwards each request unchanged. The backend receives `/api/items`.
- Same origin means no CORS and a working httpOnly cookie without
  `SameSite=None`. Leave `VITE_API_BASE_URL` at `/api`.
- Target format: `http(s)://host[:port]`, no path. Anything else stops the
  container with a message.
- nginx resolves the host at start, so the backend must be running first.
  Use `depends_on`.
- nginx adds `X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host` and
  `X-Real-IP`. The backend must trust the proxy.
- Request bodies over 1 MB get `413`. Raise `client_max_body_size` in
  `docker/nginx.conf.template` for uploads.
- For an `https://` target nginx verifies the certificate. A self-signed or
  private-CA certificate is refused with `502` until the CA is added to the
  bundle.

`docker-compose.yml` has commented examples for a backend in the same
Compose file and for one in another Compose project (a shared network).

Calling an API directly (`VITE_API_BASE_URL=https://api.example.com`) also
works, and the CSP allows that origin automatically. It needs credentialed
CORS with the `X-Request-Id` and `Accept-Language` headers, a cookie that
works cross-site, and a URL reachable from the user's browser.

## nginx behaviour

| Path | Behaviour |
| --- | --- |
| `/healthz` | Health probe |
| `/assets/` | Hashed files, cached for a year, `404` when missing |
| `/api/` | Proxy, only when `API_PROXY_TARGET` is set |
| `/` | `try_files $uri $uri/ /index.html`, the SPA fallback |
| `index.html`, `config.js` | `no-store` |

## The dev container

`pnpm docker:dev` runs `pnpm dev` inside Node 24.

- Source is bind-mounted, so edits hot-reload.
- `node_modules` lives in a named volume of about 0.5 GB, kept across
  `docker:down`. `docker compose --profile dev down -v` removes it.
- `pnpm install` runs at every start.
- `localhost` inside the container is the container. A backend on the host
  is `http://host.docker.internal:3000` with Docker Desktop.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `port is already allocated` | `WEB_PORT=8081 docker compose up`, or `DEV_PORT` |
| `down` prints `Resource is still in use` | The dev server is running. Use `--profile dev down` |
| A changed setting does not show | `curl http://localhost:8080/config.js`. If right, a CDN or proxy is caching it |
| Code changes do not show | `docker compose up --build` |
| API calls return HTML or `405` | Mocks off, base URL `/api`, no `API_PROXY_TARGET`. nginx is answering with the app |
| API calls return `502` | nginx cannot reach the backend or refuses its certificate. Check `docker compose logs web` |
| Restart loop, `host not found in upstream` | Start the backend first |
| Restart loop, `cannot write …/config.js` | Read-only file system. Make that file writable |
| Mock API does not start from another computer | Service workers need `localhost` or HTTPS |

## CI and CD

All in `.github/`.

| Workflow | Runs on | Does |
| --- | --- | --- |
| `ci.yml` | Every pull request, every push to `main` | Four jobs, below |
| `docker-publish.yml` | A published release, or manually | Builds for `linux/amd64` and `linux/arm64`, pushes to GitHub Container Registry |
| `deploy.yml` | Push to `main` (staging), published release (production) | A placeholder. Skipped until `DEPLOY_ENABLED` is `true` |
| `storybook.yml` | Push to `main`, or manually | Builds Storybook; publishes to GitHub Pages when `STORYBOOK_PAGES` is `true` |

`ci.yml` jobs:

| Job | Does |
| --- | --- |
| `verify` | Lint, typecheck, tests with coverage, build, and the generated-client drift check |
| End-to-end | Playwright against the preview build |
| `generators` | Runs every generator and checks the output is lint-clean |
| `docker` | Builds the image and runs `scripts/docker-smoke-test.sh` |

The shared setup is `.github/actions/setup`: pnpm from `package.json`, Node
from `.nvmrc`, a cached install.

Repository variables:

| Variable | Effect |
| --- | --- |
| `DEPLOY_ENABLED=true` | Turns on the deploy job |
| `STORYBOOK_PAGES=true` | Publishes Storybook to GitHub Pages |
| `DOCKER_PUBLISH=false` | Turns image publishing off. The template's own repo sets it, so its releases only tag the code |

Dependabot runs weekly with grouped updates for npm, GitHub Actions and
Docker.

## One build, every environment

| Deployed as | Settings come from |
| --- | --- |
| The Docker image | Environment variables on the container |
| Static files on object storage and a CDN | A `config.js` the deploy step writes next to `index.html` |

As shipped, the workflows do not promote one artifact: `deploy.yml` builds
for every push and every release. When wiring it up, promote the same
`sha-<commit>` image or one `dist` artifact instead of building again.

Typical settings:

| Variable | Staging | Production |
| --- | --- | --- |
| `VITE_APP_ENV` | `staging` | `production` |
| `VITE_ENABLE_MOCKS` | `false` | `false` |
| `VITE_API_BASE_URL` | `/api` with `API_PROXY_TARGET` | the same |
| `VITE_LOG_LEVEL` | `info` | `warn` |

## Releasing an app built on the template

1. Set `version` in `package.json` and commit `chore(release): 1.4.0`.
2. Publish a GitHub release tagged `v1.4.0`.
3. `docker-publish.yml` pushes `ghcr.io/<owner>/<repo>` with tags `1.4.0`,
   `1.4`, `latest` and `sha-<commit>`.

- `latest` follows the most recently published release, even a hotfix of an
  older line. Pin a version tag in production.
- New container packages can start private. Check the package visibility.
- Rollback: redeploy the previous version's image.

## Wiring up deploy.yml

1. Replace the placeholder step with the platform's deploy command.
2. Store credentials as environment secrets under `staging` and
   `production`.
3. Set `DEPLOY_ENABLED` to `true`.
4. Optional: required reviewers on the `production` environment.

Static hosting needs the host to serve `index.html` and `config.js` with
`no-store`, `/assets/*` as immutable, unknown paths as `index.html`, and
the security headers. With no entrypoint, get the inline-script hash from
`node scripts/csp-script-hashes.mjs dist/index.html`.

## Open questions

- Greenstem's other web apps deploy to on-prem Windows and IIS (see
  [[Greenstem Management]]). The template only ships a Linux nginx image.
  A static-hosting recipe for IIS (`web.config` rewrite, headers,
  `config.js`) would be needed for those.
- The shipped workflows rebuild per environment, against the "one build"
  principle. Promotion has to be wired by hand.
- `BUILD_ENV` in `playwright.config.ts` is not covered by a guard test, so
  a new variable can be forgotten there.

## Source docs

- `react-bedrock/docs/docker.md` — running, runtime config, proxy, dev
  container, troubleshooting
- `react-bedrock/docs/deployment.md` — workflows, images, releasing, wiring
  the deploy step
- `react-bedrock/Dockerfile`, `Dockerfile.dev`, `docker-compose.yml`
- `react-bedrock/docker/docker-entrypoint.sh`, `docker/nginx.conf.template`
- `react-bedrock/.github/workflows/`, `.github/dependabot.yml`

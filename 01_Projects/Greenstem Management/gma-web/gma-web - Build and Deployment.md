---
created: 2026-11-16
tags: [gma, gma-web, deployment, ci, nextjs]
---

# gma-web - Build and Deployment

How `gma-web` is built, configured and released: local commands and quality gates, environment variables and the `isLocal` switch, the standalone Next build, and the push-to-deploy pipeline that runs on a self-hosted runner on the on-prem IIS server, where PM2 keeps the Node process alive behind an IIS reverse proxy. Release ordering with the API and mobile app is in [[GMA - Deployment and Release]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-web - Architecture]] · [[gma-web - Auth and Session]] · [[gma-api - Deployment]] · [[gma-mobile - Release]] · [[GMA - Deployment and Release]]

Last checked against source: 2026-11-16 (gma-web `22dbccf`)

## Branches

| Branch | Role |
| --- | --- |
| `master` | Integration branch, where work lands |
| `production` | Release branch. Any push deploys. At `22dbccf` (2026-11-13) it equals `master` |
| Others on origin | Feature branches (`gma-chat`, `gma-ticket`, `gma-ticketV2`, `feat/*`, `impeccable-improvement`, `LJL-modification`) |

Promote by merging `master` into `production` and pushing. `DEPLOYMENT.md` recommends a branch rule on `production` (PR plus passing checks); whether it is set is not visible from the repo.

## Local development

| Command | What it does |
| --- | --- |
| `npm run dev` | Next dev server on `http://localhost:3000` (Turbopack) |
| `npm run build` | Production build (standalone output) |
| `npm run start` | Run a production build locally |
| `npm run lint` | ESLint 9 with `eslint-config-next`; React hook rules are errors |
| `npx tsc --noEmit` | Typecheck |
| `npm run verify:e2ee` | Chat crypto self-check (device-id codec matches Dart's FNV-1a, wire formats); run after touching `src/features/chat/crypto/` |
| `npm run verify:preferences`, `verify:userpicker`, `verify:events` | Self-checks for preference drafts, the user picker and event helpers |

Lint and typecheck must both be clean before committing; CI enforces them. There is no unit or end-to-end test suite.

Setup: copy `.env.example` to `.env.local`, uncomment one block, restart `next dev`. Run `gma-api` locally on `http://localhost:5203` (HTTPS on `:7198`) and prefer the HTTP URL, because Node rejects the API's local dev certificate. Sign in with an account seeded by the API's development seeder (see [[gma-api - Auth and Security]]).

## Configuration

| Variable | Scope | Read | Purpose |
| --- | --- | --- | --- |
| `GMA_API_URL` | Server only | At runtime | API base including `/api/v1`. Never prefix with `NEXT_PUBLIC_` |
| `NEXT_PUBLIC_MEDIA_BASE_URL` | Browser | Inlined at build | Origin that serves `/uploads/...`, without `/api/v1`. Must be the same host as the API, or every avatar and attachment breaks |
| `NEXT_PUBLIC_FIREBASE_VAPID_KEY` | Browser | Inlined at build | Web-push key; without it push registration is skipped |
| `isLocal` (`src/lib/runtime.ts`) | Both | Build | Code fallback: `true` uses `localhost:5203`, `false` the production API host. `false` at HEAD (changed 2026-10-26) |

Precedence: the env vars always beat `isLocal`. In production `GMA_API_URL` is set twice, in `.env.production` and in the PM2 `env` block; PM2's value wins at runtime and can be changed with `pm2 reload` without a rebuild. `NEXT_PUBLIC_*` changes need a rebuild.

Committed configuration files:

- `.env.production` is committed on purpose. It holds the API URL, the media origin and the public VAPID key; its header says real secrets must never go there.
- `src/lib/firebase.ts` holds the Firebase web app config (API key, project id, app id). Firebase web config is public by design and identifies the project; the service-account credentials that send pushes live only on the API.
- `.gitignore` excludes `.env*.local`. The repo holds no server secrets: the BFF needs none (it only forwards the user's tokens), and the GIPHY key moved to the API's `Giphy:ApiKey`.

GIF search, the only third-party key the web once held, now goes through the API (`/gif`).

## Production topology

```
Internet ─HTTPS─► IIS site (public host) ─web.config rewrite─► Node server.js on 127.0.0.1:3000 (PM2) ─Bearer─► gma-api
```

| Piece | File | Notes |
| --- | --- | --- |
| Standalone build | `next.config.ts` (`output: 'standalone'`) | `next build` emits `server.js` plus a minimal `node_modules`, so a release is a file copy |
| PM2 process | `ecosystem.config.js` | App `GreenstemManagement-Web`, 1 instance, fork mode, autorestart, restart above 512 MB, `NODE_ENV=production`, bound to `127.0.0.1:3000` |
| IIS reverse proxy | `deploy/web.config` | URL Rewrite + ARR forward everything to `http://127.0.0.1:3000`, set `X-Forwarded-Proto: https` and `X-Forwarded-Host`, preserve host, pass errors through, request limit 50 MB |
| Server prerequisites | `DEPLOYMENT.md` §3 | Node 20 LTS, PM2 as a Windows service (`pm2-installer` or `pm2-windows-startup`), IIS URL Rewrite and ARR with proxy enabled, the GitHub runner as a service with the `production` label |

IIS terminates TLS; Node never faces the internet. The IIS site's physical folder and the deploy folder are the same, so `web.config` ships with every release (otherwise the mirror copy would delete it).

The single PM2 instance matters: the BFF's refresh coalescing and grace cache are in process memory (see [[gma-web - Auth and Session]]).

## Pipeline (`.github/workflows/deploy-production.yml`)

Trigger: push to `production`, or run by hand (`workflow_dispatch`). Runs on `[self-hosted, windows, production]` with Windows PowerShell 5.1.

| Step | What happens |
| --- | --- |
| Checkout | `actions/checkout@v4` |
| Node | `actions/setup-node@v4`, Node 20, npm cache |
| Install | `npm ci` |
| Lint | `npm run lint` |
| Typecheck | `npx tsc --noEmit` |
| Build | `npm run build` |
| Assemble | Copy `public/` and `.next/static` into `.next/standalone`, plus `.env.production`, `ecosystem.config.js` and `deploy/web.config` |
| Deploy | `robocopy /MIR` the standalone folder into the IIS site folder (`DEPLOY_DIR`); exit codes 0 to 7 count as success |
| Restart | `pm2 startOrReload ecosystem.config.js --update-env`, then `pm2 save`. PM2 is called by its full path under the server's global npm prefix |

Why a self-hosted runner: the IIS server is on-prem and not reachable from GitHub's cloud runners. Building on the server means no open inbound ports and no server credentials stored in GitHub.

There is no backup, health check or rollback step, unlike the API pipeline in [[gma-api - Deployment]]. A failed lint, typecheck or build stops before files are touched; a bad build that compiles goes live, and rolling back means pushing an older commit to `production`.

## During an API deploy

The API's IIS deploy serves `app_offline.htm`, so every proxied call returns 503. The web app shows its full-screen "We're updating" overlay and polls until the API answers again, then refetches everything. Nothing in the web pipeline needs to coordinate with that. See [[gma-web - Architecture#Resilience layer]].

## Differences from mobile release

| Area | Web | Mobile ([[gma-mobile - Release]]) |
| --- | --- | --- |
| Trigger | Push to `production` | Push a `v*` tag |
| Artefact | Next standalone server, deployed in place | Signed AAB, APK and IPA in a GitHub Release, then store upload |
| Versioning | `package.json` stays `0.1.0`; no version is bumped or reported | `pubspec.yaml` version and build number, enforced by the API's version guard (HTTP 426) |
| Users get it | On next page load | After a store update |

## Gotchas and known issues

- **Workflow comment contradicts its setting.** The comment says "a newer push cancels an in-flight one", but `cancel-in-progress: false`. A newer push queues behind the running deploy instead.
- **`deploy/web.config` comment is stale.** It describes a two-folder layout (a separate proxy site folder and the app elsewhere); the pipeline and `DEPLOYMENT.md` use one folder for both.
- **`/dev/*` ships to production** and is public (see [[gma-web - Architecture#Gotchas and known issues]]).
- **No version number.** `package.json` is `0.1.0` and `CHANGELOG.md` keeps everything under `[Unreleased]`, so there is no way to tell from the running site which commit is live except by checking the `production` branch.
- **Node 20 in CI and on the server** while Next 16 is current; `DEPLOYMENT.md` allows Node 22 LTS too.

## Open questions

- Is branch protection on `production` actually configured?
- Should the pipeline gain a health check (for example a request to `/login`) and an automatic rollback, as the API pipeline has?

## Source

- [.github/workflows/deploy-production.yml](https://github.com/greenstem-web/gma-web/blob/22dbccf/.github/workflows/deploy-production.yml) - the pipeline
- [DEPLOYMENT.md](https://github.com/greenstem-web/gma-web/blob/22dbccf/DEPLOYMENT.md) - server setup and day-to-day deploys
- [ecosystem.config.js](https://github.com/greenstem-web/gma-web/blob/22dbccf/ecosystem.config.js) - PM2 process
- [deploy/web.config](https://github.com/greenstem-web/gma-web/blob/22dbccf/deploy/web.config) - IIS reverse proxy
- [next.config.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/next.config.ts) - standalone output
- [.env.example](https://github.com/greenstem-web/gma-web/blob/22dbccf/.env.example) and [.env.production](https://github.com/greenstem-web/gma-web/blob/22dbccf/.env.production) - environment
- [src/lib/runtime.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/runtime.ts), [src/lib/env.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/env.ts), [src/lib/media.ts](https://github.com/greenstem-web/gma-web/blob/22dbccf/src/lib/media.ts) - host switching
- [package.json](https://github.com/greenstem-web/gma-web/blob/22dbccf/package.json) - scripts and dependencies

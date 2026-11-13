---
created: 2026-11-12
tags: [gma, deployment]
---

# GMA - Deployment and Release

The release picture across the GMA repos: how the API and the mobile app ship side by side, and how to order a backend deploy against a store release. Pipeline detail is per repo: [[gma-api - Deployment]] and [[gma-mobile - Release]].

Related: [[Greenstem Management]] · [[gma-api - Deployment]] · [[gma-mobile - Release]] · [[GMA - Decisions]] · [[GMA - Glossary]]

Last checked against source: 2026-11-12

## At a glance

| | `gma-api` | `gma_mobile` |
| --- | --- | --- |
| CI platform | GitHub Actions | GitHub Actions |
| Release trigger | Push to the `Production` branch (or manual run) | Push of a `v*` git tag |
| Where it runs | Self-hosted Windows runner on the IIS server (label `gma-prod`) | GitHub-hosted Linux and macOS runners |
| Output | Version-stamped publish folder deployed to IIS | Signed Android AAB + APK, signed iOS IPA, GitHub Release |
| Goes live | Minutes after the push, behind an optional approval gate | Only after a human promotes it in Play Console / App Store Connect |
| Rollback | Automatic file rollback on a failed health check | No rollback; ship a new build. Backend version guard is the emergency lever |
| Main workflows | `backend-ci.yml`, `security.yml`, `deploy-production.yml`, `deploy-uat.yml`, `set-mobile-version.yml` | `ci.yml`, `release.yml` |

Backend and mobile release independently. Every backend change is expected to be additive so old app builds keep working (see [[#Coordinating backend and mobile releases]]).

## Coordinating backend and mobile releases

Backend deploys go live in minutes; a new app build takes hours to days to clear store review. Order matters:

1. Ship the backend change **additively first**, so old and new apps both work, and submit the new app build.
2. Wait until the new build is **live in both stores** (check the listings, not just "approved").
3. Only then raise the minimum: push to `Production` with `--app-version=<x.y.z> --app-build=<N>` in the last commit message, or run the deploy manually with the two inputs.
4. Check the deploy log shows old → new minimum. A request with an old build header should return 426; the web portal and `/health/ready` must be unaffected.

Raising the minimum before the new build is in the stores locks everyone out with nothing to update to. Super-Admins can see who is still on an old build via `mobileApp` on `GET /api/v1/users`.

## Open questions

- **Credential rotation status.** Both API docs mark rotation of the SQL password, SMTP password and JWT key (leaked in git history) as still required. The mobile changelog (around 2026-09-24) says the CI secrets runbooks with real signing and store keys were pushed to git history and should be treated as compromised. Has either rotation happened?

## Source docs

Listed in [[gma-api - Deployment]] and [[gma-mobile - Release]].

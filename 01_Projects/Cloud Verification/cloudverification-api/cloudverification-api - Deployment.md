---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/deployment.md
---

> [!info] Mirrored from [Docs/deployment.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/deployment.md) at `764bd00`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Deployment

The API runs on IIS on a Windows server, deployed by GitHub Actions. This page is the overview; the server setup, rollback and troubleshooting steps live in cloudverification-web's `docs/deployment-iis.md` ("API continuous deployment" and "Preprod"), and the settings design in [superpowers/specs/2026-12-02-server-settings-from-github-design.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md).

## Branches and environments

```
 feature branch ──► development ──► main ──────────► production
                         │            │                  │
                         ▼            ▼                  ▼
                      preprod      preprod           production
              (until development  (deploy-preprod)  (deploy-production,
               is merged into main)                  fast-forwarded from main
                                                     once preprod is green)
```

| Workflow | Runs on | Deploys to | GitHub environment |
|---|---|---|---|
| `.github/workflows/deploy-preprod.yml` | push to `main` or `development`; or **Run workflow** | preprod (its own database) | `preprod` |
| `.github/workflows/deploy-production.yml` | push to `production`; or **Run workflow** | production | `production` |

**Pushing `development` is a deploy**, migrations included, until `development` is merged into `main`. Both callers run the same steps in `.github/workflows/deploy.yml`; only the folders, URL, runner label and environment differ. **Run workflow** takes a `skip_migrations` input, for a settings-only change.

## What a deploy does

**On GitHub (`build` job, `windows-latest`):**

1. Restore and build (Release).
2. Start SQL Server LocalDB and run the tests ([[cloudverification-api - Testing]]).
3. `dotnet ef migrations has-pending-model-changes`: fails the deploy when the model changed without a migration.
4. `dotnet ef migrations script --idempotent --no-transactions` → `migrations.sql`.
5. `dotnet publish`, then remove `wwwroot/uploads` from the release (each site keeps its own images) and fail if a settings file, `Config/` or `ServerSettings/` slipped into it.
6. Upload the release and the migrations as artifacts.

**On the IIS server (`deploy` job, self-hosted runner):**

1. Check the release and the `CV_API_APPSETTINGS` secret; write `appsettings.Server.json` (`Write-ServerSettings.ps1`) and the Firebase key from `CV_API_FIREBASE_KEY` to the environment's secrets folder. A bad secret stops the deploy here, while the old release still serves.
2. Back up the live API.
3. Take the API offline (`app_offline.htm`: IIS stops the app and answers 503).
4. Apply the pending migrations in **one transaction** (`Invoke-MigrationScript.ps1`), unless `skip_migrations`.
5. Copy the release into the site, restrict the secret files to Administrators, the deploy and the site's app pool (`Protect-SecretFiles.ps1`).
6. Bring the API online and wait for `GET /health` to answer `Healthy`.
7. On failure after going offline: roll back to the previous release's files.
8. Always: remove the settings from the runner's workspace.

## What this means for changes

- **Migrations reach preprod, then production, with the code that needs them.** Keep each one safe to apply while the API is offline, and in one transaction.
- **A rollback restores files, not the schema.** A migration must leave the previous release working, or be reverted by a new migration.
- **Server settings** come only from `CV_API_APPSETTINGS` ([[cloudverification-api - Configuration]]). For a settings-only change: edit the master copy in the team's password manager, paste it into the GitHub environment's secret, then **Run workflow** with `skip_migrations`.
- **Logs** are on the server under the site's `logs/` folder: `cloudverification-YYYYMMDD.json`, and `startup-YYYYMMDD.log` for failures before configuration loads ([[cloudverification-api - Error Handling and Logging#Logging]]).

## Related plans

| Page | What |
|---|---|
| [superpowers/specs/2026-12-02-server-settings-from-github-design.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md) | Why servers read one GitHub secret, and the cut-over steps per environment |
| [superpowers/plans/2026-12-02-server-settings-from-github.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/plans/2026-12-02-server-settings-from-github.md) | Its implementation plan |
| [[cloudverification-api Roadmap - Server Setup Check]] | What shares the IIS server, and the app pool CPU limits |
| [[cloudverification-api Roadmap - Login Load]] | The release gates before `main` and production |

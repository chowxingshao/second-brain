---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-web, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-web/blob/987ecbff6f99e971b5d791dfbd0b15b9e351c841/docs/deployment-iis.md
---

> [!info] Mirrored from [docs/deployment-iis.md](https://github.com/greenstem-web/cloudverification-web/blob/987ecbff6f99e971b5d791dfbd0b15b9e351c841/docs/deployment-iis.md) at `987ecbf`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-web]].

# Deploying to IIS

The portal is a static single-page app on `https://cloudverification-web.greenstem.com.my`: IIS serves the files in `dist/`, and `web.config` (copied from `public/`) adds the https redirect, the security headers and the Content-Security-Policy, and sends deep links to `index.html`. The API (`cloudverification-api`) is a separate IIS site on `https://cloudverification-api.greenstem.com.my`.

## 1. Prerequisites

- IIS with the [URL Rewrite module](https://www.iis.net/downloads/microsoft/url-rewrite). Without it, IIS rejects `web.config` with a 500.19 error.
- An HTTPS binding with a valid certificate. The sign-in cookie is `Secure`, and the PWA and browser push need HTTPS (docs/pwa-and-push.md). Keep the http binding: `web.config` redirects it to https.
- For the API: the Application Initialization module (Windows feature "Application Initialization"), used by the app pool settings in step 4.

## 2. Build

```bash
pnpm install --frozen-lockfile
pnpm build
```

`.env.production` turns the mock API off and sets the currency to MYR. Copy the **contents** of `dist/` (not the folder itself) into the site folder. `web.config` and `config.js` must sit at the site root.

## 3. Configure the portal

Edit `config.js` in the site folder. It is read at page load, so no rebuild is needed:

```js
window.__APP_CONFIG__ = {
  VITE_API_BASE_URL: 'https://cloudverification-api.greenstem.com.my/api',
  VITE_FIREBASE_API_KEY: '…',
  VITE_FIREBASE_PROJECT_ID: '…',
  VITE_FIREBASE_MESSAGING_SENDER_ID: '…',
  VITE_FIREBASE_APP_ID: '…',
  VITE_FIREBASE_VAPID_KEY: '…',
};
```

The Firebase values are the `greenstem-app` project's web app settings (Firebase console → Project settings → General → Your apps); the VAPID key is the public key under Cloud Messaging → Web Push certificates.

Every variable in the table below can be set here. A value in `config.js` wins over the one built in.

| Variable                            | Default              | Notes                                                                                                    |
| ----------------------------------- | -------------------- | -------------------------------------------------------------------------------------------------------- |
| `VITE_API_BASE_URL`                 | `/api`               | The API's `/api` URL. Must be set on IIS. **Its origin is also in `web.config`'s CSP: change both**      |
| `VITE_APP_NAME`                     | `Cloud Verification` | Display name; also namespaces browser storage keys                                                       |
| `VITE_APP_ENV`                      | `production`         | `development`, `staging` or `production`                                                                 |
| `VITE_ENABLE_MOCKS`                 | `false` (production) | Never `true` on a real site                                                                              |
| `VITE_DEFAULT_LOCALE`               | `en`                 | English is the only language                                                                             |
| `VITE_DEFAULT_CURRENCY`             | `MYR` (production)   | ISO 4217 code used by `formatCurrency()`. `USD` outside production builds                                |
| `VITE_SENTRY_DSN`                   | (empty)              | Empty keeps the Sentry transport off. **Setting it needs the DSN's origin in the CSP's `connect-src`**   |
| `VITE_LOG_LEVEL`                    | `warn` (production)  | `debug`, `info`, `warn` or `error`                                                                       |
| `VITE_FEATURE_FLAGS`                | (empty)              | Comma-separated flags to turn on                                                                         |
| `VITE_FIREBASE_API_KEY`             | (empty)              | Browser push: the Firebase web app's settings. All five `VITE_FIREBASE_*` or none (docs/pwa-and-push.md) |
| `VITE_FIREBASE_PROJECT_ID`          | (empty)              | Browser push, as above                                                                                   |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | (empty)              | Browser push, as above                                                                                   |
| `VITE_FIREBASE_APP_ID`              | (empty)              | Browser push, as above                                                                                   |
| `VITE_FIREBASE_VAPID_KEY`           | (empty)              | Browser push: the Web Push certificate's public key                                                      |

Everything in `config.js` is public. Never put secrets there.

## 4. Configure the API

The API's settings are not in its repository (its `CLAUDE.md` → Configuration), and they are **not set on the app pool**. Each server's settings live in two secrets of the API repository's GitHub environment (`production`, step 8; `preprod`, step 9), and the API's deploy writes them next to the release:

| Secret                | Holds                                                                                                                                                                                                                                                   |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `CV_API_APPSETTINGS`  | One JSON object, nested like the API's `appsettings.json`, holding only what differs from its committed files. The deploy writes it as `appsettings.Server.json` in the site folder. Required.                                                          |
| `CV_API_FIREBASE_KEY` | The Firebase service-account JSON, as downloaded. The deploy writes it to the environment's secrets folder (`C:\inetpub\secrets\CloudVerificationAPI` or `…-Preprod`) and sets `Firebase:ServiceAccountPath` itself. Without it, the API sends no push. |

The API's `appsettings.Server.example.json` lists every setting a server may set, and its `CLAUDE.md` → Configuration says what each is for. For example:

```json
{
  "ConnectionStrings": { "DefaultConnection": "…" },
  "Jwt": { "Key": "…" },
  "SecureKey": "…",
  "SmtpSettings": { "Password": "…" },
  "WebSession": { "ServerClientKeys": ["…"] },
  "ReviewerAccount": { "PasswordHashed": "…", "PasswordSalted": "…", "DatabasePassword": "…" }
}
```

- **Required:** `ConnectionStrings:DefaultConnection`, `Jwt:Key` and `SecureKey`. A deploy whose secret is missing one, or isn't valid JSON, stops before taking the API offline, so the old release keeps serving. The error names the setting, never a value.
- **The file wins.** The API loads `appsettings.Server.json` last, over environment variables. At start-up it logs a warning in `logs\cloudverification-*.json` naming each setting that is also an environment variable: remove those from the app pool.
- **Who can read it:** the deploy limits `appsettings.Server.json` and the secrets folder to Administrators, SYSTEM, the runner's account and the site's app pool.
- **Changing a setting:** GitHub secrets can't be read back, so the master copy of each environment's JSON lives in the team's password manager. Edit the master copy, paste the whole of it into the secret, then on the API's Actions tab use **Run workflow** with **skip_migrations**.

`ASPNETCORE_ENVIRONMENT` is unset, which means Production: Swagger is off, HSTS is on, and `appsettings.Production.json` sets `WebPortal:BaseUrl`. The API refuses to start, and says why in `logs\startup-*.log`, when the connection string, `Jwt:Key` or `SecureKey` is missing.

**Staff invitations need email.** Inviting staff (and resending an invitation) sends an email through the `SmtpSettings` section and `SmtpSettings:Password`. Without them the admin gets "The invitation email could not be sent." and nothing is saved. The email links to the web's `/admin/accept-invite` through `WebPortal:BaseUrl` (production: `appsettings.Production.json`; preprod: in its secret, step 9); without it the email carries the code only.

**The first admin is invited.** When no staff account is `Active` (a new database), the API invites `PlatformAdmin:Email` (optional `PlatformAdmin:Name`) as an Admin at startup and emails the code, valid 72 hours, for `/admin/accept-invite`. If the email cannot be sent yet, the code is written to the API's log once, at Warning; each restart while that account is still Invited sends a fresh code. No password is configured: leave the old `PlatformAdmin:Password` out of the secret.

**The app-store reviewer account** needs `ReviewerAccount:PasswordHashed`, `PasswordSalted` and `DatabasePassword` in the secret. Without both password values its login is off.

**Despatch signs in as a key caller.** The Despatch backend signs companies in through `POST /api/web/auth/company/login` with an `X-Client-Key` header, and gets the company's tenant database credential and the refresh token in the body. Put the key in the secret as `WebSession:ServerClientKeys` (an array of long random values; a second entry during a rotation), and the same value in the Despatch backend's settings. Without a key, no caller gets the credential. The Despatch backend's settings are still on its own app pool: it sets the key as `CloudVerification__ClientKey`, and its `Jwt__Key` must equal the API's `Jwt:Key`; its `appsettings.json` holds preprod's values, so production sets both (and `CloudVerification__BaseUrl`) on the Despatch pool. The old `api/website/auth` is gone: leave `WebsiteLogin:ServerClientKeys` out of the secret.

The API's background jobs (expiry notices, retention, the push queue) only run while its worker process is alive. Keep it alive and single. This is app pool configuration, not a setting, so it stays on the pool. In an elevated prompt, with the pool's name in place of `CloudVerificationAPI`:

```bat
set POOL=CloudVerificationAPI
%windir%\system32\inetsrv\appcmd set apppool %POOL% /startMode:AlwaysRunning /processModel.idleTimeout:00:00:00 /processModel.maxProcesses:1
%windir%\system32\inetsrv\appcmd set app "<API site name>/" /preloadEnabled:true
```

Its CORS already allows `https://cloudverification-web.greenstem.com.my`, and the refresh cookie is `SameSite=Lax` (both hosts are under `greenstem.com.my`). Any other web origin, such as preprod's, goes in the secret as `Cors:AllowedOrigins` (an array). Without it, that portal's calls to the API fail CORS.

**PUT and DELETE answer 405?** On a server with WebDAV Publishing installed, IIS's WebDAV module takes PUT and DELETE before the API sees them and answers `405 Method Not Allowed` with an IIS HTML page, while GET and POST work. The API's own `web.config` (in its repository, published with every release) removes `WebDAVModule` and the `WebDAV` handler. Each deploy replaces the server's `web.config` with the release's, so make IIS changes in that file, not on the server.

## 5. Cutover

The new portal replaces the old company portal in the same IIS site. Do this in one sitting.

1. **Before:**
   - Rotate the secrets that used to be committed: the Firebase service-account key, the DB password, `Jwt:Key` (signs everyone out once) and the SMTP password. **Not `SecureKey`** (it decrypts the stored company DB credentials).
   - Add the API's `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY` secrets, and set the app pool settings (step 4).
   - Back up the database. Run the API's `Scripts/Sql/002_CheckBeforeUniqueIndexes.sql` (read-only) and `003_RemoveDuplicateUsers.sql` (preview, review, then `@Apply = 1`): a duplicate left in place makes the migrations fail.
   - After a release with the migration `StaffIdReplacesStaffCode` (staff keyed by a GUID), run the API's `Scripts/Sql/005_CheckStaffIds.sql` (read-only): every count is 0, apart from the history rows of staff deleted before the migration.
   - Deploy the API through its pipeline (step 8). It applies the pending migrations (the API's `CHANGELOG.md` → Database) and then copies the release in.
2. **Back up:** zip the portal site's folder as it is (the old company portal) and keep the zip.
3. **Swap:** empty the site folder, copy in the contents of `dist/`, and edit `config.js` (step 3).
4. **Check** (step 6). If a check fails and can't be fixed quickly, **roll back**: empty the folder and unzip the backup. The API still serves the old portal's endpoints until the legacy clean-up after sign-off.
5. **Switch off the old admin app:** stop the `cloudverification-admin.greenstem.com.my` site in IIS and remove its DNS record. Staff use the new portal's admin side.

## 6. Check

1. `http://cloudverification-web.greenstem.com.my/admin/companies` redirects (301) to https, and after signing in a refresh of that deep link loads the page, not a 404.
2. `curl -sI https://cloudverification-web.greenstem.com.my/` shows `Strict-Transport-Security`, `Content-Security-Policy`, `X-Frame-Options: DENY`, `Permissions-Policy`, and `Cache-Control: no-cache, no-store, must-revalidate`. The same for `/config.js`, `/sw.js` and `/manifest.webmanifest`; a file under `/assets/` returns `max-age=31536000, immutable`.
3. Sign in as staff and as a company account. The sign-in response sets the `cv_web_rt` cookie (path `/api/web/auth`, `Secure`, `HttpOnly`, `SameSite=Lax`), and a refresh keeps you signed in.
4. With the browser's console open, click through the admin and company portals: no "Content Security Policy" errors. Images (company and application icons) load.
5. Enable browser notifications from the bell, and trigger a push (docs/pwa-and-push.md → Trying it locally, against production): it arrives and its click opens the tab.
6. Chrome DevTools → Lighthouse → "Progressive Web App": installable. Install on Android Chrome; on iOS Safari use Share → Add to Home Screen.
7. `https://cloudverification-api.greenstem.com.my/swagger` returns 404.

## 7. Continuous deployment

After the cutover, releases go out through `.github/workflows/deploy-production.yml`, which runs the steps in `.github/workflows/deploy.yml` with production's folders, URL and runner label (preprod runs the same steps: step 9). A push to the `production` branch (or "Run workflow" on the Actions tab) deploys:

1. **`build`** (GitHub-hosted): lint, typecheck, unit tests and `pnpm build`, then a check that `web.config`'s CSP allows the built theme script, and the environment's API origin written into that CSP (production's is already there). `dist/` is uploaded as an artifact.
2. **`deploy`** (the self-hosted runner on the IIS server):
   - clears the previous run's download (the runner keeps its workspace between runs, and a stale file would be mirrored into the site);
   - refuses to start if the site has no `config.js`;
   - mirrors the live site into `C:\inetpub\deploy-backups\CloudVerification-Web` (the previous release);
   - mirrors the release into `C:\inetpub\gs-mobile\CloudVerification-Web` with `robocopy /MIR /XF config.js`: every file matches the release, except that the server's `config.js` is never copied over or deleted;
   - fetches `https://cloudverification-web.greenstem.com.my/` and checks for a 200, a CSP header that allows the API's origin, and the `index.html` just deployed;
   - if the copy or that check fails, mirrors the backup back and marks the run failed.

To release, merge into `main` (CI and the E2E suite run on the pull request). The push to `main` deploys preprod (step 9). Once preprod checks out:

```bash
git push origin main:production
```

### One-time setup on the server

The runner runs on the same server as GMA's, but as a second runner registered to this repository (GMA's runner belongs to the gma-web repository and never takes this job). It needs no Node or pnpm: it only downloads the artifact and copies files.

1. On GitHub: **cloudverification-web → Settings → Actions → Runners → New self-hosted runner**, Windows x64. Run its download and `config.cmd` commands in an elevated PowerShell, in a folder of its own: `C:\actions-runner-cv-web`, not GMA's runner folder. On Windows the scripts are `config.cmd`, even where GitHub shows `config.sh`.
   - The PowerShell must be elevated. If it isn't, the runner registers but its service fails to install: remove it (`.\config.cmd remove --token …`, with the token from the runner's **Remove** button) and configure again from an elevated prompt.
   - Name: the default (the machine name, `GREENSTEM-CLOUD`) is fine.
   - Labels: `cv-web-production`. The workflow targets `[self-hosted, windows, cv-web-production]`. A label skipped at the prompt can be added afterwards: **Runners → the runner → Labels ⚙️**.
   - Run as a service: yes. Its account defaults to `NT AUTHORITY\NETWORK SERVICE`.
2. Give the runner's service account write access to the site and the backup folder (elevated prompt):

   ```bat
   mkdir C:\inetpub\deploy-backups\CloudVerification-Web
   icacls C:\inetpub\gs-mobile\CloudVerification-Web /grant "NETWORK SERVICE:(OI)(CI)M"
   icacls C:\inetpub\deploy-backups\CloudVerification-Web /grant "NETWORK SERVICE:(OI)(CI)M"
   ```

3. Check that the server can reach its own public address, which the post-deploy check needs:

   ```powershell
   [Net.ServicePointManager]::SecurityProtocol = 'Tls12'; (Invoke-WebRequest https://cloudverification-web.greenstem.com.my/ -UseBasicParsing).StatusCode
   ```

   If this fails while browsers elsewhere reach the site, the network does not route the server back to itself: add `127.0.0.1 cloudverification-web.greenstem.com.my` to `C:\Windows\System32\drivers\etc\hosts`.

4. Create the branch: `git push origin main:production`. The push runs the first deploy.

The paths, the URLs and the runner label are the `with:` block of `deploy-production.yml`: change them there.

### Rolling back

- **Automatic:** a failed copy or post-deploy check puts the previous release back.
- **To an earlier release:** on the Actions tab, open the last good "Deploy to production (IIS)" run and choose **Re-run all jobs**. It builds and deploys that run's commit again.
- **By hand:** `robocopy C:\inetpub\deploy-backups\CloudVerification-Web C:\inetpub\gs-mobile\CloudVerification-Web /MIR /XF config.js`. The backup holds the release before the latest deploy.

### Troubleshooting

| Symptom                                             | Fix                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `deploy` waits forever ("Waiting for a runner")     | The runner is offline or lacks the label. On the server: `Get-Service actions.runner.greenstem-web-cloudverification-web.*`, and check **Settings → Actions → Runners**.                                                                                                                                                                                                                                                             |
| "config.js is missing"                              | Create `config.js` in the site folder (step 3), then run the deploy again.                                                                                                                                                                                                                                                                                                                                                           |
| robocopy fails with "Access is denied"              | The runner's account lacks write access: rerun the `icacls` lines above.                                                                                                                                                                                                                                                                                                                                                             |
| "does not serve the index.html just deployed"       | The page served lacks this release's `/assets/` files (named in the message; the log shows the page from the first difference). Something between the server and the site (a proxy or CDN) is caching, the hosts entry points elsewhere, or the IIS site is stopped or points at another folder. The release was rolled back. A warning that "something on the way changed the page" is not a failure: Cloudflare added to the HTML. |
| Every page asks for a Windows username and password | The site is stopped (another service on port 443 answers instead) or has Windows/Digest authentication on. Start it; in IIS → the site → Authentication, enable only Anonymous.                                                                                                                                                                                                                                                      |
| "Content-Security-Policy does not allow …"          | The IIS site (or a server-level setting) adds its own CSP header over `web.config`'s. Remove it in IIS Manager → the site → HTTP Response Headers. The release was rolled back.                                                                                                                                                                                                                                                      |

## 8. API continuous deployment

The API (`cloudverification-api`) deploys the same way, through its own `.github/workflows/deploy-production.yml` (the steps are in its `.github/workflows/deploy.yml`, shared with preprod: step 9), and also applies its database migrations. A push to the API repository's `production` branch (or "Run workflow" on its Actions tab) deploys:

1. **`build`** (GitHub-hosted Windows):
   - restores, builds and runs the integration tests on SQL Server LocalDB;
   - fails if the model has changes without a migration (`dotnet ef migrations has-pending-model-changes`);
   - writes the idempotent migration script (`dotnet ef migrations script --idempotent --no-transactions`), with placeholder settings: nothing connects to a database;
   - publishes the API without `wwwroot/uploads` (the images committed there are test leftovers) and refuses a release that holds `appsettings.Development.json`, `appsettings.Server.json` or `Config/`.
2. **`deploy`** (the self-hosted runner on the IIS server, environment `production`):
   - refuses to start without the `CV_API_APPSETTINGS` secret;
   - writes the settings (step 4): `appsettings.Server.json` into the release, and the Firebase key from `CV_API_FIREBASE_KEY` into `C:\inetpub\secrets\CloudVerificationAPI`. A secret that isn't valid JSON, or lacks a required setting, stops the run here, while the old release still serves;
   - mirrors the live API into `C:\inetpub\deploy-backups\CloudVerification-Api`;
   - writes `app_offline.htm` into `C:\inetpub\websites\CloudVerificationAPI`: IIS stops the API and answers 503 with a "being updated" page;
   - applies the pending migrations in **one transaction** (`.github/deploy/Invoke-MigrationScript.ps1`, `XACT_ABORT ON`), with the connection string from `CV_API_APPSETTINGS`. Any error (for example a duplicate blocking a unique index) rolls all of them back, so the database is unchanged;
   - mirrors the release into the site with `robocopy /MIR`, except for `logs`, `wwwroot\uploads` and `Config`, which are never copied over or deleted (`Config` in case a Firebase key still sits there);
   - limits `appsettings.Server.json` and the secrets folder to Administrators, SYSTEM, the runner's account and the app pool;
   - removes `app_offline.htm` and waits up to two minutes for `https://cloudverification-api.greenstem.com.my/health` to answer `200 Healthy` (the API is up and reaches its database);
   - on any failure after the API went offline, mirrors the backup back (if the copy had started), removes `app_offline.htm` and marks the run failed;
   - always deletes the runner's copy of `appsettings.Server.json` at the end.

The API is down from `app_offline.htm` until `/health` answers: usually under a minute, longer while a large migration runs. Meanwhile the web portal stays up: requests fail with a "Can't reach Cloud Verification right now. It may be updating" toast, and a reload shows a "Can't reach Cloud Verification" screen that keeps the session and carries on by itself once the API is back (docs/auth.md, step 4).

**Migrations go forward only.** A rollback puts the previous files back, but migrations that were applied stay applied, and the log says so. Before a release whose `CHANGELOG.md` lists a migration under Database, back up the database. Data scripts (`Scripts/Sql/`) never run in the pipeline: run them by hand first, as in step 5. To deploy files without migrating, use "Run workflow" with **skip_migrations**.

To release, merge into the API's `main`. The push to `main` deploys preprod and migrates the preprod database (step 9), so every migration runs there first. Once preprod checks out:

```bash
git push origin main:production
```

### One-time setup on the server and on GitHub

1. **Runner:** a third runner on the server, registered to the API repository (the web's and GMA's runners never take this job). On GitHub: **cloudverification-api → Settings → Actions → Runners → New self-hosted runner**, Windows x64. In an elevated PowerShell, in its own folder `C:\actions-runner-cv-api`, run its download and `config.cmd` commands. Use label `cv-api-production`, run as a service, and keep the default account, `NT AUTHORITY\NETWORK SERVICE`. It needs no .NET SDK, because it only copies files and runs SQL from Windows PowerShell. The notes in step 7 (elevation, adding a label afterwards) apply here too.
2. **Folders** (elevated prompt):

   ```bat
   mkdir C:\inetpub\deploy-backups\CloudVerification-Api
   mkdir C:\inetpub\secrets\CloudVerificationAPI
   icacls C:\inetpub\websites\CloudVerificationAPI /grant "NETWORK SERVICE:(OI)(CI)M"
   icacls C:\inetpub\deploy-backups\CloudVerification-Api /grant "NETWORK SERVICE:(OI)(CI)M"
   icacls C:\inetpub\secrets\CloudVerificationAPI /grant "NETWORK SERVICE:(OI)(CI)F"
   ```

   The runner can't create the secrets folder itself, and needs full control of it: each deploy resets the folder's permissions.

3. **Environment and secrets** (needs admin on the repository): **cloudverification-api → Settings → Environments → New environment** `production`.
   - Under **Deployment branches and tags**, choose **Selected branches and tags** and add `production`. Only a run from that branch can read the secrets, so a workflow pushed on another branch cannot use them.
   - Optionally, set **Required reviewers** for an approval gate before each deploy.
   - Add the environment secrets `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY` (step 4). The migrations use the same `ConnectionStrings:DefaultConnection` as the API, so its login must be allowed to alter the schema (`db_owner`). Windows PowerShell's `System.Data.SqlClient` reads it for the migrations: use `Server`, `Database`, `User Id`, `Password`, `Encrypt` and `TrustServerCertificate`; keywords that only `Microsoft.Data.SqlClient` knows (such as `Encrypt=Strict`) fail.
   - An older `CV_API_DB_CONNECTION` secret is no longer read: delete it once the API reads its settings from `CV_API_APPSETTINGS`.
4. **Move the settings into the secret** (step 4). Collect what the API's app pool, its old `web.config` and machine-wide variables set: the API's `Scripts/Server/Export-ServerSettings.ps1` does this and writes the first JSON (its `Docs/server-settings-from-github.md`, step 0). After the first deploy, remove from the pool the settings the start-up warnings name. Settings that were only on the pool get no warning: check that each is in the secret before you clean the pool.
5. **Reachability:** as in step 7, the server must reach `https://cloudverification-api.greenstem.com.my/health`. If it can't, add a hosts entry for `cloudverification-api.greenstem.com.my`.
6. **Create the branch** from `main`: `git push origin main:production`. The push runs the first deploy, migrations included, so do the database steps of step 5 first.

The paths, the health URL, the runner label and the environment are the `with:` block of `deploy-production.yml`.

### Rolling back the API

- **Automatic:** a failed migration leaves the database and the files as they were. A failed copy or health check puts the previous files back, but not the database.
- **To an earlier release:** re-run its "Deploy to production (IIS)" run (**Re-run all jobs**). Its migration step finds nothing to apply, so the database keeps the newer schema. If the older code can't run against it, restore the database backup as well.
- **By hand:** put an `app_offline.htm` into the site, then run `robocopy C:\inetpub\deploy-backups\CloudVerification-Api C:\inetpub\websites\CloudVerificationAPI /MIR /XD logs uploads Config /XF app_offline.htm`, then delete `app_offline.htm`.

### Troubleshooting the API deploy

| Symptom                                                   | Fix                                                                                                                                                                                                         |
| --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `deploy` waits forever ("Waiting for a runner")           | `Get-Service actions.runner.greenstem-web-cloudverification-api.*` on the server, and check **Settings → Actions → Runners**.                                                                               |
| "Branch … is not allowed to deploy to production"         | The run is not from `production` (or, for `preprod`, not from `main`). That is the environment's branch rule working.                                                                                       |
| "The CV_API_APPSETTINGS secret is empty"                  | Add the secret to the environment the message names: `production` (setup step 3) or `preprod` (step 9).                                                                                                     |
| "CV_API_APPSETTINGS is not valid JSON" or "… is missing:" | Fix the master copy (step 4), paste it into the secret again, and rerun. The API was never taken offline.                                                                                                   |
| "Write the server settings" fails with "Access is denied" | The runner can't create or write the secrets folder: run the secrets folder lines of setup step 2.                                                                                                          |
| "Batch N of M failed, so every migration was rolled back" | The database is unchanged and the previous release is back online. The SQL error follows the message. A duplicate: run `002`/`003` (step 5). Fix it, then run the deploy again.                             |
| "did not answer Healthy within 2 minutes"                 | Read `logs\startup-*.log` (a missing setting) and `logs\cloudverification-*.json` in the site. `503 Unhealthy` means the secret's connection string doesn't reach the database. The files were rolled back. |
| robocopy "Access is denied" or a file in use              | Rerun the `icacls` lines. A file in use means IIS had not stopped the API yet: run again.                                                                                                                   |
| The build job's "Start SQL Server LocalDB" step fails     | GitHub's Windows image no longer has LocalDB and the Chocolatey install failed. Check the step's log; the tests need a LocalDB instance named `MSSQLLocalDB`.                                               |

## 9. Preprod

Every push to `main` deploys preprod: `.github/workflows/deploy-preprod.yml` in each repository runs the same `deploy.yml` steps as production (steps 7 and 8), on the same server and the same runners, into preprod's own sites and database:

|                    | Web                                                       | API                                                             |
| ------------------ | --------------------------------------------------------- | --------------------------------------------------------------- |
| URL                | `https://cloudverification-web-preprod.greenstem.com.my`  | `https://cloudverification-api-preprod.greenstem.com.my`        |
| Site folder        | `C:\inetpub\gs-mobile\CloudVerification-Web-Preprod`      | `C:\inetpub\websites\CloudVerificationAPI-Preprod`              |
| Backup folder      | `C:\inetpub\deploy-backups\CloudVerification-Web-Preprod` | `C:\inetpub\deploy-backups\CloudVerification-Api-Preprod`       |
| Runner label       | `cv-web-preprod`                                          | `cv-api-preprod`                                                |
| Secrets folder     | none                                                      | `C:\inetpub\secrets\CloudVerificationAPI-Preprod`               |
| GitHub environment | none                                                      | `preprod` (its own `CV_API_APPSETTINGS`, `CV_API_FIREBASE_KEY`) |

The release flow is then: pull request → `main` → preprod deploys (the API migrates the preprod database) → check preprod → `git push origin main:production` in each repository. Production gets exactly what preprod ran, and every migration has run on preprod first.

The web build is the same for both. Only the API origin in `web.config`'s CSP differs: the build job writes preprod's in, and the deploy checks that the live CSP allows it. Everything else (`VITE_API_BASE_URL`, `VITE_APP_ENV`) is in the preprod site's own `config.js`. If production's API origin in `public/web.config` ever changes, update `built` in that build step: the build fails until you do.

The workflows fire only from `main`, so nothing deploys until `deploy-preprod.yml` is on `main`. That first push to `main` is the first preprod deploy, migrations included: finish the setup below first.

### One-time setup

1. **DNS and certificates** for both hostnames, then two IIS sites on the folders above, set up like production's (steps 1 and 4): the API gets its own app pool, with `AlwaysRunning` and preload only if you want its background jobs running on preprod.
2. **Runner labels:** no new runner. On GitHub, **Settings → Actions → Runners → the runner → Labels ⚙️**: add `cv-web-preprod` to the web repository's runner and `cv-api-preprod` to the API repository's. A production and a preprod deploy of one repository then queue on the same runner.
3. **Folders** (elevated prompt):

   ```bat
   mkdir C:\inetpub\deploy-backups\CloudVerification-Web-Preprod
   mkdir C:\inetpub\deploy-backups\CloudVerification-Api-Preprod
   mkdir C:\inetpub\secrets\CloudVerificationAPI-Preprod
   icacls C:\inetpub\gs-mobile\CloudVerification-Web-Preprod /grant "NETWORK SERVICE:(OI)(CI)M"
   icacls C:\inetpub\deploy-backups\CloudVerification-Web-Preprod /grant "NETWORK SERVICE:(OI)(CI)M"
   icacls C:\inetpub\websites\CloudVerificationAPI-Preprod /grant "NETWORK SERVICE:(OI)(CI)M"
   icacls C:\inetpub\deploy-backups\CloudVerification-Api-Preprod /grant "NETWORK SERVICE:(OI)(CI)M"
   icacls C:\inetpub\secrets\CloudVerificationAPI-Preprod /grant "NETWORK SERVICE:(OI)(CI)F"
   ```

4. **Database:** a database of its own, never production's (for example a production backup restored under a new name), with a login that may alter the schema.
5. **The preprod `CV_API_APPSETTINGS`** (step 4):
   - `ConnectionStrings:DefaultConnection`: the preprod database.
   - `Jwt:Key`: its own, so a production token is not accepted on preprod. `SecureKey`: production's when the database is a copy of production (it decrypts the stored company DB credentials), otherwise its own.
   - `Cors:AllowedOrigins` = `["https://cloudverification-web-preprod.greenstem.com.my"]`, and `WebPortal:BaseUrl` = the same URL (`appsettings.Production.json` points it at production). Without the CORS origin, the preprod portal can't reach the API.
   - `PasswordHashing:MaxConcurrentHashes` = `2`, so a preprod login burst can't take the CPU from production on the same server.
   - **A copy of production holds real customers.** Its background jobs would email and push to them, and it holds the companies' database credentials. Leave `SmtpSettings:Password` out of the secret and `CV_API_FIREBASE_KEY` empty, or use test ones, and decide whether preprod may reach the companies' databases (or scrub those credentials in the copy). Consider restricting both preprod sites to the office network (IIS → IP Address and Domain Restrictions).
6. **The preprod web's `config.js`** (step 3), in its site folder: `VITE_API_BASE_URL: 'https://cloudverification-api-preprod.greenstem.com.my/api'` and `VITE_APP_ENV: 'staging'`. Add the five `VITE_FIREBASE_*` values for browser push, or leave them out to keep it off.
7. **Environment and secrets** in the API repository: **Settings → Environments → New environment** `preprod`, deployment branch rule `main` (and `development`, while the API's `development` branch also deploys preprod), secrets `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY` for preprod (the same rules as step 8, setup step 3).
8. **Reachability:** the server must reach both preprod URLs (step 7, setup step 3); add hosts entries if it can't.
9. **First deploy:** a push to `main`, or "Run workflow" on **Deploy to preprod (IIS)** once the workflow is on `main`.

### Rolling back and troubleshooting preprod

Everything in steps 7 and 8 applies, with preprod's folders: a failed deploy restores the previous files, migrations stay applied, and "Re-run all jobs" on an earlier "Deploy to preprod (IIS)" run deploys that commit again. A preprod database that a bad migration left unusable can be restored from production's latest backup.

## What `web.config` does

- **HTTPS redirect:** plain http gets a 301 to the same URL on https.
- **SPA fallback:** anything that is not a real file, a folder or `/api/…` is served `index.html`, so deep links work.
- **Caching:** HTML, `config.js`, `sw.js` and the manifest are never cached, so a deploy or a config change applies on the next load (a cached `sw.js` would keep an old app alive). Hashed files under `assets/` are cached for a year.
- **Headers on every response:** `X-Content-Type-Options`, `Referrer-Policy`, `Strict-Transport-Security` (one year, this host only), `X-Frame-Options: DENY`, `Permissions-Policy`, and the Content-Security-Policy (docs/security.md). `src/test/iis-config.guard.test.ts` checks all of it, and `vite preview` sends the same headers, so the E2E suite runs under the production CSP.

## Adding an environment variable

Every new `VITE_*` variable goes in `src/config/env.ts`, `.env.example`, `BUILD_ENV` in `playwright.config.ts` and the table above (see CLAUDE.md).

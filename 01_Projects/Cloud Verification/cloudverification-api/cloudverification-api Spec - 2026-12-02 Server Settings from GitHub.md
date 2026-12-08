---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md
---

> [!info] Mirrored from [Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md) at `031578a`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Server settings from GitHub secrets: design

Status: **approved** 2026-12-02. Implementation plan: [2026-12-02-server-settings-from-github.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/superpowers/plans/2026-12-02-server-settings-from-github.md).

## Goal

Stop configuring the API's servers through IIS app pool environment variables. Each environment keeps all
of its server-specific settings in one GitHub environment secret. The deploy validates that secret and
writes it next to the release, and the API loads it last.

Today a new or changed setting means opening IIS Manager or running `appcmd` on the server. Nobody can
see what a server is set to without remote access. Leftover variables are invisible. Production's
connection string doesn't even come from its app pool: the 2026-12-02 server check found no
`ConnectionStrings__DefaultConnection` there.

## Decisions (agreed 2026-12-02)

| Question | Decision |
|---|---|
| What goes in the secret | Everything server-specific: the secrets plus per-server tuning, such as `PasswordHashing:MaxConcurrentHashes` and preprod's `WebPortal:BaseUrl`. |
| Firebase service-account key | Also from GitHub, as a second secret. The deploy writes it outside the site folder. |
| File vs environment variable | The file wins. The API warns at start-up, by name only, about any setting also set as an environment variable. |
| `CV_API_DB_CONNECTION` | Same login and database as the API's. It is dropped, and the migration step reads `ConnectionStrings:DefaultConnection` from the new secret. |
| Approach | One JSON secret per environment, written as a file by the deploy. Rejected: one secret per setting pushed into app pool variables with `appcmd`, and values written into `web.config`. |

## Not in scope

- The IIS CPU limit. It is app pool configuration, not an API setting, and stays a one-time manual step
  ([[cloudverification-api Roadmap - Server Setup Check]]).
- Development machines. They keep `appsettings.Development.json`.
- The Despatch backend's own app pool variables (for example `CloudVerification__ClientKey`). That is
  another repo.
- Editing cloudverification-web's `docs/deployment-iis.md`. This design lists what to change there
  (see [[#Docs|Docs]]). The change itself is made in that repo.

## 1. The settings file and how the API loads it

### GitHub environment secrets

Each of the `preprod` and `production` environments holds:

| Secret | Holds |
|---|---|
| `CV_API_APPSETTINGS` | A JSON object nested like `appsettings.json`, holding only what differs from the committed files. For example: `{"ConnectionStrings":{"DefaultConnection":"…"},"Jwt":{"Key":"…"},"SecureKey":"…","PasswordHashing":{"MaxConcurrentHashes":2}}`. Required: a deploy fails without it. |
| `CV_API_FIREBASE_KEY` | The Firebase service-account JSON, as downloaded from Firebase. Optional. |
| `CV_API_DB_CONNECTION` | Removed at the end of the cut-over (step 5). |

GitHub secrets can't be read back. The master copy of each JSON lives in the team's password manager,
and every change is made there first, then pasted into GitHub.

### Loading

- New file `Extensions/ServerSettingsFile.cs`:
  - `const string FileName = "appsettings.Server.json"`.
  - `AddServerSettingsFile(this IConfigurationManager config, string folder)` adds
    `<folder>/appsettings.Server.json` as an **optional** JSON source with `reloadOnChange: false`.
  - It is added **last**, after environment variables and the command line, so the file wins over both.
  - It returns the names of the settings in the file that are also set as environment variables. It checks
    both the `A__B` and `A:B` spellings, and never looks at the values.
- `Program.cs` calls it right after `WebApplication.CreateBuilder(args)` and before
  `EnsureRequiredSecrets()`, with `builder.Environment.ContentRootPath`. On IIS that is the site folder.
- **The leftover warning:** once the app's logger is up (after `builder.Build()`), the API logs one
  `Warning` per name: `Setting {SettingName} is set both in appsettings.Server.json and as an environment
  variable; the file wins`. The value is never logged.
- On a developer machine the file doesn't exist. Nothing changes, and no warning is logged.

### Never in git or a release

- `.gitignore` excludes `appsettings.Server.json`.
- `CloudVerification.Api.csproj` gives it `CopyToPublishDirectory="Never"`, like
  `appsettings.Development.json`.
- The workflow's publish check adds it to the files a release must never contain.

### Related changes

- `RequiredSecrets`'s error message says that on a server the three settings come from the
  `CV_API_APPSETTINGS` secret (`appsettings.Server.json`).
- New committed `appsettings.Server.example.json`: every setting a server may set, with empty values and
  the optional ones marked. It replaces `app-pool-env.example.txt`, which is deleted. Its notes become a
  short "what each setting is for" table in `CLAUDE.md`, Configuration.

## 2. The deploy

### New inputs

These go in `deploy-preprod.yml` and `deploy-production.yml`, and are passed to `deploy.yml`:

| Input | Preprod | Production |
|---|---|---|
| `app_pool` | `CloudVerificationAPI-Preprod` | `CloudVerificationAPI` |
| `secrets_dir` | `C:\inetpub\secrets\CloudVerificationAPI-Preprod` | `C:\inetpub\secrets\CloudVerificationAPI` |

### New scripts

Both go in `.github/deploy/`, next to `Invoke-MigrationScript.ps1`, and are copied into the migrations
artifact the same way.

- **`Write-ServerSettings.ps1`**
  - Parameters: `-ReleaseDir`, `-SecretsDir`, `-SettingsVariable` (default `CV_API_APPSETTINGS`),
    `-FirebaseKeyVariable` (default `CV_API_FIREBASE_KEY`).
  - It reads the secrets from those environment variables, never from parameters, so they don't
    appear on a command line.
  - It does everything listed in step 1 below.
  - It can be run locally against sample JSON and a temp folder.
- **`Protect-SecretFiles.ps1`**
  - Parameters: `-Path` (one or more files or folders) and `-AppPool`.
  - It removes inherited permissions.
  - It gives full control to Administrators (`*S-1-5-32-544`), SYSTEM (`*S-1-5-18`) and the account
    running the script (`WindowsIdentity.GetCurrent()`), so the next deploy can still overwrite.
  - It gives read only to `IIS AppPool\<AppPool>`. Folders get `(OI)(CI)` inheritance.
  - A path that doesn't exist is skipped with a note. For example, the backup has no settings file until
    the second deploy after this change.

### Deploy job

Only the new and changed steps of `deploy.yml` are described, in order.

**Check the release and the settings secret (changed).** It checks `CV_API_APPSETTINGS` instead of
`CV_API_DB_CONNECTION`, and fails when the secret is empty. This check also runs with `skip_migrations`.

**Write the server settings (new).** This runs before **Take the API offline**, so a bad secret fails
the deploy while the old release is still serving. `Write-ServerSettings.ps1` does the following:

1. **Parse the secret.** It parses `CV_API_APPSETTINGS`. On failure it reports only
   `CV_API_APPSETTINGS is not valid JSON`. It never echoes the parser's message, which can quote the value.
2. **Check the required settings.** It fails naming any of `ConnectionStrings:DefaultConnection`,
   `Jwt:Key` or `SecureKey` that is missing or blank.
3. **Mask the values.** It writes `::add-mask::` for every string value of 8 characters or more, and for
   every value whose name contains `Password`, `Key`, `Secret` or `Connection`, whatever its length.
   This is a second safety layer: the script never prints a value itself.
4. **Write the Firebase key.** If `CV_API_FIREBASE_KEY` is set, it checks that the key parses as JSON,
   creates `SecretsDir`, writes `<SecretsDir>\firebase-service-account.json`, and sets
   `Firebase:ServiceAccountPath` in the settings to that path. If the secret is empty, it logs a
   warning and leaves `Firebase` as the settings JSON has it.
5. **Write the settings file.** It writes `<ReleaseDir>\appsettings.Server.json` as UTF-8 without a BOM,
   serialised with enough depth that arrays such as `WebSession:ServerClientKeys` survive.

**Back up the live API (unchanged command, one new line).** The backup now carries the live
`appsettings.Server.json`. Afterwards, `Protect-SecretFiles.ps1` runs on the backup's copy.

**Apply the database migrations (changed).** The step parses `CV_API_APPSETTINGS` in memory and sets
`$env:CV_API_DB_CONNECTION` for its own process only. It then calls `Invoke-MigrationScript.ps1` as
today: the default `-ConnectionStringVariable` is unchanged. Nothing is written to disk.

**Copy the release into the site (unchanged).** Robocopy `/MIR` carries `appsettings.Server.json` into
the site.

**Lock down the secret files (new).** This runs after the copy and before **Bring the API online**.
`Protect-SecretFiles.ps1` runs on `<site_dir>\appsettings.Server.json` and on `secrets_dir`. If it fails,
the existing rollback runs.

**Roll back to the previous release (one new line).** After restoring the files, it runs
`Protect-SecretFiles.ps1` on the restored `appsettings.Server.json`, if one exists.

**Remove the settings from the workspace (new, `if: always()`).** This is the last step. It deletes
`release\appsettings.Server.json` from the runner's workspace, so the secrets don't sit in the runner's
`_work` folder until the next run.

### Build job

The publish check adds `appsettings.Server.json` to the list of files that must never ship. It also
copies the two new scripts into the migrations artifact.

### Behaviour that follows

- **A settings-only change:** edit the master copy, paste it into the GitHub secret, then use
  **Run workflow** with `skip_migrations` ticked. It's a normal deploy that leaves the database alone.
- **A failed deploy:** the rollback restores the previous release and the `appsettings.Server.json` that
  went with it.
- **Before cut-over step 3:** an older release ignores `appsettings.Server.json` and still finds the
  app pool variables, so a rollback across this change is safe.
- **After step 3:** an older release would start without its secrets. The workflow's backup is always the
  release just before, so this only matters for a manual restore of an older build.

## 3. The cut-over

### Coupling with `development`

The first push of this change to `development` deploys preprod. While `deploy-preprod.yml` triggers on
`development`, it also deploys everything else waiting on `development`: the login-load work and the
`AddUserSessionRefreshTokenHashIndex` migration. Preprod has its own database, so that is acceptable,
but it settles the roadmap's open question "Push `development`?".

### Steps

Progress: steps 0–3 are done for preprod (2026-12-03). Production is at step 4: its secrets exist, and
it waits for Gate 1 and Gate 2.

**0. Prepare (on the server, before any code ships).**
- Create the secrets folders and give the runner's account full control of them. The runner can't create
  them itself: preprod's first deploy failed at **Write the server settings** for that reason. The API
  runners run as NETWORK SERVICE (`*S-1-5-20`). Check with
  `Get-CimInstance Win32_Service -Filter "Name like 'actions.runner.%'" | Select-Object Name, StartName`,
  and use the runner's own account if it differs. In an elevated PowerShell:

  ```powershell
  foreach ($d in 'C:\inetpub\secrets\CloudVerificationAPI-Preprod', 'C:\inetpub\secrets\CloudVerificationAPI') { New-Item -ItemType Directory -Force $d | Out-Null; icacls $d /grant '*S-1-5-20:(OI)(CI)F' }
  ```

  Each deploy then narrows the folder to Administrators, SYSTEM, the runner's account and the app pool
  (`Protect-SecretFiles.ps1`).
- Run the new `Scripts/Server/Export-ServerSettings.ps1 -AppPool <pool> -OutFile <path>` in an elevated
  PowerShell, once per API app pool. It collects every setting the API reads, from three places, lowest
  precedence first:
  - machine-wide environment variables, with names that contain `__` or match
    `appsettings.Server.example.json`;
  - the pool's `environmentVariables`;
  - the site's `system.webServer/aspNetCore/environmentVariables` in `applicationHost.config`.

  It turns `A__B__0` into nested JSON (numeric parts become arrays), prints a table of **setting name
  and source only**, and writes the values to `OutFile`. `OutFile` is protected like the deployed file,
  Administrators only. This is how production's connection string is found.

**1. Build the secrets.**
- Review each exported JSON. Drop settings the API no longer reads (the old `PlatformAdmin__Password`,
  `WebsiteLogin__*`) and machine-wide variables that belong to other software. Then add preprod's `"PasswordHashing": {"MaxConcurrentHashes": 2}`.
- Check that every setting that was **only** on the pool is in the secret. Step 2's warnings name only
  settings set in both places, so a pool-only setting is lost without a warning once the pool is cleaned,
  and the API falls back to its default. The ones that break something:
  - `Cors:AllowedOrigins`: preprod needs `https://cloudverification-web-preprod.greenstem.com.my`.
    Without it the preprod web portal's calls to the API fail CORS. Production's web origins are built in
    (`Program.cs`), so production needs it only for extra origins.
  - `ReviewerAccount:PasswordHashed`, `PasswordSalted`, `DatabasePassword`: without both password
    values the app-store reviewer login is off.
- Save each as the master copy in the password manager, and paste it into `CV_API_APPSETTINGS` for its
  environment.
- Paste each Firebase key file into `CV_API_FIREBASE_KEY`.
- Delete the export files.

**2. Preprod.**
- Merge the change into `development` and push. That deploys preprod.
- Check:
  - `GET /health` answers `Healthy`;
  - a staff login to the web portal works;
  - a mobile login works;
  - one push notification arrives;
  - one email is sent (an invitation resend).
- The start-up log's "set both in appsettings.Server.json and as an environment variable" warnings are
  expected, and they list what to remove. They are in the site's
  `logs\cloudverification-YYYYMMDD.json`, not in `startup-*.log`. To list them (time and name, never a
  value) in an elevated PowerShell on the server:

  ```powershell
  Get-ChildItem 'C:\inetpub\websites\CloudVerificationAPI-Preprod\logs\cloudverification-*.json' | Where-Object LastWriteTime -gt (Get-Date).AddDays(-2) | Select-String 'set both in' | ForEach-Object { $e = $_.Line | ConvertFrom-Json; '{0}  {1}' -f $e.'@t', $e.SettingName } | Sort-Object -Unique
  ```

  Every start-up repeats them, so read the newest timestamp.

**3. Clean up preprod.**
- Remove the named variables from the `CloudVerificationAPI-Preprod` pool, and recycle it. To list what
  the pool still has (names only):

  ```powershell
  Import-Module WebAdministration; (Get-ItemProperty 'IIS:\AppPools\CloudVerificationAPI-Preprod' -Name environmentVariables).Collection | Select-Object -ExpandProperty name
  ```

- Check that the warnings are gone and `GET /health` is `Healthy`.
- On preprod the pool variables were removed early, before this step. `Cors:AllowedOrigins` was only on
  the pool and not yet in the secret, so the preprod web portal lost access to the API until it was added
  and the API redeployed.

**4. Production.** This goes with the roadmap's Gate 1 (merge into `main`) and Gate 2 (fast-forward
`production`).
- Production's secrets must exist before `production` moves. Both were added to its GitHub environment on
  2026-12-03, next to the old `CV_API_DB_CONNECTION`. GitHub can't show their values, so before Gate 2
  check the master copy against step 1, built from the `CloudVerificationAPI` export:
  - it has production's `ConnectionStrings:DefaultConnection`, `Jwt:Key` and `SecureKey`;
  - it has `SmtpSettings:Password`, `WebSession:ServerClientKeys` and `ReviewerAccount:*`;
  - it leaves out preprod's `WebPortal:BaseUrl` (production's is in `appsettings.Production.json`),
    preprod's `MaxConcurrentHashes: 2`, `PlatformAdmin:*` (a new database only) and the settings the API no
    longer reads.
- On 2026-12-03 production still ran a build from before this change (`GET /health` answered 404), and
  the API repository had no `production` branch yet. Its first deploy from `production` is the first to
  use the secrets.
- Don't remove production's pool variables before the deploy has run and the step 2 checks pass.
- Browser push also needs the web portal's `config.js` on the server to hold the five `VITE_FIREBASE_*`
  values (cloudverification-web's `docs/deployment-iis.md`, step 3). The web deploy never overwrites
  `config.js`, so each server's copy is edited by hand. Preprod's was empty until 2026-12-03.
  On 2026-12-03 production's web portal was still the old create-react-app site, which has no
  `config.js` (`/config.js` returns the page itself). Production's `config.js` is created when the rebuilt
  web portal goes to production, and the web deploy refuses to run without it. Use preprod's
  `VITE_FIREBASE_*` values (the same Firebase project) with production's `VITE_API_BASE_URL` and
  `VITE_APP_ENV: 'production'`. Until then production has no browser push, and the API doesn't need it.
- After the deploy, run the step 2 checks, then the step 3 clean-up on `CloudVerificationAPI`.
- If the export showed that production's connection string is a machine-wide variable:
  - first check that no other site on the server uses it;
  - remove it in a quiet window (IIS sees machine variables only after `iisreset`).

**5. Final clean-up.**
- Delete `CV_API_DB_CONNECTION` from both GitHub environments.
- Delete the old Firebase key file once the start-up log and a push confirm the new path.

## Tests

- **New `tests/CloudVerification.Api.Tests/ServerSettingsFileTests.cs`.** It uses a plain
  `ConfigurationManager` and a temp folder, not the shared host. It checks that:
  - the file's value beats an environment variable;
  - a missing file changes nothing and returns no names;
  - the file alone satisfies `EnsureRequiredSecrets`;
  - the returned names list a setting set in both places, in either spelling;
  - nothing returned contains a value.
- **`Write-ServerSettings.ps1`** is run locally against a temp folder with sample secrets:
  - invalid JSON: fails, and the value isn't echoed;
  - a missing `Jwt:Key`: fails, naming it;
  - with a Firebase key: the key file is written, and `Firebase:ServiceAccountPath` points at it;
  - without one: a warning, and `Firebase` is left unchanged;
  - a two-element `WebSession:ServerClientKeys` and a one-element array: both survive as arrays;
  - the `::add-mask::` lines cover the expected values.

  The plan records the commands and their results.
- **`Export-ServerSettings.ps1`:** its name-to-JSON conversion is a function, run locally on sample names
  (`Jwt__Key`, `WebSession__ServerClientKeys__0`/`__1`, `Cors__AllowedOrigins__0`). The IIS part only runs
  on the server.
- **The existing suite** (`dotnet test tests/CloudVerification.Api.Tests`) still passes. It sets
  environment variables and has no `appsettings.Server.json`.

## Docs

These change in the same commit as the code:

- `CLAUDE.md`, Configuration: secrets come from `CV_API_APPSETTINGS` and `CV_API_FIREBASE_KEY`, and the
  file wins. It also gets the per-setting table from `app-pool-env.example.txt`.
- `CLAUDE.md`, Deployment: the new steps and secrets.
- `CHANGELOG.md`: **Changed**, **Security** and **Removed** (`app-pool-env.example.txt`), with
  **Action required** listing cut-over steps 0–5.
- `Docs/server-setup-check.md`: the preprod hash limit goes in the settings JSON, not a pool variable. The
  step 2 script's database-server check reads `appsettings.Server.json`.
- `Docs/login-load-roadmap.md`: the cut-over sits before Gate 1.

These are for cloudverification-web's `docs/deployment-iis.md`, done in that repo:

- Step 4: replace the app pool variable steps with the GitHub secrets.
- "API continuous deployment" and "Preprod": add the new secrets and inputs, and drop
  `CV_API_DB_CONNECTION`.

## Risks

| Risk | Mitigation |
|---|---|
| A typo in the secret takes the API down | Parsing and the required-key check run before the API goes offline. A start-up failure triggers the existing rollback. |
| The secrets are readable on disk | Only Administrators, SYSTEM, the runner account and the site's own pool can read them, in the site, the backup and `secrets_dir`. The workspace copy is deleted after every run. The app pool variables were plain text in `applicationHost.config` too. |
| A leftover environment variable confuses someone | The file wins, and the start-up warning names every overlap until it is removed. |
| Anyone who can edit workflows can read the secrets | This is already true for `CV_API_DB_CONNECTION`. Branch rules on the environments limit which branches can deploy. |
| The master copy and GitHub drift apart | The password manager entry is the source. GitHub only ever receives a paste of it. |
| Every service running as NETWORK SERVICE can read the secrets | The API and web runners all run as NETWORK SERVICE, and `Protect-SecretFiles.ps1` gives the runner's account full control. Not acted on. A dedicated runner account would narrow it. |
| A setting only on the app pool is lost when the pool is cleaned | The start-up warnings can't name it. Step 1 checks the export against the secret before step 3 (see preprod's CORS break). |

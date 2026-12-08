---
created: 2026-12-08
synced: 2026-12-08
tags: [modulith-backend, mirror]
status: mirror
source: https://github.com/jackyjiale-oss/modulith-backend/blob/07ec050b18518c7f36aa4a70143bf00eacc50afb/docs/deployment/production-checklist.md
---

> [!info] Mirrored from [docs/deployment/production-checklist.md](https://github.com/jackyjiale-oss/modulith-backend/blob/07ec050b18518c7f36aa4a70143bf00eacc50afb/docs/deployment/production-checklist.md) at `07ec050`. Edit the repo, not this note; the next sync overwrites it. Back to [[modulith-backend]].

# Production checklist

The checklist of the blueprint (section 16.3), each line with the code or setting that enforces it, what is left to you, and where the template falls short. "Enforced" means a test, a start-up validation or the pipeline refuses the wrong state; "yours" means nothing in the template checks it. Nothing on this page was verified on a real production system; the `container` job proves only that the image starts in Production against an empty SQL Server with the minimum configuration ([[modulith-backend Deployment - Docker#Verifying an image by hand]]).

| Line | Status |
|---|---|
| [[#ASPNETCORE_ENVIRONMENT=Production\|`ASPNETCORE_ENVIRONMENT=Production`]] | Default of the image; yours elsewhere |
| [[#Scalar UI and a job dashboard disabled or protected\|Scalar UI and a job dashboard disabled]] | Enforced; there is no job dashboard |
| [[#HTTPS, HSTS and a valid certificate\|HTTPS and HSTS, valid certificate]] | Code enforces redirection and HSTS; the certificate is yours |
| [[#Migrations applied by a command, not on startup\|Migrations applied by a command, not on startup]] | Enforced by the defaults and the pipeline |
| [[#Secrets from the environment, none in files\|Secrets from the environment, none in files]] | Partly enforced |
| [[#Data Protection keys persisted and protected\|Data Protection keys persisted and protected]] | Persisted; protected by a certificate you supply, which the host requires |
| [[#Forwarded headers behind a proxy or load balancer\|Forwarded headers behind a proxy]] | Yours, validated when set |
| [[#Health checks wired to the load balancer or monitor\|Health checks wired]] | Endpoints and image check exist; the wiring is yours |
| [[#Log level Information, and masking\|Log level and masking]] | Defaults set; masking is limited |
| [[#Backups and a tested restore\|Backups and a tested restore]] | Yours |
<!--#if (files)-->
| [[#File storage\|File storage]] | The host refuses a missing or unwritable root; the volume, its backup and the proxy limit are yours |
<!--#endif-->

## `ASPNETCORE_ENVIRONMENT=Production`

The environment of a .NET host that is not told otherwise is `Production`, and the image does not change it (`container-verify.sh` sets it explicitly). Production differs in code, so a wrong value is felt: the host refuses to start without a JWT signing key (`Auth:Jwt:SigningKeys`, validated on start; only Development and Testing may use an ephemeral one) and without a usable key ring certificate (`Auth:DataProtection:Certificate`, [[#Data Protection keys persisted and protected|below]]), OpenAPI and Scalar are not mapped, HSTS and HTTPS redirection are on, logs are compact JSON, and the migrations do not run on start. On IIS set the variable on the app pool; leaving it unset gives Production too. **Yours:** check the deployed value (`Development` in a deployed environment exposes the API reference and the exception details of a 500 response).

## Scalar UI and a job dashboard disabled or protected

`Program.cs` maps `MapOpenApi` and `MapScalarApiReference` only when the environment is not Production, and `HostTests.Scalar_is_not_mapped_in_production` starts the host in Production and checks it. The template has **no job dashboard**: recurring jobs run on its own scheduler (ADR 0026), not on Hangfire, so there is nothing to protect. Nothing to do.

## HTTPS, HSTS and a valid certificate

`Program.cs` calls `UseHsts` and `UseHttpsRedirection` whenever the environment is not Development; HSTS acts on requests the application sees as https. The **certificate and TLS are not the application's**: they end at the proxy or load balancer, or at the IIS https binding. **Yours:** a valid certificate on that endpoint, and the proxy forwarding the scheme ([[#Forwarded headers behind a proxy or load balancer|below]]). The container needs no https port: with none configured, `UseHttpsRedirection` only logs a warning and passes the request on ([[modulith-backend Deployment - Docker#Running it]]). `/health/*` is exempt from the redirect, so a health probe over plain HTTP is answered even when an https port is known, in the container and on IIS (an https binding gives the application its https port through `ASPNETCORE_ANCM_HTTPS_PORT`); every other path is redirected. `IIS_HEALTH_URL` can therefore be `http://localhost/health/ready` (an http binding, and `localhost` in `AllowedHosts`) or the site's public `https://<public host>/health/ready` ([[modulith-backend Deployment - IIS#Health URL]]; [[modulith-backend ADR 0033 - Delivery Pipeline|ADR 0033]], amended 2026-11-26).

## Migrations applied by a command, not on startup

`Database:ApplyMigrationsOnStartup` is `false` in `appsettings.json` and nothing but a local setting turns it on. The pipeline applies migrations with the `migrate` mode before the roll-out (staging and production jobs, and the IIS script); there are no EF migration bundles, the mode runs the same code as development and tests (ADR 0006, [[modulith-backend Deployment - Migrations]]). **Yours:** make sure no deployed environment sets `Database__ApplyMigrationsOnStartup=true`, and that `MIGRATION_CONNECTION_STRING` is the DDL login while the running API has a login without DDL rights (unproven; see [[modulith-backend Deployment - Migrations#Two logins]]).

## Secrets from the environment, none in files

- The hard rule of the repository: no secret in a file (`CLAUDE.md`); `appsettings*.json` holds none.
- `gitleaks.yml` scans every pull request and the history on `main`; GitHub secret scanning with push protection is switched on for the template repository only; a generated project switches it on in its own repository settings.
- A missing required secret stops the host: `ConnectionStrings:Database` and the signing key are validated on start; a social-login provider that is enabled without its settings stops it too, and the Facebook app secret comes from user secrets or the environment, never a file.
- `container-verify.sh` generates its SQL password and signing key per run, masks them in the Actions log and writes them to no file; the deploy jobs pass `MIGRATION_CONNECTION_STRING` by name from an environment secret.

**Yours:** the template reads secrets from environment variables and user secrets; it ships no key vault integration. Inject them from your vault into the container, the app pool or the orchestrator, and keep `Auth:Seed:AdminPassword` set only for the first start.

<!--#if (notifications)-->
## Push credentials, if push is on

- Push is off by default (`Notifications:Push:Enabled`); a project that turns it on sets `Notifications:Push:Fcm:ProjectId` and either `Notifications:Push:Fcm:CredentialsJson` (the service-account JSON, from the environment or the vault, never a file) or Google's application default credentials on the host. The host does not start with push on and no project id, or with credentials that are not a service-account JSON ([[modulith-backend Module - Notifications#Push channel|notifications]]).
- iOS devices are reached through FCM: upload the app's APNs key to the Firebase project, or FCM answers `THIRD_PARTY_AUTH_ERROR` and every iOS push is retried and then dead-lettered (`fcm_third_party_auth_error`).

**Yours:** create the Firebase project and its service account (role Firebase Cloud Messaging API Admin), keep the key in your vault, and rotate it as you rotate other keys.

## SMS, if phone numbers are on

- SMS and phone numbers are off by default (`Notifications:Sms:Enabled`, `Auth:Phone:Enabled`); a project turns them on together and sets `Notifications:Sms:Twilio:AccountSid`, `Notifications:Sms:Twilio:AuthToken` (from the environment or the vault, never a file) and exactly one of `Notifications:Sms:Twilio:From` (a number in E.164) or `Notifications:Sms:Twilio:MessagingServiceSid`. The host does not start with SMS on and any of these missing ([[modulith-backend Module - Notifications#SMS channel|notifications]]).
- Set `Auth:Phone:AllowedRegions` to the countries you serve; empty accepts every region.
- Phone sign-in (`Auth:Phone:SignInEnabled`, off by default) turns a verified number into a way to sign in: turn it on only after the four Twilio steps below, decide whether `Auth:Phone:SignInDeniedRoles` (`SuperAdmin`, `Admin` by default) fits your roles, and encourage TOTP for accounts a SIM swap must not open ([[modulith-backend ADR 0041 - Phone Number Sign-in|ADR 0041]]).
- **Required before SMS goes live**, at Twilio, because the per-user limits bound one account and many accounts can still pump premium-rate numbers:
  - turn on **SMS Pumping Protection** for Programmable Messaging;
  - limit **geo permissions** to the regions in `Auth:Phone:AllowedRegions`;
  - set a **spend limit**: a usage trigger on SMS spend, and auto-recharge off or capped;
  - send **alerts** to the operators: Twilio's usage triggers, plus the app's signals (SMS dead letters, a `twilio_20003` or `twilio_21606` configuration fault, a jump in `auth.phone_verification` or `auth.phone_sign_in` notifications created).
- SMS is at least once and never guaranteed: `Sent` means Twilio accepted the text, and a timed-out send can arrive twice with the same code ([[modulith-backend Module - Notifications#SMS channel|delivery guarantees]]).

**Yours:** create the Twilio account and sender (a number or a Messaging Service, registered for the countries you text, which some require), keep the auth token in your vault, rotate it as you rotate other keys, and do the four steps above.
<!--#endif-->

## Data Protection keys persisted and protected

**Persisted: yes.** The key ring is stored in `auth.DataProtectionKeys` (`PersistKeysToDbContext<AuthDbContext>`, ADR 0017), so every instance and every restart reads the same keys; keep `Auth:DataProtection:ApplicationName` the same on every instance and never truncate the table or restore the rest of the schema without it ([[modulith-backend Module - Auth#Recovering access|Auth module]]).

**Protected: yes, by a certificate you supply.** Each key in the ring is wrapped with an RSA certificate (ASP.NET Core's `ProtectKeysWithCertificate`, [[modulith-backend ADR 0042 - Key Ring Protected by a Certificate|ADR 0042]]), so a copy of the database no longer reads the TOTP secrets of authenticator apps (ADR 0022) or the single-use links in pending outbox rows (ADR 0017, ADR 0020) without the certificate. The template ships no certificate; the key ring needs one that is **RSA, has a private key and is valid now**, and a self-signed one is enough, because nothing but the template uses it.

| Setting | Meaning |
|---|---|
| `Auth:DataProtection:Certificate:Source` | `Store` or `File` |
| `Auth:DataProtection:Certificate:Thumbprint`, `StoreLocation` (default `LocalMachine`), `StoreName` (default `My`) | `Store`: a certificate in the certificate store; on IIS the app pool identity needs read access to its private key ([[modulith-backend Deployment - IIS#The key ring certificate]]) |
| `Auth:DataProtection:Certificate:Path`, `Password` | `File`: a PFX; in Docker mounted read-only, the password a secret and never in the image or a committed file ([[modulith-backend Deployment - Docker#The key ring certificate]]) |
| `Auth:DataProtection:PreviousCertificates` | A list of the same shape: every certificate that ever wrapped a key, used only to unwrap |

**The host refuses to start** outside Development and Testing, with one message that names the setting and [[modulith-backend Runbook - Restore Backup]], when: no active certificate is configured or one cannot be loaded (not found, wrong password, no private key, not RSA); the active certificate is not valid now (the message gives its dates); the ring holds a **plaintext key** (one created before a certificate was configured); or a key in the ring is wrapped under a certificate that is not configured (the message gives its thumbprint). There is no flag to bypass it, and in Production with no certificate automatic key generation is off, so no plaintext key is ever saved. The `migrate` mode never starts the host, so it needs no certificate. Development and Testing keep an unwrapped ring unless a certificate is configured. **Upgrading a project that already ran in Production without a certificate** therefore stops at start, even with a certificate configured, because the existing ring holds a plaintext key and no converter is built: follow [[modulith-backend Runbook - Restore Backup#B. Start a new protected ring (a plaintext ring, or a certificate that is lost)|procedure B of the restore runbook]] (a new ring, which ends enrolled authenticators and queued single-use links).

**Yours:**

- Make or buy the certificate, keep it **and every certificate that ever wrapped a key** with its password in a secret store and in the backup set next to the database backups: a restored ring cannot be read without them.
- Rotate **before the expiry date**: an expired active certificate stops the next restart, not the running process. Rotation moves the old certificate to `PreviousCertificates`, in two phases for a rolling deploy or a web farm (list the new one on every instance first, then make it active); it is never dropped while the ring exists ([[modulith-backend Runbook - Restore Backup]], procedure C).
- Not built: re-wrapping old keys under a new certificate, and Key Vault or DPAPI protectors (a project swaps the protector in its `AuthModule`, ADR 0042).

## Forwarded headers behind a proxy or load balancer

`ForwardedHeaders:KnownProxies` and `ForwardedHeaders:KnownNetworks` are empty by default, so only a loopback proxy is trusted and a proxy anywhere else has its `X-Forwarded-For` and `X-Forwarded-Proto` ignored. Each entry is validated on start (a valid address or CIDR). **Yours:** set the proxy's address or network, make the proxy send both headers, and set `AllowedHosts` to the public host names **plus `127.0.0.1`** for a container (the image's health check sends that host; without it the check gets 400 and the container is restarted), plus the host of `IIS_HEALTH_URL` on IIS (the public host, so already listed) and any host a load balancer's probe sends ([[modulith-backend Deployment - Docker#Running it]], [[modulith-backend - API Service#ForwardedHeaders|`services/api.md`]]).

## Health checks wired to the load balancer or monitor

`/health/live` (the process answers) and `/health/ready` (the readiness checks: one per database schema, and any other check tagged `ready`) exist, are anonymous and exempt from rate limiting. The image's `HEALTHCHECK` probes `/health/live`, `container-verify.sh` and the CD smoke test call `/health/ready`, and the IIS script polls the URL you give it. **Yours:** point the load balancer or uptime monitor at `/health/ready` (a database outage then takes the instance out of rotation) and alert on it.
<!--#if (files)-->
One of the readiness checks is `files-storage`: an unmounted or read-only storage root takes the instance out of rotation too ([[#File storage|File storage]]).
<!--#endif-->
<!--#if (caching == "redis")-->
With Redis down `/health/ready` answers 200 `Degraded`, by design ([[modulith-backend - API Service#Health|`services/api.md`]]).
<!--#endif-->

## Log level Information, and masking

`appsettings.json` sets `Serilog:MinimumLevel:Default` to `Information` (with `Microsoft.AspNetCore`, `Microsoft.EntityFrameworkCore` and `System` at `Warning`); Production writes compact JSON to the console and sets `Application` and `Environment` on every event. Destructured objects have the values of properties named like `password`, `token`, `secret`, `otp` or `apikey` replaced by `***` (`SensitiveDataDestructuringPolicy`, tested by `SensitiveDataDestructuringPolicyTests`; `AccessTokenRedactionTests` covers the access token), and the modules' tests check that their flows log no token, link, code or secret. **That is not blanket masking**: free text in a message, a header you log yourself or a property with another name is not covered. **Yours:** read the production logs of a real sign-in and password reset once, and check the sink (Seq, Loki, a cloud service) for retention and access.

## Backups and a tested restore

Nothing in the template takes or tests a backup. **Yours:** schedule database backups and restore one into a scratch database. Back the database up and restore it **as a whole**: the schema holds `auth.DataProtectionKeys`, and a restore that loses it makes every stored TOTP secret unreadable ([[modulith-backend Module - Auth#Recovering access|Auth module]]). The backups contain the key ring wrapped with your certificate ([[#Data Protection keys persisted and protected|above]]): keep the certificate with the backup set (but not its password beside the PFX), and protect both like secrets. Retention of rows inside the database (outbox, inbox, audit trails) is a different matter and is configured per kind of data ([[modulith-backend - API Service#Retention|`services/api.md`]]).

The procedures for restoring a backup, the key ring and its certificate, a contract-phase release and the other operations are the [runbooks](https://github.com/jackyjiale-oss/modulith-backend/blob/07ec050b18518c7f36aa4a70143bf00eacc50afb/docs/runbooks/README.md); read them before you need them.
<!--#if (files)-->

## File storage

Uploaded files are on disk under `Files:Local:RootPath`, not in the database. Outside Development and Testing the host refuses to start when the root is missing, relative, inside the content root or not writable, and the readiness check `files-storage` fails while it stops being usable. **Yours:**

- **The root.** On IIS, a folder outside the site that the pool identity may modify ([[modulith-backend Deployment - IIS#File storage]]); in a container, a named volume at `/data/files` with `Files__Local__RootPath=/data/files` ([[modulith-backend Deployment - Docker#File storage]]). Several instances share one root and one database.
- **One root, one database.** A storage root belongs to exactly one database: never point two environments or two databases at one root (the orphan sweep deletes every blob the connected database does not name, after one day). Its brakes skip the sweep while `files.FileObjects` is empty, stop it for the run once more than half of at least 200 examined blobs are unowned, and cap it at `Retention:BatchSize` x `Jobs:MaxBatchesPerRun` deletions a run, but neither a database that names at least half of the blobs nor a window of fewer than 200 blobs (a small store, such as two Development databases sharing the default temp root) is caught ([[modulith-backend Module - Files#Retention|Files module]]).
- **Backups.** The database backup does **not** hold the files: back the root up on the same schedule and restore both together. Restoring a database backup means restoring the files volume to the same point in time.
- **Disk space.** Watch the free space of the volume that holds the root: no total disk cap exists, and each account may use up to `Files:MaxBytesPerUser`.
- **Request limits in front.** IIS: the shipped `web.config` raises `maxAllowedContentLength` for `api/v1/files` to 500 MiB plus 1 MiB, and must be raised with any `Files:Kinds:*:MaxBytes` above that ([[modulith-backend Deployment - IIS#Request size limits]]). A reverse proxy: raise its body limit (nginx `client_max_body_size`) and read timeout for `/api/v1/files`.
- **Retention.** `Files:Retention:Deleted` and `Files:Retention:Quarantined` (30 days each) decide how long deleted and quarantined files stay on disk; set them to what your users are promised ([[modulith-backend Module - Files#Retention|Files module]]).
- **Memory.** Image processing needs about 200 MB per image at the default `Files:Images:MaxPixels` (400 MB when it rotates one); lower it on a small host ([[modulith-backend Module - Files#Image processing|Files module]]).
- **A real scanner,** if users upload files for others: the default `IFileScanner` reports every file clean.
- **Video thumbnails (optional).** Off until you install ffmpeg and set `Files:Video:FfmpegPath`; the template ships none ([[modulith-backend Module - Files#Video thumbnails|Files module]], [[modulith-backend ADR 0045 - Video Poster with ffmpeg|ADR 0045]]). If you turn it on: install it as in [[modulith-backend Deployment - Docker#Video thumbnails (ffmpeg)]] (a static binary copied into the chiseled image, run as the image user) or [[modulith-backend Deployment - IIS#Video thumbnails (ffmpeg)]] (outside the site, Read and Execute for the pool identity); **run the API under a low-privilege account**, because ffmpeg is a native parser of untrusted uploads and runs with the API's permissions (the template applies no sandbox, and the forced input format does not close every route by which ffmpeg could read another local file); **keep ffmpeg updated**; **limit its memory**: the template caps ffmpeg's time and output only, never its memory, so set a container memory limit (and on IIS the application pool's private memory limit) sized for decoding a large keyframe, and run it under a low-privilege account as above; **keep `2 x Files:Video:Timeout + 20 s` below `Outbox:LeaseDuration`** (the defaults, 30 s and one minute, do not satisfy it in the worst case: lower the timeout to 15 s or raise the lease), or a slow video can be processed twice by two instances and holds up its batch ([[modulith-backend Module - Files#The timeout and the outbox lease|the timeout and the lease]]); make sure the temp folder is writable (a run uses a `TemplateName.Ffmpeg-*` folder, and a copy of the video of up to `Files:Kinds:Video:MaxBytes` only if the storage gives no local path); and **check the licence of your own build**: the builds the template measured were GPL, a build may be LGPL or GPL, and the template does not ship one. Only new uploads get a thumbnail, and a failed poster leaves the video without one (one warning in the log).
<!--#endif-->

## Also before the first release

- [ ] Every item above has an owner and a date.
- [ ] The key ring certificate is configured on every instance, its password is a secret, and the certificate and every previous one are in the backup set; the expiry date of the active one is in a calendar ([[#Data Protection keys persisted and protected|above]]).
- [ ] `Auth:Links`,
  <!--#if (notifications)-->
  `Notifications:Email`,
  <!--#endif-->
  `Cors:AllowedOrigins` and the other environment-specific settings name your real hosts; the defaults point at `localhost`.
- [ ] The runtime database login has no DDL rights, and the migration login exists only as the environment secret.
- [ ] `build/deploy/maintenance.html` carries your brand and contact; `maintenance.sh` is written, and its `on` passes `/health/live` and `/health/ready` through to the API ([[modulith-backend Deployment - Docker#The maintenance hook]]). A release in maintenance mode fails before `migrate` without the hook. A release that never completed its production deploy is still seen by the next one, because detection compares with the last successful production deployment; only a project that deployed by hand before the pipeline existed needs `maintenance: on` once, for its first pipeline release ([[modulith-backend - Deployment#Maintenance mode]]).
- [ ] `roll-out.sh` is written, `DEPLOY_ENABLED` is set only after it is, and `production` (ideally `staging` too) has required reviewers.
- [ ] Each environment's **Deployment branches and tags** allows only `main` and `v*` tags, and a tag ruleset protects `v*` (who may create, move or delete one). The workflow's own ref check guards against mistakes, not a malicious writer ([[modulith-backend - Deployment#What to configure]]).
- [ ] `MIGRATION_CONNECTION_STRING` is a secret of each environment, not a repository secret (a release run, called from `release.yml`, is not handed repository secrets).
- [ ] `AllowedHosts` lists the public host names and `127.0.0.1` ([[modulith-backend Deployment - Docker#Running it]]).
- [ ] The checks `container`, `codeql` and `gitleaks` are required on `main`, and `.gitleaks.toml` and `.github/` have a CODEOWNERS entry ([[modulith-backend - Deployment#CodeQL and gitleaks]]).
- [ ] For IIS: the [[modulith-backend Deployment - IIS#Manual checklist for a real server|manual checklist]] has been run on a test server.
<!--#if (files)-->
- [ ] The file storage root is set, backed up with the database, and the proxy's body limit admits uploads ([[#File storage|above]]).
<!--#endif-->

---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/server-setup-check.md
---

> [!info] Mirrored from [Docs/superpowers/server-setup-check.md](https://github.com/greenstem-web/cloudverification-api/blob/764bd00bb7b139a9d4d29408d4b11f0684180e94/Docs/superpowers/server-setup-check.md) at `764bd00`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Server setup check and IIS CPU limit

Part 3, steps 2 and 3 of [[cloudverification-api Roadmap - Login Load]]. Written 2026-12-02.

Step 2 records what shares the machine with the API. Step 3 caps how much CPU each API app pool can
take, so that a burst of logins (each Argon2 hash is 64 MB and 4 passes) or a preprod load test can't
starve production or SQL Server.

## Already known from the repo

- **Production and preprod run on the same IIS server.** One self-hosted runner, with labels
  `cv-api-production` and `cv-api-preprod`, deploys both sites (`.github/workflows/deploy-preprod.yml`).
  - Production folder: `C:\inetpub\websites\CloudVerificationAPI`
  - Preprod folder: `C:\inetpub\websites\CloudVerificationAPI-Preprod`
- **In-process hosting** (`web.config`, `hostingModel="inprocess"`). Each site runs as one `w3wp.exe`,
  so an app pool CPU limit covers the whole API.
- **Unknown until the check below runs:**
  - where SQL Server runs;
  - how many cores the machine has;
  - what else runs on it;
  - each API site's app pool name.
- **A push to `development` deploys preprod today.** Until `development` reaches `main`,
  `deploy-preprod.yml` triggers on both branches. Such a push also applies pending migrations to the
  preprod database.

## Step 2: check the server (read-only)

Run this in an elevated Windows PowerShell on the IIS server. It changes nothing.

It never prints the connection string. It prints only the database server's name, and whether that
name is this machine. It needs the `IISAdministration` module (Windows Server 2016 or later).

```powershell
Import-Module IISAdministration
$apiFolders = 'C:\inetpub\websites\CloudVerificationAPI', 'C:\inetpub\websites\CloudVerificationAPI-Preprod'
$manager = Get-IISServerManager

$cs = Get-CimInstance Win32_ComputerSystem
"Machine: $env:COMPUTERNAME, $($cs.NumberOfLogicalProcessors) logical processors, " +
    "$([math]::Round($cs.TotalPhysicalMemory / 1GB, 1)) GB RAM, $((Get-CimInstance Win32_OperatingSystem).Caption)"

$cpu = (Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 10).CounterSamples.CookedValue |
    Measure-Object -Average -Maximum
"CPU over the last 20 s: average $([math]::Round($cpu.Average))%, peak $([math]::Round($cpu.Maximum))%"

$sites = $manager.Sites | ForEach-Object {
    $root = $_.Applications['/']
    $folder = [Environment]::ExpandEnvironmentVariables($root.VirtualDirectories['/'].PhysicalPath).TrimEnd('\')
    [pscustomobject]@{
        Site    = $_.Name
        State   = $(try { $_.State } catch { 'unknown' })
        AppPool = $root.ApplicationPoolName
        IsApi   = $apiFolders -contains $folder
        Folder  = $folder
    }
}
'', 'Sites on this server:'
$sites | Sort-Object AppPool | Format-Table -AutoSize

'App pools (CPU limit as % of the whole machine; 0 = no limit):'
$manager.ApplicationPools | ForEach-Object {
    [pscustomobject]@{
        AppPool      = $_.Name
        State        = $(try { $_.State } catch { 'unknown' })
        CpuLimitPct  = $_.Cpu.Limit / 1000
        CpuAction    = $_.Cpu.Action
        MaxProcesses = $_.ProcessModel.MaxProcesses
        QueueLength  = $_.QueueLength
    }
} | Sort-Object AppPool | Format-Table -AutoSize

'SQL Server services on this machine (none listed = SQL Server runs elsewhere):'
Get-Service -Name 'MSSQL*' -ErrorAction SilentlyContinue | Format-Table Name, Status, StartType -AutoSize

'Database server each API site uses (server name only):'
$thisMachine = @('.', 'localhost', '(local)', '127.0.0.1', '::1', $env:COMPUTERNAME,
    [System.Net.Dns]::GetHostEntry($env:COMPUTERNAME).HostName) +
    @(Get-NetIPAddress -ErrorAction SilentlyContinue | ForEach-Object { $_.IPAddress })
foreach ($site in $sites | Where-Object IsApi) {
    $server = $null; $from = $null
    $file = Join-Path $site.Folder 'appsettings.Server.json'
    if (Test-Path -LiteralPath $file) {
        $value = (Get-Content -LiteralPath $file -Raw | ConvertFrom-Json).ConnectionStrings.DefaultConnection
        if ($value) { $server = (New-Object System.Data.SqlClient.SqlConnectionStringBuilder $value).DataSource; $from = 'appsettings.Server.json' }
    }
    if (-not $server) {
        $setting = $manager.ApplicationPools[$site.AppPool].GetChildElement('environmentVariables').GetCollection() |
            Where-Object { $_['name'] -eq 'ConnectionStrings__DefaultConnection' }
        if ($setting) { $server = (New-Object System.Data.SqlClient.SqlConnectionStringBuilder $setting['value']).DataSource; $from = 'app pool variable' }
    }
    if (-not $server) { "  $($site.Site): no connection string in appsettings.Server.json or on app pool $($site.AppPool)"; continue }
    $hostName = (($server -replace '^(tcp|np|lpc):', '') -split '[\\,]')[0]
    "  $($site.Site) (from $from): $server, on this machine: $($thisMachine -contains $hostName)"
}
```

Record the answers in the roadmap's **Open questions**:

- the core count and RAM;
- the production and preprod app pool names;
- whether SQL Server runs on this machine;
- what other sites share it.

The tenant companies' own databases aren't covered here. Their hosts live in encrypted credentials;
Part 3, step 1 deals with them.

## Step 3: set the CPU limit

The limit is set per app pool, in thousandths of a percent of the whole machine: `80000` is 80%.

| App pool | Limit | Action | Why |
|---|---|---|---|
| Production API | 80% (`80000`) | `ThrottleUnderLoad` | Uses the whole CPU while the machine is quiet; held to 80% only when something else needs CPU. |
| Preprod API | 25% (`25000`) | `Throttle` | A hard cap, so that a preprod load test (Part 3, step 6) can't slow production. |

If step 2 shows SQL Server on this machine, use 70% for production instead. SQL Server isn't an IIS
app pool, so nothing here caps it. The point of the limit is to leave it room.

Before you start, note the following:

- IIS recycles an app pool when its settings change. Expect a few seconds of cold start, and do this
  outside busy hours.
- These settings live in the server's `applicationHost.config`, not in the API's `web.config`. Deploys
  don't overwrite them.
- Put the app pool names from step 2 in place of `<production pool>` and `<preprod pool>`.

Production:

```powershell
& "$env:windir\system32\inetsrv\appcmd.exe" set apppool "<production pool>" /cpu.limit:80000 /cpu.action:ThrottleUnderLoad
```

Preprod:

```powershell
& "$env:windir\system32\inetsrv\appcmd.exe" set apppool "<preprod pool>" /cpu.limit:25000 /cpu.action:Throttle
```

To check, run the step 2 script again. The **App pools** table shows the new limit and action. Then
check that `GET /health` answers `Healthy` on both sites.

To undo, put an app pool back to no limit:

```powershell
& "$env:windir\system32\inetsrv\appcmd.exe" set apppool "<pool>" /cpu.limit:0 /cpu.action:NoAction
```

### The hash gate under a hard cap

The hash gate runs at most `PasswordHashing:MaxConcurrentHashes` Argon2 hashes at once. By default
that is one per core (`Environment.ProcessorCount`). Under a 25% hard cap, a hash runs slower, so more
of them wait past `PasswordHashing:QueueTimeoutSeconds` and get 503 `SERVICE_BUSY`.

In preprod's settings secret (`CV_API_APPSETTINGS`), set `PasswordHashing:MaxConcurrentHashes` to cores
× 25%, rounded down, with a minimum of 1. For example, 8 cores gives 2. That way the number doesn't depend
on how .NET counts cores under a cap.

Leave production at the default for now. Part 3, step 7 sets both from the load test.

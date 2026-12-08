---
created: 2026-12-08
synced: 2026-12-08
tags: [cloud-verification, cloudverification-api, mirror]
status: mirror
source: https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/testing.md
---

> [!info] Mirrored from [Docs/testing.md](https://github.com/greenstem-web/cloudverification-api/blob/031578a60fba4637dd69715a5993820aebcbc5f4/Docs/testing.md) at `031578a`. Edit the repo, not this note; the next sync overwrites it. Back to [[cloudverification-api]].

# Testing

Integration tests only: each test sends real HTTP requests to the API hosted in-process (`WebApplicationFactory<Program>`) over a throwaway SQL Server LocalDB database.

```powershell
dotnet test tests/CloudVerification.Api.Tests
dotnet test tests/CloudVerification.Api.Tests -c Release              # while `dotnet run` locks bin/Debug
dotnet test tests/CloudVerification.Api.Tests --filter "FullyQualifiedName~WebAuthRefreshTests"
```

The tests are their own project (xUnit 2.9, `Microsoft.AspNetCore.Mvc.Testing` 8). `CloudVerification.Api.csproj` removes `tests/**` from its globs, so the API never compiles them. The deploy runs them on GitHub before anything reaches a server ([[cloudverification-api - Deployment]]).

## What a run does

```
ApiFixture.InitializeAsync
  ├─ TestDatabase.Create()      CREATE DATABASE CloudVerification_Test_<guid> on (localdb)\MSSQLLocalDB
  │                             create every Seq_* sequence the model's DEFAULTs name
  │                             EnsureCreated(): tables from the EF model, not from migrations
  ├─ environment variables      override appsettings.json before Program reads a setting
  ├─ TestApiFactory             environment "Testing"; IEmailService → CapturingEmailService;
  │                             IAccessValidationService → FaultableAccessValidation
  └─ refuses to run unless the API's connection string names the test database
… every test class …
ApiFixture.DisposeAsync → TestDatabase.Drop()
```

- **One host for the whole run.** Program's Serilog bootstrap logger can be frozen once per process, so every test class is in `[Collection(ApiCollection.Name)]` (`"api"`) and shares `ApiFixture`. Tests therefore run one at a time.
- **Nothing real is reached.** The fixture sets `ConnectionStrings__DefaultConnection`, `Jwt__Key`, `SecureKey`, `Firebase__ServiceAccountPath` (empty: Firebase is not initialised), `PlatformAdmin__Email` (empty: no seeding) and `WebSession__ServerClientKeys__0` to test-only values, and replaces the email service. No test reaches SMTP, Firebase or a configured database.
- **Settings tuned for tests:** `LoginProtection__PerIpPermitLimit=0` (every request comes from one address), `PasswordHashing__QueueTimeoutSeconds=1`, `DatabaseValidation__ConnectTimeoutSeconds=1`, and a test origin in `Cors__AllowedOrigins__0`.
- **The "Testing" environment** serves Swagger (the contract tests read it) and sends no HSTS.
- **Schema caveat:** `EnsureCreated` uses the model's column types, so a mismatch between the model and the real database is invisible to the tests. Check new columns against `sys.columns` ([[cloudverification-api - Data Model#Column types]]).

If a run is killed, its `CloudVerification_Test_<guid>` database stays in LocalDB; drop it by hand. A leftover `CloudVerification.Api.Tests/` folder of build artifacts at the repo root can be deleted.

## Infrastructure (`tests/CloudVerification.Api.Tests/Infrastructure/`)

| File | What it gives a test |
|---|---|
| `ApiFixture.cs` | `api.Client(bearer?)`: an HTTPS client that follows no redirects and stores no cookies; `api.WithDbAsync(db => …)` and `api.WithServicesAsync(sp => …)` for a scoped `ApplicationDbContext` or services; `api.Email`, every email sent |
| `TestDatabase.cs` | Creates and drops the LocalDB database |
| `Seed.cs` | Rows straight in the database: `StaffAsync`, `InvitedStaffAsync`, `CompanyAsync`, `ApplicationAsync(parentCode?)`, `SubscriptionAsync`, `UserInCompanyAsync`, `DeviceAsync`, `MobileUserAsync` (a user and a token); `Email(prefix)` / `StaffEmail(prefix)` give unique addresses |
| `Tokens.cs` | Mint JWTs without signing in: `api.AdminAsync(staff)`, `api.CompanyAsync(company)`, `api.RoleLessAsync()`, `api.MintAsync(claims)` |
| `WebSignIn.cs` | The web portal flow: `WebSignInAsync`, `SwitchCompanyAsync`, `ExitCompanyAsync`, `WebSignOutAsync`, `RegisterPushTokenAsync`, `NewPushToken()` |
| `ApiResponse.cs` | `response.DataAsync()` (the envelope's `data`), `SetCookie(name)`, `CookieValue(header)` |
| `CapturingEmailService.cs` | Replaces `IEmailService`; records each email (invitation codes, OTPs) |
| `FaultableAccessValidation.cs` | Wraps the real access check; `FaultableAccessValidation.FailNext(ex)` makes the next check throw once |
| `SqlFailures.cs` | Real SqlClient failures to throw: `PoolTimeoutAsync`, `CommandTimeoutAsync`, `BadQueryAsync` |
| `Eventually.cs` | `Eventually.GetAsync(check, timeoutMs)` polls for background work (the push queue) |

## Writing a test

```csharp
[Collection(ApiCollection.Name)]
public class CompanyScopeExampleTests(ApiFixture api)
{
    [Fact]
    public async Task A_company_cannot_read_another_company()
    {
        var mine = await Seed.CompanyAsync(api);
        var other = await Seed.CompanyAsync(api);
        var token = await api.CompanyAsync(mine);

        var response = await api.Client(token).GetAsync($"/api/Company/{other.CompanyCode}");

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    }
}
```

- Seed unique data in every test (`Seed.Email("x")`); the database is shared by the whole run and never reset between tests.
- Assert on the status code and the envelope (`DataAsync()`), as a client would see them.
- Name tests as sentences (`Health_answers_200_without_a_token_when_the_database_is_reachable`).
- A test that needs Firebase, SMTP or a company's own database replaces the service or uses an unreachable server; never point a test at a real one.

## What the suites cover

| Area | Test classes |
|---|---|
| Web sign-in, refresh, key callers, switch company | `WebAuthLoginTests`, `WebAuthRefreshTests`, `WebAuthKeyCallerTests`, `WebAuthSwitchCompanyTests`, `WebSessionRepositoryTests`, `ServerClientKeyTests` |
| Roles and company scope | `AdminOnlyTests`, `CompanyScopeTests`, `DeviceScopeTests`, `UserScopeTests`, `NotificationScopeTests`, `CompanyDatabaseFieldsTests` |
| Company users, seats, onboarding | `CompanyUserManagementTests`, `OnboardTests`, `SeatLimitTests`, `RemoveFromCompanyTests` |
| Mobile login and tenant databases | `DatabaseValidationTests`, `CompanyDatabaseTests`, `CompanyDatabaseUnreachableTests`, `Vb6KeyVerifierTests` |
| Login protection and passwords | `LoginProtectionTests`, `LoginAttemptLimiterTests`, `PasswordHashGateTests`, `PasswordHashVectorTests` (pins the Argon2 output), `PasswordRoleResolutionTests`, `StrongStaffPasswordTests` |
| Staff and invitations | `StaffAdminTests`, `StaffIdTests`, `StaffEmailDomainTests`, `StaffInviteTests`, `StaffInvitationPublicTests`, `StaffInvitationSchemaTests`, `InvitedStaffGapTests`, `InvitationCodeTests`, `PlatformAdminSeederTests` |
| Applications | `ApplicationHierarchyTests` |
| Notifications, inbox, push | `DeviceNotificationTests`, `FirebaseMessageTests`, `InboxTests`, `InboxPublishTests`, `InboxSchemaTests`, `PushDeliveryStaffTests`, `WebPushTokenTests`, `RetentionTests` |
| Lists and filters | `CompanyFilterTests`, `SubscriptionFilterTests`, `UserSessionFilterTests`, `DeviceBulkDeleteTests` |
| Failure handling | `DatabaseUnavailableTests`, `HealthTests` |
| Start-up and configuration | `RequiredSecretsTests`, `ServerSettingsFileTests`, `SecurityExtensionsTests`, `SwaggerContractTests`, `HarnessTests` |
| Contract clean-ups | `RemovedEndpointsTests`, `DroppedFieldsTests`, `RuleHelperTests` |

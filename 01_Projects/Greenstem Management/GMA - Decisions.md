---
created: 2026-11-12
tags: [gma]
---

# GMA - Decisions

A log of the significant design decisions, breaking changes and module removals in `gma-api` and `gma-mobile`, with the reason and the cost of each. Standing architectural decisions come first (undated); dated decisions follow, newest first.

Related: [[Greenstem Management]] · [[gma-api - Architecture]] · [[gma-api - Auth and Security]] · [[gma-api - Database and Migrations]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[GMA - Deployment and Release]] · [[GMA - Glossary]]

Last checked against source: 2026-11-12

How to read this note:

- Dates are when the change landed, taken from the changelogs. A few early API entries record only the month (`2026-07`).
- "Superseded" means a later entry in this log replaced the decision; follow the date.
- The API changelog marks changes 🔴 breaking, 🟢 additive, 🟡 behavioural, ⚫ removed. Breaking and removed changes are called out here in words.

---

## Undated - standing architecture

### Undated - Modular monolith, not microservices

**Decision:** `gma-api` is one deployable ASP.NET Core app split into strongly isolated modules, each a bounded context that owns its data.

**Why:** the user base is bounded (hundreds to low thousands of employees) and one team maintains everything. No feature has a scaling profile different enough to justify distributed transactions, network failure handling, eventual consistency and the DevOps load of microservices.

**Trade-off / consequence:** most of the organisational benefit (ownership, low coupling, parallel work) without the distributed-systems cost. A module can still be extracted later; Moments is the most likely candidate because it is media-heavy. Independent scaling and deployment per module are given up.

**Source:** `gma-api/docs/02-architecture.md`, `01-overview.md`

### Undated - Modules never reference each other; one database, one schema per module

**Decision:** each module is its own project (`GMA.Modules.*`) with no project reference to another module. Cross-module needs go through published contracts (ports in the shared kernel, later `GMA.Contracts`). Each module owns one or more schemas with its own `DbContext` and migration history in a single SQL Server database.

**Why:** a hard, compiler-checked boundary is what keeps a module extractable and lets people work in parallel.

**Trade-off / consequence:** physical isolation (a database per module) is not enforced; acceptable at this scale and revisited only if a module is extracted. Data that another module needs must come through a port, which sometimes means extra round trips or small duplicated readers (for example the Dashboard's own presence reader).

**Source:** `gma-api/docs/02-architecture.md`

### Undated - Module tiers decide what "removable" means

**Decision:** modules are grouped into three tiers. Tier 0 platform modules (Identity with auth, Department, Media, Notification, Reporting) are non-deletable and their ports have no fallback. Tier 1 feature modules hold real, hard dependencies on each other where the dependency is genuine. Tier 2 aggregators (Calendar, Dashboard) may only read through `IEnumerable<T>` plugin ports and Tier 0 ports, so they degrade to empty when a contributor is removed.

**Why:** "module independence" means explicit, compiler-checked dependencies, not that every module can be deleted. A no-op notification service would silently swallow every notification; failing fast at build time is the feature.

**Trade-off / consequence:** a no-op `Null*` fallback is allowed only when "capability absent" has a truthful answer ("no date is a holiday", "no handbook content"). Never for a port with side effects (`INotificationService`, `IEmailSender`, `ILeaveDayCanceller`) or an identity/labelling port (`IUserDirectory`). Fallbacks are registered with `TryAddScoped` before modules, so real registrations win.

**Source:** `gma-api/docs/02-architecture.md` (Module tiers)

### Undated - Vertical slices with CQRS-lite on MediatR

**Decision:** inside a module, each use case (endpoint, request/response, validation, handler) lives in one file under `Features/`. Commands and queries are separated in code only, through thin wrappers over MediatR; queries use `AsNoTracking()` and project straight to DTOs. Logging and validation run as MediatR pipeline behaviors.

**Why:** layered folders (controllers / services / repositories) force "shotgun surgery" across folders for one change. Read and write shapes genuinely differ (simple handbook reads vs a leave approval chain).

**Trade-off / consequence:** high cohesion per change; slices can be thin CRUD or rich workflows. No separate read and write databases, which would be overkill. MediatR is pinned to its Apache-2.0 12.x line.

**Source:** `gma-api/docs/02-architecture.md`, `01-overview.md`

### Undated - Expected failures travel as Result, not exceptions (both API and mobile)

**Decision:** API handlers return `Result` / `Result<T>` carrying an `Error`; `ApiResults.Match()` maps them to HTTP status codes in one place. The only exception path is `ValidationException`, turned into RFC 7807 problem details by `GlobalExceptionHandler`. On mobile, the network layer maps `DioException` to a sealed `AppException`; `BaseApi` and repositories return `Result<T>`; controllers turn a failure into `AsyncError` for `AppErrorView`; unexpected errors go to global handlers in `bootstrap.dart`.

**Why:** keeps the happy path clean and puts status-code mapping (API) and error rendering (mobile) in exactly one place.

**Trade-off / consequence:** every caller must handle the `Result`; no exception crosses a layer boundary on mobile, and nothing reaches a raw red screen.

**Source:** `gma-api/docs/02-architecture.md`, [docs/02-architecture.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/02-architecture.md)

### Undated - Rich domain modelling only where it earns it; no generic repository

**Decision:** DDD aggregates and the State pattern are used where there is a real lifecycle (Leave's approval workflow, see [[gma-api Module - Leave]]). CRUD modules such as PublicHolidays, Announcements and Calendar stay plain. Slices query the EF Core `DbContext` directly; there is no generic `IRepository<T>`.

**Why:** EF Core's `DbContext`/`DbSet` already are unit-of-work and repository; a wrapper adds friction and hides features. Aggregates on CRUD features would be over-engineering.

**Trade-off / consequence:** illegal leave transitions are impossible by construction (each state class only allows its own transitions, others return 409). A repository is introduced only if a specific aggregate benefits; none does yet.

**Source:** `gma-api/docs/02-architecture.md`

### Undated - Domain events dispatched in-process after commit

**Decision:** aggregates raise domain events that `DomainEventsInterceptor` publishes through MediatR after `SaveChanges` commits. Auditing (`CreatedBy/On`, `ModifiedBy/On`) is stamped automatically by `AuditableEntityInterceptor`.

**Why:** handlers never see uncommitted state, and producers stay decoupled (Leave raises `LeaveRequestApproved`; a handler calls the notification port).

**Trade-off / consequence:** no durable outbox for domain events, so delivery is not guaranteed across a crash and would not work across services. Event handlers are best-effort; their failures are logged, never failing the committed request. (Push delivery got its own durable outbox later, see 2026-10-29.)

**Source:** `gma-api/docs/02-architecture.md`, `04-modules.md`

### Undated - SSE for live web updates, FCM for mobile push, both from one payload

**Decision:** server-to-client realtime uses Server-Sent Events, with `?access_token=` accepted on `/stream` paths because the browser `EventSource` cannot send headers. Mobile push uses FCM. One `NotifyAsync` call feeds the in-app feed, SSE and push. See [[gma-api Module - Notifications]].

**Why:** notifications are one-directional, so SSE is the lightest fit: plain HTTP with built-in reconnect, no SignalR or WebSockets.

**Trade-off / consequence:** the SSE fan-out and the per-user session cache are in memory, so the API is single-instance until a Redis (or similar) backplane is added. Access tokens in query strings can land in logs; only short-lived access tokens are allowed there.

**Source:** `gma-api/docs/02-architecture.md`, `04-modules.md`, `07-security-and-auth.md`

### Undated - Self-contained JWT auth with one session per platform

**Decision:** the API issues and validates its own HS256 access tokens (15 minutes) and opaque rotating refresh tokens (30 days), with no Entra / Azure AD. A user may be signed in on web and mobile at once; a new login on one platform ends only that platform's previous session, enforced on every request through the `sid` claim. Accounts are admin-provisioned; there is no public sign-up. See [[gma-api Module - Auth]] and [[gma-api - Auth and Security]].

**Why:** one app issuing and validating its own tokens makes a symmetric key the simplest correct choice. Short access tokens bound revocation latency; rotation with reuse detection gives long sessions without long-lived bearer credentials.

**Trade-off / consequence:** must move to RS256 if an external service ever validates tokens. Android and iOS share one `Mobile` session bucket, so logging in on a new phone signs the old phone out, which shaped the chat device-migration designs below.

**Source:** `gma-api/docs/07-security-and-auth.md`, `02-architecture.md`

### Undated - Attendance split into five modules; auth split from Identity

**Decision:** before 2026-07, the combined Attendance module was split into Attendance plus four satellites (WorkSchedule, OfficeLocation, PublicHolidays, Payroll), each with its own schema, wired through ports. The original Identity module was split three ways into Auth, Identity and Department.

**Why:** separate ownership and data per concern, consistent with module isolation.

**Trade-off / consequence:** routes stayed grouped under their old prefixes for clients (`/attendance`, `/schedules`, `/locations`, `/holidays`, `/pay-rules`, `/pay-profiles`, `/payroll`). The Auth split was partly reversed on 2026-09-10 when Auth merged back into Identity.

**Source:** `gma-api/docs/CHANGELOG.md` (Earlier structural refactors)

### Undated - Mobile: feature-first slices with lite Clean Architecture

**Decision:** `gma-mobile` organises code by feature (`lib/features/<name>/`), one slice per backend module, each with `data`, `domain` and `presentation` layers. Dependencies point inward: presentation → domain ← data. Cross-cutting infrastructure lives in `core/`, the design system in `shared/`. New features copy `lib/features/_template/`.

**Why:** one consistent pattern for every feature keeps the app easy to maintain, test and onboard into.

**Trade-off / consequence:** adding a feature never touches `core/`; swapping an implementation happens behind a repository interface. Some boilerplate per slice. See [[gma-mobile - Architecture]].

**Source:** [docs/02-architecture.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/02-architecture.md), `01-overview.md`

### Undated - Mobile: GetIt owns services, Riverpod owns state

**Decision:** long-lived services (`Dio`, logger, storage, database, `SessionManager`, `BaseApi`) are GetIt singletons built at bootstrap. Riverpod exposes them through thin providers and holds all UI and async state in code-generated `@riverpod` controllers. Widgets and controllers depend on providers, never on `getIt` directly.

**Why:** GetIt is a fast, simple locator for wiring; Riverpod is reactive with first-class test overrides.

**Trade-off / consequence:** two DI systems with a clear rule; UI is overridable in tests with `ProviderScope(overrides: ...)`.

**Source:** [docs/02-architecture.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/02-architecture.md)

### Undated - Mobile: a small shared kernel, added to on the second consumer

**Decision:** domain types used by two or more features with no natural owner live in `lib/shared/domain/`, mirroring the backend's `GMA.SharedKernel`: `AttendanceType`, `DayType`, `WorkTimeMode`, `LeaveType`, `LeaveDayPortion`.

**Why:** keeping these enums inside one feature coupled Payroll to Attendance and created an Attendance ↔ WorkSchedule import cycle.

**Trade-off / consequence:** the kernel must stay small; a type joins only on its second consumer, never speculatively. `Role` stays in `features/auth`.

**Source:** [docs/02-architecture.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/02-architecture.md)

### Undated - Mobile: generated code is committed and checked for drift

**Decision:** `*.g.dart`, `*.freezed.dart` and generated l10n files are committed. CI regenerates them and fails on any `git diff`.

**Why:** regenerate-then-diff is the strongest available correctness gate for code generation.

**Trade-off / consequence:** bigger diffs in PRs; every developer must run `build_runner` and `gen-l10n` before pushing.

**Source:** [docs/15-ci-cd.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/15-ci-cd.md)

### Undated - Deliberately avoided

| Tempting choice | Why not |
| --- | --- |
| Microservices | Distributed-systems cost with no benefit at this scale |
| Generic `IRepository<T>` | EF Core already is unit-of-work + repository |
| Rich aggregates on CRUD features | Invariants and state machines they do not need |
| Heavyweight CQRS (separate read/write databases) | Code-level split is enough |
| GraphQL | REST is the simplest thing that works on both clients |
| Throwing for expected failures | Result pattern centralises status mapping |
| Kubernetes, containers, IaC (for now) | IIS + PowerShell + GitHub Actions is the right tier; revisit on a cloud move |
| Monorepo | Separate repos with independent release cadences; a monorepo adds path-filter complexity for no present benefit |

Source: `gma-api/docs/02-architecture.md`, `ci-cd-architecture.md`

---

## Dated decisions (newest first)

### 2026-11-11 - Dashboard owns a small schema for Home settings

**Decision:** Dashboard stays a Tier 2 aggregator but gains a `dashboard` schema with a single-row `home_hero` table for the admin-set Home header image (light and dark). See [[gma-api Module - Dashboard]].

**Why:** the header image is Home-screen configuration no other module owns.

**Trade-off / consequence:** the aggregated sections never read this schema, so they still degrade to empty when contributors are removed. Rule recorded in the docs: do not add aggregated or per-user data to this schema.

**Source:** `gma-api/docs/CHANGELOG.md`, `04-modules.md`

### 2026-11-10 - Activation is the only way out of "Invited"

**Decision:** `User.SetPasswordHash` no longer flips `Invited → Active`. Forgot-password does nothing for un-activated accounts, OTP reset rejects them, and `set-password` returns `403 Auth.AccountNotActivated`. See [[gma-api Module - Identity]].

**Why:** invitees who used "forgot password" became Active with no NRIC, birthday or contact number, and could never supply them because activation requires `Invited`.

**Trade-off / consequence:** un-activated users must use their invite code or be re-invited (`POST /api/v1/users/{id}/reinvite`). The forgot-password screen still reports success for them. Accounts already in the bad state were not repaired.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-11-10 - Force outdated mobile builds to update with HTTP 426

**Decision:** mobile requests carry `X-App-Platform`, `X-App-Build`, `X-App-Version`. Builds below the configured minimum get `426 App.UpdateRequired` with the store URL. The guard runs before authentication. The minimum ships in `appsettings.MobileVersion.json`, changes only through a commit-message flag or a manual workflow, and goes live atomically with the code. Each user's last reported build is stored in a new `identity.user_mobile_apps` table.

**Why:** the team needs a way to retire app builds that break against a changed backend. The version is kept off the `User` row because `User` is audited: writing it on every refresh would overwrite the record of the last real admin edit.

**Trade-off / consequence:** web and header-less requests are never blocked, so builds installed before this change keep working until a release that sends the headers becomes the baseline. Raising the minimum too early locks everyone out; the release order is documented in [[GMA - Deployment and Release]].

**Source:** `gma-api/docs/CHANGELOG.md`, `deployment.md`

### 2026-11-06 - Availability and Venue modules removed; events lose rooms

**Decision:** every `/availability/*` and `/venues*` endpoint is gone, with their ports. Events no longer have a `venueId`; free-text `location` is the only place field and there is no double-booking check. The team board moved to `GET /dashboard/team-board`; `GET /users` lost `availability`. Mobile removed the Venues page and room picker the same day. See [[gma-api Module - Events]].

**Why:** the dashboard team board replaced the Availability board, and room booking was retired. Both modules had been created only on 2026-08-18.

**Trade-off / consequence:** breaking for clients using those routes or fields. The old `venue` schema stays in the database until someone drops it with `scripts/Drop-ModuleSchema.sql`.

**Source:** `gma-api/docs/CHANGELOG.md`, [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md)

### 2026-11-05 - Dashboard contract v2: ranked feed and semantic actions

**Decision:** dashboard tiles and agenda rows carry a semantic action `open { id, type, target, params? }` from a backend allowlist (`DashboardActionCatalog`) instead of `deepLink` strings. A new `GET /dashboard/feed` returns the few items that need the caller now, ranked by priority band then `0.6·urgency + 0.4·recency`, with a per-source cap. The mobile Home screen was rebuilt around this "Needs your attention" feed and its tabs and "Customize dashboard" setting were removed.

**Why:** deep-link strings disagreed between modules (`/leave/{id}` vs `/leave/requests/{id}`); an allowlist lets each client map targets to routes once. Items are re-derived per request, so they appear when relevant and vanish when resolved.

**Trade-off / consequence:** breaking change to the summary envelope (`contractVersion: 2`). No server cache, on purpose: a stale count right after the user approves something looks broken. The new team board shows every colleague's leave type (see Open questions).

**Source:** `gma-api/docs/CHANGELOG.md`, `04-modules.md`, [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md)

### 2026-11-03 - Meetings and Events unified on the Apple Calendar model; Reminders added

**Decision:** the Meetings module's design (invitees, RSVP, recurrence with per-occurrence edits, notes, attachments, free/busy) moved under the Event name, route `/api/v1/events` and schema `event`. Public sign-up events were removed; every event is invite-only and an event with no invitees is personal. A new Reminders module provides personal to-dos. See [[gma-api Module - Events]] and [[gma-api Module - Reminders]].

**Why:** two overlapping calendar concepts became one, modelled on a familiar calendar app.

**Trade-off / consequence:** breaking: every `/meetings*` route, `meeting.*` notification type and deep link changed. **Approved data wipe:** existing meetings and sign-up events were dropped with no migration. A follow-up fix on 2026-11-10 made the wipe run in production through `--migrate`.

**Source:** `gma-api/docs/CHANGELOG.md`, [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md)

### 2026-10-29 - Push goes through a durable outbox, at-least-once

**Decision:** `NotifyAsync`, `BroadcastAsync` and `ResolveAsync` write the feed row, a dedup row and one outbox row per device in one transaction. A background `PushDispatcher` sends and retries transient FCM failures with backoff. Requests can carry `DedupKey`, `CollapseKey` and `PushTimeToLive`.

**Why:** inline sends could be lost or duplicated (attendance reminders fired twice), and push failures could surface as request failures.

**Trade-off / consequence:** delivery is at-least-once; clients use `collapseKey` as the local notification id so repeats replace rather than stack. A missing device receipt never triggers a resend, because receipts are unreliable and the feed row already preserves the content.

**Source:** `gma-api/docs/CHANGELOG.md`, `04-modules.md`

### 2026-10-22 - Chat push suppression follows foreground presence

**Decision:** a `chat.message` push is skipped only for a device actively viewing that conversation, tracked per platform with about a 45-second TTL through `POST /api/v1/chat/presence`. It replaced "the user has any SSE socket open". See [[gma-api Module - Chat]].

**Why:** the old test silenced a backgrounded phone whose socket the OS had not closed yet, and let an open web tab silence the phone. The 2026-10-21 suppression audit rows made this measurable.

**Trade-off / consequence:** clients must send presence pings; without them a user gets pushes while reading the chat, so clients also suppress the tray notification themselves.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-10-22 - Engagement module removed

**Decision:** the scaffolded Engagement module (leaderboards / gamification) and its `/api/v1/engagement/ping` placeholder were deleted.

**Why:** it never had a schema, endpoints or data, and nothing depended on it.

**Trade-off / consequence:** pure removal. Several docs still describe it as scaffolded (see Open questions).

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-09-24 - Mobile CI/CD: checks on every PR, signed builds only from tags

**Decision:** `gma-mobile` gained `ci.yml` (verify, guards, changelog, android, ios, web) and `release.yml` (tag `v*` → signed AAB/APK/IPA → GitHub Release). Store upload jobs exist but stay off unless `ENABLE_STORE_UPLOAD` is `true`, and Play uploads go only to the internal track. The iOS PR job builds unsigned.

**Why:** replaces a fully manual build/sign/upload process and catches mistakes before `main`. Signing two iOS bundle ids on every PR would burn macOS minutes for no correctness gain. Uploading only to the internal track means a tag never reaches real users automatically.

**Trade-off / consequence:** promotion to wider tracks stays manual in Play Console. Actions are pinned by commit SHA. The secrets runbook folder was committed with real values before its ignore rule worked, so those credentials must be treated as compromised.

**Source:** [docs/15-ci-cd.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/15-ci-cd.md), [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md)

### 2026-09-15 - Chat E2EE: one active device per platform bucket

**Decision:** many devices may be registered per bucket (`Primary` = phones, `Companion` = web), but only one per bucket is active. A new device auto-activates only into an empty bucket; otherwise it lands dormant. `POST /chat/devices/{deviceId}/activate` switches the live device; activating a phone hard-revokes all web companions. `ReplacePrimary` and `Chat.PrimaryExists` were removed. Dormant devices drop out of group rosters. See [[gma-api Module - Chat]].

**Why:** the earlier "one active primary, reject a second" rule (with the 2026-09-14 hole where a revoked phone silently reactivated) was brittle. Treating dormant devices as removed makes clients rotate Sender Keys, giving each device's history the intended isolation.

**Trade-off / consequence:** breaking for clients sending `ReplacePrimary` or handling `409 Chat.PrimaryExists`. Switching phones is deliberately disruptive: web must re-scan and re-link. Two filtered unique indexes enforce the invariant in the database (added 2026-09-14, tightened here).

**Source:** `gma-api/docs/CHANGELOG.md`, `E2EE_IMPLEMENTATION.md`, `e2ee/HYBRID_MULTI_DEVICE_PLAN.md`

### 2026-09-10 - ADR-001: `GMA.Contracts` split out; Auth merged into Identity

**Decision:** the 14 per-module contract folders moved from `GMA.SharedKernel` into a new `GMA.Contracts` project. The Auth module was merged into Identity as one project, keeping its namespaces and its separate `auth` schema and `DbContext`. A new `tests/GMA.ArchitectureTests` project enforces module isolation with six reflection rules.

**Why:** contracts changed constantly and every edit recompiled all 28 modules on a build that already needs `-m:1`; the kernel's primitives (`Result`, `Entity`, querying) are meant to be frozen. Auth and Identity depended on each other in both directions, which signals one boundary, not a missing port.

**Trade-off / consequence:** no frontend change and no database change. Both merged `DbContext`s switched to explicit `ApplyConfiguration` calls so each does not absorb the other's entity configuration. Docs that still list Auth as a separate module are stale.

**Source:** `gma-api/docs/CHANGELOG.md`, `02-architecture.md`

### 2026-09-10 - Aggregators degrade instead of failing; fan-in reads use consumer-owned contracts

**Decision:** the dashboard is served as sections split by query cost and refresh rate (`/dashboard/summary`, later `/feed`, `/team-board`, `/handbook`), not one growing endpoint. Each source runs sequentially under a timeout; a source that throws or hangs is omitted and listed in `degradedSources`. For any new "collect across modules" read, the default is one consumer-owned interface implemented by every contributing module and injected as `IEnumerable<T>` (as `ICalendarEventSource`, `IDashboardWidgetSource`, `IDashboardFeedSource` already do). An audit found zero ports worth converting to domain events.

**Why:** the dashboard is the first screen after login with no fallback, so a 500 there makes the app look dead. Running sources in parallel would break EF Core (not thread-safe) or exhaust the connection pool. The inverted contract means a new contributor is the only thing that changes. Candidate ports such as `ILeaveDayCanceller` return results the caller must act on synchronously.

**Trade-off / consequence:** dashboard latency is the sum of its sources, mitigated by per-source timing logs. Charts and paginated feeds stay with the module that owns the data, so authorization is not restated in two places. Leave-type masking was consolidated into one `LeaveDisclosure.For(...)` function.

**Source:** `gma-api/docs/CHANGELOG.md`, `02-architecture.md`

### 2026-09-09 - Export is a sibling route; the generic reporting engine and module lock were removed

**Decision:** a generic report engine (`/api/v1/reports/{key}`, with Excel via ClosedXML) and a Super-Admin module availability lock (date-gated 403s) were both added on 2026-09-08 and removed within a day. Exports are now a sibling `/export` route on the endpoint that already owns the query, rendered by a `Reporting` module that owns no schema or endpoints, through `IReportMap<TDto>` and `IReportRenderingService`.

**Why:** export reuses the owning endpoint's filtering and sorting instead of redeclaring it in a central catalog, and keeps QuestPDF out of every module's dependencies. A separate route keeps each OpenAPI response truthful. The lock had no lasting use.

**Trade-off / consequence:** CSV output is UTF-8 with a BOM (Excel mangles Malay and Chinese names otherwise) and prefixes formula-leading characters to block spreadsheet formula injection. Exports are synchronous and capped at 20,000 rows (`Report.TooManyRows`). `Xlsx` and `Docx` are on the format enum but have no renderer yet.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-09-09 - Store user ids, resolve names at read time

**Decision:** `chat_messages.SenderName` was dropped; notifications store only `SenderId`; announcement and moment author names were dropped earlier (2026-07-22). Names and avatars are resolved through `IUserDirectory` in one batch per page or fan-out.

**Why:** denormalized names went stale on rename and duplicated identity data across modules.

**Trade-off / consequence:** renames now show everywhere; a hard-deleted user reads as "Unknown". Resolution is batched to avoid N+1 lookups.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-09-05 - Backend CI/CD on GitHub Actions with a self-hosted IIS runner

**Decision:** GitHub Actions runs backend CI (`backend-ci.yml`), security scanning (`security.yml`) and production deploys from `Production` on a self-hosted Windows runner. Deploy logic moved into `deployment/*.ps1`. Production gates on `/health/ready`, rolls back files automatically, never reverts migrations, and writes an audit record. Swagger is off in production. Serilog with correlation ids was added.

**Why:** code is already on GitHub, which gives environment secrets and approval gates with no extra server. The app, SQL Server and media are on-prem, unreachable from hosted runners. Database changes ride with the code so schema and code cannot drift.

**Trade-off / consequence:** automatic database rollback is ruled out, so all schema changes must follow expand → migrate → contract. UAT is scaffolded but inactive. The runner sits on the production box although the design doc recommends a dedicated one. Details in [[GMA - Deployment and Release]].

**Source:** `gma-api/docs/CHANGELOG.md`, `ci-cd-architecture.md`, `deployment.md`

### 2026-08-29 - Module names are singular; HTTP routes stay plural

**Decision:** nine plural modules were renamed singular (Announcement, Event, Form, Meeting, Moment, Note, PublicHoliday, Ticket, Notification): folders, projects, namespaces, schemas, policies and error-code prefixes. HTTP routes, table names, media folder prefixes and migration ids were left unchanged. Mobile renamed its feature folders to match the day before.

**Why:** uniform naming, and a 1:1 match between mobile slices and backend modules.

**Trade-off / consequence:** breaking only for generated API clients (Swagger tags changed) and for clients reading error codes of five modules (for example `Moments.NotFound` → `Moment.NotFound`). A `SchemaTransfer.RenameSchemaAsync` helper moves tables to the new schema on first startup; back up the database before that deploy.

**Source:** `gma-api/docs/CHANGELOG.md`, [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md)

### 2026-08-19 - Personal identifiers and leave types are not company-readable

**Decision:** `GET /users` returns `nricNumber`, `tinNumber`, `epfNumber` and `birthday` only to Admin and Super-Admin. Everywhere a colleague's leave appears (calendar, timeline, board), its type reads "On leave" for anyone but the owner; half-day portion stays visible. See [[gma-api Module - Identity]] and [[gma-api Module - Leave]].

**Why:** leave type reveals medical or maternity absence, which Malaysia's PDPA 2010 treats as sensitive personal data. Masking is uniform on purpose: hiding only sensitive types would make the blank label itself a disclosure.

**Trade-off / consequence:** breaking for any non-admin client reading those fields; redaction is server-side so every client is covered. Managers and HR read full leave data through Leave's own endpoints. The 2026-11-05 dashboard team board departs from this rule.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-08-18 - Claims module removed; password reset is OTP-only

**Decision:** the expense Claims module was deleted in full. The reset-by-link password flow (`POST /auth/forgot-password`) was removed; reset is `POST /auth/forgot-password/otp` then `POST /auth/reset-password/otp`.

**Why:** Claims was deprecated; two reset flows were redundant, and the email links pointed at routes that did not exist.

**Trade-off / consequence:** the `claims` schema is not auto-dropped and must be removed manually in deployed databases. Clients calling the link flow had to move to OTP. `07-security-and-auth.md` still lists the link flow.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-08-18 - Recurring meetings are one row with virtual occurrences

**Decision:** a recurring meeting (now event) is a single row carrying its recurrence rule, expanded on read. Cancelled or edited occurrences are stored as exceptions (the RFC 5545 EXDATE / RECURRENCE-ID pairing), each storing the occurrence's full state. RSVP is per occurrence, written lazily. An occurrence is identified by its original start time.

**Why:** materialising rows cost 52 rows for a year of weekly meetings and capped open-ended series at 12 months.

**Trade-off / consequence:** breaking: the series entity and its endpoints were removed. `EffectiveEndsOn` is denormalized so SQL can prefilter before expansion. Clients must echo `occurrenceStart` back verbatim, because an edited occurrence's start differs from its identity.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-08-14 - Chat "move to a new phone" by QR, not a scoped login session

**Decision:** the old phone encrypts its decrypted message history under a random 256-bit secret, uploads only ciphertext (`chat_qr_transfers`, about 10-minute TTL, one per user) and shows the transfer id and secret as a QR. The new phone logs in normally, scans, downloads, decrypts, then takes over as primary with a fresh identity. This replaced the 2026-08-13 design of scope-limited migration tokens, provisional 2-step login and code-pick approval, which was removed the next day. Companion (web) linking moved to a QR on 2026-08-18 that the phone scans, with the match code verified on approve.

**Why:** Android and iOS share one auth session bucket, so a live phone-to-phone handoff required carving special auth sessions. With QR, nothing needs both phones signed in at once: the old phone parks ciphertext before it is signed out. Two factors protect the payload: same-user authentication and the secret that never leaves the QR.

**Trade-off / consequence:** no auth changes; additive endpoints only. Identity is not transferred, so peers see a one-time "safety number changed". Fallbacks remain: restore from passphrase backup, or start fresh with no history.

**Source:** `gma-api/docs/CHANGELOG.md`, `e2ee/HYBRID_MULTI_DEVICE_PLAN.md`

### 2026-08-08 - Public holidays get their own attendance type and pay rule

**Decision:** `AttendanceType` gains `Holiday` (ordinal 4, not 3), priced by its own pay rule and capped by the schedule's `holidayRequiredHours`. Non-working days can declare `requiredHours`, and payroll pays at most that many hours per day. See [[gma-api Module - Attendance]] and [[gma-api Module - Payroll]].

**Why:** a worked holiday was priced by the rest-day rule, so payslips could not tell them apart. Ordinal 3 belonged to the retired `OnCall`, and the API accepts enum integers, so reusing it could let an old client's `3` mean something new.

**Trade-off / consequence:** there is no fallback: without a `Holiday` pay rule, worked holidays silently pay `0.00`. History is untouched (past holiday sessions stay `RestDay`) so re-running closed payroll reproduces what was paid. A required-hours value of `0` means uncapped, not zero. Rest-day amounts can drop silently for schedules that already had `requiredHours` set.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-08-06 - Attendance is classified per session at clock-in

**Decision:** each `AttendanceSession` gets its type (`Normal`, `Overtime`, `RestDay`, later `Holiday`) once, at its clock-in, and it is never revised. The day no longer stores type or status. On-call became an `IsOnCall` flag with no effect on pay. Schedules gained a work-time mode (fixed window or required hours, for flexi staff) and a break mode. A weekday missing from a schedule now classifies as `Overtime`. See [[gma-api Module - Attendance]] and [[gma-api Module - Work Schedule]].

**Why:** one date can legitimately hold a normal morning and an overtime evening, which a day-level type could not express. Payroll can then simply sum minutes per session type.

**Trade-off / consequence:** overtime is recorded only when the employee clocks out at the end of the shift and clocks back in; the clock-out reminder is now load-bearing. Arriving early is never overtime. Historical overtime was not carried forward, so re-running closed periods shows zero overtime. Existing `OnCall` pay rules were deleted. Schedules that relied on omitting Sunday needed an explicit `RestDay` row.

**Source:** `gma-api/docs/CHANGELOG.md`, `04-modules.md`

### 2026-07-31 - Chat is end-to-end encrypted; the server is a blind relay

**Decision:** chat uses the Signal Protocol: X3DH to set up pairwise sessions, Double Ratchet for forward secrecy, and Sender Keys for groups. Every 1:1 chat is a two-member group, so all content is encrypted once with a group Sender Key; pairwise sessions only ship Sender Keys to devices. The server stores public keys and opaque ciphertext and never sees text, attachment bytes, previews or private keys. Mobile (2026-08-12) scopes keys and the crypto database per user so people sharing a phone get separate identities. See [[gma-api Module - Chat]].

**Why:** the goal was a WhatsApp-level guarantee that the server, DBAs, hosting and admins can never read messages.

**Trade-off / consequence:** breaking wire format; existing plaintext messages were not migrated. Server-side message search was removed; search is now client-side over decrypted local messages. Push carries no content; an iOS Notification Service Extension decrypts previews. The server still sees metadata (who talks to whom, when, sizes, reactions, plaintext group names). Identity-key verification is not enforced by the client, so an actively malicious server could insert a "ghost device". Downgrading the migration or restoring a pre-E2EE backup brings back plaintext storage.

**Source:** `gma-api/docs/E2EE_IMPLEMENTATION.md`, `gma-api/docs/CHANGELOG.md`, [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md)

### 2026-07-29 - Geofence gates clock-in; office network is the fallback

**Decision:** a clock-in counts as on-site when the GPS fix is inside any active office geofence, or the device is on an office network (CIDR). Outside both, the clock-in still works but needs a reason (`Attendance.OffsiteReasonRequired`, with distance and radius in the error). With no office configured, no reason is needed. See [[gma-api Module - Office Location]].

**Why:** the office network alone was the only gate and GPS was recorded but ignored.

**Trade-off / consequence:** `OnOfficeNetwork` now means "verified on-site by either method", so the client's off-site marker kept working unchanged. The raw network match is still available through `LocationId`.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-07-28 - One list engine: cursor or offset paging, whitelisted sort and filter

**Decision:** every list endpoint goes through `ToPagedListAsync` in `GMA.SharedKernel.Querying`. Cursor (keyset) mode is the default; adding `?page=` switches to offset mode with totals. Sorting (`?sort=-createdOn`) and filtering (`?field.op=value`) only work on fields each endpoint whitelists, always tie-broken on `Id`.

**Why:** infinite scroll needs O(1) cursor paging, while admin tables need "jump to page" with totals. Whitelists keep arbitrary queries out.

**Trade-off / consequence:** offset mode adds a `COUNT`. Dynamic filters are read from the raw query string, so they do not appear in Swagger and are documented by hand. A non-whitelisted field returns a localized 400.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-07-24 - Short-notice leave is recorded as Emergency

**Decision:** a new leave request whose earliest day is within 3 days of submission is stored as `Emergency` instead of the type picked. A same-day request is auto-approved. On 2026-11-06 `POST /leave/emergency` gained the same 3-day rule (auto-approve within 3 days, otherwise Super-Admins approve). See [[gma-api Module - Leave]].

**Why:** short-notice absences need to be visible as such; the 3-day constant is shared (`LeaveDateRules.EmergencyNoticeDays`).

**Trade-off / consequence:** clients must expect `Emergency` back when they sent another type. Known gap: a relabelled request still deducts the type the employee picked, but refunds now credit Annual, so a refunded relabelled Sick request credits the wrong balance.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-07-23 - Grace is an overtime concept, never a lateness tolerance

**Decision:** any clock-in after the scheduled start is `Late` and any clock-out before the scheduled end is `LeftEarly`, regardless of grace. Grace only widens the window outward so slightly early arrivals and slightly late departures do not count as overtime. From 2026-08-06, a clock-in exactly on the start is also `Late`. See [[gma-api Module - Work Schedule]].

**Why:** the 2026-07 introduction of grace had made it double as a lateness tolerance, which was wrong.

**Trade-off / consequence:** more clock-ins read `Late`; this feeds the `onTimeDays` / `lateDays` counts on payroll. Worth telling staff.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-07 - Push is data-only and notifications are actionable

**Decision:** FCM messages are sent without an OS `notification` block on every platform; the app builds the notification itself in all states. Notifications carry action buttons, media preview, a typed `deepLink`, priority and a subject. When the action completes, the owning module calls `ResolveAsync`, which clears the buttons across all recipients and devices. See [[gma-api Module - Notifications]].

**Why:** data-only push is what allows action buttons and custom design in every app state.

**Trade-off / consequence:** a terminated iOS app does not wake for silent pushes, so on 2026-07-28 iOS visible pushes switched to APNs alerts (with a Notification Service Extension), while Android and web stay data-only. Chat messages and attendance reminders became push-only (no feed rows) the same week. Breaking: `data.url` became `deepLink`.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-07 - Attendance days hold multiple sessions; off-site clock-in allowed with a reason

**Decision:** one `AttendanceDay` per user per date holds many `AttendanceSession`s, so staff can clock out for a site visit and back in. The hard office-network block was removed: off-site clock-ins are allowed, flagged and require a reason. Clocking in on a full-day leave day returns 409 unless the user confirms `cancelLeave=true`, which cancels that day's leave and restores its quota. Payroll moved to exact integer minutes.

**Why:** real working days include leaving and returning; a hard network gate blocked legitimate off-site work; rounding to decimal hours before pricing drifted.

**Trade-off / consequence:** destructive migration (the old entries table was dropped and the dev database recreated). Punctuality is graded once at the day's first clock-in.

**Source:** `gma-api/docs/CHANGELOG.md`

### 2026-07 - Policies, Requests and Training modules removed

**Decision:** the Policies, Requests and Training modules were deleted with their endpoints and project references.

**Why:** not recorded in the changelog beyond the removal itself.

**Trade-off / consequence:** clients targeting `/api/v1/policies` and the others had to drop that code. The mobile overview doc still lists Policies as implemented and Requests/Training as stubs.

**Source:** `gma-api/docs/CHANGELOG.md`

---

## Open questions

- **Team board vs PDPA masking.** The 2026-08-19 decision makes a colleague's leave type caller-relative because it is sensitive personal data. The 2026-11-05 `GET /dashboard/team-board` deliberately shows everyone's `leaveType`, and the changelog itself says to revisit this if it is a PDPA concern. Has anyone decided?
- **Leave notifications vs approvers.** Since 2026-07, leave submission and cancellation notifications go only to Super-Admins, but `Leave.CanApprove` also lets Admins approve. Are approvals delegated to Admins in practice?
- **Emergency relabel refund gap.** A request relabelled `Emergency` deducts the type the employee picked, but refunds credit Annual. Known and unfixed as of 2026-11-06.
- **Leave entitlements have no year.** `leave_entitlements` holds one running row per user, so past-year balances in the annual matrix show today's balance (flagged `entitlementIsCurrentBalance`). Is a year dimension planned?
- **Stale module lists in docs.** `01-overview.md`, `04-modules.md` and `07-security-and-auth.md` still describe Auth as a separate module (merged 2026-09-10) and Engagement as scaffolded (removed 2026-10-22). `07-security-and-auth.md` still lists the link-based `POST /forgot-password` removed on 2026-08-18. [docs/01-overview.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/01-overview.md) lists Policies as implemented and Requests/Training as stubs.
- **Moments author name.** `04-modules.md` says Moments denormalizes `AuthorName`; the changelog says that column was dropped on 2026-07-22.
- **Geofence wording.** `04-modules.md` says GPS is advisory and never blocks; the 2026-07-29 changelog says the geofence gates clock-in (with a reason as the way through). Which wording reflects current code?
- **Departments.** `04-modules.md` says departments live in the Identity module (`identity.departments`), while its own status table lists a separate Department module with a `department` schema.
- **Unknown modules.** The tier table in `02-architecture.md` lists `Gif` and `Walkthrough` feature modules and a Tier 0 `Reporting` module that no other doc describes.
- **QR migration after 2026-09-15.** `HYBRID_MULTI_DEVICE_PLAN.md` still describes the new phone taking over with `replacePrimary` after hitting `Chat.PrimaryExists`; both were removed on 2026-09-15. How does the QR flow promote the new phone now: register dormant, then `activate`?
- **E2EE hardening.** Client-side identity-key verification is not enforced, and `GET /keybundle` has no visible rate limiting (pre-key drain). Rate limiting on `ApproveDeviceLink` was left optional. Are these planned?
- **Broken cross-reference.** `E2EE_IMPLEMENTATION.md` points to `docs/12-chat-e2ee.md`, which does not exist; the client doc is now [docs/features/chat-e2ee.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/chat-e2ee.md).
- **Changelog ordering.** The API changelog is mostly newest first but has out-of-order blocks (2026-08-05 entries after 2026-07-22, month-only `2026-07` entries) and a duplicated 2026-09-05 CI/CD entry. Dates in this note follow each entry's own heading.

## Source docs

- `gma-api/docs/02-architecture.md` — macro decision, module isolation and tiers, slices, CQRS-lite, Result pattern, DDD scope, avoided patterns, trade-offs
- `gma-api/docs/CHANGELOG.md` — dated backend changes, scanned for design decisions, breaking changes and module removals
- `gma-api/docs/E2EE_IMPLEMENTATION.md` — chat encryption model, what the server stores, known flaws
- `gma-api/docs/e2ee/HYBRID_MULTI_DEVICE_PLAN.md` — device roles, QR phone migration, companion linking
- `gma-api/docs/e2ee/WEB_E2EE_HANDOFF.md` — web companion rules (outline only)
- `gma-api/docs/ci-cd-architecture.md` — CI/CD design choices
- [docs/02-architecture.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/02-architecture.md) — mobile layering, DI split, error model, shared kernel
- [CHANGELOG.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/CHANGELOG.md) — mobile-side changes matching backend decisions
- [docs/15-ci-cd.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/15-ci-cd.md) — mobile pipeline design choices

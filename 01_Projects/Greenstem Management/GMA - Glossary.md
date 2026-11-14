---
created: 2026-11-12
tags: [gma]
---

# GMA - Glossary

Plain-language definitions of the HR domain terms and technical terms used across `gma-api` and `gma-mobile`, alphabetical, with links to the module note where one applies.

Related: [[Greenstem Management]] · [[gma-api - Architecture]] · [[gma-api - Auth and Security]] · [[gma-api - Database and Migrations]] · [[gma-mobile - Architecture]] · [[gma-mobile - UI and Theme]] · [[GMA - Deployment and Release]] · [[GMA - Decisions]]

Last checked against source: 2026-11-12

Exact code names are in backticks. "API" means `gma-api`, "mobile" means `gma-mobile`.

## A

- **Access token** — the short-lived signed JWT (HS256, 15 minutes by default) sent as `Authorization: Bearer` on every request. It carries the user id, email, name, role, department and session id (`sid`). See [[gma-api Module - Auth]].
- **Actionable notification** — a notification that carries buttons (for example Approve / Reject on a leave submission). Tapping one calls the normal API endpoint; when the action is done, the server "resolves" the notification so the buttons disappear for every recipient on every device. See [[gma-api Module - Notifications]].
- **Activation** — the only way a new account becomes usable. A Super-Admin creates the user as `Invited`, the user receives a 6-digit code by email (valid 7 days, 5 attempts), enters it, fills in personal details (NRIC, birthday, contact number, optional TIN/EPF) and sets a password. Password reset cannot activate an account. See [[gma-api Module - Identity]].
- **Activity** — a structured daily work log that replaces the team's end-of-day WhatsApp report. Each entry records a customer, what was done and how it ended (Done, Pending, Follow-up); managers get a report that also names people who logged nothing. See [[gma-api Module - Activity]].
- **Aggregator** — a module that owns no data of its own and collects entries from other modules through a shared interface, such as Calendar and Dashboard. If a contributing module is removed, the aggregator returns less rather than failing. See [[gma-api Module - Calendar]] and [[gma-api Module - Dashboard]].
- **Announcement category** — a fixed label on every announcement: `Memo`, `Announcement` (default) or `Policy`. The set is closed because the apps colour each category differently. See [[gma-api Module - Announcements]].
- **App-store review account** — a single configured login (`ReviewAccount`) for Apple and Google reviewers. It has no database row, is read-only by default, and sees only shared content. See [[gma-api Module - Auth]].
- **AppException** — mobile's sealed error type. Network errors are converted into it so the rest of the app handles one known set of failures instead of raw exceptions. See [[gma-mobile - Architecture]].
- **Attendance day** — one record per employee per calendar date (`AttendanceDay`). It holds that day's sessions, the punctuality grade of the first clock-in and last clock-out, and any admin adjustment. See [[gma-api Module - Attendance]].
- **Attendance session** — one clock-in to clock-out pair within a day (`AttendanceSession`). An employee can have several per day, for example leaving for a site visit and clocking back in. Each session has its own type, on-call flag, location fix and off-site reason. See [[gma-api Module - Attendance]].
- **Attendance type** — how a session is classified for pay: `Normal`, `Overtime`, `RestDay` or `Holiday`. It is decided once, at the session's clock-in, and never changes; payroll sums minutes per type. See [[gma-api Module - Attendance]].
- **Auto clock-out** — a nightly job (`AutoClockOutService`, 23:59) that closes any session the employee forgot to end, marks the day as adjusted with note `AUTO_CLOCKED_OUT`, and notifies the employee. Stops forgotten sessions inflating payroll hours. See [[gma-api Module - Attendance]].

## B

- **BaseApi** — mobile's wrapper around the Dio HTTP client. Every remote data source goes through it, and it always returns a `Result` instead of throwing. See [[gma-mobile - Architecture]].
- **Break mode** — how a work-schedule day defines its break: `FixedWindow` (a set start and end) or `Duration` (just a length). A half day on a duration-only break has no clear boundary, so punctuality is not graded for it. See [[gma-api Module - Work Schedule]].

## C

- **Clock-in status (punctuality)** — the on-time grade of a day: `OnTime`, `Late`, `LeftEarly` (for clock-out) or `NotApplicable`. Grading is strict: a clock-in at or after the scheduled start is `Late`, whatever the grace. Only normal fixed-window days are graded. See [[gma-api Module - Attendance]].
- **Companion device** — in encrypted chat, a web browser linked to the user's phone. It has its own keys but can only read and send after the active phone approves it by scanning the QR it shows. It can never approve other devices. See [[gma-api Module - Chat]].
- **CQRS-lite** — the API separates commands (writes) from queries (reads) in code, through MediatR, but uses one database for both. Reads project straight to response shapes. See [[gma-api - Architecture]].
- **Cursor pagination** — the default way lists are paged: the response includes a token pointing at the last item, and the next request passes it back (keyset paging). It is fast at any depth and suits infinite scroll; adding `?page=` switches a list to numbered pages with totals.

## D

- **Day portion** — how much of a date a leave day covers: full day, AM half or PM half (`LeaveDayPortion`). A half day shifts the expected clock-in or clock-out to the break boundary. See [[gma-api Module - Leave]].
- **Day type** — what kind of day a weekday is in a work schedule: `Normal` (working day), `RestDay` or `OffDay` (`DayType`). It drives session classification, grace and replacement holidays. See [[gma-api Module - Work Schedule]].
- **Degraded source** — a dashboard contributor that failed or timed out (default 3 seconds). Its tiles are left out and its key is listed in `degradedSources`, so the Home screen still loads. See [[gma-api Module - Dashboard]].
- **Device bucket** — in encrypted chat, the platform group a device belongs to: `Primary` (phones) or `Companion` (web). A user may register many devices per bucket, but only one per bucket is active; the others are dormant and cannot read new messages until activated. See [[gma-api Module - Chat]].
- **Domain event** — a record that something happened, such as `LeaveRequestApproved`, raised by the API after the database change commits. Other code reacts to it (for example by sending a notification) without the producing module knowing.

## E

- **E2EE (end-to-end encryption)** — chat messages and attachments are encrypted on the sender's device and decrypted only on recipients' devices. The server stores and relays ciphertext and public keys but can never read content. See [[gma-api Module - Chat]].
- **Emergency leave** — a leave type for short notice. Any request starting within 3 days is recorded as `Emergency`; a request for today (or via the emergency endpoint within 3 days) is approved automatically. Emergency leave deducts from the Annual entitlement. See [[gma-api Module - Leave]].
- **Entitlement** — an employee's leave quota per leave type (`LeaveEntitlement`): days entitled, days used, days remaining. Submitting deducts days; rejecting or cancelling restores them. Applying is not blocked when the balance runs out, so remaining can go negative. See [[gma-api Module - Leave]].
- **Expand, migrate, contract** — the rule for risky database changes: add the new shape alongside the old, move data and readers across, and only remove the old shape in a later release. It keeps an older app version working if a deploy is rolled back. See [[gma-api - Database and Migrations]].

## F

- **FCM (Firebase Cloud Messaging)** — the service the API uses to send push notifications to phones and browsers. Android and web get data-only messages the app renders itself; iOS visible notifications are sent as APNs alerts. See [[gma-api Module - Notifications]].
- **Feed (Home)** — the ranked "Needs your attention" list on the mobile Home screen (`GET /dashboard/feed`): event invites, due reminders, unread announcements, leave to approve, held tickets. Items are recomputed on every request and carry semantic actions such as Accept or Complete instead of hard-coded links. See [[gma-api Module - Dashboard]].
- **Flavor** — a mobile build environment: `dev`, `staging` or `prod`. Each has its own entrypoint (`lib/main_prod.dart` etc.) and `.env` file; store builds must use the prod entrypoint. See [[GMA - Deployment and Release]].
- **Form availability window** — an optional period when an assigned form can be submitted: always, a day range every month, or fixed dates. Combined with a submission limit (for example once per month). A closed form still shows in the list but cannot be submitted. See [[gma-api Module - Forms]].
- **Forward-only migration** — the deploy pipeline applies new database migrations but never reverts them. A bad migration is fixed with a new one. See [[gma-api - Database and Migrations]].

## G

- **Geofence** — a circle (centre and radius) around an office location. A clock-in from inside any active geofence, or from an office network, counts as on-site. See [[gma-api Module - Office Location]].
- **Grace** — minutes added outside a scheduled shift (`clockInGraceMinutes`, `clockOutGraceMinutes`) so that arriving slightly early or leaving slightly late is not counted as overtime. Grace never forgives lateness. It applies only to the day types listed in the schedule's `graceAppliesTo`. See [[gma-api Module - Work Schedule]].

## H

- **Health probes** — anonymous API endpoints for monitoring: `/health/live` (process is up), `/health/ready` (database reachable) and `/version` (build number and commit). The deploy pipeline waits for `/health/ready` before declaring success. See [[GMA - Deployment and Release]].
- **Holiday required hours** — how many hours a worked public holiday is worth, set on the work schedule (`holidayRequiredHours`). Payroll pays at most this many hours per holiday, and further sessions that day count as overtime. `0` means uncapped. See [[gma-api Module - Work Schedule]].
- **HRP (Hourly Rate of Pay)** — an employee's hourly rate, computed by the server from the pay profile. Overtime pay rules can multiply it (for example 1.5x). See [[gma-api Module - Payroll]].

## K

- **Key backup** — an encrypted copy of a user's chat keys, protected by a passphrase only the user knows (Argon2id key derivation). It lets a new phone restore chat history when the old phone is gone. The server cannot read it. See [[gma-api Module - Chat]].
- **Key bundle** — the public keys a sender fetches to start an encrypted session with another device: identity key, signed pre-key and one one-time pre-key (used up on each fetch). If the one-time pool is empty the signed pre-key is used alone. See [[gma-api Module - Chat]].

## L

- **Leave disclosure (masking)** — the rule that a colleague's leave type is hidden from everyone except the owner, shown simply as "On leave". It exists because leave type can reveal medical information, which is sensitive personal data under PDPA. Half-day portion stays visible. See [[gma-api Module - Leave]].
- **Leave status** — the lifecycle of a leave request: `Draft → Submitted → Approved` or `Rejected`, with `Cancelled` reachable from Draft, Submitted and Approved. Each state only allows its legal moves (State pattern), so for example approving twice returns 409. Single days can be cancelled without cancelling the whole request. See [[gma-api Module - Leave]].

## M

- **Mandatory event** — an event flagged `isMandatory`. Every invitee is alerted using the organizer's alert times (or at the event start if none), even if they declined. See [[gma-api Module - Events]].
- **Migrate mode** — running the API as `dotnet GMA.Api.dll --migrate`: it applies every module's database migrations, with pre-migration fix-ups, and exits without starting the web server or seeding data. Used by the deploy pipeline. See [[gma-api - Database and Migrations]].
- **Module** — one self-contained area of the API (a bounded context) with its own code project, database schema and endpoints, such as Leave or Chat. Modules never reference each other directly. On mobile, each module has a matching feature slice. See [[gma-api - Architecture]].
- **Module tier** — the class of a module: Tier 0 platform modules that everything relies on (Identity, Department, Media, Notification), Tier 1 feature modules (Leave, Attendance, Chat and so on), and Tier 2 aggregators (Calendar, Dashboard). The tier decides which dependencies are allowed and whether a no-op fallback is acceptable. See [[gma-api - Architecture]].
- **Moment** — a post in the company social feed: photos or videos (up to 20) with a caption, plus likes and comments. See [[gma-api Module - Moments]].

## N

- **Note** — a short Instagram-story-style text note that lasts 24 hours, with read receipts and reactions. Not the same as the notes in an event's Discussion thread, which belong to the Events module. See [[gma-api Module - Notes]].
- **Notification Service Extension (NSE)** — a small iOS app extension (`NotificationService`) that runs when a push arrives, decrypts the encrypted chat preview and attaches images. It is signed separately from the main app. See [[gma-api Module - Chat]].
- **Null fallback** — a do-nothing implementation of a cross-module interface, registered only if the real module is absent (for example "no date is a holiday"). Allowed only where "nothing" is a truthful answer; never for something that sends notifications or changes data. See [[gma-api - Architecture]].

## O

- **Occurrence** — one instance of a repeating event, identified by its original start time. Editing or cancelling a single occurrence stores an exception row; the series itself stays one row. RSVP and alerts can be per occurrence. See [[gma-api Module - Events]].
- **Office network** — an office's IP address ranges in CIDR form. A clock-in from one of them counts as on-site even without a GPS fix. See [[gma-api Module - Office Location]].
- **Off-site clock-in** — a clock-in from outside every office geofence and network. It is allowed but flagged and requires a short reason; the error returned first tells the user how far they are from the office. See [[gma-api Module - Attendance]].
- **On-call** — a flag (`isOnCall`) an employee can set on a session. It is informational only and has no effect on classification or pay. See [[gma-api Module - Attendance]].
- **ORP (Ordinary Rate of Pay)** — an employee's daily rate under Malaysia's Employment Act 1955, computed by the server from the pay profile. Rest-day pay rules can use the Act's ORP tiers (half day, full day, excess), applied per rest day. See [[gma-api Module - Payroll]].
- **OT-eligible** — whether an employee qualifies for overtime pay (`overtimeEligible` on the pay profile). For employees who are not eligible, payroll zeroes overtime (shown as "Not OT-eligible"); the docs tie this to an RM4,000 wage rule. See [[gma-api Module - Payroll]].
- **Outbox (push)** — the queue of pending push messages (`push_outbox`). The API writes one row per device in the same transaction as the notification, and a background dispatcher sends and retries them. Dedup keys stop repeats, collapse keys make a repeat replace the tray item, and a time-to-live drops stale pushes. See [[gma-api Module - Notifications]].
- **Overtime** — work outside the grace-widened shift, recorded only as its own session: the employee must clock out at the end of the shift and clock back in. Also any work on a weekday missing from the schedule, or beyond required hours on a flexi day or holiday. See [[gma-api Module - Attendance]].

## P

- **Pay method** — how a pay rule prices hours: `MultiplierHrp` (hours × HRP × multiplier), `MultiplierOrp` (Employment Act rest-day tiers on ORP), `FlatPerHour`, or `FlatPerHourCapped` (flat rate up to an hour cap per period). See [[gma-api Module - Payroll]].
- **Pay profile** — an employee's wage settings used by payroll: monthly wage, normal hours per day, working days per month and OT eligibility. The server derives ORP and HRP from it. Only Super-Admins see it. See [[gma-api Module - Payroll]].
- **Pay rule** — a rule that prices one non-normal attendance type (`Overtime`, `RestDay` or `Holiday`) with a pay method. Normal hours are covered by base salary. If no rule exists for a type, those hours pay nothing; the newest rule wins if there are two. A rule can attach a form (for example an OT claim form). See [[gma-api Module - Payroll]].
- **Payable minutes** — on a payroll line, the minutes actually priced, as opposed to minutes worked. They differ only when a day is capped by its required hours. See [[gma-api Module - Payroll]].
- **PDPA** — Malaysia's Personal Data Protection Act 2010. It classifies health data as sensitive, which is why leave types and government identity numbers are hidden from colleagues. See [[gma-api - Auth and Security]].
- **Port** — an interface one module publishes for others to use, kept in the shared contracts project and implemented by the owning module, for example `IMediaService` or `ILeaveDayCanceller`. It is how modules cooperate without referencing each other. See [[gma-api - Architecture]].
- **Presence (chat)** — a short-lived signal (`POST /chat/presence`, about 45 seconds) that a device is actively viewing a conversation. Pushes for that chat are suppressed only for that device. See [[gma-api Module - Chat]].
- **Primary device** — in encrypted chat, the user's active phone. It is the root of trust: it approves web companions and sends history to them. Activating a different phone revokes all web companions. See [[gma-api Module - Chat]].
- **Public holiday** — a company-wide non-working date (`PublicHoliday`). It can repeat every year from one stored row (`repeatsAnnually`). Worked holiday sessions are classified `Holiday`. See [[gma-api Module - Public Holidays]].

## Q

- **QR transfer** — the way to move chat history to a new phone. The old phone encrypts its history under a random secret shown only in a QR code and uploads the ciphertext (kept about 10 minutes); the new phone scans, downloads and decrypts it, then becomes the primary device with a fresh identity. See [[gma-api Module - Chat]].

## R

- **Refresh token** — a long-lived opaque token (30 days by default) used to get a new access token. Each use replaces it with a new one; reusing an old one within the same session is treated as theft and ends the session. Stored only as a hash. See [[gma-api Module - Auth]].
- **Reinvite** — re-sending an activation code to a user still in `Invited` status (`POST /users/{id}/reinvite`), which replaces the old code. Used when the 7-day invite expired. See [[gma-api Module - Identity]].
- **Reminder** — a to-do with optional due date and time, urgency and repeat. It can be shared with colleagues as one shared to-do (anyone completing it completes it for all) and can auto-complete once past due. See [[gma-api Module - Reminders]].
- **Replacement holiday** — an extra one-off holiday created automatically when a public holiday falls on an Off Day in the default schedule. It lands on the next normal working day that is not already a holiday, and is kept in sync if the original is moved or deleted. See [[gma-api Module - Public Holidays]].
- **Repository (mobile)** — the data-access layer of a mobile feature. Its interface lives in the feature's domain layer; its implementation combines the remote API and local storage and returns `Result` values with domain entities. See [[gma-mobile - Architecture]].
- **Required hours (flexi day)** — a work-schedule day with no fixed start and end, only a number of hours to work (`workTimeMode: RequiredHours`). There is no punctuality grading; sessions after the hours are met count as overtime. On a rest day, required hours cap how much is paid. See [[gma-api Module - Work Schedule]].
- **Rest day / Off day** — non-working day types in a work schedule. Work on a rest day is classified `RestDay` and priced by the rest-day pay rule. A public holiday on an Off Day triggers a replacement holiday. See [[gma-api Module - Work Schedule]].
- **Result** — the success-or-failure value returned by API handlers and mobile repositories (`Result` / `Result<T>`) instead of throwing exceptions. The API maps failures to HTTP codes (400, 403, 404, 409) in one place.
- **Roles** — the three access levels: `Super-Admin` (everything, including user management, payroll and org-wide lists), `Admin` (approvals and content management such as leave approval and handbook) and `User` (self-service). See [[gma-api - Auth and Security]].
- **Roster (chat)** — the list of active, approved devices of every member in a chat group (`GET /chat/groups/{id}/devices`). Senders use it to know which devices need the group's Sender Key; dormant devices and unapproved web companions are left out. See [[gma-api Module - Chat]].

## S

- **Safety number** — the identity fingerprint peers see for a chat contact. It changes once when someone moves to a new phone, because the new phone has a fresh identity; this is expected, not an attack. See [[gma-api Module - Chat]].
- **Schema per module** — each API module stores its tables in its own SQL Server schema (for example `leave`, `attendance`, `chat`) with its own migration history, inside one shared database. See [[gma-api - Database and Migrations]].
- **Sender Key** — the group encryption key a device uses to encrypt its messages once for the whole group. It is shipped to each member device through pairwise encrypted sessions via a server mailbox (key deliveries), and rotated when membership changes. Every 1:1 chat is treated as a two-member group. See [[gma-api Module - Chat]].
- **Session (auth)** — a signed-in state per platform. A user can have one web session and one mobile session at the same time; a new login on the same platform ends the previous one, which is rejected on its next request. Password change, role change or disabling the user ends all sessions. See [[gma-api Module - Auth]].
- **Shared kernel** — the small set of building blocks every module shares: `Result`, base entities, pipeline behaviours, paging and querying, localization, current-user access. Mobile has its own small shared kernel of cross-feature enums in `lib/shared/domain/`. See [[gma-api - Architecture]].
- **Signal Protocol** — the encryption protocol chat uses (the same family as WhatsApp and Signal): X3DH to set up sessions, Double Ratchet for forward secrecy, Sender Keys for groups. See [[gma-api Module - Chat]].
- **Slice** — on the API, a vertical slice is one use case (endpoint, validation, handler, response) in a single file under a module's `Features/`. On mobile, a slice is one feature folder under `lib/features/` with `data`, `domain` and `presentation` layers. See [[gma-api - Architecture]] and [[gma-mobile - Architecture]].
- **SSE (Server-Sent Events)** — a one-way live stream from server to client over plain HTTP, used for live notifications, announcements and chat updates. Because browsers cannot add headers to it, the token is passed as `?access_token=` on `/stream` URLs. See [[gma-api Module - Notifications]].

## T

- **Team board** — the "who's in today" view (`GET /dashboard/team-board`): each colleague's current status such as Not clocked in, Present, Late, Clocked out, Overtime, On leave, Rest day or Holiday. See [[gma-api Module - Dashboard]].
- **Ticket** — a work item. Workflow tickets move through a configurable multi-department process with stages and queues; general tickets are self-created, JIRA-style items with assignees, collaborators, sub-tasks, links and @mentions. Mobile shows them read-only. See [[gma-api Module - Tickets]].
- **Tile** — a small "At a glance" card on Home (`GET /dashboard/summary`), such as today's attendance, leave balance, next event or unread notifications. Each tile has one of five shapes: stat, status, agenda, people or queue. See [[gma-api Module - Dashboard]].

## V

- **Version guard** — the API's way to force app updates. Mobile sends its platform and build number on every request; a build below the configured minimum gets HTTP 426 with the store link, and the app shows a blocking update screen. Web is never blocked. See [[GMA - Deployment and Release]].

## W

- **Work schedule** — a template of working hours per weekday: day type, work-time mode, start and end or required hours, break, and grace. One schedule is the org default; others are assigned to specific employees. See [[gma-api Module - Work Schedule]].

## X

- **X3DH** — the Signal key-agreement step that lets two devices set up an encrypted session using the other's published key bundle, even when the other device is offline. See [[gma-api Module - Chat]].

## Open questions

- **Engagement.** The API overview lists Engagement (leaderboards) as scaffolded, but the changelog says it was removed on 2026-10-22. The term is left out of this glossary; [[gma-api Module - Engagement]] may not need a note.
- **Auth vs Identity.** Docs describe Auth as its own module, but it was merged into the Identity project on 2026-09-10 (separate `auth` schema kept). Links here still point at [[gma-api Module - Auth]] for login and session terms.
- **Dashboard and Profile on mobile.** [docs/01-overview.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/01-overview.md) says only `profile` is a presentation-only slice, while `docs/features/README.md` says both `dashboard` and `profile` have no data or domain layer. Which is current?
- **Geofence role.** `04-modules.md` calls GPS advisory ("never blocks"); the changelog says the geofence gates clock-in since 2026-07-29. The definition above follows the changelog.
- **OT-eligible threshold.** `04-modules.md` mentions an "RM4,000 rule" without explaining it. Is eligibility set manually on the pay profile, or derived from the wage?
- **Day types.** The changelog uses `OffDay` and `RestDay` as distinct schedule day types (replacement holidays trigger only on `OffDay`), but no doc defines the difference between the two.
- **Approver wording.** `04-modules.md` names the leave approver "Head-Dept / Super-Admin", but the only roles are Super-Admin, Admin and User. Admin appears to be the department head role.
- **Unexplained modules.** The tier table in `02-architecture.md` lists `Gif`, `Walkthrough` and `Reporting` modules not described anywhere else.

## Source docs

- `gma-api/docs/01-overview.md` — module list, design goals, short glossary
- `gma-api/docs/04-modules.md` — per-module purpose, domain model, attendance and payroll rules
- `gma-api/docs/07-security-and-auth.md` — tokens, sessions, roles, activation, review account
- `gma-api/docs/02-architecture.md` — tiers, ports, slices, CQRS-lite, Result pattern
- `gma-api/docs/E2EE_IMPLEMENTATION.md` and `docs/e2ee/HYBRID_MULTI_DEVICE_PLAN.md` — chat encryption terms
- `gma-api/docs/CHANGELOG.md` — newer terms (replacement holiday, mandatory event, version guard, outbox)
- `gma-api/docs/05-api-reference.md` — pay profile and pay rule fields (checked for those terms only)
- [docs/01-overview.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/01-overview.md) — mobile glossary (flavor, slice, BaseApi, Result)
- [docs/features/README.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/README.md) — one-line description of each mobile feature
- [docs/features/payroll.md](https://github.com/greenstem-web/gma-mobile/blob/11dc7e18/docs/features/payroll.md) — pay method and pay profile wording

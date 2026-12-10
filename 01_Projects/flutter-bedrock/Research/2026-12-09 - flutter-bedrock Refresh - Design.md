---
created: 2026-12-09
tags: [flutter-bedrock, design, vault]
status: done
---

# flutter-bedrock refresh - design

Design for bringing the [[flutter-bedrock]] notes up to date with the repository, and adding notes for the areas the template gained since they were written.

## Intent

The 17 flutter-bedrock notes were written on 2026-11-16 from `82dce9c` (2026-11-06). `main` is now at `d2c2187` (2026-12-08): 258 commits, 13 merged pull requests, about 84,000 lines added (much of it goldens, launcher icons and planning docs under `docs/superpowers/`).

The notes exist so that, a year from now, I can start a product from the template and know what it gives me, how each part works and what I must replace. Several notes now say the opposite of the code, and six areas have no note at all. The refresh fixes both.

What changed, by merged pull request (from the repo's `CHANGELOG.md`):

| PR | Change |
| --- | --- |
| #2 | Trustworthy generators: wired feature slice, `verify_generators`, design-token guard, ARB parity test |
| #3 | CI on Flutter 3.44.6; iOS plugins through Swift Package Manager only (Podfile removed); CI disk clean-up |
| (on `main`) | Resilience: `Redactor` and `LogTransport`s, crash-reporting gate, release build-error view, connectivity and offline banner, `RetryInterceptor` |
| (on `main`) | State and navigation: `PagedListController`, URL query codec, route-policy table, routed Items detail, unsaved-changes guard, deep links and not-found page |
| #4 | Contributor workflow: git hooks, Conventional Commits, `docs/rules/` rulebook, coverage gate (75 %), more token checks, first goldens, unused ARB keys test |
| #5 | Token refresh: `SessionRefreshInterceptor`, session generations, offline cold start keeps the session |
| #6 | Local database: Drift `AppDatabase` in `lib/app/database/`, migrations and snapshots, Items cached (`ReadCache`), session-end wipe |
| #7 | Generator database modes: `--cached` and `--local` features |
| #8 | Native flavors: Android product flavors and iOS schemes for dev/staging/prod; Dart entry points removed |
| #9 | Test and CI hardening: emulator integration job, 40 whole-screen goldens, commit lint, pre-push hook, `update-goldens` workflow |
| #12 | Component stories: 58 catalog stories replace `catalog_examples.dart`; story coverage test; generator writes stories |
| #13 | App gates: force update, update available, maintenance |
| #14 | Deferred gaps: notification-tap routing, push init fix, backend reachability check |
| #15 | Product services: analytics, remote config, in-app review (all opt-in) |
| #16 | Opt-in security: privacy screen, certificate pinning |

The repo is still moving: its production-readiness roadmap lists a debug drawer (sub-project 7) and a common motion library (sub-project 9) as next.

## Goals

- Every existing note matches the code at the pinned commit, with no statement the code contradicts.
- The six new areas are documented, four of them in new notes.
- A reader can still follow the adoption path in [[flutter-bedrock - Starting a New Project]] end to end.
- Each note says which commit it was checked against.

## Non-goals

- No notes for roadmap items not yet merged (debug drawer, motion library). The index note names them as planned, in one line.
- No mirror of the repo's planning documents (`docs/superpowers/specs`, `plans`, roadmaps). Notes may link to them as sources.
- Nothing built or run. Notes are written from the code and the repo's own docs, as before. Reading the repo's GitHub Actions run results with `gh` (read only) is allowed as evidence for what CI proves, such as whether the iOS build passes; cite the run by its GitHub URL and date (my call: it is my repo, and it is the only evidence for iOS that does not need a Mac build).
- No edits to the repository.

## Anti-goals

- A changelog in disguise. Notes describe how the template works now; "what changed" goes only in the index note's progress log and in the upgrade list in [[flutter-bedrock - Starting a New Project]] (see below).
- Notes that repeat the repo's docs. Write in my own words, short, and link to the repo guide for detail.

## Constraints

- Vault rules in `CLAUDE.md`: Git URLs only, no machine paths, `[[WikiLinks]]`, frontmatter, direct style, short paragraphs and lists.
- Source links pinned to the commit, `https://github.com/chowxingshao/flutter-bedrock/blob/<sha>/<path>`, every one resolving at that commit.
- Existing notes are written in the first person ("I keep one Dio client"), because the template is mine. New notes follow the same voice.
- The folder already holds 17 notes, so the 7-note subfolder rule is long met; notes stay flat in `01_Projects/flutter-bedrock/` as now. This design and its plan go in `Research/`.

## Approaches

| Approach | Trade-off |
| --- | --- |
| Fold everything into the existing 16 topic notes | Same shape, but Persistence and Auth and Security would roughly double, and areas like app gates have no natural home. |
| **Update the existing notes in place and add four new topic notes (chosen)** | Each note stays readable and single-topic; four new links to wire into the index and neighbours. Same pattern that gave gma-web readable per-feature notes. |
| A separate "changes since November" note | Rejected: the old notes would still be wrong, and one topic would be split across two notes. |

Chosen by me on 2026-12-09, after recommending it.

## Pinned commit

Write against the tip of `main` when execution starts, recorded in the plan. At the time of this design it is `d2c2187` (2026-12-08). If `main` moves during execution, do not chase it: finish at the pinned commit and note the newer head in the progress log, as the warehouse refresh did.

## New notes

| Note | Covers | Moves out of |
| --- | --- | --- |
| `flutter-bedrock - Offline and Local Database` | Drift `AppDatabase` and where it lives, `composeDatabase`, migrations (`drift_schemas/`, `stepByStep`, migration tests), `ReadCache`, `FreshnessPolicy`, `Cached`/`CachedPage`, Items caching behaviour, saved-data banner, session-end wipe and interrupted-wipe recovery, backup guidance, encryption at rest (documented, not built), generator `--cached`/`--local` (link to Tooling) | Drift part of Errors Logging and Persistence; Drift row in Optional Capabilities |
| `flutter-bedrock - Resilience and Connectivity` | `ConnectivityService`, online status and grace period, backend reachability check (`ENABLE_REACHABILITY_CHECK`, `HEALTH_CHECK_PATH`), offline banner, `RetryInterceptor` (which requests, which failures, backoff), how retry, refresh and pinning interact, refresh of lists on reconnect | Nothing existing; Networking links here |
| `flutter-bedrock - App Gates and Product Services` | Version policy endpoint, force update, update available, maintenance screen and mid-session 503, offline policy cache, store URLs; analytics (`AnalyticsEvent`, screen views, privacy pass, consent), remote config (`ConfigKey`, cache, refresh on resume), in-app review policy; the dev switches in Settings | Nothing existing |
| `flutter-bedrock - Deep Links and Notifications` | `bedrock://app/<path>` scheme, https App Links, opt-in iOS Universal Links, not-found page, deep-linked pages and `popOrGoHome`, path normalisation, notification tap routing through the route policy, push init timing and cold-start taps | Deep-link material in State and Routing; push tap in Optional Capabilities |

Security (privacy screen, certificate pinning) stays in [[flutter-bedrock - Auth and Security]], as agreed.

## Existing notes: what changes

Each note is rewritten where needed, not patched line by line, but keeps its name (so links hold) and its role in the index.

- **[[flutter-bedrock]] (index)**: snapshot, history and overview table; notes list gains the four new notes; stack table (native flavors, cache, opt-in services); "What may surprise a new consumer" (flavors are native now, auth refresh exists); rules list re-checked against `CLAUDE.md` and `docs/rules/`; one line on planned roadmap items; dated progress-log entry; Next actions re-checked (tag question still open?).
- **Architecture**: native flavors and `default-flavor`, bootstrap and composition (`composeAuth`, `composeDatabase`), `lib/app/database/`, the full `Env` flag list, provider failures logged.
- **State and Routing**: `PagedListController`, URL query codec and URL-backed filters, route-policy table replacing guards, routed detail, `bedrockRedirect` with `Uri` and `sessionExpired`; deep-link detail moves to the new note with a link.
- **Networking and API Codegen**: interceptor order now (auth, refresh, retry, error, logging, as the code has it), `buildDio(bridge:)`, `BaseApi.skipRefresh`, regenerated client with `/auth/refresh`; retry and reachability link to Resilience; pinning links to Auth and Security.
- **Auth and Security**: token refresh (single shared refresh, replay rules, which failures keep or end the session), session generations, offline cold start, session-expired notice and return path, session-end hooks; privacy screen and certificate pinning; `docs/security.md`.
- **Errors Logging and Persistence**: `Redactor`, `LogTransport`s, `ENABLE_CRASH_REPORTING`, `AppBuildErrorView`, `AppLogger` signature; secure storage and preferences stay; Drift moves to the new note with a link. The name stays, my call, to avoid breaking links; the note's first line says where the database went.
- **Optional Capabilities**: the full flag table (auth, push, biometrics, database, crash reporting, reachability, app gates, analytics, remote config, in-app review, privacy screen, pinning), defaults per `.env` file, links to each owning note.
- **Example Feature and Mocks**: Items on `PagedListController`, cached reads, URL filters, routed detail, unsaved-changes guard; mock backend endpoints added (`/auth/refresh`, `/app/version-policy`, `/app/config`), `MockScenario.offline`, demo token lifetimes, Settings dev switches.
- **Forms and Validation**: `AppUnsavedChangesGuard`, `docs/forms.md`, `docs/rules/forms.md`.
- **Design System**: token guard scope (spacing, radius, colour, font size, icon size, durations), `// token-ok:` escape; re-check motion and brand sections; launcher icons per flavor if they belong here rather than CI.
- **UI Rulebook and Catalog**: stories (family, story, states), story coverage test and exemptions, `docs/rules/` with named checks and the rulebook test, `AppSavedDataBanner`, `AppStateView` scrolling.
- **Localization and Formatting**: key-parity and unused-key tests, removed keys, Malay and Chinese goldens.
- **Tooling and Generators**: feature generator output now (PagedListController, `?q=` search, route policy entry, ARB keys, `--cached`, `--local`), name-clash refusal, component generator writes story and test, `verify_generators`, the guard list (`check_architecture`, `check_design_tokens`, `check_commits`, `check_coverage`, native config, release readiness), git hooks and `doctor`, `setup_project` renaming flavors, `docs/generators.md`.
- **Testing**: goldens (component and whole-screen, Linux-only, `update-goldens`), story smoke tests, emulator integration flows (count at the pinned commit), Drift migration tests, coverage gate, which platform checks are still missing.
- **CI and Native Delivery**: jobs list now (analyze/test, generators, commits, integration, Android/iOS builds, staging APK artifact), SPM-only iOS, free-disk action, flavored release outputs, Firebase files per flavor, release readiness.
- **Starting a New Project**: re-walk the ordered checklist against `docs/starting-a-project.md` and the code: flavor ids and names, per-flavor Firebase, deep link host, store URLs, version policy and config endpoints, cert pins, which opt-ins to switch on. Its "Keep the product current" section gains **Upgrading a copy taken before December 2026**: the one list of "Breaking for custom code" items, grouped by area, each linking the topic note that explains the new behaviour (my call: one place, next to the existing template-update advice, so topic notes stay "how it works now").
- **Decisions and Source Gaps**: re-check **every** listed gap (currently 1–6), each marked fixed, changed or still open, with evidence; add decisions visible in the roadmap (the inclusion rule, opt-in by default, Linux as golden reference) and any new gaps found while writing.

Every touched note gets `Last checked against source: 2026-12-09, commit <sha>.` under its Related line, and its source links re-pinned to that commit.

## Outside the folder

- [[react-bedrock]], [[modulith-backend]] and [[despatch-mobile - Architecture]] link to [[flutter-bedrock]]. Check each sentence that describes the template still holds; fix only what the new code contradicts.
- [[Flutter]] resource notes: no changes planned. If a reusable lesson stands out (for example the token-refresh replay rules), list it as a candidate in the progress log instead of writing it now.

## Verification

- The note checker (`check_notes.py` in the session scratchpad) passes for every touched note: frontmatter, Last-checked line, every source link resolves at the pinned commit.
- Every `[[WikiLink]]` in a touched note resolves to a vault note, except deliberate links to notes not yet written.
- A reviewer pass compares each note's claims with the code at the pinned commit before commit.

## Left to the builder

- Section order and headings inside each note, following the existing notes' shape.
- Which facts are worth a table versus a list.
- How much of a "Breaking for custom code" list to carry; only what an adopter of a November copy would hit.
- Commit grouping (one commit per batch of related notes, as the warehouse refresh did).

## Outcome

Done 2026-12-10 at template commit `d2c2187` (2026-12-08), which was still the tip of `main`.

- All 17 existing notes refreshed and four added: [[flutter-bedrock - Offline and Local Database]], [[flutter-bedrock - Resilience and Connectivity]], [[flutter-bedrock - App Gates and Product Services]], [[flutter-bedrock - Deep Links and Notifications]]. Every note carries a Last-checked line and source links pinned to `d2c2187`; the note checker passes on all 21.
- CI evidence came from the public GitHub API (`gh` is not installed): iOS compiles only on pull-request runs (PR #16 run, the test merge), never on `main` pushes; the release workflow has no run on record.
- Gap re-check in [[flutter-bedrock - Decisions and Source Gaps]]: old gaps 2 and 3 fixed, 5 changed, 1, 4 and 6 still open; new gaps added (screen golden count drift in `docs/testing.md`, `verify_generators` time drift, no release run, prod artifacts on `main` cannot start with a blank URL, stale comments).
- Each batch passed a task review against the code; the final whole-set review was skipped at the owner's request.
- Left as known small wording issues (recorded by task reviewers, not fixed): token-refresh "unrecognised failure" row (Auth), reachability probe trigger wording (Networking), "every feature uses the network" (Offline), escaped backticks around `API_MODE` and consent default wording (App Gates), 404/405 and `/auth/*` ordering (Example Feature), iOS cleanup step under `always()` (CI), two inferred adoption steps and a missing job URL (Starting a New Project, Decisions), "no notes for them" (index).

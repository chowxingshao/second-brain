---
created: 2026-12-09
tags: [flutter-bedrock, plan, vault]
status: done
---

# flutter-bedrock Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring the 17 flutter-bedrock notes up to the code at a pinned commit and add four new topic notes.

**Architecture:** Notes are written by hand from a full clone of flutter-bedrock at a pinned commit, in batches of related notes. After each batch the note checker (kept outside the vault) verifies frontmatter, the Last-checked line, resolving links and pinned source links. A reviewer then compares every claim with the code before the batch is committed. The controller pushes.

**Tech Stack:** Obsidian Markdown, git, Python 3 (checker only), `gh` (read-only CI evidence). flutter-bedrock is Flutter/Dart (Riverpod, GetIt, Dio, GoRouter, Drift).

**Spec:** [[2026-12-09 - flutter-bedrock Refresh - Design]]

## Global Constraints

- Repo: `https://github.com/chowxingshao/flutter-bedrock`, branch `main`, pinned to its tip when Task 1 runs (`d2c2187` on 2026-12-08). If `main` moves during execution, do not chase it: finish at the pinned commit and record the newer head in the progress log.
- Source links: `https://github.com/chowxingshao/flutter-bedrock/blob/<sha>/<path>` (or `/tree/<sha>/<dir>`), every path present at `<sha>`.
- Every touched note carries, under its `Related:` line: `Last checked against source: 2026-12-09, commit `<sha>`. Written from the code and the repo's docs. Nothing was built or run.`
- Notes keep their names; new notes are named `flutter-bedrock - <Topic>` and live flat in `01_Projects/flutter-bedrock/`. Frontmatter keeps `created:`; new notes use `created: 2026-12-09` and tags `[flutter-bedrock, flutter, <topic>]`.
- First person ("I keep one Dio client"), direct, short paragraphs and lists. Describe how the template works now. "What changed" appears only in the index progress log and in the upgrade list in Starting a New Project.
- Not covered: debug drawer and motion library (named as planned in the index, one line); `docs/superpowers/` is linked as a source, never mirrored.
- Nothing built or run. `gh` may read GitHub Actions results, read only; cite a run by its GitHub URL and date.
- Git URLs only. No local checkout, scratch or machine paths in any note.
- Vault `CLAUDE.md`: commit after each batch; push after editing; `[[WikiLinks]]`.

## Review Focus

1. **Flag defaults stated wrongly per flavor.** A reader expects "on in dev, off in prod" claims to match the three `.env` files. Task 2 builds the one flag table from the `.env.*` files and `Env`; later notes link to it instead of restating defaults, and each review step greps the batch for `ENABLE_` and checks every default against that table.
2. **A stale claim surviving from the November note** (Dart entry-point flavors, no 401 refresh, `route_guards.dart`, CocoaPods, `catalog_examples.dart`). Each write step starts by listing the old note's factual claims and marking each kept, changed or removed; each review step checks that list against the code. Task 9 greps the folder for the stale terms.
3. **Source links to files that moved or were deleted** (`lib/main_prod.dart`, `lib/core/storage/` database, `route_guards.dart`, `ios/Podfile`). The checker's `cat-file` test catches these.
4. **Two notes describing one mechanism differently** (interceptor order, refresh/retry/pinning interplay, session-end wipe). Task 9's consistency step greps the folder for each mechanism and reconciles.
5. **A roadmap or opt-in item described as shipped or default** (debug drawer, motion library, iOS Universal Links, encryption at rest). Task 9 greps for these and checks each is marked planned, opt-in or documented-only.

---

### Task 1: Pin, checker and CI evidence

**Files:**
- Outside the vault only: `<scratch>/fb` (full clone), `<scratch>/check_notes.py`, `<scratch>/ci.txt`

`<scratch>` is the session scratchpad. Never write its path into a note.

**Interfaces:**
- Produces: `<sha>` (7 characters), used by every task.
- Produces: `python3 <scratch>/check_notes.py --vault <vault> --repo <scratch>/fb --sha <sha> --url https://github.com/chowxingshao/flutter-bedrock [--skip-last-checked] <note.md>...` — prints `OK <n> notes` and exits 0, or `FAIL <note>: <reason>` and exits 1; unresolved body links print `WARN`.
- Produces: `<scratch>/ci.txt`, the latest `main` runs with job conclusions, for Tasks 7 and 8.

- [ ] **Step 1:** `git -C <scratch>/fb fetch -q && git -C <scratch>/fb rev-parse --short=7 origin/main`. Expected `d2c2187` or a newer sha; record it as `<sha>` here and check it out detached.
- [ ] **Step 2:** Run the checker on the unchanged `flutter-bedrock - Optional Capabilities.md` with `--sha <sha>`. Expected: `FAIL` for the missing Last-checked line and for links pinned to `82dce9c` (proves both checks work).
- [ ] **Step 3:** `gh run list --repo chowxingshao/flutter-bedrock --branch main --limit 5 --json databaseId,headSha,conclusion,createdAt,url,workflowName > <scratch>/ci.txt`, then `gh run view <id> --repo chowxingshao/flutter-bedrock --json jobs` for the newest run at or before `<sha>`, appending job names and conclusions. Expected: a run whose job list includes the iOS build and the integration job, with conclusions.

No commit: nothing in the vault changed.

### Write and review pattern (Tasks 2–8)

For each note in the task:

1. Read the design's line for the note, the current note, and the repo guide(s) it cites (`docs/*.md`, `docs/rules/*.md`) at `<sha>`.
2. List the old note's factual claims; mark each kept, changed or removed after reading the code.
3. Rewrite the note from the code. Keep its H1, frontmatter `created:`, role and `Related:` line (add new neighbours, including the new notes). Add the Last-checked line. Re-pin every source link to `<sha>`.
4. Run the checker on the batch. Expected: `OK <n> notes`.
5. Review: a fresh reader checks every claim and every `ENABLE_` default against the code and Task 2's flag table, and the claim list from step 2. Fix, re-run the checker.
6. Commit: `git add` the batch's notes by name; message `Refresh flutter-bedrock notes to <sha>: <note names>` with the `Co-Authored-By` trailer.

### Task 2: Architecture and flags

**Files:** Modify `flutter-bedrock - Architecture.md`, `flutter-bedrock - Optional Capabilities.md`

**Interfaces:**
- Produces: `[[flutter-bedrock - Optional Capabilities#Flags]]`, a table with one row per `ENABLE_*` flag and related setting in `Env`: flag, default in `.env.dev`, `.env.staging`, `.env.prod`, what it turns on, owning note (link). Later notes link here instead of restating defaults.
- Produces: the four new note names, used as links by every later task: `flutter-bedrock - Offline and Local Database`, `flutter-bedrock - Resilience and Connectivity`, `flutter-bedrock - App Gates and Product Services`, `flutter-bedrock - Deep Links and Notifications`.

- [ ] **Step 1:** Build the flag table from `lib/core/config/env.dart` and the three `.env` files at `<sha>`. Expected: every `ENABLE_*` key in `env.dart` appears once, and every row has three defaults.
- [ ] **Step 2:** Write Architecture (native flavors and `default-flavor`, unknown flavor throws, bootstrap and composition including `composeAuth` and `composeDatabase`, `lib/app/database/`, provider failures logged) and Optional Capabilities (the `## Flags` table, then per-capability seams that have no other home: biometrics, media, push setup) per the pattern.
- [ ] **Step 3:** Checker and review per the pattern; commit.

### Task 3: Network, resilience and auth

**Files:** Modify `flutter-bedrock - Networking and API Codegen.md`, `flutter-bedrock - Auth and Security.md`; Create `flutter-bedrock - Resilience and Connectivity.md`

**Interfaces:**
- Consumes: Task 2's flag table and note names.
- Produces: `[[flutter-bedrock - Networking and API Codegen#Interceptors]]`, the single statement of interceptor order as `buildDio` installs it; Auth and Resilience link to it.

- [ ] **Step 1:** Read `dio_client.dart` and the interceptors directory; write the interceptor order with the file each comes from.
- [ ] **Step 2:** Write the three notes per the design: Networking (order, `buildDio(bridge:)`, `skipAuth`, `skipRefresh`, regenerated client with `/auth/refresh`); Resilience (connectivity, grace period, reachability, offline banner, `RetryInterceptor` methods, statuses, attempts and backoff, refresh of lists on reconnect, how a pin failure is not retried); Auth and Security (refresh and replay rules, which failures keep or end the session, generations, offline cold start, session-expired return path, session-end hooks, privacy screen per platform, certificate pinning with pin count and expiry).
- [ ] **Step 3:** Checker and review per the pattern, plus: the retry, refresh and pinning statements in all three notes agree. Commit.

### Task 4: Errors, logging and the local database

**Files:** Modify `flutter-bedrock - Errors Logging and Persistence.md`; Create `flutter-bedrock - Offline and Local Database.md`

- [ ] **Step 1:** Write Offline and Local Database per the design (database location and composition, migrations and snapshots and tests, `ReadCache`, `FreshnessPolicy` values, `Cached`/`CachedPage`, Items behaviour, saved-data banner, session-end wipe and interrupted-wipe recovery, backup guidance, encryption at rest documented only; generator modes link to Tooling).
- [ ] **Step 2:** Rewrite Errors Logging and Persistence: first line says the database moved to the new note; `Redactor`, `LogTransport`s, `ENABLE_CRASH_REPORTING`, `AppBuildErrorView`, `AppLogger` signature, secure storage keys including the refresh token, preferences.
- [ ] **Step 3:** Checker and review per the pattern; commit.

### Task 5: Routing, deep links and app services

**Files:** Modify `flutter-bedrock - State and Routing.md`; Create `flutter-bedrock - Deep Links and Notifications.md`, `flutter-bedrock - App Gates and Product Services.md`

- [ ] **Step 1:** Write State and Routing (`PagedListController`, `UrlQueryCodec`, route-policy table fields, routed detail, `bedrockRedirect(Uri, sessionExpired:)`), with deep-link detail moved out by link.
- [ ] **Step 2:** Write Deep Links and Notifications (scheme, App Links host from `tool/native_contract.json`, Universal Links opt-in, not-found page, path normalisation, `popOrGoHome`, notification tap routing, push init after first frame, cold-start taps, ignored-link logging).
- [ ] **Step 3:** Write App Gates and Product Services (version-policy endpoint and gates, maintenance and mid-session 503, offline policy cache, store URLs; analytics, remote config, in-app review with their settings; Settings dev switches in mock mode).
- [ ] **Step 4:** Checker and review per the pattern; commit.

### Task 6: What users see

**Files:** Modify `flutter-bedrock - Example Feature and Mocks.md`, `flutter-bedrock - Forms and Validation.md`, `flutter-bedrock - Design System.md`, `flutter-bedrock - UI Rulebook and Catalog.md`, `flutter-bedrock - Localization and Formatting.md`

- [ ] **Step 1:** Write the five notes per the design's lines. Example Feature lists every mock-backend route at `<sha>` (read the mock backend's route table, do not copy the changelog).
- [ ] **Step 2:** Checker and review per the pattern, plus: the story count and the list of catalog families match `lib/catalog/stories/` at `<sha>`. Commit.

### Task 7: Tooling, testing and delivery

**Files:** Modify `flutter-bedrock - Tooling and Generators.md`, `flutter-bedrock - Testing.md`, `flutter-bedrock - CI and Native Delivery.md`

**Interfaces:**
- Consumes: `<scratch>/ci.txt` from Task 1.

- [ ] **Step 1:** List workflows and jobs from `.github/workflows/*.yml` at `<sha>`, the integration flows in `integration_test/`, and the `tool/*.dart` guards. These lists, not the changelog, are the source for counts.
- [ ] **Step 2:** Write the three notes per the design. Every claim about what CI proves (iOS build, emulator flows) cites the run from `ci.txt` by URL and date; with no such run, say "unverified at `<sha>`".
- [ ] **Step 3:** Checker and review per the pattern; commit.

### Task 8: Adoption and gaps

**Files:** Modify `flutter-bedrock - Starting a New Project.md`, `flutter-bedrock - Decisions and Source Gaps.md`

**Interfaces:**
- Consumes: every note written in Tasks 2–7 (for links in the upgrade list); `<scratch>/ci.txt`.

- [ ] **Step 1:** Re-walk Starting a New Project against `docs/starting-a-project.md` and the code. Add `### Upgrading a copy taken before December 2026` under its "Keep the product current" section: the "Breaking for custom code" items from `CHANGELOG.md` between `82dce9c` and `<sha>`, grouped by area, each linking the topic note.
- [ ] **Step 2:** Re-check every gap in Decisions and Source Gaps (currently six): mark each fixed, changed or open, with a pinned link or CI run as evidence. Add the roadmap decisions (inclusion rule, opt-in by default, Linux as golden reference) and any new gaps the earlier tasks recorded.
- [ ] **Step 3:** Checker and review per the pattern; commit.

### Task 9: Index, links in, consistency and close-out

**Files:** Modify `flutter-bedrock.md`, this plan and its design (status and Outcome); check `react-bedrock.md`, `modulith-backend.md`, `despatch-mobile - Architecture.md`

- [ ] **Step 1:** Rewrite the index per the design: overview table (snapshot `<sha>`, commit count since first commit, tags, platforms, SDK pin), notes list with the four new notes in the right groups, stack table, "What may surprise a new consumer", rules re-checked against `CLAUDE.md` and `docs/rules/`, one line naming the debug drawer and motion library as planned, a `### 2026-12-09` progress-log entry (including any reusable lessons noted as candidates for [[Flutter]] resource notes, not written), Next actions re-checked. The index gets the Last-checked line too, and its overview-table snapshot row says the same sha.
- [ ] **Step 2:** Consistency: `grep -rn` the folder for `main_prod|main_dev|-t lib/main|route_guards|Podfile|CocoaPods|catalog_examples|lib/core/storage/app_database|does not implement 401`. Expected: no hits except in the upgrade list or progress log. Grep for `debug drawer|motion library|Universal Links|encryption at rest` and check each is marked planned, opt-in or documented-only. Grep for `interceptor` and check each mention agrees with Networking's `#Interceptors`.
- [ ] **Step 3:** Read each sentence in the three outside notes that describes flutter-bedrock; fix only what `<sha>` contradicts.
- [ ] **Step 4:** Run the checker on all 21 notes. Expected: `OK 21 notes`. Every `WARN` is a deliberate link to a note not yet written.
- [ ] **Step 5:** Set this plan and the design to `status: done`, add an Outcome section to each (pinned sha, notes changed and added, anything deferred). Commit, then push.

## Outcome

Done 2026-12-10 at template commit `d2c2187` (2026-12-08), which was still the tip of `main`.

- All 17 existing notes refreshed and four added: [[flutter-bedrock - Offline and Local Database]], [[flutter-bedrock - Resilience and Connectivity]], [[flutter-bedrock - App Gates and Product Services]], [[flutter-bedrock - Deep Links and Notifications]]. Every note carries a Last-checked line and source links pinned to `d2c2187`; the note checker passes on all 21.
- CI evidence came from the public GitHub API (`gh` is not installed): iOS compiles only on pull-request runs (PR #16 run, the test merge), never on `main` pushes; the release workflow has no run on record.
- Gap re-check in [[flutter-bedrock - Decisions and Source Gaps]]: old gaps 2 and 3 fixed, 5 changed, 1, 4 and 6 still open; new gaps added (screen golden count drift in `docs/testing.md`, `verify_generators` time drift, no release run, prod artifacts on `main` cannot start with a blank URL, stale comments).
- Each batch passed a task review against the code; the final whole-set review was skipped at the owner's request.
- Left as known small wording issues (recorded by task reviewers, not fixed): token-refresh "unrecognised failure" row (Auth), reachability probe trigger wording (Networking), "every feature uses the network" (Offline), escaped backticks around `API_MODE` and consent default wording (App Gates), 404/405 and `/auth/*` ordering (Example Feature), iOS cleanup step under `always()` (CI), two inferred adoption steps and a missing job URL (Starting a New Project, Decisions), "no notes for them" (index).

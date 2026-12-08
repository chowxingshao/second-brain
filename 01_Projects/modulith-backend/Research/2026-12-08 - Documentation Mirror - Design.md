---
created: 2026-12-08
tags: [modulith-backend, design, vault]
status: approved
---

# modulith-backend documentation mirror - design

Design for bringing [[modulith-backend]] into the vault the way [[Cloud Verification]] is: the repo's docs mirrored word for word by a script, with one hand-written project note on top.

## Intent

The vault is Chow's one place for every project. modulith-backend documents itself thoroughly in its repo, and the vault's hand-written notes from 2026-11-17 (`bd686ef`) are already 62 commits behind (`14c32da`, 2026-12-07). A mirror refreshed by script cannot drift the way hand-copied notes did. This is the same reasoning as the Cloud Verification redesign ([[2026-12-08 - Documentation Redesign - Design]]), and Chow asked for the same result.

## Goals

- Every repo doc listed under "What is mirrored" lives in the vault word for word, refreshed by one command.
- One sync script serves both projects. Cloud Verification's output stays byte-for-byte the same.
- The hand-written project note explains what modulith-backend is and indexes the mirrored notes.

## Non-goals

- No code review and no "possible issues" list this time; the notes describe the docs, not a fresh read of the code.
- Specs, plans, the generated code index and the blueprint are not mirrored (same rule as Cloud Verification since 2026-12-08: decisions live in the ADRs, the design history stays on GitHub).
- No scheduled or automatic sync. It runs by hand, like Cloud Verification's.

## Anti-goals

- The sync must never overwrite or delete a hand-written note.
- A secret in a doc must never reach the vault. Loosening the secret check to let this repo through must not let real secrets through. The one loosened name rule (below) covers decision-record titles only.
- Notes must not record local checkout paths (vault rule: reference source by Git URL only).
- Cloud Verification must not change as a side effect.

## Approaches

| Approach | Trade-off |
| --- | --- |
| **One shared script (picked by Chow)** | One copy of link handling, fence and table rules, secret checks, safety stops and tests; the four fixes made on 2026-12-08 apply to both projects. Costs a rework of a working script, guarded by its 50 tests and by a Cloud Verification sync that must report `unchanged 43`. |
| A separate copy (`sync_modulith_docs.py`) | Fastest, and Cloud Verification cannot be affected. Every later fix has to be made twice. |
| Hand-written notes | Rejected: Chow wants the docs word for word, and hand-written notes are what drifted. |

## The repo

- GitHub: https://github.com/jackyjiale-oss/modulith-backend. Docs live on `main` (no branch caveat, unlike Cloud Verification).
- A `dotnet new` template for a modular-monolith ASP.NET Core 10 backend. Modules: Auth, Notifications, Audit, Sample, Files.
- Docs contain template-engine markers such as `<!--#if (files)-->` ... `<!--#endif-->` (ADR 0035). They are HTML comments, mirrored as they are; Obsidian hides them in reading view.

## What is mirrored

75 notes. Names follow the vault rule `<repo> - <Topic>` for general notes and `<repo> <Kind> - <Topic>` for families, as `<repo> Module - <Name>` already does.

| Repo file | Note name | Folder | Count |
| --- | --- | --- | --- |
| `docs/architecture/overview.md` | `modulith-backend - Architecture` | project folder | 1 |
| `docs/services/api.md` | `modulith-backend - API Service` | project folder | 1 |
| `docs/coding-conventions.md`, `api-compatibility.md`, `social-login-setup.md`, `releasing.md`, `repository-management.md` | `modulith-backend - <Title>` | project folder | 5 |
| `docs/building-blocks/<x>.md` | `modulith-backend Building Block - <Title>` | project folder | 5 |
| `docs/modules/<x>.md` (not `_template.md`) | `modulith-backend Module - <Title>` | `Modules/` | 5 |
| `docs/deployment/README.md` | `modulith-backend - Deployment` | project folder | 1 |
| `docs/deployment/<x>.md` | `modulith-backend Deployment - <Title>` | project folder | 4 |
| `docs/runbooks/<x>.md` (not `README.md`) | `modulith-backend Runbook - <Title>` | project folder | 6 |
| `docs/adr/<nnnn>-<slug>.md` | `modulith-backend ADR <nnnn> - <Title>` | `Decisions/` | 45 |
| `CHANGELOG.md` | `modulith-backend - Changelog` | project folder | 1 |
| `CONTRIBUTING.md` | `modulith-backend - Contributing` | project folder | 1 |

Folders: `Decisions/` (45 notes) and `Modules/` (the vault's existing convention for repo modules). Runbooks (6), deployment (5) and building blocks (5) stay flat under the 7-note subfolder rule. Unlike Cloud Verification, modulith-backend is a single-repo project, so the repo folder is the project folder: `01_Projects/modulith-backend/`.

Not mirrored; links to them become GitHub URLs pinned to the doc's last commit, as today:

- `docs/superpowers/` (specs, plans, the generated index)
- `BACKEND_TEMPLATE_BLUEPRINT.md` and `docs/blueprint-review.md`
- `README.md`, `CLAUDE.md`, `SECURITY.md`, `docs/README.md`, `docs/runbooks/README.md`, `docs/modules/_template.md`
- `build/template-content/CHANGELOG.md`, `templates/modulith-module/docs/modules/ModuleName.md` (template payload, not docs)

## The shared script

- **Name and command.** Rename `.scripts/sync_cloudverification_docs.py` to `.scripts/sync_repo_docs.py`, with the project as the first argument:
  - `python3 .scripts/sync_repo_docs.py cloud-verification --api <checkout> --web <checkout>`
  - `python3 .scripts/sync_repo_docs.py modulith-backend --repo <checkout>`
  The tests move with it (`.scripts/tests/test_sync_repo_docs.py`).
- **Per-project settings** replace today's `REPOS` dict and the hard-coded parts: the project folder under `01_Projects/`, the project tag written into each note's `tags` (`cloud-verification`, `modulith-backend`), and for each repo: its CLI key, its GitHub repo name, its folder inside the project (`cloudverification-api` / `cloudverification-web`; empty for modulith-backend), files to skip, and an ordered list of rules. A rule is a non-recursive glob, a name pattern and a subfolder. Cloud Verification's current behaviour (guides, rules, roadmaps, changelog) is expressed as rules.
- **Names.** Titles come from the file slug through `title_case` with an acronym table. modulith-backend needs more acronyms (for example SQL, EF, JWT, TOTP, MFA, SMS, IIS, HTTP, OpenAPI, SignalR, ETag). ADR names keep the 4-digit number and title the rest.
- **Safety stops stay as they are:** a wrong or swapped checkout (remote does not end in the configured repo name), a checkout with no docs, a hand-written note at a target name, a secret. Nothing is written when any stop fires.
- **Clean-up.** Removing stale mirrors and empty folders already works recursively within a repo's folder. For modulith-backend that folder is the whole project folder, so it touches only `status: mirror` notes and empty folders there.
- **Secret check tightened** for three false positives found in this repo's docs. Each fix needs a test, and the existing "real secret stops the sync" tests must still pass:
  - `password=…` (an ellipsis placeholder, `docs/building-blocks/platform-redis.md`) is not a secret, like `<…>` and `{…}` today.
  - `$password = Read-Host -AsSecureString` (a PowerShell variable assigned from a command, `docs/deployment/iis.md`, `docs/runbooks/restore-backup.md`) is not a secret.
  - A `-----BEGIN PRIVATE KEY-----` header mentioned in prose (`docs/modules/auth.md`) is not a secret; a header followed by a base64 key body is.
- **Decision-record names may contain "secret" (Chow's decision, 2026-12-08).** Three ADRs have it in their titles: 0017 Outbox Secrets Protected with Data Protection, 0020 Secrets in Cross-Module Events, 0022 TOTP Secrets and Replay Protection. Two protections block them today: the sync's note-name check (`secret|api_key`) and the vault's `.gitignore` rule `*secret*`, which would keep the notes out of git even if written. The exemption is as narrow as possible:
  - The name check skips only notes made by the ADR rule (a flag on that rule, not a general switch). Every other note name is still checked, and the body check still runs on ADR notes.
  - `.gitignore` gets one negation line right after `*secret*`: `!01_Projects/modulith-backend/Decisions/modulith-backend ADR *.md`. `git check-ignore` must show the three ADR notes as tracked and any other `*secret*` path as still ignored.
  - CLAUDE.md's Version control rule gains the exception: files with `secret` or `api_key` in the name are git-ignored, except modulith-backend's mirrored decision records in `01_Projects/modulith-backend/Decisions/`.

## Hand-written notes

- **Rewrite `modulith-backend.md`** (today the setup wizard's empty stub) as the project note, in the shape of [[Cloud Verification]]: what it is and who uses it ([[react-bedrock]] and [[flutter-bedrock]] pair with it), stack, how to create a project from the template and run it, the sync command, an index of the mirrored notes by family, links to the blueprint and specs on GitHub, a progress log entry recording this decision and why, and Next Actions.
- **Delete the five notes from 2026-11-17**: Architecture, Data and Persistence, Docker and Deployment, Module - Audit, Module - Notifications. They describe things the mirrors cover, hold no findings of their own (checked 2026-12-08), and three of them sit at names the mirrors need (Architecture, Module - Audit, Module - Notifications), which would otherwise stop the sync.
- **Inbound links.** [[Backend - Database Indexes]] links to `modulith-backend Module - Audit`, which the mirror recreates under the same name. [[react-bedrock]] and [[flutter-bedrock]] link to [[modulith-backend]], which stays. Links to the never-written notes (Testing, Decisions, and others) disappear with the deleted notes.

## Other updates

- `.scripts/README.md`: one section for the shared script, both commands, what each project mirrors.
- [[Cloud Verification]]: the sync command in its note changes to the new script name.
- `CLAUDE.md` "Tools and scripts": add the sync command (this is Claude's call; the list there names the vault's scripts). "Version control": the decision-record exception above (Chow's decision).
- `.gitignore`: the one negation line above.

## Verification

- Tests pass, including new ones for the per-project rules, modulith-backend names (one per family, plus acronym cases), the three secret cases, and the name check (an ADR note with "secret" passes; any other note with "secret" in its name still stops the sync).
- `git check-ignore` tracks the three ADR notes and still ignores a test path such as `00_Inbox/my-secret.md`.
- Cloud Verification sync against `origin/development` and `origin/rebuild` reports `unchanged 43`.
- modulith-backend first sync adds 75 notes and stops on nothing; a second run reports `unchanged 75`.
- Every wikilink in the new and changed notes resolves.

## Left to the builder

- The exact acronym list and any per-file title overrides; review all 75 note names once before the first real sync and list them in the plan.
- How the per-project settings are structured in code, as long as Cloud Verification's output is unchanged.
- Whether `doc_commit` and `repo_info` need changes for a single-repo project (they should not).
- Commit order, as long as each commit leaves the tests passing and the vault's links resolving.

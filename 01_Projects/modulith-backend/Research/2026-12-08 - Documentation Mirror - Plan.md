---
created: 2026-12-08
tags: [modulith-backend, plan, vault]
status: active
---

# modulith-backend documentation mirror - implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One sync script mirrors both Cloud Verification and modulith-backend docs into the vault; modulith-backend gets 75 mirrored notes and a real project note.

**Architecture:** `.scripts/sync_cloudverification_docs.py` becomes `.scripts/sync_repo_docs.py`, driven by a `PROJECTS` table of `Project` → `Repo` → `Rule` settings instead of the hard-coded `REPOS` dict. Cloud Verification is re-expressed as rules and must produce byte-identical notes. modulith-backend is added as a second project.

**Tech Stack:** Python 3.9, standard library only (Node is not installed). `unittest`.

**Spec:** [[2026-12-08 - Documentation Mirror - Design]] (`01_Projects/modulith-backend/Research/2026-12-08 - Documentation Mirror - Design.md`)

## Global Constraints

- Python 3.9, stdlib only; type hints from `typing` (`Dict`, `List`, `Optional`, `Tuple`).
- Cloud Verification's mirrors must not change: its sync reports `added 0, changed 0, removed 0, unchanged 43`.
- Nothing is written when any safety stop fires (wrong or swapped checkout, no docs, hand-written note at a target name, secret).
- No local checkout path is written into any note (vault rule). Commands in notes use `<path to …>` placeholders.
- The only loosened name rule: notes made by the ADR rule may contain "secret". `.gitignore` gets exactly one line after `*secret*`: `!01_Projects/modulith-backend/Decisions/modulith-backend ADR *.md`.
- Commit after each task (vault rule). Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Do not push; auto mode blocks it, and Chow pushes.
- Checkouts for verification: detached worktrees in the scratchpad, never moving a user branch. Cloud Verification docs: `origin/development` (API), `origin/rebuild` (web). modulith-backend: `origin/main` of the local clone (it is on `main`, equal to `origin/main`); a detached worktree is still used.

## Review Focus

1. **Rule order.** `docs/deployment/README.md` must hit the fixed-title "Deployment" rule, not `docs/deployment/*.md`; `docs/*.md` must not swallow files in subfolders. Test: `test_deployment_readme_is_deployment` and `test_guides_glob_is_not_recursive` (Task 3).
2. **The name exemption leaking.** A non-ADR note with "secret" in its name must still stop the sync, in either project. Test: `test_secret_word_only_allowed_for_adr_rule` (Task 2).
3. **Clean-up in a single-repo project.** The project folder is the repo folder, so the stale-mirror sweep runs over `Research/` and the hand-written project note too. Only `status: mirror` files may go. Test: `test_single_repo_cleanup_keeps_hand_written_notes` (Task 3).
4. **Duplicate tag.** modulith-backend's project tag equals its repo name; the note must carry `tags: [modulith-backend, mirror]`, not the name twice. Test: `test_tags_not_repeated_for_single_repo_project` (Task 3).
5. **A real PEM key or real password next to the new exceptions.** `$password = "Hunter22!"` (a literal, not a command) and a header followed by base64 must still stop. Tests in Task 2.

---

### Task 1: Shared script with Cloud Verification as rules

**Files:**
- Rename: `.scripts/sync_cloudverification_docs.py` → `.scripts/sync_repo_docs.py` (`git mv`)
- Rename: `.scripts/tests/test_sync_cloudverification_docs.py` → `.scripts/tests/test_sync_repo_docs.py` (`git mv`)
- Modify: `.scripts/README.md` (the "Cloud Verification docs sync" section), `01_Projects/Cloud Verification/Cloud Verification.md` (its sync command)

**Interfaces:**
- Produces, in `sync_repo_docs.py`:

```python
@dataclass(frozen=True)
class Rule:
    glob: str                      # repo-relative, non-recursive (same matching as today's _match)
    name: str                      # format string: {repo}, {title}, {number}
    subdir: str = ""               # folder under the repo folder
    title: Optional[str] = None    # fixed title instead of one from the slug
    strip_suffix: str = ""         # removed from the stem first, e.g. "-roadmap"
    numbered: bool = False         # stem "NNNN-slug": {number} = "NNNN", title from "slug"
    secret_word_ok: bool = False   # name check skipped (Task 2 uses it)

@dataclass(frozen=True)
class Repo:
    key: str                       # CLI flag name: "api", "web", "repo"
    name: str                      # GitHub repo name and note prefix
    folder: str                    # folder inside the project folder; "" = the project folder itself
    rules: Tuple[Rule, ...]        # first match wins
    skip: Tuple[str, ...] = ()

@dataclass(frozen=True)
class Project:
    key: str                       # CLI positional: "cloud-verification", "modulith-backend"
    folder: str                    # under 01_Projects/
    tag: str
    repos: Tuple[Repo, ...]

PROJECTS: Dict[str, Project]
def repo_config(project_key: str, repo_key: str) -> Repo
def rule_for(repo: Repo, rel_path: str) -> Optional[Rule]
def note_for(repo: Repo, rel_path: str) -> Optional[Tuple[str, str]]       # (note name, subdir)
def list_sources(repo: Repo, checkout: Path) -> List[str]                  # files any rule matches, minus skip
LinkContext(repo: Repo, source_path: str, blob_base: str, headings: Dict[str, Dict[str, str]], warnings: List[str])
def render_note(project: Project, repo: Repo, rel_path: str, body: str, info: RepoInfo, created: str, synced: str) -> str
def sync(project: Project, checkouts: Dict[str, Path], infos: Dict[str, RepoInfo], project_dir: Path, today: str) -> SyncResult
def main(argv: List[str]) -> int   # sync_repo_docs.py <project> --<repo key> <checkout> ...
```

Cloud Verification as rules (order as listed; `{repo}` is the repo name):

| Repo key / name / folder | Rules |
| --- | --- |
| `api` / `cloudverification-api` / `cloudverification-api` | `CHANGELOG.md` → `{repo} - {title}`, title `Changelog`; `Docs/superpowers/*.md` → `{repo} Roadmap - {title}`, strip `-roadmap`; `Docs/*.md` → `{repo} - {title}`. Skip `Docs/README.md` |
| `web` / `cloudverification-web` / `cloudverification-web` | `CHANGELOG.md` as above; `docs/superpowers/*.md` as above; `docs/rules/*.md` → `{repo} - Rules - {title}`; `docs/*.md` → `{repo} - {title}`. Skip `docs/README.md` |

Project: key `cloud-verification`, folder `Cloud Verification`, tag `cloud-verification`.

- [ ] **Step 1: Rename both files with `git mv`, then point the tests at the new API.** Replace `from sync_cloudverification_docs import …` with `from sync_repo_docs import …`, add `API = repo_config("cloud-verification", "api")`, `WEB = repo_config("cloud-verification", "web")`, and change every `note_for("api", …)` / `list_sources("api", …)` / `LinkContext("api", …)` / `"web"` call to pass `API` / `WEB`. `SyncTests` and `ReviewFixTests` call `sync(PROJECTS["cloud-verification"], {"api": …}, …)`. Add:

```python
def test_repo_config_finds_both_cloud_verification_repos(self):
    self.assertEqual(API.name, "cloudverification-api")
    self.assertEqual(WEB.folder, "cloudverification-web")

def test_cli_takes_project_then_repo_flags(self):
    # main() with a missing --web exits through argparse (SystemExit 2)
    with self.assertRaises(SystemExit):
        main(["cloud-verification", "--api", "x"])
```

- [ ] **Step 2: Run tests, expect import failures.** Run: `python3 -m unittest discover -s .scripts/tests` (from the vault root). Expected: `ImportError` / failures naming `repo_config`.

- [ ] **Step 3: Implement the dataclasses, `PROJECTS`, `repo_config`, `rule_for`, and port `note_for`, `list_sources`, `LinkContext`, `render_note`, `sync`, `main`.** `render_note` writes `tags: [{project.tag}, {repo.name}, mirror]`, dropping `{repo.name}` when it equals `project.tag`. `sync` writes to `project_dir / repo.folder / subdir / f"{name}.md"`; its clean-up sweeps `project_dir / repo.folder` (unchanged logic). The wrong-checkout and no-docs messages say `--{repo.key}`. `main` builds one argparse sub-parser per project with a required `--{repo.key}` per repo, and resolves `project_dir = vault / "01_Projects" / project.folder`. Update the module docstring's usage line.

- [ ] **Step 4: Run tests, expect pass.** Same command. Expected: `OK` (52 tests: the 50 old ones plus 2 new).

- [ ] **Step 5: Byte-identical check.** Create detached worktrees of `cloudverification-api` at `origin/development` and `cloudverification-web` at `origin/rebuild` in the scratchpad, then run `python3 .scripts/sync_repo_docs.py cloud-verification --api <api worktree> --web <web worktree>`. Expected last line: `added 0, changed 0, removed 0, unchanged 43`, and `git status --short` shows no change under `01_Projects/Cloud Verification/`. Remove the worktrees.

- [ ] **Step 6: Update the README section and the Cloud Verification note's command** to `python3 .scripts/sync_repo_docs.py cloud-verification --api <path to cloudverification-api> --web <path to cloudverification-web>`. Retitle the README section "Repo docs sync" and add the modulith-backend command line too (it works after Task 3).

- [ ] **Step 7: Commit.** `git add -A .scripts "01_Projects/Cloud Verification/Cloud Verification.md"` and commit "Turn the Cloud Verification docs sync into a shared repo docs sync".

---

### Task 2: Secret checks for modulith-backend's docs

**Files:**
- Modify: `.scripts/sync_repo_docs.py` (`SECRET_BODY`, `find_secrets`, the `find_secrets` call in `sync`)
- Test: `.scripts/tests/test_sync_repo_docs.py`

**Interfaces:**
- Consumes: `Rule.secret_word_ok`, `rule_for` (Task 1).
- Produces: `find_secrets(note_name: str, body: str, check_name: bool = True) -> List[str]`. `sync` passes `check_name=not rule.secret_word_ok`.

- [ ] **Step 1: Write the failing tests** (new class `ModulithSecretTests`):

```python
def test_ellipsis_placeholder_password_is_not_a_secret(self):
    self.assertEqual(find_secrets("n", "for example `localhost:6379,password=…,ssl=true`"), [])

def test_powershell_password_from_a_command_is_not_a_secret(self):
    self.assertEqual(find_secrets("n", "$password = Read-Host -AsSecureString"), [])

def test_powershell_password_literal_is_a_secret(self):
    self.assertTrue(find_secrets("n", '$password = "Hunter22!"'))

def test_private_key_header_in_prose_is_not_a_secret(self):
    self.assertEqual(find_secrets("n", "The output (`-----BEGIN PRIVATE KEY-----` ...) is the PEM"), [])

def test_private_key_with_body_is_a_secret(self):
    pem = "-----BEGIN PRIVATE KEY-----\nMIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQg" + "A" * 20 + "\n"
    self.assertTrue(find_secrets("n", pem))

def test_name_check_can_be_skipped(self):
    self.assertEqual(find_secrets("modulith-backend ADR 0020 - Secrets in Cross Module Events", "", check_name=False), [])

def test_secret_word_only_allowed_for_adr_rule(self):
    adr = Rule("docs/adr/*.md", "{repo} ADR {number} - {title}", subdir="Decisions", numbered=True, secret_word_ok=True)
    guide = Rule("docs/*.md", "{repo} - {title}")
    repo = Repo("repo", "demo", "", (adr, guide))
    project = Project("demo", "demo", "demo", (repo,))
    # fixture git checkout (origin = https://github.com/x/demo) holding docs/adr/0020-secrets-in-events.md:
    #   sync(project, ...) writes "demo ADR 0020 - Secrets in Events.md" under Decisions/ (no SyncError)
    # same checkout plus docs/secrets.md:
    #   sync(project, ...) raises SyncError whose message names "demo - Secrets"
```

Build the fixture checkout the way `SyncTests.setUp` does (temp dir, `git init`, `remote add origin`, one commit).

The existing `test_real_connection_string_password_is_a_secret`, `test_secret_stops_sync_before_writing` and `test_secret_message_does_not_quote_the_secret` must keep passing unchanged.

- [ ] **Step 2: Run tests, expect the new ones to fail.** `python3 -m unittest discover -s .scripts/tests`. Expected: failures in `ModulithSecretTests` only.

- [ ] **Step 3: Tighten `SECRET_BODY`.** Password pattern: not preceded by `$` or a word character, and the value's negative lookahead also rejects `…`, `...` and a PowerShell command start (`Read-Host`, `ConvertTo-SecureString`, `Get-`). Private-key pattern: the `-----BEGIN … PRIVATE KEY-----` header followed by a newline and a base64 line of at least 40 characters. `SECRET_KINDS` stays aligned with `SECRET_BODY`.

- [ ] **Step 4: Add `check_name` to `find_secrets`** and pass `check_name=not rule.secret_word_ok` from `sync`.

- [ ] **Step 5: Run tests, expect pass.** Expected: `OK`.

- [ ] **Step 6: Commit** "Let the docs sync pass modulith-backend's placeholder passwords and ADR titles".

---

### Task 3: modulith-backend as a second project

**Files:**
- Modify: `.scripts/sync_repo_docs.py` (`PROJECTS`, `ACRONYMS`, `SMALL`, `OVERRIDES`)
- Test: `.scripts/tests/test_sync_repo_docs.py`

**Interfaces:**
- Consumes: everything from Tasks 1 and 2.
- Produces: `PROJECTS["modulith-backend"]` with one repo: key `repo`, name `modulith-backend`, folder `""`. Project folder `modulith-backend`, tag `modulith-backend`.

Rules, in this order:

| Glob | Name | Extra |
| --- | --- | --- |
| `CHANGELOG.md` | `{repo} - {title}` | title `Changelog` |
| `CONTRIBUTING.md` | `{repo} - {title}` | title `Contributing` |
| `docs/architecture/overview.md` | `{repo} - {title}` | title `Architecture` |
| `docs/services/api.md` | `{repo} - {title}` | title `API Service` |
| `docs/deployment/README.md` | `{repo} - {title}` | title `Deployment` |
| `docs/deployment/*.md` | `{repo} Deployment - {title}` | |
| `docs/building-blocks/*.md` | `{repo} Building Block - {title}` | |
| `docs/modules/*.md` | `{repo} Module - {title}` | subdir `Modules` |
| `docs/runbooks/*.md` | `{repo} Runbook - {title}` | |
| `docs/adr/*.md` | `{repo} ADR {number} - {title}` | subdir `Decisions`, numbered, `secret_word_ok` |
| `docs/*.md` | `{repo} - {title}` | |

Skip: `docs/README.md`, `docs/runbooks/README.md`, `docs/modules/_template.md`, `docs/blueprint-review.md`.

Title additions (shared tables; Task 1's byte-identical check is re-run to prove Cloud Verification is unaffected):
- `ACRONYMS` add: `sql` SQL, `v1` v1, `guids` GUIDs, `ef` EF, `openapi` OpenAPI, `sqlclient` SqlClient, `opentelemetry` OpenTelemetry, `es256` ES256, `jwt` JWT, `signalr` SignalR, `totp` TOTP, `amr` AMR, `mfa` MFA, `http` HTTP, `etag` ETag, `sms` SMS, `ffmpeg` ffmpeg.
- `SMALL` add: `per`, `as`, `over`.
- `OVERRIDES` add: `phone-number-sign-in` → `Phone Number Sign-in`; `version-1-0-and-what-the-package-promises` → `Version 1.0 and What the Package Promises`.

- [ ] **Step 1: Write the failing tests** (new class `ModulithNamesTests`, `M = repo_config("modulith-backend", "repo")`):

```python
def test_adr_name_and_folder(self):
    self.assertEqual(note_for(M, "docs/adr/0004-sql-server-ordered-sequential-guids.md"),
                     ("modulith-backend ADR 0004 - SQL Server Ordered Sequential GUIDs", "Decisions"))

def test_adr_acronyms_and_overrides(self):
    self.assertEqual(note_for(M, "docs/adr/0015-es256-jwt-with-configured-signing-keys.md")[0],
                     "modulith-backend ADR 0015 - ES256 JWT with Configured Signing Keys")
    self.assertEqual(note_for(M, "docs/adr/0043-version-1-0-and-what-the-package-promises.md")[0],
                     "modulith-backend ADR 0043 - Version 1.0 and What the Package Promises")
    self.assertEqual(note_for(M, "docs/adr/0041-phone-number-sign-in.md")[0],
                     "modulith-backend ADR 0041 - Phone Number Sign-in")

def test_module_in_modules_folder(self):
    self.assertEqual(note_for(M, "docs/modules/auth.md"), ("modulith-backend Module - Auth", "Modules"))

def test_fixed_titles(self):
    self.assertEqual(note_for(M, "docs/architecture/overview.md")[0], "modulith-backend - Architecture")
    self.assertEqual(note_for(M, "docs/services/api.md")[0], "modulith-backend - API Service")
    self.assertEqual(note_for(M, "CONTRIBUTING.md")[0], "modulith-backend - Contributing")

def test_deployment_readme_is_deployment(self):
    self.assertEqual(note_for(M, "docs/deployment/README.md"), ("modulith-backend - Deployment", ""))
    self.assertEqual(note_for(M, "docs/deployment/iis.md")[0], "modulith-backend Deployment - IIS")

def test_families(self):
    self.assertEqual(note_for(M, "docs/building-blocks/shared-kernel.md")[0], "modulith-backend Building Block - Shared Kernel")
    self.assertEqual(note_for(M, "docs/runbooks/lost-mfa-device.md")[0], "modulith-backend Runbook - Lost MFA Device")
    self.assertEqual(note_for(M, "docs/coding-conventions.md")[0], "modulith-backend - Coding Conventions")

def test_skipped(self):
    for p in ("docs/README.md", "docs/runbooks/README.md", "docs/modules/_template.md", "docs/blueprint-review.md",
              "README.md", "CLAUDE.md", "BACKEND_TEMPLATE_BLUEPRINT.md", "docs/superpowers/specs/x-design.md"):
        self.assertIsNone(note_for(M, p), p)

def test_guides_glob_is_not_recursive(self):
    self.assertIsNone(note_for(M, "docs/superpowers/index/MAP.md"))

def test_tags_not_repeated_for_single_repo_project(self):
    note = render_note(PROJECTS["modulith-backend"], M, "docs/releasing.md", "# x\n", INFO, "2026-12-08", "2026-12-08")
    self.assertIn("tags: [modulith-backend, mirror]\n", note)

def test_single_repo_cleanup_keeps_hand_written_notes(self):
    # temp project dir holding: modulith-backend.md (status: active), Research/plan.md (status: active),
    # Decisions/old ADR.md (status: mirror, no longer in the checkout). After sync of a fixture checkout
    # with one doc: the old mirror is gone, both hand-written notes remain, Research/ remains.
```

- [ ] **Step 2: Run tests, expect failures** (`KeyError: 'modulith-backend'`).

- [ ] **Step 3: Add the project, rules, acronyms, small words and overrides** as tabled above. In the numbered branch of name building, the `{title}` comes from `title_case` of the slug after `NNNN-`, so `OVERRIDES` keys are that slug.

- [ ] **Step 4: Run tests, expect pass.**

- [ ] **Step 5: Re-run the Cloud Verification byte-identical check** (Task 1 Step 5). Expected: `unchanged 43`.

- [ ] **Step 6: Preview all 75 names.** In a scratchpad worktree of modulith-backend at `origin/main`, print `note_for` for every `list_sources` result. Expected: 75 names; read each once for a bad title and add an `OVERRIDES` entry (with a test) for any that reads wrong.

- [ ] **Step 7: Commit** "Add modulith-backend to the repo docs sync".

---

### Task 4: First modulith-backend sync

**Files:**
- Modify: `.gitignore` (one line after `*secret*`), `CLAUDE.md` ("Version control" rule; "Tools and scripts" list)
- Delete: `01_Projects/modulith-backend/modulith-backend - Architecture.md`, `… - Data and Persistence.md`, `… - Docker and Deployment.md`, `Modules/modulith-backend Module - Audit.md`, `Modules/modulith-backend Module - Notifications.md`
- Create (by the sync): 75 notes under `01_Projects/modulith-backend/`

- [ ] **Step 1: Add the ignore exception.** Insert `!01_Projects/modulith-backend/Decisions/modulith-backend ADR *.md` on the line after `*secret*`. Check: `git check-ignore -v --no-index "01_Projects/modulith-backend/Decisions/modulith-backend ADR 0017 - Outbox Secrets Protected with Data Protection.md"` exits 1 (not ignored), and `git check-ignore --no-index 00_Inbox/my-secret.md` prints the path (ignored).

- [ ] **Step 2: Update CLAUDE.md.** Version control bullet becomes: "Never commit API keys or passwords. `.env`, `.mcp.json` and files with `secret` or `api_key` in the name are git-ignored, except modulith-backend's mirrored decision records in `01_Projects/modulith-backend/Decisions/` (titles only; the sync still scans their text)." Tools and scripts: add `python3 .scripts/sync_repo_docs.py <project> …   # Mirror a project's repo docs (cloud-verification, modulith-backend); see .scripts/README.md`.

- [ ] **Step 3: Delete the five old notes** with `git rm`.

- [ ] **Step 4: First sync.** Detached scratchpad worktree of the modulith-backend clone at `origin/main`; run `python3 .scripts/sync_repo_docs.py modulith-backend --repo <worktree>`. Expected: `added 75, changed 0, removed 0, unchanged 0`, no "sync stopped". Note any warnings for the project note's Next Actions.

- [ ] **Step 5: Second sync.** Same command. Expected: `added 0, changed 0, removed 0, unchanged 75`.

- [ ] **Step 6: Git sees all 75.** `git status --short 01_Projects/modulith-backend | grep -c '^??'` counts the new files, and `git add -A 01_Projects/modulith-backend && git diff --cached --name-only | grep -c 'Decisions/.*ADR'` prints `45` (the three "Secrets" ADRs included).

- [ ] **Step 7: Commit** "Mirror the modulith-backend docs into the vault" with `.gitignore`, `CLAUDE.md`, the deletions and the 75 notes. Remove the worktree.

---

### Task 5: The modulith-backend project note

**Files:**
- Modify: `01_Projects/modulith-backend/modulith-backend.md` (rewrite the stub), `01_Projects/modulith-backend/Research/2026-12-08 - Documentation Mirror - Design.md` (status `done`), this plan (status `done`)

- [ ] **Step 1: Rewrite `modulith-backend.md`** in the shape of [[Cloud Verification]], from the mirrored notes (README is not mirrored; read it from the repo for "what it is" and "how to run"). Frontmatter `created: 2026-11-11`, `updated`, `status: active`, `tags: [project, modulith-backend, backend, dotnet]`. Sections: Project Overview (repository URL, what it is: a `dotnet new` template for a modular-monolith ASP.NET Core 10 backend; modules Auth, Notifications, Audit, Sample, Files; pairs with [[react-bedrock]] and [[flutter-bedrock]]), Notes in this project (the mirror rule and the sync command with placeholders; an index by family linking every mirrored note: start-here guides, building blocks, modules, deployment, runbooks, decision records 0001-0045, changelog and contributing), Not mirrored (blueprint, blueprint review, specs and plans as GitHub links at `14c32da`), Progress Log (2026-12-08 entry: mirrored word for word through the shared script; **why**: one place, cannot drift; old hand-written notes from 2026-11-17 removed as 62 commits stale; the decision-record exemption and why), Open Questions, Next Actions (re-run the sync after repo docs change; any warnings from Task 4).

- [ ] **Step 2: Link check.** Every `[[…]]` in `modulith-backend.md` and in the 75 mirrors resolves to a note, and every `#heading` part to a heading (use the same check as on 2026-12-08: headings compared with backticks and asterisks removed). Expected: none broken except headings the sync itself warned about.

- [ ] **Step 3: Full test run and both syncs.** `python3 -m unittest discover -s .scripts/tests` → `OK`; Cloud Verification sync → `unchanged 43`; modulith-backend sync → `unchanged 75`.

- [ ] **Step 4: Mark the design and this plan `status: done`, commit** "Write the modulith-backend project note". Report to Chow: the pushes waiting (`git push origin main`), any sync warnings, and the five calls listed in the design.

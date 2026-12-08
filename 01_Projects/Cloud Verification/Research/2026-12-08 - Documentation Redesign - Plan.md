---
created: 2026-12-08
tags: [cloud-verification, plan, vault]
status: done
---

# Cloud Verification Documentation Redesign Implementation Plan

> [!note] Changed later on 2026-12-08
> Design specs are no longer mirrored, and the web's `Specs/` folder is gone; the roadmaps stay. See the [[Cloud Verification#Progress Log|progress log]].

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Cloud Verification notes with word-for-word mirrors of both repos' docs, kept fresh by a sync script, plus hand-written hub notes.

**Architecture:** One stdlib-only Python module, `.scripts/sync_cloudverification_docs.py`, maps each repo doc to a vault note name, rewrites its links into wikilinks or GitHub URLs, adds frontmatter and a banner, and writes, skips or deletes notes. Hand-written notes (project, decisions, one per repo) are written by hand against the mirrored notes. Links from other projects are repointed last.

**Tech Stack:** Python 3.9 (no third-party packages, no 3.10+ syntax), `unittest`, git, Obsidian-flavoured Markdown.

**Spec:** [[2026-12-08 - Documentation Redesign - Design]] (same folder). Read it first.

## Global Constraints

- Vault root is the repo root of this vault. All paths below are relative to it.
- Project folder: `01_Projects/Cloud Verification/`. Repo folders: `cloudverification-api/`, `cloudverification-web/`; web specs in `cloudverification-web/Specs/`.
- Git URLs: `https://github.com/greenstem-web/cloudverification-api`, `https://github.com/greenstem-web/cloudverification-web`.
- Never write a local checkout path into a note, the script's config or a commit. The script takes paths as arguments.
- No note name may contain `secret` or `api_key` (case-insensitive): `.gitignore` would drop it silently.
- Mirrored notes are word for word except links. Hand-written notes never present the project as living on a branch.
- Hand-written notes follow the vault's writing style (`CLAUDE.md`): direct statements, short paragraphs, lists, frontmatter with `created`, `tags`, `status`.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. After each commit, `git push`.

## Source checkouts

The script reads two checkouts, referred to below as `<api-checkout>` and `<web-checkout>`. Use read-only, detached worktrees so nobody's working branch moves:

```bash
git -C <local clone of cloudverification-api> fetch origin
git -C <local clone of cloudverification-api> worktree add --detach <scratch>/api origin/development
git -C <local clone of cloudverification-web> fetch origin
git -C <local clone of cloudverification-web> worktree add --detach <scratch>/web origin/rebuild
```

Clone from the Git URLs if no local clone exists. Remove the worktrees in Task 8.

## Review Focus

- A link inside a fenced code block or inline code span (docs show `[x](y)` in code samples) must come through untouched. Test in Task 2.
- A wikilink alias inside a Markdown table row must be written `\|`, or the table breaks. Many links in `api-reference.md` and the docs indexes sit in tables. Test in Task 2.
- An anchor that matches no heading in the target doc must still produce a working link (to the note, no anchor) and a printed warning, not a crash. Test in Task 2.
- Re-running the sync on an unchanged checkout the next day must not rewrite any note just because `synced` would differ. Test in Task 3.
- A hand-written or old note sitting at a mirror's target name must stop the sync, never be overwritten. Test in Task 3.

---

### Task 1: Doc-to-note mapping

**Files:**
- Create: `.scripts/sync_cloudverification_docs.py`
- Create: `.scripts/tests/test_sync_cloudverification_docs.py`
- Add to the commit: the design doc and this plan

**Interfaces:**
- Produces:
  - `REPOS: dict` — config per repo key `"api"` / `"web"`: `name` (`"cloudverification-api"`), `guides` (list of glob patterns relative to repo root), `rules_glob` (web only), `specs_glob`, `roadmaps_glob`, `changelog` (`"CHANGELOG.md"`), `specs_subdir` (`None` for api, `"Specs"` for web), `skip` (paths never mirrored).
  - `title_case(slug: str) -> str`
  - `note_for(repo_key: str, rel_path: str) -> Optional[Tuple[str, str]]` — returns `(note_name, subdir)` where `subdir` is `""` or `"Specs"`, or `None` if the file is not mirrored.
  - `list_sources(repo_key: str, checkout: Path) -> List[str]` — repo-relative POSIX paths of every mirrored file, sorted.

Mapping (from the spec):

| Repo | Source | Note name | Subdir |
| --- | --- | --- | --- |
| api | `Docs/*.md` except `Docs/README.md` | `cloudverification-api - <Title>` | |
| api | `Docs/superpowers/specs/*.md` | `cloudverification-api Spec - <YYYY-MM-DD> <Title>` | |
| api | `Docs/superpowers/*.md` | `cloudverification-api Roadmap - <Title>` (strip a trailing `-roadmap`) | |
| api | `CHANGELOG.md` | `cloudverification-api - Changelog` | |
| web | `docs/*.md` | `cloudverification-web - <Title>` | |
| web | `docs/rules/*.md` | `cloudverification-web - Rules - <Title>` | |
| web | `docs/superpowers/specs/*.md` | `cloudverification-web Spec - <YYYY-MM-DD> <Title>` | `Specs` |
| web | `docs/superpowers/*.md` | `cloudverification-web Roadmap - <Title>` | `Specs` |
| web | `CHANGELOG.md` | `cloudverification-web - Changelog` | |

Everything else (`superpowers/plans/**`, READMEs, `CLAUDE.md`, code) returns `None`.

Spec titles: drop the date prefix, a leading `<repo>-`, and a trailing `-design`.

`title_case` rules: split on `-`; words in `ACRONYMS = {"api": "API", "iis": "IIS", "pwa": "PWA", "i18n": "i18n", "id": "ID", "github": "GitHub"}` use the mapped form; words in `SMALL = {"a", "an", "and", "the", "of", "to", "from", "for", "in", "on", "by", "with"}` stay lowercase unless first; everything else capitalised. `OVERRIDES = {"deployment-iis": "IIS Deployment"}`, keyed by the slug, is checked before title-casing.

- [ ] **Step 1: Write the failing tests**

```python
class NoteForTests(unittest.TestCase):
    def test_api_guide(self):
        self.assertEqual(note_for("api", "Docs/error-handling-and-logging.md"),
                         ("cloudverification-api - Error Handling and Logging", ""))
    def test_api_reference_acronym(self):
        self.assertEqual(note_for("api", "Docs/api-reference.md")[0], "cloudverification-api - API Reference")
    def test_docs_index_skipped(self):
        self.assertIsNone(note_for("api", "Docs/README.md"))
    def test_plans_skipped(self):
        self.assertIsNone(note_for("web", "docs/superpowers/plans/2026-11-25-app-shell.md"))
    def test_readme_and_claude_skipped(self):
        self.assertIsNone(note_for("web", "README.md"))
        self.assertIsNone(note_for("api", "CLAUDE.md"))
    def test_api_spec(self):
        self.assertEqual(note_for("api", "Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md"),
                         ("cloudverification-api Spec - 2026-12-02 Server Settings from GitHub", ""))
    def test_api_roadmaps(self):
        self.assertEqual(note_for("api", "Docs/superpowers/login-load-roadmap.md")[0], "cloudverification-api Roadmap - Login Load")
        self.assertEqual(note_for("api", "Docs/superpowers/server-setup-check.md")[0], "cloudverification-api Roadmap - Server Setup Check")
    def test_web_spec_strips_repo_name(self):
        self.assertEqual(note_for("web", "docs/superpowers/specs/2026-11-18-cloudverification-web-rebuild-design.md"),
                         ("cloudverification-web Spec - 2026-11-18 Rebuild", "Specs"))
    def test_web_spec_id(self):
        self.assertEqual(note_for("web", "docs/superpowers/specs/2026-11-27-staff-id-and-no-forced-password-change-design.md")[0],
                         "cloudverification-web Spec - 2026-11-27 Staff ID and No Forced Password Change")
    def test_web_roadmap_in_specs(self):
        self.assertEqual(note_for("web", "docs/superpowers/polish-roadmap.md"), ("cloudverification-web Roadmap - Polish", "Specs"))
    def test_web_rules(self):
        self.assertEqual(note_for("web", "docs/rules/icons.md")[0], "cloudverification-web - Rules - Icons")
    def test_overrides_and_acronyms(self):
        self.assertEqual(note_for("web", "docs/deployment-iis.md")[0], "cloudverification-web - IIS Deployment")
        self.assertEqual(note_for("web", "docs/pwa-and-push.md")[0], "cloudverification-web - PWA and Push")
        self.assertEqual(note_for("web", "docs/i18n.md")[0], "cloudverification-web - i18n")
        self.assertEqual(note_for("web", "docs/starting-a-new-project.md")[0], "cloudverification-web - Starting a New Project")
    def test_changelog(self):
        self.assertEqual(note_for("api", "CHANGELOG.md"), ("cloudverification-api - Changelog", ""))
```

Plus `ListSourcesTests.test_counts_against_fixture`: build a temp dir with `Docs/a.md`, `Docs/README.md`, `Docs/superpowers/x-roadmap.md`, `Docs/superpowers/specs/2026-01-01-y-design.md`, `Docs/superpowers/plans/2026-01-01-y.md`, `CHANGELOG.md`, `README.md`; assert `list_sources("api", tmp)` equals the four mirrored paths, sorted. The test file adds `.scripts/` to `sys.path` before importing.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest discover -s .scripts/tests -v`
Expected: FAIL / ERROR — `ModuleNotFoundError: No module named 'sync_cloudverification_docs'`

- [ ] **Step 3: Implement `REPOS`, `title_case`, `note_for`, `list_sources`**

Glob with `Path.glob` per pattern; non-recursive (`Docs/*.md` must not pick up `Docs/superpowers/*.md`).

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest discover -s .scripts/tests -v`
Expected: all PASS

- [ ] **Step 5: Against the real checkouts, print the mapping and check counts**

Run: `python3 -c "import sys; sys.path.insert(0,'.scripts'); import sync_cloudverification_docs as s; from pathlib import Path; [print(k, len(s.list_sources(k, Path(p)))) for k,p in (('api','<api-checkout>'),('web','<web-checkout>'))]"`
Expected: `api 17` (13 guides + 1 spec + 2 roadmaps + changelog), `web 41` (21 guides + 4 rules + 14 specs + 1 roadmap + changelog). No printed name contains `secret` or `api_key`.

- [ ] **Step 6: Commit**

```bash
git add .scripts/sync_cloudverification_docs.py .scripts/tests/test_sync_cloudverification_docs.py "01_Projects/Cloud Verification/Research/"
git commit -m "Add Cloud Verification docs redesign spec, plan and doc-to-note mapping"
git push
```

---

### Task 2: Link rewriting

**Files:**
- Modify: `.scripts/sync_cloudverification_docs.py`
- Modify: `.scripts/tests/test_sync_cloudverification_docs.py`

**Interfaces:**
- Consumes: `note_for` (Task 1).
- Produces:
  - `github_slug(heading_text: str) -> str` — GitHub's anchor for one heading (no duplicate suffix).
  - `heading_index(markdown: str) -> Dict[str, str]` — slug (with GitHub's `-1`, `-2` duplicate suffixes) → Obsidian heading reference, ignoring `#` lines inside fenced code.
  - `obsidian_heading(heading_text: str) -> str` — heading text with `` ` ``, `*`, `_` emphasis markers and link markup removed, and `# | ^ [ ] :` replaced by a space, spaces collapsed.
  - `@dataclass LinkContext`: `repo_key: str`, `source_path: str`, `blob_base: str` (`https://github.com/greenstem-web/<repo>/blob/<commit>`), `headings: Dict[str, Dict[str, str]]` (repo-relative path → `heading_index`), `warnings: List[str]`.
  - `rewrite_links(markdown: str, ctx: LinkContext) -> str`

Rules for each inline link `[text](target)` outside fenced blocks (```` ``` ```` or `~~~`) and outside inline code spans:

| Target | Output |
| --- | --- |
| `http://`, `https://`, `mailto:` | unchanged |
| `#anchor` only | `[[#<heading>\|text]]` (same note) |
| Relative path resolving (POSIX, from the source file's folder) to a mirrored file | `[[<note name>\|text]]`, or `[[<note name>#<heading>\|text]]` when an anchor is given and found |
| Anchor given but not found in the target | link without the anchor; append a warning `"<source>: no heading for #<anchor> in <target>"` |
| Relative path to anything not mirrored (including `../` paths, folders, code files) | `[text](<blob_base>/<resolved path>[#anchor])` |
| Relative path that escapes the repo root | unchanged, with a warning |

Write `\|` instead of `|` for the alias when the line, stripped, starts with `|`. If the link text equals the note name, drop the alias.

- [ ] **Step 1: Write the failing tests**

```python
def ctx(source="Docs/architecture.md", repo="api", headings=None):
    return LinkContext(repo, source, "https://github.com/greenstem-web/cloudverification-api/blob/abc123",
                       headings or {"Docs/authentication.md": heading_index("## `AuthenticationMiddleware`\n## Web sessions\n")}, [])

class SlugTests(unittest.TestCase):
    def test_github_slug_strips_code_and_punctuation(self):
        self.assertEqual(github_slug("Staff login `POST /api/web/auth/staff/login` (`[EnableRateLimiting]`)"),
                         "staff-login-post-apiwebauthstafflogin-enableratelimiting")
    def test_duplicate_headings_get_suffix(self):
        idx = heading_index("## Notes\n## Notes\n")
        self.assertIn("notes", idx); self.assertIn("notes-1", idx)
    def test_headings_in_code_fences_ignored(self):
        self.assertEqual(heading_index("```\n# not a heading\n```\n"), {})

class RewriteTests(unittest.TestCase):
    def test_doc_link_with_anchor(self):
        self.assertEqual(rewrite_links("See [auth](authentication.md#authenticationmiddleware).", ctx()),
                         "See [[cloudverification-api - Authentication#AuthenticationMiddleware|auth]].")
    def test_alias_dropped_when_same_as_name(self):
        self.assertEqual(rewrite_links("[cloudverification-api - Authentication](authentication.md)", ctx()),
                         "[[cloudverification-api - Authentication]]")
    def test_table_row_escapes_pipe(self):
        self.assertEqual(rewrite_links("| [auth](authentication.md) | x |", ctx()),
                         "| [[cloudverification-api - Authentication\\|auth]] | x |")
    def test_missing_anchor_warns(self):
        c = ctx()
        self.assertEqual(rewrite_links("[a](authentication.md#nope)", c), "[[cloudverification-api - Authentication|a]]")
        self.assertEqual(len(c.warnings), 1)
    def test_unmirrored_file_goes_to_github(self):
        self.assertEqual(rewrite_links("[readme](../README.md)", ctx()),
                         "[readme](https://github.com/greenstem-web/cloudverification-api/blob/abc123/README.md)")
    def test_plan_goes_to_github(self):
        self.assertEqual(rewrite_links("[p](superpowers/plans/2026-12-02-x.md)", ctx()),
                         "[p](https://github.com/greenstem-web/cloudverification-api/blob/abc123/Docs/superpowers/plans/2026-12-02-x.md)")
    def test_external_unchanged(self):
        s = "[iis](https://www.iis.net/downloads/microsoft/url-rewrite)"
        self.assertEqual(rewrite_links(s, ctx()), s)
    def test_code_untouched(self):
        s = "```md\n[a](authentication.md)\n```\nand `[b](authentication.md)`"
        self.assertEqual(rewrite_links(s, ctx()), s)
    def test_same_note_anchor(self):
        c = ctx(source="Docs/authentication.md")
        self.assertEqual(rewrite_links("[up](#web-sessions)", c), "[[#Web sessions|up]]")
    def test_web_rules_link_from_guide(self):
        c = LinkContext("web", "docs/forms.md", "https://github.com/greenstem-web/cloudverification-web/blob/def456", {"docs/rules/forms.md": {}}, [])
        self.assertEqual(rewrite_links("[rules](rules/forms.md)", c), "[[cloudverification-web - Rules - Forms|rules]]")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest discover -s .scripts/tests -v`
Expected: Task 1 tests PASS; new tests ERROR with `ImportError` / `NameError` for `LinkContext`, `rewrite_links`, `github_slug`, `heading_index`.

- [ ] **Step 3: Implement `github_slug`, `obsidian_heading`, `heading_index`, `LinkContext`, `rewrite_links`**

`github_slug`: render to plain text first (drop backticks and emphasis markers, `[x](y)` → `x`), lowercase, keep only `\w`, space and `-` (`re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)`), spaces → `-`. Process line by line, tracking fence state; within a line, split on backtick runs so code spans are skipped.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest discover -s .scripts/tests -v`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add .scripts/sync_cloudverification_docs.py .scripts/tests/test_sync_cloudverification_docs.py
git commit -m "Rewrite Cloud Verification doc links into wikilinks and GitHub URLs"
git push
```

---

### Task 3: Rendering, sync and the command line

**Files:**
- Modify: `.scripts/sync_cloudverification_docs.py`
- Modify: `.scripts/tests/test_sync_cloudverification_docs.py`
- Modify: `.scripts/README.md` (add a "Cloud Verification docs sync" section: what it does, the command, "edit the repo, not the mirrored notes")

**Interfaces:**
- Consumes: Tasks 1-2.
- Produces:
  - `@dataclass RepoInfo`: `url: str` (no `.git`, `git@github.com:` normalised to `https://github.com/`), `commit: str` (full SHA).
  - `repo_info(checkout: Path) -> RepoInfo` — `git -C <checkout> remote get-url origin` and `rev-parse HEAD`.
  - `render_note(repo_key: str, rel_path: str, body: str, info: RepoInfo, created: str, synced: str) -> str`
  - `find_secrets(note_name: str, body: str) -> List[str]` — reasons, empty if clean.
  - `@dataclass SyncResult`: `added`, `changed`, `removed`, `unchanged`: `List[str]` (vault-relative note paths); `warnings: List[str]`.
  - `sync(checkouts: Dict[str, Path], infos: Dict[str, RepoInfo], project_dir: Path, today: str) -> SyncResult` — raises `SyncError` (a new `Exception` subclass) before writing anything if any secret is found or any target note exists without `status: mirror`.
  - `main(argv: List[str]) -> int` — `--api`, `--web` (both required). Prints each added/changed/removed path, the warnings, and a summary line `added A, changed C, removed R, unchanged U`. Warns (does not fail) when `git -C <checkout> branch -r --contains HEAD` is empty: the blob URLs would 404.

`render_note` output, exactly:

```
---
created: <created>
synced: <synced>
tags: [cloud-verification, <repo name>, mirror]
status: mirror
source: <url>/blob/<commit>/<rel_path>
---

> [!info] Mirrored from [<rel_path>](<url>/blob/<commit>/<rel_path>) at `<commit[:7]>`. Edit the repo, not this note; the next sync overwrites it. Back to [[<repo name>]].

<body with links rewritten>
```

`find_secrets` patterns: name matches `(?i)secret|api_key`; body matches `(?i)(?:password|pwd)\s*=\s*(?!<|\{|\$)[^;\s"'<>]{3,}`, `-----BEGIN [A-Z ]*PRIVATE KEY-----`, `AIza[0-9A-Za-z_\-]{35}`.

`sync` behaviour:
- Build `headings` for every mirrored file of the repo first, then render each note.
- Existing note with `status: mirror`: keep its `created`; compare the new note with the old one ignoring the `synced:` line. Equal → `unchanged`, file not written. Different → write with `synced: today`, `changed`.
- No existing note → `created = synced = today`, `added`.
- After writing: in `<project_dir>/<repo name>/` and its `Specs/`, delete every `.md` with `status: mirror` in its frontmatter that was not produced this run → `removed`. Notes without `status: mirror` are never deleted.
- Create `Specs/` only when a note goes there.

- [ ] **Step 1: Write the failing tests**

Fixture helper: a temp checkout with `Docs/authentication.md` (`# Authentication\n## Web sessions\nSee [arch](architecture.md).\n`), `Docs/architecture.md` (`# Architecture\n`), `CHANGELOG.md`; a temp project dir; `INFO = RepoInfo("https://github.com/greenstem-web/cloudverification-api", "abc1234def")`. Only the `"api"` checkout is passed.

```python
class SyncTests(unittest.TestCase):
    def test_first_sync_adds_notes(self):
        r = sync({"api": co}, {"api": INFO}, proj, "2026-12-08")
        self.assertEqual(len(r.added), 3)
        text = (proj / "cloudverification-api" / "cloudverification-api - Authentication.md").read_text()
        self.assertTrue(text.startswith("---\ncreated: 2026-12-08\nsynced: 2026-12-08\n"))
        self.assertIn("status: mirror", text)
        self.assertIn("source: https://github.com/greenstem-web/cloudverification-api/blob/abc1234def/Docs/authentication.md", text)
        self.assertIn("at `abc1234`.", text)
        self.assertIn("[[cloudverification-api - Architecture|arch]]", text)
    def test_resync_next_day_unchanged_writes_nothing(self):
        sync({"api": co}, {"api": INFO}, proj, "2026-12-08")
        before = note.read_text()
        r = sync({"api": co}, {"api": INFO}, proj, "2026-12-09")
        self.assertEqual(r.changed, []); self.assertEqual(len(r.unchanged), 3)
        self.assertEqual(note.read_text(), before)
    def test_changed_source_keeps_created_bumps_synced(self):
        sync(..., "2026-12-08"); edit Docs/authentication.md; r = sync(..., "2026-12-09")
        self.assertEqual(len(r.changed), 1)
        text = note.read_text()
        self.assertIn("created: 2026-12-08", text); self.assertIn("synced: 2026-12-09", text)
    def test_removed_source_deletes_mirror_only(self):
        sync(...); delete Docs/architecture.md
        hand = proj / "cloudverification-api" / "cloudverification-api.md"; hand.write_text("---\nstatus: active\n---\n# hub\n")
        r = sync(...)
        self.assertEqual(len(r.removed), 1)
        self.assertFalse((proj / "cloudverification-api" / "cloudverification-api - Architecture.md").exists())
        self.assertTrue(hand.exists())
    def test_refuses_to_overwrite_hand_written_note(self):
        (proj / "cloudverification-api").mkdir(parents=True)
        old = proj / "cloudverification-api" / "cloudverification-api - Architecture.md"
        old.write_text("---\nstatus: active\n---\nold\n")
        with self.assertRaises(SyncError): sync(...)
        self.assertEqual(old.read_text(), "---\nstatus: active\n---\nold\n")
        self.assertFalse((proj / "cloudverification-api" / "cloudverification-api - Authentication.md").exists())
    def test_secret_stops_sync_before_writing(self):
        write "Server=x;Password=hunter22;" into Docs/architecture.md
        with self.assertRaises(SyncError): sync(...)
        self.assertFalse((proj / "cloudverification-api").exists())
    def test_placeholder_password_is_not_a_secret(self):
        self.assertEqual(find_secrets("n", "Password=<your password>;"), [])
    def test_secret_in_name(self):
        self.assertTrue(find_secrets("cloudverification-api - Secrets", ""))

class RepoInfoTests(unittest.TestCase):
    def test_normalises_url(self):
        # git init a temp repo, set origin to git@github.com:greenstem-web/x.git, commit once
        self.assertEqual(repo_info(tmp).url, "https://github.com/greenstem-web/x")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest discover -s .scripts/tests -v`
Expected: Tasks 1-2 PASS; new tests ERROR on missing `sync`, `RepoInfo`, `SyncError`, `find_secrets`, `repo_info`.

- [ ] **Step 3: Implement `RepoInfo`, `repo_info`, `render_note`, `find_secrets`, `SyncError`, `SyncResult`, `sync`, `main`, and the `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))` guard**

`main` derives `project_dir` as `<vault root>/01_Projects/Cloud Verification`, vault root being the script file's parent's parent; `today` is `date.today().isoformat()`. Frontmatter is read with a small line parser (first block between `---` lines), not YAML.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest discover -s .scripts/tests -v`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add .scripts/sync_cloudverification_docs.py .scripts/tests/test_sync_cloudverification_docs.py .scripts/README.md
git commit -m "Add Cloud Verification docs sync command"
git push
```

---

### Task 4: Remove the old notes and run the first sync

**Files:**
- Delete: `01_Projects/Cloud Verification/cloudverification-admin/` (whole folder)
- Delete: in `01_Projects/Cloud Verification/cloudverification-api/`: `cloudverification-api - Architecture.md`, `- Data Model.md`, `- API Reference.md`, `- Auth and Access Control.md`, `- Configuration and Running.md`, `- Mobile Login Flow.md`, `- Supporting Services.md`
- Create: the 58 mirrored notes (17 api, 41 web)

Keep `cloudverification-api.md` and `cloudverification-web.md`; Tasks 5-6 rewrite them. The old API note's issue list is needed in Task 5: it stays readable at vault commit `b1df336`.

- [ ] **Step 1: Delete the old notes**

```bash
git rm -r "01_Projects/Cloud Verification/cloudverification-admin"
git rm "01_Projects/Cloud Verification/cloudverification-api/cloudverification-api - "{Architecture,"Data Model","API Reference","Auth and Access Control","Configuration and Running","Mobile Login Flow","Supporting Services"}.md
```

- [ ] **Step 2: Run the sync**

Run: `python3 .scripts/sync_cloudverification_docs.py --api <api-checkout> --web <web-checkout>`
Expected: `added 58, changed 0, removed 0, unchanged 0`. Read every warning. A warning for an anchor is acceptable only if the target doc really has no such heading; a slug bug is fixed in the script (with a test) before going on.

- [ ] **Step 3: Run it again**

Run: same command
Expected: `added 0, changed 0, removed 0, unchanged 58`

- [ ] **Step 4: Check the output**

- `git status --porcelain --ignored "01_Projects/Cloud Verification" | grep '^!!'` prints nothing.
- `grep -rL "status: mirror" "01_Projects/Cloud Verification/cloudverification-web/Specs"` prints nothing.
- `grep -rnE "/Users/|/private/tmp|<scratch>" "01_Projects/Cloud Verification" --include=*.md | grep -v "/Research/"` prints nothing (inspect any hit; a checkout path must never reach a note).
- Open three notes (`cloudverification-api - API Reference`, `cloudverification-web - Auth`, `cloudverification-web Spec - 2026-11-18 Rebuild`) and confirm tables render, wikilinks point at existing notes, and code blocks are untouched.

- [ ] **Step 5: Commit**

```bash
git add -A "01_Projects/Cloud Verification"
git commit -m "Mirror cloudverification-api and cloudverification-web docs into the vault"
git push
```

---

### Task 5: Hand-written `cloudverification-api` note, with the issue recheck

**Files:**
- Modify (rewrite): `01_Projects/Cloud Verification/cloudverification-api/cloudverification-api.md`

**Interfaces:**
- Consumes: the mirrored `cloudverification-api - *` notes (Task 4); the old note at `git show b1df336:"01_Projects/Cloud Verification/cloudverification-api/cloudverification-api.md"`; the code in `<api-checkout>`.

Frontmatter: `created: 2026-11-13` (keep), `tags: [cloud-verification, cloudverification-api, dotnet, backend]`, `status: active`.

Sections, in order:
1. One-paragraph summary; `Related:` line (`[[Cloud Verification]] · [[cloudverification-web]] · [[Cloud Verification - Decisions]] · [[Backend]]`); `**Repository**:` Git URL; "Last checked against source: 2026-12-08, commit `<short sha>`."
2. **What it does** — the licensing model (company → subscriptions → users and devices), multi-tenant login against each company's own database, live access re-check on every request.
3. **Stack** table — runtime, data (EF Core with migrations), auth, logging (Serilog), push, email, tests. Read versions from `CloudVerification.Api.csproj`.
4. **Who calls it** table — caller, route prefix, from `README.md`: warehouse apps and Despatch (`/api/mobile/auth`), salesman app (`/api/salesmanApp/auth`), web portal (`/api/web/auth`), Despatch backend as key caller, Despatch and Warehouse pushes (`POST /api/Notification/send`).
5. **Run it** — the README's steps in three lines, and the `dotnet ef database update` warning; for how deploys work, link `[[cloudverification-api - Deployment]]` (no branch names here).
6. **Notes** — every mirrored API note as a wikilink with a one-line description, grouped: Start here (Getting Started, Repo Layout, Contributing), How it works (Architecture, Data Model, Authentication, Services, Notifications, Error Handling and Logging), Reference (API Reference, Configuration), Running it (Testing, Deployment), History and plans (Changelog, the Spec, both Roadmaps).
7. **Possible issues** — for each of the 19 issues from 2026-11-13, check the code and record one of:
   - still open: keep it, numbered, with today's evidence (file and what it does);
   - fixed in the code: one line saying what fixed it (cite the doc note or file).
   Issues 1-3 (committed secrets): whatever the code now does, state that values pushed before stay in git history and need rotating, and add the open question "Have the secrets committed before 2026-12 been rotated, and has production moved to GitHub-held settings?"
8. **Open questions** — the six from 2026-11-13, each answered from the new docs or carried forward.
9. **History** — first commit 2025-10-03; renamed from `Mobile_Cloud_Verification` to `CloudVerification.Api`; the web portal rebuild replaced the separate admin portal (link [[Cloud Verification - Decisions]]).

- [ ] **Step 1: Recheck each issue against `<api-checkout>` and note the verdicts**
- [ ] **Step 2: Write the note**
- [ ] **Step 3: Verify**

Run: `grep -nE "\b(development|rebuild) branch|on (the )?\`?(development|rebuild)\`?" "01_Projects/Cloud Verification/cloudverification-api/cloudverification-api.md"`
Expected: no output. Every `[[cloudverification-api - …]]` in the note names an existing file (check with `ls`).

- [ ] **Step 4: Commit**

```bash
git add "01_Projects/Cloud Verification/cloudverification-api/cloudverification-api.md"
git commit -m "Rewrite the cloudverification-api note for the rebuilt API"
git push
```

---

### Task 6: Hand-written `cloudverification-web` note

**Files:**
- Modify (rewrite): `01_Projects/Cloud Verification/cloudverification-web/cloudverification-web.md`

**Interfaces:**
- Consumes: the mirrored `cloudverification-web - *` notes and specs (Task 4); `<web-checkout>/README.md`, `<web-checkout>/src/` routes.

Frontmatter: `created: 2026-11-13` (keep), `tags: [cloud-verification, cloudverification-web, react, frontend]`, `status: active`.

Sections, in order:
1. Summary: one portal for Greenstem staff (admin portal, `/admin/*`) and company accounts (company portal, `/company/*`); staff can view as a company. `Related:` (`[[Cloud Verification]] · [[cloudverification-api]] · [[react-bedrock]] · [[Cloud Verification - Decisions]] · [[Frontend]]`); repository URL; "Last checked against source: 2026-12-08, commit `<short sha>`."
2. **Stack** — built on [[react-bedrock]] at commit `e765447`: React 19, Vite, TypeScript, pnpm, TanStack Query, Zustand, React Hook Form + Zod, shadcn/Radix, Tailwind v4, MSW mocks, PWA; Orval API codegen from `openapi/`. Confirm against `package.json`.
3. **Screens** — admin portal (Clients: Companies, Subscriptions, Devices, Users; Platform: Applications, Staff, Database validation; Monitoring: Audit log, Mobile sessions, Notification history) and company portal (Subscriptions, Devices, Users, Notification history, Company profile), plus shared (sign-in pages, forgot password, Settings, bell and push, tab workspace). Check each against the routes in `src/`; list only what exists.
4. **Run it** — `pnpm install`, `pnpm dev` (mocks on), the real-API command, and the checks, from the README.
5. **Notes** — every mirrored web note as a wikilink with a one-line description, grouped: Project-specific (Auth, Workspace, List Screens, PWA and Push, IIS Deployment, Design System), From the template (the remaining guides and the four Rules notes), History and plans (Changelog, Roadmap - Polish, and the 14 specs with dates).
6. **History** — replaced the two Create React App portals (the old company portal in this repo and the separate `cloudverification-admin` repo, now archived); the rebuild spec is [2026-11-18 Rebuild spec](https://github.com/greenstem-web/cloudverification-web/blob/3c1c4df6d658fa8db52f4c274d5a0694c70fad19/docs/superpowers/specs/2026-11-18-cloudverification-web-rebuild-design.md).

- [ ] **Step 1: Read the routes in `<web-checkout>/src/` and `package.json`; list the screens and versions**
- [ ] **Step 2: Write the note**
- [ ] **Step 3: Verify** — same branch-wording grep as Task 5 on this note: no output. Every wikilink names an existing file.
- [ ] **Step 4: Commit**

```bash
git add "01_Projects/Cloud Verification/cloudverification-web/cloudverification-web.md"
git commit -m "Write the cloudverification-web note for the combined portal"
git push
```

---

### Task 7: Project note and decisions note

**Files:**
- Modify (rewrite): `01_Projects/Cloud Verification/Cloud Verification.md`
- Create: `01_Projects/Cloud Verification/Cloud Verification - Decisions.md`

**Interfaces:**
- Consumes: Tasks 4-6; every `* Spec - *` note; the template `06_Metadata/Templates/Project Template.md`.

**`Cloud Verification.md`** — keep `created: 2026-11-11`; `tags: [project, greenstem, cloud-verification, dotnet, react]`; `status: active`. Follow the project template's headings:
- Opening paragraph: what it is (central licensing and sign-in service for Greenstem's mobile apps and web portal) and its two parts.
- `Related:` keep `[[Work]] · [[Backend]] · [[Despatch Management]] · [[Warehouse Management]] · [[Cloud Verification Ecosystem]]`.
- Project Overview: started 2025-10-03; status active; the two repositories with Git URLs.
- Notes in this project: table of the two repo notes and the decisions note, one line each.
- Objectives and Success Criteria: keep the empty placeholders as they are.
- Context: the problem, the licensing model, the callers (same list as Task 5), the Despatch integration links (keep `[[despatch-api]]`, `[[Despatch Management - Cloud Verification Integration]]`).
- Key Resources: the two repo notes, [[Cloud Verification - Decisions]], [[cloudverification-api - Authentication]], [[cloudverification-web - Workspace]], [[Cloud Verification Ecosystem]].
- Progress Log: add on top `### 2026-12-08 - Rebuilt project re-documented` — two repos now; the admin and company portals merged into one react-bedrock app and the admin repo archived; the notes now mirror each repo's docs through `.scripts/sync_cloudverification_docs.py`, with hand-written notes on top; why (the repos carry full docs, the vault keeps all project knowledge in one place). Keep every older entry unchanged.
- Open Questions and Next Actions: carry forward what still applies; add the stale-statement list from Task 8 as next actions (Task 8 fills it in); drop "write the admin/web notes".

**`Cloud Verification - Decisions.md`** — `created: 2026-12-08`, `tags: [cloud-verification, decisions]`, `status: active`. One `##` entry per decision, newest first, each: date, the decision in one or two lines, the reason, and `Source: [[<spec note>]]`. Cover at least: the rebuild (one app on react-bedrock, tab workspace, cards/table lists, staff switch to company portal, bell and push, PWA, web refresh tokens, IIS static hosting — the decisions table in the rebuild spec), separate sign-ins, staff rules and invitations, staff ID and no forced password change, API cleanup and web auth, Despatch key caller login, server settings from GitHub. Group the UI specs (app shell, color tokens, form fields, hover and clickable items, motion, page header layout, sign-in page, shell layout) under one entry "Look and feel" with one line each.

- [ ] **Step 1: Write `Cloud Verification - Decisions.md` from the specs**
- [ ] **Step 2: Rewrite `Cloud Verification.md`**
- [ ] **Step 3: Verify** — branch-wording grep (Task 5) on both notes: no output; every wikilink to a Cloud Verification note names an existing file.
- [ ] **Step 4: Commit**

```bash
git add "01_Projects/Cloud Verification/Cloud Verification.md" "01_Projects/Cloud Verification/Cloud Verification - Decisions.md"
git commit -m "Rewrite the Cloud Verification project note and add its decisions note"
git push
```

---

### Task 8: Repoint links from other notes, final checks, clean up

**Files:**
- Modify: every note outside `01_Projects/Cloud Verification/` linking to a removed note. Today: `03_Resources/Full Stack/Cloud Verification Ecosystem - Login Handoffs.md`, `03_Resources/Computer Science/Computer Science - RSA-2048.md`, `01_Projects/Warehouse Management/warehouse-mobile/Features/warehouse-mobile Feature - Authentication.md`, `01_Projects/Warehouse Management/warehouse-api/warehouse-api - Authentication and Tenant Sessions.md`, `01_Projects/Warehouse Management/warehouse-api/Modules/warehouse-api Module - Stock Verification.md`, `01_Projects/Despatch Management/despatch-mobile/Features/despatch-mobile Feature - Auth.md`, `01_Projects/Despatch Management/despatch-api/despatch-api - Auth and Sessions.md`, `01_Projects/Despatch Management/Despatch Management - Maps and Route Planning.md`, `01_Projects/Despatch Management/Despatch Management - Cloud Verification Integration.md`
- Modify: `01_Projects/Cloud Verification/Cloud Verification.md` (stale list into Next Actions)

Mapping:

| Old link | New link |
| --- | --- |
| `[[cloudverification-api - Mobile Login Flow]]` | `[[cloudverification-api - Authentication]]`, plus `#<heading>` for the mobile sign-in section if one exists |
| `[[cloudverification-api - Auth and Access Control]]` (any anchor) | `[[cloudverification-api - Authentication]]` with the matching heading if one exists |
| `[[cloudverification-api - Supporting Services]]` | `[[cloudverification-api - Services]]` or `[[cloudverification-api - Notifications]]`, by what the sentence is about |
| `[[cloudverification-api - Configuration and Running]]` | `[[cloudverification-api - Configuration]]` |
| `[[cloudverification-admin]]` | `[[cloudverification-web]]` |

Change only the link target; keep the alias, or add the old name as alias if the sentence reads wrong otherwise. Do not rewrite surrounding text.

- [ ] **Step 1: Find every link into a removed note**

Run: `grep -rnE "\[\[(cloudverification-api - (Mobile Login Flow|Auth and Access Control|Supporting Services|Configuration and Running)|cloudverification-admin)" --include=*.md . | grep -v "/Research/"`
Expected: the hits in the files listed above (re-run to catch any new ones).

- [ ] **Step 2: Repoint each link per the mapping**

- [ ] **Step 3: Read the linking notes and the two other Ecosystem notes for statements the new docs contradict**

Look for: the admin app as a separate repo, `/api/website/auth/login` or `/api/staff/auth/login`, "no migrations", "no tests", "`.github/workflows/` is empty", "role `Company`/`Admin`" claims. Do not edit them. Add each as a Next Actions checkbox in `Cloud Verification.md`: `- [ ] Update [[<note>]]: says <claim>; now <fact> (see [[<mirrored note>]])`.

- [ ] **Step 4: Final checks**

- Re-run Step 1's grep: no output.
- Every `[[cloudverification-…]]` and `[[Cloud Verification…]]` link in the vault resolves:
  `grep -rhoE "\[\[(cloudverification-[^]|#\\]+|Cloud Verification[^]|#\\]*)" --include=*.md . | sed 's/^\[\[//' | sort -u | while read n; do [ -n "$(find . -name "$n.md" -not -path './.git/*' | head -1)" ] || echo "MISSING: $n"; done`
  Expected: no `MISSING` lines.
- `python3 .scripts/sync_cloudverification_docs.py --api <api-checkout> --web <web-checkout>` → `unchanged 58`.
- `python3 -m unittest discover -s .scripts/tests` → OK.
- `git status --porcelain --ignored | grep '^!!' | grep -i "cloud verification"` → no output.

- [ ] **Step 5: Mark the design and plan done and commit**

Set `status: done` in both Research notes.

```bash
git add -A
git commit -m "Repoint links to the new Cloud Verification notes and list stale statements"
git push
```

- [ ] **Step 6: Remove the scratch worktrees**

```bash
git -C <local clone of cloudverification-api> worktree remove <scratch>/api
git -C <local clone of cloudverification-web> worktree remove <scratch>/web
```

Expected: `git worktree list` in each clone shows only the main checkout.

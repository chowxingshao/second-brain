---
created: 2026-12-08
tags: [cloud-verification, design, vault]
status: done
---

# Cloud Verification documentation redesign - design

Design for rebuilding the [[Cloud Verification]] notes in this vault after the project's rebuild.

> [!note] Changed later on 2026-12-08
> Design specs are no longer mirrored, and the web's `Specs/` folder is gone; the roadmaps stay. See the [[Cloud Verification#Progress Log|progress log]].

## Intent

The vault is Chow's central record of every project, everything learned and dealt with. The Cloud Verification notes describe a project that no longer exists: three repos, an old API, no web notes. Both repos now carry thorough developer docs of their own. The vault should hold those docs in full, so all Cloud Verification knowledge sits in one organised place next to the other projects, and stay easy to refresh as the repos change.

## What changed in the project

- Two repos now, not three. `cloudverification-admin` is gone: the staff portal and the company portal were merged into `cloudverification-web`, rebuilt on [[react-bedrock]]. The admin repo is archived.
- `cloudverification-api` was renamed (`CloudVerification.Api`), gained EF migrations, an integration test project, Serilog logging, GitHub-driven deploys, a salesman-app sign-in, web sessions with refresh rotation, a web inbox and push, and a trusted Despatch key caller.
- API docs: `Docs/` (13 guides, an index, plus `Docs/superpowers/` with 1 spec, 1 plan, 2 roadmap documents) and a root `CHANGELOG.md`.
- Web docs: `docs/` (21 guides plus 4 under `docs/rules/`), `docs/superpowers/` (14 specs, 1 roadmap, ~30 plans) and a root `CHANGELOG.md`.

## Goals

- Every repo guide, spec, roadmap and changelog is in the vault as a note, word for word.
- A script refreshes those notes from the repos in one command.
- A small set of hand-written notes ties it together: what the project is, why it was rebuilt, what was decided, what is still wrong.
- Links from other projects' notes keep working.

## Non-goals

- Rewriting the repo docs in vault style.
- Copying the implementation plans (`superpowers/plans/`, ~80,000 lines of task-by-task steps).
- Copying `CLAUDE.md` (agent rules) or the repo READMEs (their content goes into the hand-written repo notes).
- Rewriting the [[Cloud Verification Ecosystem]] notes or the Despatch and Warehouse notes. Only their links are fixed.

## Anti-goals

- Hand edits inside mirrored notes. They would be lost on the next sync; Chow's own thinking goes in the hand-written notes.
- Framing the project as work in progress on a branch (`development`, `rebuild`) in the hand-written notes. They describe the rebuilt project as *the* project. Mirrored notes are exempt: they stay word for word, including the repo docs' own branch and deploy rules (decided 2026-12-08, my call). Where a hand-written note needs the deploy flow, such as the README's "pushing deploys preprod" warning, it links to [[cloudverification-api - Deployment]] instead of restating branch names.
- Recording local checkout paths in notes or in the script's committed config (vault rule: Git URLs only).
- Any secret value reaching the vault.

## Constraints

- Vault conventions in `CLAUDE.md`: multi-repo project folder with one subfolder per repo; repo notes named `<repo> - <Topic>`; shared notes named `<APP> - <Topic>`; frontmatter with `created`, `tags`, `status`; a subfolder only once there are 7 or more related notes; at most one extra level inside a repo folder.
- `.gitignore` ignores any file with `secret` or `api_key` in its name. No note name may contain those strings, or it silently never reaches GitHub.
- The source docs are read from the API's development line and the web's rebuild line. The script takes checkout paths as arguments, so it reads whatever is checked out.
- After editing notes: `git add`, `git commit`, `git push` (vault rule).

## Approaches

1. **Mirror only, scripted.** Copy each doc as a note; links become wikilinks; one command re-syncs. Faithful and cheap to keep current, but nothing explains the project as a whole.
2. **Rewrite everything in vault style.** Fits the vault's voice, but a large job, and with nothing tying the notes back to the repo they drift out of date again.
3. **Mirror plus hand-written hub notes. Chosen.** Approach 1 for the docs, plus a few notes written for the vault. Mirrored notes stay untouched and refreshable; the project-level picture and Chow's own notes live in the hand-written ones, which a sync never overwrites.

## The design

### Folder layout

```
01_Projects/Cloud Verification/
├── Cloud Verification.md                      hand-written (rewritten)
├── Cloud Verification - Decisions.md          hand-written (new)
├── Research/
│   └── 2026-12-08 - Documentation Redesign - Design.md   this document
├── cloudverification-api/
│   ├── cloudverification-api.md               hand-written (rewritten)
│   ├── cloudverification-api - <Topic>.md     13 mirrored guides + Changelog
│   ├── cloudverification-api Spec - 2026-12-02 Server Settings from GitHub.md
│   ├── cloudverification-api Roadmap - Login Load.md
│   └── cloudverification-api Roadmap - Server Setup Check.md
└── cloudverification-web/
    ├── cloudverification-web.md               hand-written (rewritten)
    ├── cloudverification-web - <Topic>.md     21 guides + Changelog
    ├── cloudverification-web - Rules - <Topic>.md   4 rule files
    └── Specs/
        ├── cloudverification-web Spec - <YYYY-MM-DD> <Topic>.md   14 specs
        └── cloudverification-web Roadmap - Polish.md
```

The API's spec and roadmaps stay in the repo folder: three notes do not meet the 7-note subfolder rule. The web has 15, so they get `Specs/`. The four web `rules/` files (under 7) stay flat with a `Rules - ` prefix.

### Note names

- Guides: `<repo> - <Title>`, the title from the filename in title case, with acronyms kept (`API`, `IIS`, `PWA`, `i18n`). A small override map fixes awkward names; at least `deployment-iis` → `IIS Deployment`, `api-codegen` → `API Codegen`, `pwa-and-push` → `PWA and Push`.
- Specs: `<repo> Spec - <YYYY-MM-DD> <Topic>`, dropping the `-design` suffix and the repo name from the filename (`2026-11-18-cloudverification-web-rebuild-design.md` → `cloudverification-web Spec - 2026-11-18 Rebuild`).
- Roadmaps: `<repo> Roadmap - <Topic>`.
- Changelogs: `<repo> - Changelog`.
- Docs indexes (`Docs/README.md`) are not mirrored: the hand-written repo note is the index.

### Mirrored notes

Each mirrored note is the source file's body, unchanged except for links, with this added on top:

```markdown
---
created: <date first synced>
synced: <date of this sync>
tags: [cloud-verification, <repo>, mirror]
status: mirror
source: https://github.com/greenstem-web/<repo>/blob/<commit>/<path>
---

> [!info] Mirrored from [<path>](<source URL>) at `<short commit>`. Edit the repo, not this note; the next sync overwrites it. Back to [[<repo>]].
```

Link rewriting, outside fenced and inline code only:

| Link in the source | Becomes |
| --- | --- |
| Another mirrored doc, with or without `#anchor` | `[[<note name>#<heading text>\|<original link text>]]`, the anchor resolved to the heading it slugs from |
| A file that is not mirrored (plans, source code, config files) | The GitHub blob URL at the synced commit |
| An external URL | Unchanged |

### Sync script

- `.scripts/sync_cloudverification_docs.py` (Python 3.9+, standard library only), run as `python3 .scripts/sync_cloudverification_docs.py --api <path> --web <path>`. Changed from Node while planning: Node is not installed on this machine, Python 3 is.
- Reads the Git URL and current commit from each checkout, the doc list from a mapping at the top of the script.
- Writes notes; keeps a note's `created` on re-sync; a re-sync with no source change produces no diff.
- Deletes a mirrored note (`status: mirror`) whose source no longer exists. Never touches a note without `status: mirror`.
- Refuses to write a note whose name contains `secret` or `api_key`, and stops if a doc matches a secret pattern (connection string password, private key block, Google API key).
- Prints what it added, changed and removed.

### Hand-written notes

**`Cloud Verification.md`** (rewrite, from the project template)
- What it is and who calls it: warehouse mobile apps and Despatch, the salesman app, the web portal (staff and company), the Despatch backend as a key caller, Despatch and Warehouse sending pushes.
- The two repos with Git URLs, and a notes table pointing at both repo notes and the decisions note.
- Context: the problem it solves, the licensing model (company → subscriptions → users and devices).
- History: three repos until late 2026; the admin and company portals merged into one react-bedrock app; the admin repo archived.
- Keep the existing progress log entries; add a 2026-12-08 entry recording the rebuild and this restructure, with the reason.
- Keep the Objectives and Success Criteria placeholders for Chow to fill.
- Open questions and next actions brought up to date, including the list of stale statements in other notes (below).

**`Cloud Verification - Decisions.md`** (new)
- One entry per decision from the specs: date, the decision, the reason, a link to the spec note. Covers both repos (rebuild decisions table, separate sign-ins, staff rules and invitations, staff id and no forced password change, API cleanup and web auth, Despatch key caller login, server settings from GitHub, and the UI specs grouped briefly).

**`cloudverification-api.md`** (rewrite)
- What it does, stack, who calls it (with login routes), how to run it (from the README), notes index grouped by topic, short history (renamed from `Mobile_Cloud_Verification`).
- **Possible issues**: each of the 19 issues recorded on 2026-11-13 rechecked against the rebuilt code. Keep the ones still open, with today's evidence; list the fixed ones in one line each as "fixed in the code" with what fixed them. Fixed in code is not the same as rotated or released: for the committed secrets (issues 1-3), say plainly that they stay in git history and need rotating until production has moved to GitHub-held settings, and leave whether that has happened as an open question. Same treatment for the old open questions.

**`cloudverification-web.md`** (rewrite)
- What it is: one portal, staff at `/admin/*`, companies at `/company/*`, staff can view as a company.
- Stack and base: [[react-bedrock]] at commit `e765447`; link [[react-bedrock]] notes for the template's own background.
- Screens per portal (from the rebuild spec, checked against the routes in `src/`), how to run it, notes index, history (replaces the two Create React App portals).

### Removed

- `cloudverification-admin/` (folder and stub note).
- `cloudverification-api - Auth and Access Control`, `- Configuration and Running`, `- Mobile Login Flow`, `- Supporting Services`. `- Architecture`, `- Data Model` and `- API Reference` are replaced by mirrored notes of the same name.

### Links from other notes

Repoint every link into the old notes:

| Old target | New target |
| --- | --- |
| `cloudverification-api - Mobile Login Flow` | `cloudverification-api - Authentication` (with a heading anchor where one fits) |
| `cloudverification-api - Auth and Access Control` | `cloudverification-api - Authentication` |
| `cloudverification-api - Supporting Services` | `cloudverification-api - Services` or `- Notifications`, whichever the sentence is about |
| `cloudverification-admin` | `cloudverification-web` |

Known callers: the two Ecosystem notes, Despatch (integration, maps, despatch-api auth, despatch-mobile auth), Warehouse (warehouse-api auth, stock verification, warehouse-mobile auth), and Computer Science - RSA-2048. While there, note any statement that the new docs contradict (old login routes, the admin app, "no migrations") without rewriting it; the list goes in the project note's next actions and the final report.

## Verification

- Every `[[cloudverification-…]]` and `[[Cloud Verification…]]` link in the vault resolves to an existing note.
- Running the sync a second time changes nothing.
- `git check-ignore` reports none of the new notes as ignored.
- Hand-written notes do not present the project as living on a branch; no local paths anywhere in notes or committed config.
- Commit and push.

## Calls made without asking (check these)

- Mirrored notes keep branch names word for word; only hand-written notes avoid branch framing.
- The rebuilt code is treated as the project. Statements in other notes about the admin app, old login routes or "no migrations" go on the stale list.
- Issues fixed in the rebuilt code are listed as fixed in the code, with the secrets caveat above.
- The API's spec and roadmaps stay flat (under the 7-note rule); the web's go in `Specs/`.
- Repo READMEs, `Docs/README.md` and `CLAUDE.md` are not mirrored; the plans are skipped.

## Left to the builder

- Exact title-casing and the full override map.
- Heading-slug matching details (GitHub's slug rules).
- Wording and structure of the hand-written notes within the outline above.
- Order of work.

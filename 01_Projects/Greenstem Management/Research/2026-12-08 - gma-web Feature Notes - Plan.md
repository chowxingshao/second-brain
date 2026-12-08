---
created: 2026-12-08
tags: [gma, gma-web, plan, vault]
status: draft
---

# gma-web Feature Notes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Write one feature note per gma-web feature, link them from the matching gma-api and gma-mobile notes, and correct the gma-web and Greenstem Management index notes.

**Architecture:** Notes are written by hand from a full clone of gma-web at a pinned commit. A small checker script, kept outside the vault, verifies each batch: frontmatter, the "Last checked" line, links that resolve, GitHub links pinned to the commit and present in it, and no local paths. Each task writes a batch, runs the checker, then commits and pushes.

**Tech Stack:** Obsidian Markdown, git, Python 3 (checker only). gma-web is Next.js / TypeScript.

**Spec:** [[2026-12-08 - gma-web Feature Notes - Design]]

## Global Constraints

- Notes go in `01_Projects/Greenstem Management/gma-web/Features/`, named `gma-web Feature - <Name>`.
- Source: `https://github.com/greenstem-web/gma-web`, branch `master`, pinned to its tip when Task 1 runs (`22dbccf` on 2026-12-08). If `master` has moved, use the new tip and record it.
- Every note carries `Last checked against source: 2026-12-08, commit <sha>. Written from the code. Nothing was built or run.`
- No business rules restated: link `[[gma-api Module - <Name>]]` for rules, endpoints and data.
- Disagreements with gma-api or gma-mobile notes go under `## Open questions`, naming both sides. Never fix the other note silently.
- No padding: a note is as long as its code needs.
- Git URLs only. No local checkout paths, scratch paths or machine paths in any note.
- Not covered: `src/app/dev/`, `.claude/skills/impeccable`, `GMA-Presentation.html`, other files beside the code. The repo's `docs/` is not mirrored.
- The four topic notes ([[gma-web - Architecture]], [[gma-web - Auth and Session]], [[gma-web - Build and Deployment]], [[gma-web - UI and Theme]]) are linked, not rewritten. Correct one only if a feature note proves it wrong, and say so in the progress log.
- Vault `CLAUDE.md`: commit and push after editing; direct style; `[[WikiLinks]]`.

## Review Focus

1. **Role gating taken from the nav menu rather than the route guard.** A reader expects "who can open this page" to match what the server or layout enforces. Each task's write step requires citing the guard (layout, middleware or hook) for every role claim.
2. **A web note quietly disagreeing with its gma-api note** (for example, which roles may approve leave). A reader expects the conflict to be flagged. Each task's review step compares against the paired API note and lists conflicts under Open questions.
3. **Source links to files that are not in the pinned commit** (moved, renamed, typed from memory). The checker's `cat-file` check catches these.
4. **A local or scratch path leaking into a note.** The checker's path check catches it.
5. **A feature folder or page route left out of every note** (`media`, `notes`, `gif`, `home-hero`, `preferences`, a nested admin route). Task 10's coverage step lists every folder and route and finds the note that names it.

---

### Task 1: Clone and checker

**Files:**
- Create (outside the vault): `<scratch>/gma-web` (full clone), `<scratch>/check_notes.py`

`<scratch>` is the session scratch folder. Never write its path into a note.

**Interfaces:**
- Produces: `<sha>`, the pinned commit (7 characters), used by every later task.
- Produces: `python3 <scratch>/check_notes.py --vault <vault> --repo <clone> --sha <sha> --url <repo-url> [--sections "H1,H2,..."] [--skip-last-checked] <note.md>...`
  - Fails a note when: no frontmatter with `created:` and `tags:` at the top; no single `Last checked against source:` line containing `` `<sha>` `` (not checked with `--skip-last-checked`, for project notes that carry no such line); a `[[link]]` on the `Related:` line does not resolve to a vault note (strip `|alias` and `#anchor`, match `.md` basenames anywhere in the vault except `.git`); a link under `<repo-url>/blob/` or `/tree/` uses another commit, or its path is missing at that commit (`git -C <clone> cat-file -e <sha>:<path>`); the text matches `/Users/|/private/|/tmp/|[A-Za-z]:\\|scratchpad`; a heading in `--sections` is missing.
  - Prints `WARN <note>: unresolved [[X]]` for other unresolved links (the vault allows links to notes that do not exist yet).
  - Prints `FAIL <note>: <reason>` per failure and exits 1, or prints `OK <n> notes` and exits 0.

- [ ] **Step 1:** Clone `https://github.com/greenstem-web/gma-web` into `<scratch>/gma-web`. Run `git -C <scratch>/gma-web rev-parse --short=7 origin/master`. Expected: `22dbccf`, or a newer sha to record as `<sha>`.
- [ ] **Step 2:** Write `check_notes.py` to the interface above.
- [ ] **Step 3:** Run it on `gma-web/gma-web - Architecture.md` with `--sha 22dbccf --url https://github.com/greenstem-web/gma-web`. Expected: `OK 1 notes`.
- [ ] **Step 4:** Copy that note to `<scratch>/bad.md`, append `Related: [[No Such Note]]` and `/Users/x`, and run the checker on it. Expected: two `FAIL` lines and exit 1.

No commit: nothing in the vault changed.

### Note shape (applies to Tasks 2–8)

Mirror `gma-mobile Feature - Leave`:

```markdown
---
created: 2026-12-08
tags: [gma, gma-web, feature]
---

# gma-web Feature - <Name>

The `gma-web` side of the <Name> module: <one or two sentences on what staff and admins do here>. What the module does, its business rules, endpoints and data are in [[gma-api Module - <ApiName>]].

Related: [[Greenstem Management]] · [[gma-web]] · [[gma-api Module - <ApiName>]] · [[gma-mobile Feature - <Name>]] · [[gma-web - Architecture]] · <other topic notes used>

Last checked against source: 2026-12-08, commit `<sha>`. Written from the code. Nothing was built or run.

## Implementation
## Open questions
## Source docs
```

`## Implementation` covers, where they exist: staff routes and admin routes; main components; data hooks and query keys; which roles see what (cite the guard); realtime or polling; notable UI behaviour and gotchas. Subheadings are allowed. `## Source docs` lists GitHub links pinned to `<sha>`.

Before writing, read the four gma-web topic notes, the paired gma-api module note and the paired gma-mobile feature note.

**Feature map** (web folders → note → pairs):

| Note | Web code | Routes | gma-api | gma-mobile |
| --- | --- | --- | --- | --- |
| Activity | `features/activity` | `(app)/activity`, `admin/activity`, `admin/activity/customers` | Activity | Activity |
| Announcements | `features/announcements` | `(app)/announcements`, `…/[id]`, `admin/announcements` | Announcements | Announcements |
| Attendance | `features/attendance` | `(app)/attendance`, `admin/attendance` | Attendance | Attendance |
| Calendar | `features/calendar` | `(app)/calendar`, `admin/calendar` | Calendar | Calendar |
| Chat | `features/chat`, `features/gif` | `(app)/chat`, `…/[groupId]`, `admin/chat`, `…/[groupId]` | Chat | Chat |
| Dashboard | `features/dashboard`, `features/home-hero` | `(app)/dashboard`, `admin`, `admin/dashboard`, `admin/home-photo` | Dashboard | Dashboard |
| Department | `features/departments` | `admin/departments` | Department | Department |
| Events | `features/events` | `(app)/events`, `…/[id]` | Events | Events |
| Forms | `features/forms` | `(app)/forms`, `…/[id]`, `admin/forms`, `…/new`, `…/[id]`, `…/[id]/responses` | Forms | Forms |
| Handbook | `features/handbook` | `(app)/handbook`, `…/[contentId]`, `admin/handbook/…` (3 levels) | Handbook | Handbook |
| Identity | `features/users` | `admin/users` | Identity | Identity |
| Leave | `features/leave` | `(app)/leave`, `admin/leave` | Leave | Leave |
| Moments | `features/moments` | `(app)/moments`, `admin/moments` | Moments | Moments |
| Notes | `features/notes` | none | Notes | Notes |
| Notifications | `features/notifications` | `(app)/notifications`, `admin/notifications` | Notifications | Notifications |
| Office Location | `features/office-locations` | `admin/office-locations` | Office Location | Office Location |
| Payroll | `features/payroll` | `admin/payroll`, `admin/payroll/rules` | Payroll | Payroll |
| Profile | `features/profile`, `features/preferences` | `(app)/profile`, `(app)/settings` | Identity | Profile |
| Public Holidays | `features/public-holidays` | `admin/public-holidays` | Public Holidays | Public Holidays |
| Reminders | `features/reminders` | `(app)/reminders` | Reminders | Reminders |
| Tickets | `features/tickets` | `(app)/tickets`, `…/[id]`, `…/general/[id]`, `admin/tickets`, `…/new`, `…/[id]`, `…/settings` | Tickets | Tickets |
| Work Schedule | `features/work-schedules` | `admin/work-schedules` | Work Schedule | Work Schedule |
| People | `features/people` | `(app)/people/[userId]` | Identity | none |
| Walkthrough | `features/walkthrough` | none (overlay) | none | none |

Builder's calls left by the spec: `features/media` goes into the note of the feature that uses it most. If `features/notes` turns out to be a helper inside another feature (for example meeting notes inside Calendar or Events), fold it there, drop the Notes row, and record that in Task 10's progress log entry. If a feature calls an API module not in this table (for example Engagement), add it to that note's `Related:` line.

### Tasks 2–8: Feature note batches

Each batch follows the same five steps. Only the notes differ.

| Task | Notes |
| --- | --- |
| 2 | Chat (also link [[GMA - Chat End-to-End Encryption]]) |
| 3 | Walkthrough |
| 4 | Tickets · Forms |
| 5 | Events · Activity · Calendar · Reminders · Notes |
| 6 | Leave · Attendance · Work Schedule · Public Holidays · Payroll · Office Location |
| 7 | Dashboard · Announcements · Moments · Handbook · Notifications |
| 8 | Identity · People · Department · Profile |

**Files:** Create `01_Projects/Greenstem Management/gma-web/Features/gma-web Feature - <Name>.md` for each note in the batch.

**Interfaces:**
- Consumes: `<sha>` and `check_notes.py` from Task 1; the note shape and feature map above.
- Produces: the batch's note files, named exactly `gma-web Feature - <Name>`. Tasks 9 and 10 link to them by these names.

- [ ] **Step 1: Write the notes** from the code at `<sha>`, following the note shape. Cite the guard for every role claim.
- [ ] **Step 2: Compare** each note with its paired gma-api and gma-mobile notes. Add every disagreement to `## Open questions`, naming both notes. Mark the ones worth acting on with `**Possible issue:**` so Task 10 can collect them.
- [ ] **Step 3: Check.** Run `check_notes.py --sha <sha> --url https://github.com/greenstem-web/gma-web --sections "Implementation,Open questions,Source docs"` on the batch. Expected: `OK <n> notes`. Fix every `FAIL`. Leave a `WARN` only for a deliberate link to a note that does not exist yet.
- [ ] **Step 4: Commit and push.**

```bash
git add "01_Projects/Greenstem Management/gma-web/Features"
git commit -m "Write gma-web feature notes: <names>"
git push
```

### Task 9: Links back from gma-api and gma-mobile

**Files:** Modify the `Related:` line of each `gma-mobile/Features/gma-mobile Feature - <Name>.md` and each `gma-api/Modules/gma-api Module - <ApiName>.md` that a web note pairs with in the feature map (as finally written after Tasks 2–8).

**Interfaces:**
- Consumes: the final set of web note names from Tasks 2–8.

- [ ] **Step 1:** For each pair, append ` · [[gma-web Feature - <Name>]]` to the end of the target note's single `Related:` line. Skip a target that already links that note. [[gma-api Module - Identity]] gets three links: Identity, Profile and People. Change nothing else in those notes.
- [ ] **Step 2: Check.** Every target has exactly one `Related:` line: `grep -c '^Related:'` on each returns `1`. `git diff --stat` shows only these files, one line changed each. Run `grep -l 'gma-web Feature' gma-mobile/Features/*.md gma-api/Modules/*.md | wc -l`. Expected: the number of paired targets.
- [ ] **Step 3: Commit and push**, with the message `Link gma-api and gma-mobile notes to their gma-web feature notes`.

### Task 10: Index, project note and coverage

**Files:**
- Modify: `01_Projects/Greenstem Management/gma-web/gma-web.md` (rewrite)
- Modify: `01_Projects/Greenstem Management/Greenstem Management.md`
- Modify: this plan's and the design's frontmatter, to `status: done`

- [ ] **Step 1: Coverage.** List every `src/features/*` folder and every `page.tsx` route under `src/app/(app)` and `src/app/admin` at `<sha>`. For each one, find the note that names it: a feature note or one of the four topic notes. Expected: none missing. Add any that are missing to the right note, and rerun that note's checker.
- [ ] **Step 2: Rewrite [[gma-web]]** in [[gma-mobile]]'s shape:
  - Keep `created: 2026-11-13`.
  - Intro line: the Next.js web portal of [[Greenstem Management]]; notes here cover the `gma-web` repository only.
  - Related line and **Repository** URL.
  - `## Notes`: the four topic notes, one line each.
  - **Features (<n>):** every feature note, alias-linked, alphabetical.
  - The shared GMA notes line.
  - Delete the "Not documented yet" sentence and the Next Actions item.
- [ ] **Step 3: Update [[Greenstem Management]]:**
  - Replace "**Scope of the notes**: `gma-api` and `gma-mobile`. `gma-web` is not covered yet." with a line covering all three repos.
  - Change the `gma-web` table row's "Not documented yet" to a short description with the feature count.
  - Tick `- [ ] Write the \`gma-web\` notes`.
  - Add `### 2026-12-08 - gma-web feature notes` to the Progress Log: what was written, at which commit, why (to match gma-mobile's depth), and the calls made (Users named Identity, links added back, any folding of `media` or `notes`).
  - Leave the 2026-11-11 entry ("`gma-web` left out for now") as history.
- [ ] **Step 4: Collect possible issues.** Add each `**Possible issue:**` item from the web notes to "Possible issues found while writing the notes", in that section's style, linking its note. Include the known leave-approval conflict (web treats `/admin/leave` as Super-Admin only; the API lets Admins approve).
- [ ] **Step 5: Check.** Run `check_notes.py` on `gma-web.md`, and with `--skip-last-checked` on `Greenstem Management.md`, both without `--sections`. Expected: `OK` for each. Every feature note is linked from `gma-web.md`: `grep -o 'gma-web Feature - [^]|]*' gma-web/gma-web.md | sort -u | wc -l` equals the number of files in `gma-web/Features/`.
- [ ] **Step 6:** Set `status: done` on this plan and on the design.
- [ ] **Step 7: Commit and push**, with the message `Index the gma-web feature notes and update the project note`. Then `git status -sb`. Expected: `main...origin/main`, nothing ahead.

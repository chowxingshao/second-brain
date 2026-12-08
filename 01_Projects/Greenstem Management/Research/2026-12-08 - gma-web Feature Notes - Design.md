---
created: 2026-12-08
tags: [gma, gma-web, design, vault]
status: done
---

# gma-web feature notes - design

Design for documenting the web portal of [[Greenstem Management]] feature by feature, the way [[gma-mobile]] and [[gma-api]] already are.

## Intent

Chow felt some project notes were thinner than others. A survey on 2026-12-08 found that note length mostly tracks code size, but `gma-web` is a real gap:

- Four deep topic notes exist (Architecture, Auth and Session, Build and Deployment, UI and Theme; about 7,900 words, checked at `22dbccf`, which is still the latest commit on `master`).
- There are **no per-feature notes**. gma-mobile has 24 and gma-api has 24 modules; the web portal has 29 feature folders and 55 pages with none.
- [[gma-web]] (the repo's index note) and [[Greenstem Management]] still say gma-web is "not documented", and neither links the four topic notes.

Chow picked feature notes (approach A below) so GMA has the same depth across all three repos.

## Goals

- One feature note per web feature in `01_Projects/Greenstem Management/gma-web/Features/`, written from the code at a pinned commit.
- Each note covers both sides of the portal: the staff page under `src/app/(app)/` and the admin page under `src/app/admin/`, where both exist.
- Notes that share a name with a gma-mobile feature or gma-api module link to both, so the three repos connect.
- [[gma-web]] and [[Greenstem Management]] tell the truth about coverage and index every note.

## Non-goals

- No business rules restated. What a module does, its endpoints and data stay in the gma-api module notes and are linked, as gma-mobile's feature notes do.
- The four existing topic notes are not rewritten; only linked, and corrected if a feature note finds them wrong.
- No notes for `src/app/dev/` preview pages, the `.claude/skills/impeccable` skill, `GMA-Presentation.html` or other files beside the code.
- No code changes to gma-web and no review findings filed as issues. Problems found go under each note's "Open questions".
- The repo's own `docs/` folder is not mirrored.

## Anti-goals

- Padding. A note is as long as its code needs; a one-file feature gets a short note, not filler.
- Local checkout paths in any note (vault rule: Git URLs only).
- Contradicting gma-api or gma-mobile notes silently. A disagreement goes under "Open questions" in the web note, naming both sides.

## Approaches

| Approach | Trade-off |
| --- | --- |
| **A. Feature notes (picked by Chow)** | Matches gma-mobile and gma-api, so GMA reads the same across repos. About 24 notes; the largest job of the three. |
| B. Mirror the repo's `docs/` with the sync script | Cheap and refreshable, but covers only a few features, overlaps the four topic notes, and our own Architecture note calls `docs/02-architecture.md` partly stale. Dropped. |
| C. One "Screens and Features" map note | Small and answers "where is X", but adds no depth, which is what Chow asked for. |

## The notes

Named `gma-web Feature - <Name>`. Where the feature matches, `<Name>` is the gma-mobile feature name, so `[[gma-mobile Feature - Leave]]` and `[[gma-web Feature - Leave]]` pair up.

**Shared with gma-mobile (22):** Activity · Announcements · Attendance · Calendar · Chat · Dashboard · Department · Events · Forms · Handbook · Identity · Leave · Moments · Notes · Notifications · Office Location · Payroll · Profile · Public Holidays · Reminders · Tickets · Work Schedule

- **Identity** is the web's `admin/users` Super-Admin user console (`features/users`). It is named Identity because [[gma-api Module - Identity]] and [[gma-mobile Feature - Identity]] cover the same console. *(Builder check; my call.)*

**Web only (2):** People (`/people/[userId]` and `features/people`, the colleague directory, which reads users through Identity) · Walkthrough (`features/walkthrough`, 28 files)

**Folded into another note, not their own:**

- `features/auth` and `(auth)/login`, `api/bff/*`, `api/proxy` → already in [[gma-web - Auth and Session]]; no feature note.
- `features/gif` → Chat.
- `features/home-hero`, `admin/home-photo` → Dashboard.
- `features/preferences`, `(app)/settings` → Profile.
- `features/media` → the note of the feature that uses it most; builder's call.

Mobile features with no web counterpart (Media as a screen) get no web note.

### Shape of each note

Same as gma-mobile's feature notes:

- Frontmatter: `created`, `tags: [gma, gma-web, feature]`.
- One-paragraph intro: the web side of the module, pointing to `[[gma-api Module - <Name>]]` for rules and endpoints.
- `Related:` line: [[Greenstem Management]] · [[gma-web]] · the gma-api module · the gma-mobile feature · relevant topic notes.
- `Last checked against source: <date>, commit <sha>. Written from the code. Nothing was built or run.`
- `## Implementation`: routes (staff and admin), main components, data hooks and query keys, which roles see what, realtime or polling, notable UI behaviour.
- `## Open questions`: gaps, contradictions with the API or mobile notes, things the code leaves unclear.
- `## Source docs`: GitHub links pinned to the commit.

## Links back from gma-api and gma-mobile

For each shared feature, add `[[gma-web Feature - <Name>]]` to the `Related:` line of the matching `gma-api Module - <Name>` and `gma-mobile Feature - <Name>` notes, about 44 one-line edits. Without them the web notes are reachable only through backlinks, and the three repos are not really connected. Nothing else in those notes changes. *(Builder check; my call: a mechanical link fix under the vault rules.)*

## Index and project note fixes

- [[gma-web]]: rewrite to match [[gma-mobile]]'s index: what the repo is, links to the four topic notes, a **Features** line listing every feature note, the shared GMA notes.
- [[Greenstem Management]]: remove "`gma-web` is not covered yet", change the repo table row from "Not documented yet", tick "Write the `gma-web` notes", add a dated Progress Log entry with the commit and why.
- [[Greenstem Management]] "Possible issues found while writing the notes": add the web problems worth acting on from the feature notes' Open questions, as the API and mobile ones are, each linking its note. One is already known: [[gma-web - Auth and Session]] says `/admin/leave` is Super-Admin only, but the API lets Admins approve leave. *(Builder check; my call: follows the section's existing use.)*

## Constraints

- Read the code from a full clone of `https://github.com/greenstem-web/gma-web` in a scratch folder outside the vault. The history-only clone from the survey has no file contents.
- Source: `https://github.com/greenstem-web/gma-web`, branch `master`, pinned to its latest commit when writing starts (`22dbccf` on 2026-12-08). If `master` has moved, use the new tip and record it.
- Vault rules in `CLAUDE.md`: Git URLs only, `[[WikiLinks]]`, direct style, commit and push after editing.
- `gma-web/Features/` is allowed as a fourth level by the vault's folder rule (repo folder inside a multi-repo project).

## Left to the builder

- Where `features/media` and `features/notes` belong if they turn out to be helpers rather than features.
- Grouping or order of writing; batching notes into commits.
- Whether a feature is small enough for a short note.

## Outcome

Shipped as 23 notes, not 24: Notes was folded into Moments (the code has no route of its own) and media is documented in Forms. See the 2026-12-08 entry in [[Greenstem Management#2026-12-08 - gma-web feature notes]].

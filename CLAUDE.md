# Second Brain - Vault Guidelines

Generated on: November 11, 2026
Last updated: December 8, 2026
Based on your preferences for: work project notes, learning and knowledge base,
daily notes, research and writing

This file tells Claude Code how to work in this vault. Edit it freely; re-run
the setup wizard any time by asking to "re-run the setup wizard".

## About me

- **Name**: Chow Xing Shao
- **Work**: full-stack developer. Source code for my projects lives on GitHub;
  each project note in `01_Projects/` records its repository URLs. Reference
  source through Git URLs only. Do not record checkout folders or machine-specific
  paths in notes. If a checkout is missing, clone it from the project note's URL.
- **Topics I study**: Flutter, backend, React, frontend, full stack, design,
  Figma.

### Active projects (`01_Projects/`)

Cloud Verification, Despatch Management, Greenplus Web Accounting, Greenstem Management,
Warehouse Management, flutter-bedrock, modulith-backend, one23balloon,
react-bedrock, tteducationplus.

Not wanted in the vault, do not re-add: Spareparts Management, TUHU
Requirements, Salesman, MIAPEX2026, Marketplace, token-dashboard, Exhibition.

### Areas (`02_Areas/`)

Work, Career, Finance, Family.

### Resource topics (`03_Resources/`)

Flutter, Backend, React, Frontend, Full Stack, Design, Figma, Mobile Release,
Computer Science.

Keep these three lists current when folders are added, archived or renamed.

## How Claude should work here

**Default mode: thinking partner first.** When I bring an idea, problem or
half-formed note:

1. Search the vault for related notes before responding.
2. Ask 3-5 clarifying questions and explore the idea with me.
3. Only draft, restructure or file notes once I say to move forward
   ("write it up", "file it", "go ahead").

Exceptions where Claude acts directly without the question round:

- Quick captures ("save this to my inbox")
- Mechanical tasks (rename, move, add frontmatter, fix links)
- The daily review, weekly review and inbox processing workflows below

## Version control

The vault is a git repo backed up to a private GitHub repository
(`origin`, branch `main`).

- **Start of every session**: run `git pull`.
- **After creating or editing notes**: `git add .`, `git commit -m "message"`,
  `git push`.
- Use `git status` to check for changes made in Obsidian between sessions, and
  commit those too.
- Never commit API keys or passwords. `.env`, `.mcp.json` and files with
  `secret` or `api_key` in the name are git-ignored, except modulith-backend's
  mirrored decision records in `01_Projects/modulith-backend/Decisions/`
  (titles only; the sync still scans their text).

## Folder structure (PARA)

```
second-brain/
├── 00_Inbox/           # Capture point - new notes land here
│   └── Daily/          # Daily notes (YYYY-MM-DD.md)
├── 01_Projects/        # Time-bound work with a clear finish
├── 02_Areas/           # Ongoing responsibilities, no end date
├── 03_Resources/       # Knowledge base and reference material
├── 04_Archive/         # Completed or inactive items
├── 05_Attachments/     # Images, PDFs and other files
│   └── Organized/      # Attachments that have been renamed and linked
├── 06_Metadata/        # Templates and reference docs
│   ├── Reference/
│   └── Templates/
└── WEEKLY_REVIEW.md    # Friday review checklist
```

### Where things go

| Kind of note                          | Location                                   |
| ------------------------------------- | ------------------------------------------ |
| Quick capture, unsorted idea          | `00_Inbox/`                                |
| Daily note                            | `00_Inbox/Daily/`                          |
| Requirements, meetings, decisions, progress for a project | `01_Projects/<Project>/` |
| Ongoing responsibility                | `02_Areas/<Area>/`                         |
| How-tos, technology notes, patterns   | `03_Resources/<Topic>/`                    |
| Sources and drafts for a piece of writing | `01_Projects/<Piece>/` while active, then `04_Archive/` |
| Finished or dropped work              | `04_Archive/`                              |

## Workflows

### Daily notes

- One note per day at `00_Inbox/Daily/YYYY-MM-DD.md`, created from
  `06_Metadata/Templates/Daily Note Template.md`.
- Capture throughout the day; do not organise while capturing.
- End of day: ask for a "daily review". Claude looks at what changed today and
  fills in accomplishments, insights, blockers and tomorrow's top 3.
- Daily notes older than 3 months move to `04_Archive/Daily/<YYYY>/`.

### Work project notes

- Each project gets a folder in `01_Projects/` holding a main note named after
  the project (`01_Projects/Despatch/Despatch.md`), based on
  `06_Metadata/Templates/Project Template.md`. Naming the note after the
  project makes `[[Despatch]]` link to it; areas and resource topics follow the
  same pattern.
- **Folder naming follows the repos:**
  - One repo: the project folder is named after the repo
    (`01_Projects/react-bedrock/react-bedrock.md`).
  - Several repos that form one app: the project folder is named after the app
    (`01_Projects/Greenstem Management/`) and holds one subfolder per repo,
    named after the repo (`gma-api/`, `gma-mobile/`, `gma-web/`).
  - A repo folder holds notes about that repo only, starting with a note named
    after the repo (`gma-api/gma-api.md`). Never mix two repos in one note.
  - Notes that span repos (decisions, glossary, release coordination) stay in
    the project folder.
  - Repo notes are named `<repo> - <Topic>` (`gma-api - Architecture`); one
    note per backend module or mobile feature goes in `Modules/` or
    `Features/` (`gma-api Module - Leave`, `gma-mobile Feature - Leave`).
    Shared notes are named `<APP> - <Topic>` (`GMA - Decisions`).
- **Only repositories go into the vault.** A local project folder also holds
  loose files beside the repos (store artwork, screenshots, exports, slides).
  Ignore them: do not list them, describe them or create notes for them.
- The vault holds notes about a project, never its source code. Read the code
  from the repository when a note needs it, and cite the Git URL.
- Subfolders, created only when needed:
  - `Research/` - requirements, source material, references
  - `Chats/` - useful AI conversations worth keeping
  - `Daily Progress/` - running log of what moved
- Record decisions in the project note's progress log with the date and the
  reason, so the "why" survives.
- When a project finishes: write a short summary note, move the folder to
  `04_Archive/`, commit.

### Learning and knowledge base

- One idea or topic per note in `03_Resources/<Topic>/`.
- Write in my own words first; paste source snippets only as supporting quotes
  with a link to where they came from.
- Link generously with `[[WikiLinks]]`, including to notes that do not exist
  yet.
- When something learned on a project is reusable, extract it into
  `03_Resources/` and link back to the project.

### Research and writing

- Start from `06_Metadata/Templates/Research Note Template.md`.
- Capture everything read into the vault; let important ideas resurface through
  search and links.
- Start drafts early - writing tests understanding.
- For web content, prefer Claude's built-in WebSearch and WebFetch, and save
  results to `00_Inbox/Clippings/` with the source URL in frontmatter.

### Inbox

- The inbox is temporary. Target: fewer than 20 items outside `Daily/`.
- Ask to "process my inbox" for a proposed destination per item. Claude
  proposes, I approve, then Claude moves.
- `README.md` and `Welcome.md` stay where they are.

### Weekly review - Friday afternoon

Follow `WEEKLY_REVIEW.md`. In short: clear the inbox, update each active
project, archive what is finished, run a weekly synthesis, pick next week's
focus.

## File conventions

### Naming

- Daily notes: `YYYY-MM-DD.md`
- Meeting notes: `Meeting - [Topic] - YYYY-MM-DD.md`
- Ideas: `Idea - [Brief Description].md`
- Resources: `Resource - [Topic] - [Source].md`
- Clippings: `YYYY-MM-DD - [Article Title] - [Source].md`

### Note format

- Obsidian-flavoured Markdown with `[[WikiLinks]]` for internal references.
- YAML frontmatter on organised notes: `created`, `tags`, `status` where
  relevant.
- Keep the folder tree shallow (3 levels at most; a repo folder inside a
  multi-repo project may add one, such as `gma-api/Modules/`). Create a
  subfolder only once there are 7 or more related notes.

### Moving files

- Move, never copy, so there are no duplicates.
- Check the destination folder exists first.
- Update links that pointed to the old location.

### Attachments

- All non-text files live in `05_Attachments/`.
- Once renamed and linked from a note, move them to
  `05_Attachments/Organized/` as `[RelatedNote]_[Description].[ext]`.
- Keep files under 10 MB so the git repo stays small.

## Writing style

- Direct and confident statements; no filler lead-ins or clichéd transitions.
- Short paragraphs and lists over long prose.
- Notes should make sense to me in a year without the surrounding context.

## Tools and scripts

This vault runs on Windows. The npm helper scripts in `package.json` assume a
Unix shell, so run the underlying scripts through bash instead:

```bash
bash .scripts/vault-stats.sh          # Note counts and recent activity
bash .scripts/transcript-extract.sh <youtube-url>   # Save a YouTube transcript to 00_Inbox/Clippings/ (needs yt-dlp)
python3 .scripts/sync_repo_docs.py <project> ...  # Mirror a project's repo docs (cloud-verification, modulith-backend); see .scripts/README.md
```

Optional add-ons, not set up yet:

- **Gemini Vision** (images, PDFs, video): get a key from
  https://aistudio.google.com/apikey, set `GEMINI_API_KEY`, run `npm install`,
  then `claude mcp add --scope project gemini-vision node .claude/mcp-servers/gemini-vision.mjs`.
- **Firecrawl** (save web pages as markdown): get a key from
  https://firecrawl.dev and configure the scripts in `.scripts/`.

## Claude skills

Skills trigger from plain-language requests:

- "Help me think through X" - `thinking-partner`
- "Daily review" / "wrap up my day" - `daily-review`
- "Process my inbox" - `inbox-processor`
- "Weekly review" / "weekly synthesis" - `weekly-synthesis`
- "Research X across my notes" - `research-assistant`
- "Add frontmatter to this note" - `add-frontmatter`
- "Re-run the setup wizard" - `init-bootstrap`

Skills live in `.agents/skills/` with links in `.claude/skills/`.

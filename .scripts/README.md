# Scripts Directory

Helper scripts for vault automation and web content capture.

## Available Scripts

### Attachment Management

These are primarily called via npm/pnpm commands in package.json:

- `update-attachment-links.js` - Updates note links after moving attachments
- `fix-renamed-links.js` - Fixes links after renaming files

### Web Content Capture

**Note**: These scripts require API keys to function:

#### firecrawl-scrape.sh

Scrapes a single URL and saves as markdown.

```bash
# Requires FIRECRAWL_API_KEY environment variable
.scripts/firecrawl-scrape.sh <url> <output_file>
```

#### firecrawl-batch.sh

Scrapes multiple URLs and auto-generates filenames.

```bash
# Requires FIRECRAWL_API_KEY environment variable

# Basic usage - saves to 00_Inbox/Clippings/
.scripts/firecrawl-batch.sh <url1> <url2> <url3>

# Custom output directory
.scripts/firecrawl-batch.sh -o 01_Projects/Research/ <url1> <url2>
.scripts/firecrawl-batch.sh --output-dir 03_Resources/Articles/ <url1> <url2>
```

### Transcript Extraction

#### transcript-extract.sh

Extracts transcripts from YouTube videos.

```bash
# Basic usage - saves to 00_Inbox/Clippings/
.scripts/transcript-extract.sh <youtube-url>

# Custom output directory
.scripts/transcript-extract.sh <youtube-url> 01_Projects/Research/
```

## NPM Scripts

Run these from the vault root with `pnpm`:

| Command                        | Description                           |
| ------------------------------ | ------------------------------------- |
| `attachments:list`             | Show first 20 unprocessed attachments |
| `attachments:count`            | Count unprocessed attachments         |
| `attachments:organized`        | Count files in Organized folder       |
| `attachments:unprocessed`      | Same as count                         |
| `attachments:refs <file>`      | Find references to a specific file    |
| `attachments:sizes`            | Show 20 largest attachment files      |
| `attachments:orphans`          | Find unreferenced attachments         |
| `attachments:recent`           | Show files added in last 7 days       |
| `attachments:create-organized` | Create the Organized subfolder        |

## Setup Requirements

### For Web Scraping

1. Get a Firecrawl API key from [firecrawl.dev](https://firecrawl.dev)
2. Add to your shell profile:
   ```bash
   export FIRECRAWL_API_KEY="your-key-here"
   ```

### For Transcript Extraction

- Requires `yt-dlp` and `jq` installed:

  ```bash
  # macOS
  brew install yt-dlp jq

  # Linux
  apt-get install yt-dlp jq
  ```

## Adding Custom Scripts

1. Create script in `.scripts/`
2. Make it executable: `chmod +x .scripts/your-script.sh`
3. Add npm script to `package.json` if needed
4. Document here

## Notes

- Scripts assume Unix-like environment (macOS/Linux)
- Windows users may need WSL or Git Bash
- All paths are relative to vault root
- Check script comments for additional requirements

### Repo docs sync

#### sync_repo_docs.py

Mirrors a project's repo docs into its folder under `01_Projects/` as Obsidian notes. Each mirrored note (`status: mirror`) is the repo doc word for word, with links turned into wikilinks or GitHub URLs. Notes without `status: mirror` (the hand-written ones) are never overwritten or deleted. `PROJECTS` in the script says, per project, which files are mirrored and how their notes are named.

| Project | Mirrored | Not mirrored (links go to GitHub) |
| --- | --- | --- |
| `cloud-verification` | Guides, rules, roadmaps and the changelogs of `cloudverification-api` and `cloudverification-web` | Design specs, implementation plans, READMEs, `CLAUDE.md` |
| `modulith-backend` | Guides, architecture, API service, building blocks, modules, deployment, runbooks, decision records, `CHANGELOG.md`, `CONTRIBUTING.md` | Specs, plans, the code index, the blueprint and its review, READMEs, `CLAUDE.md`, `SECURITY.md` |

```bash
# Pass the paths of your checkouts; nothing about them is stored
python3 .scripts/sync_repo_docs.py cloud-verification --api <path to cloudverification-api> --web <path to cloudverification-web>
python3 .scripts/sync_repo_docs.py modulith-backend --repo <path to modulith-backend>

# Tests
python3 -m unittest discover -s .scripts/tests -v
```

Edit the repo, not the mirrored notes: the next sync overwrites them. The sync stops before writing anything if a doc looks like it holds a secret or a mirror would overwrite a hand-written note.

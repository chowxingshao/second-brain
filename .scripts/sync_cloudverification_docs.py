#!/usr/bin/env python3
"""Mirror the Cloud Verification repos' docs into the vault as Obsidian notes.

Usage (from anywhere):
    python3 .scripts/sync_cloudverification_docs.py --api <api checkout> --web <web checkout>

Each mirrored note is the source doc word for word, except that links become
wikilinks (to other mirrored notes) or GitHub URLs (to everything else). Edit
the repo, not the mirrored notes: the next sync overwrites them.
"""
import re
from pathlib import Path
from typing import List, Optional, Tuple

# Per repo: which files are mirrored and where their notes go.
REPOS = {
    "api": {
        "name": "cloudverification-api",
        "guides": ["Docs/*.md"],
        "rules_glob": None,
        "specs_glob": "Docs/superpowers/specs/*.md",
        "roadmaps_glob": "Docs/superpowers/*.md",
        "changelog": "CHANGELOG.md",
        "specs_subdir": None,
        "skip": ["Docs/README.md"],
    },
    "web": {
        "name": "cloudverification-web",
        "guides": ["docs/*.md"],
        "rules_glob": "docs/rules/*.md",
        "specs_glob": "docs/superpowers/specs/*.md",
        "roadmaps_glob": "docs/superpowers/*.md",
        "changelog": "CHANGELOG.md",
        "specs_subdir": "Specs",
        "skip": ["docs/README.md"],
    },
}

ACRONYMS = {"api": "API", "iis": "IIS", "pwa": "PWA", "i18n": "i18n", "id": "ID", "github": "GitHub"}
SMALL = {"a", "an", "and", "the", "of", "to", "from", "for", "in", "on", "by", "with"}
OVERRIDES = {
    "deployment-iis": "IIS Deployment",
    "sign-in-page": "Sign-in Page",
    "separate-sign-ins": "Separate Sign-ins",
}

DATED = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)$")


def title_case(slug: str) -> str:
    """Turn a file slug such as 'error-handling-and-logging' into a note title."""
    if slug in OVERRIDES:
        return OVERRIDES[slug]
    words = []
    for i, word in enumerate(slug.split("-")):
        low = word.lower()
        if low in ACRONYMS:
            words.append(ACRONYMS[low])
        elif i > 0 and low in SMALL:
            words.append(low)
        else:
            words.append(low[:1].upper() + low[1:])
    return " ".join(words)


def _match(rel_path: str, pattern: Optional[str]) -> bool:
    """True when rel_path is directly inside the pattern's folder (non-recursive glob)."""
    if not pattern:
        return False
    return Path(rel_path).match(pattern) and len(Path(rel_path).parts) == len(Path(pattern).parts)


def note_for(repo_key: str, rel_path: str) -> Optional[Tuple[str, str]]:
    """The (note name, subdir) a repo file is mirrored to, or None if it is not mirrored."""
    cfg = REPOS[repo_key]
    name = cfg["name"]
    if rel_path in cfg["skip"]:
        return None
    stem = Path(rel_path).stem
    specs_subdir = cfg["specs_subdir"] or ""

    if rel_path == cfg["changelog"]:
        return f"{name} - Changelog", ""
    if _match(rel_path, cfg["specs_glob"]):
        m = DATED.match(stem)
        date, rest = (m.group(1), m.group(2)) if m else ("", stem)
        if rest.startswith(name + "-"):
            rest = rest[len(name) + 1:]
        if rest.endswith("-design"):
            rest = rest[: -len("-design")]
        title = f"{date} {title_case(rest)}".strip()
        return f"{name} Spec - {title}", specs_subdir
    if _match(rel_path, cfg["roadmaps_glob"]):
        rest = stem[: -len("-roadmap")] if stem.endswith("-roadmap") else stem
        return f"{name} Roadmap - {title_case(rest)}", specs_subdir
    if _match(rel_path, cfg["rules_glob"]):
        return f"{name} - Rules - {title_case(stem)}", ""
    if any(_match(rel_path, g) for g in cfg["guides"]):
        return f"{name} - {title_case(stem)}", ""
    return None


def list_sources(repo_key: str, checkout: Path) -> List[str]:
    """Repo-relative POSIX paths of every file in the checkout that is mirrored."""
    cfg = REPOS[repo_key]
    patterns = cfg["guides"] + [cfg["rules_glob"], cfg["specs_glob"], cfg["roadmaps_glob"], cfg["changelog"]]
    found = set()
    for pattern in filter(None, patterns):
        for f in checkout.glob(pattern):
            rel = f.relative_to(checkout).as_posix()
            if f.is_file() and note_for(repo_key, rel) is not None:
                found.add(rel)
    return sorted(found)

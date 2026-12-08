#!/usr/bin/env python3
"""Mirror the Cloud Verification repos' docs into the vault as Obsidian notes.

Usage (from anywhere):
    python3 .scripts/sync_cloudverification_docs.py --api <api checkout> --web <web checkout>

Each mirrored note is the source doc word for word, except that links become
wikilinks (to other mirrored notes) or GitHub URLs (to everything else). Edit
the repo, not the mirrored notes: the next sync overwrites them.
"""
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote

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


# ---------------------------------------------------------------- links

FENCE = re.compile(r"^\s*(```+|~~~+)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
MD_LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
CODE_SPAN = re.compile(r"(`+).+?\1")


def _plain(text: str) -> str:
    """Heading text as rendered: link markup reduced to its text, backticks and asterisks dropped."""
    text = MD_LINK.sub(r"\1", text)
    return text.replace("`", "").replace("*", "")


def github_slug(heading_text: str) -> str:
    """GitHub's anchor for one heading, without the duplicate suffix."""
    text = _plain(heading_text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def obsidian_heading(heading_text: str) -> str:
    """Heading text in the form an Obsidian [[note#heading]] link uses."""
    text = re.sub(r"[#|^\[\]:]", " ", _plain(heading_text))
    return re.sub(r"\s+", " ", text).strip()


def _outside_fences(markdown: str):
    """Yield (line, in_fence) for every line."""
    fence = None
    for line in markdown.split("\n"):
        m = FENCE.match(line)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker[0] * 3
                yield line, True
                continue
            if marker.startswith(fence):
                fence = None
                yield line, True
                continue
        yield line, fence is not None


def heading_index(markdown: str) -> Dict[str, str]:
    """Map each heading's GitHub slug (with -1, -2 suffixes for repeats) to its Obsidian heading reference."""
    index: Dict[str, str] = {}
    seen: Dict[str, int] = {}
    for line, in_fence in _outside_fences(markdown):
        if in_fence:
            continue
        m = HEADING.match(line)
        if not m:
            continue
        slug = github_slug(m.group(2))
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        index[slug if n == 0 else f"{slug}-{n}"] = obsidian_heading(m.group(2))
    return index


@dataclass
class LinkContext:
    repo_key: str
    source_path: str  # repo-relative path of the doc being rewritten
    blob_base: str  # https://github.com/<org>/<repo>/blob/<commit>
    headings: Dict[str, Dict[str, str]]  # repo-relative path -> heading_index of that doc
    warnings: List[str] = field(default_factory=list)


def _wikilink(name: str, heading: Optional[str], text: str, in_table: bool) -> str:
    target = f"{name}#{heading}" if heading else name
    if text == target or (not heading and text == name):
        return f"[[{target}]]"
    sep = "\\|" if in_table else "|"
    return f"[[{target}{sep}{text}]]"


def _rewrite_one(text: str, target: str, ctx: LinkContext, in_table: bool) -> Optional[str]:
    """The replacement for one [text](target) link, or None to leave it as it is."""
    if re.match(r"^(https?:|mailto:)", target, re.I):
        return None
    path, _, anchor = target.partition("#")
    path = unquote(path)

    if not path:  # same-note anchor
        heading = ctx.headings.get(ctx.source_path, {}).get(anchor.lower())
        if heading is None:
            ctx.warnings.append(f"{ctx.source_path}: no heading for #{anchor} in itself")
            return None
        return _wikilink("", heading, text, in_table)

    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(ctx.source_path), path))
    if resolved == ".." or resolved.startswith("../") or resolved.startswith("/"):
        ctx.warnings.append(f"{ctx.source_path}: link {target} leaves the repo")
        return None

    note = note_for(ctx.repo_key, resolved)
    if note is None:
        suffix = f"#{anchor}" if anchor else ""
        return f"[{text}]({ctx.blob_base}/{resolved}{suffix})"

    heading = None
    if anchor:
        heading = ctx.headings.get(resolved, {}).get(anchor.lower())
        if heading is None:
            ctx.warnings.append(f"{ctx.source_path}: no heading for #{anchor} in {resolved}")
    return _wikilink(note[0], heading, text, in_table)


def _rewrite_line(line: str, ctx: LinkContext) -> str:
    spans = [m.span() for m in CODE_SPAN.finditer(line)]
    in_table = line.lstrip().startswith("|")

    def replace(m):
        start = m.start()
        if any(a < start < b for a, b in spans):
            return m.group(0)
        new = _rewrite_one(m.group(1), m.group(2), ctx, in_table)
        return m.group(0) if new is None else new

    return MD_LINK.sub(replace, line)


def rewrite_links(markdown: str, ctx: LinkContext) -> str:
    """Rewrite every Markdown link outside code into a wikilink or a GitHub URL."""
    out = []
    for line, in_fence in _outside_fences(markdown):
        out.append(line if in_fence else _rewrite_line(line, ctx))
    return "\n".join(out)

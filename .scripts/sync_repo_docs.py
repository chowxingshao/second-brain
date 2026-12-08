#!/usr/bin/env python3
"""Mirror a project's repo docs into the vault as Obsidian notes.

Usage (from anywhere):
    python3 .scripts/sync_repo_docs.py cloud-verification --api <api checkout> --web <web checkout>

PROJECTS says, per project, which repo files are mirrored and how their notes are named.

Each mirrored note is the source doc word for word, except that links become
wikilinks (to other mirrored notes) or GitHub URLs (to everything else). Edit
the repo, not the mirrored notes: the next sync overwrites them.

Design specs and implementation plans are not mirrored; links to them become GitHub URLs.
"""
import argparse
import posixpath
import re
import subprocess
import sys
from datetime import date
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote

@dataclass(frozen=True)
class Rule:
    """Which repo files a note family takes, and how its notes are named."""

    glob: str  # repo-relative, non-recursive
    name: str  # format string: {repo}, {title}, {number}
    subdir: str = ""  # folder under the repo folder
    title: Optional[str] = None  # fixed title instead of one from the file name
    strip_suffix: str = ""  # removed from the file stem first, e.g. "-roadmap"
    numbered: bool = False  # stem "NNNN-slug": {number} is NNNN, the title comes from slug
    secret_word_ok: bool = False  # note names may contain "secret" (decision-record titles)


@dataclass(frozen=True)
class Repo:
    key: str  # command-line flag: --<key>
    name: str  # GitHub repo name and note prefix
    folder: str  # folder inside the project folder; "" is the project folder itself
    rules: Tuple[Rule, ...]  # first match wins
    skip: Tuple[str, ...] = ()


@dataclass(frozen=True)
class Project:
    key: str  # command-line project name
    folder: str  # folder under 01_Projects/
    tag: str
    repos: Tuple[Repo, ...]

    def repo(self, key: str) -> Repo:
        return next(r for r in self.repos if r.key == key)


def _cv_repo(key: str, name: str, docs: str, extra: Tuple[Rule, ...] = ()) -> Repo:
    return Repo(
        key,
        name,
        name,
        (
            Rule("CHANGELOG.md", "{repo} - {title}", title="Changelog"),
            Rule(f"{docs}/superpowers/*.md", "{repo} Roadmap - {title}", strip_suffix="-roadmap"),
            *extra,
            Rule(f"{docs}/*.md", "{repo} - {title}"),
        ),
        skip=(f"{docs}/README.md",),
    )


PROJECTS: Dict[str, Project] = {
    p.key: p
    for p in (
        Project(
            "cloud-verification",
            "Cloud Verification",
            "cloud-verification",
            (
                _cv_repo("api", "cloudverification-api", "Docs"),
                _cv_repo("web", "cloudverification-web", "docs", (Rule("docs/rules/*.md", "{repo} - Rules - {title}"),)),
            ),
        ),
        Project(
            "modulith-backend",
            "modulith-backend",
            "modulith-backend",
            (
                Repo(
                    "repo",
                    "modulith-backend",
                    "",
                    (
                        Rule("CHANGELOG.md", "{repo} - {title}", title="Changelog"),
                        Rule("CONTRIBUTING.md", "{repo} - {title}", title="Contributing"),
                        Rule("docs/architecture/overview.md", "{repo} - {title}", title="Architecture"),
                        Rule("docs/services/api.md", "{repo} - {title}", title="API Service"),
                        Rule("docs/deployment/README.md", "{repo} - {title}", title="Deployment"),
                        Rule("docs/deployment/*.md", "{repo} Deployment - {title}"),
                        Rule("docs/building-blocks/*.md", "{repo} Building Block - {title}"),
                        Rule("docs/modules/*.md", "{repo} Module - {title}", subdir="Modules"),
                        Rule("docs/runbooks/*.md", "{repo} Runbook - {title}"),
                        Rule(
                            "docs/adr/[0-9][0-9][0-9][0-9]-*.md",
                            "{repo} ADR {number} - {title}",
                            subdir="Decisions",
                            numbered=True,
                            secret_word_ok=True,
                        ),
                        Rule("docs/*.md", "{repo} - {title}"),
                    ),
                    skip=("docs/README.md", "docs/runbooks/README.md", "docs/modules/_template.md", "docs/blueprint-review.md"),
                ),
            ),
        ),
    )
}


def repo_config(project_key: str, repo_key: str) -> Repo:
    return PROJECTS[project_key].repo(repo_key)


ACRONYMS = {
    "api": "API", "iis": "IIS", "pwa": "PWA", "i18n": "i18n", "id": "ID", "github": "GitHub",
    "sql": "SQL", "v1": "v1", "guids": "GUIDs", "ef": "EF", "openapi": "OpenAPI", "sqlclient": "SqlClient",
    "opentelemetry": "OpenTelemetry", "es256": "ES256", "jwt": "JWT", "signalr": "SignalR", "totp": "TOTP",
    "amr": "AMR", "mfa": "MFA", "http": "HTTP", "etag": "ETag", "sms": "SMS", "ffmpeg": "ffmpeg",
}
SMALL = {"a", "an", "and", "the", "of", "to", "from", "for", "in", "on", "by", "with", "per", "as", "over"}
OVERRIDES = {
    "deployment-iis": "IIS Deployment",
    "phone-number-sign-in": "Phone Number Sign-in",
    "version-1-0-and-what-the-package-promises": "Version 1.0 and What the Package Promises",
}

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


def rule_for(repo: Repo, rel_path: str) -> Optional[Rule]:
    """The first rule that takes rel_path, or None when the file is not mirrored."""
    if rel_path in repo.skip:
        return None
    return next((r for r in repo.rules if _match(rel_path, r.glob)), None)


def note_for(repo: Repo, rel_path: str) -> Optional[Tuple[str, str]]:
    """The (note name, subdir) a repo file is mirrored to, or None if it is not mirrored."""
    rule = rule_for(repo, rel_path)
    if rule is None:
        return None
    stem = Path(rel_path).stem
    if rule.strip_suffix and stem.endswith(rule.strip_suffix):
        stem = stem[: -len(rule.strip_suffix)]
    number = ""
    if rule.numbered:
        m = re.match(r"^(\d+)-(.+)$", stem)
        if m:
            number, stem = m.group(1), m.group(2)
    title = rule.title or title_case(stem)
    return rule.name.format(repo=repo.name, title=title, number=number), rule.subdir


def list_sources(repo: Repo, checkout: Path) -> List[str]:
    """Repo-relative POSIX paths of every file in the checkout that is mirrored."""
    patterns = [r.glob for r in repo.rules]
    found = set()
    for pattern in filter(None, patterns):
        for f in checkout.glob(pattern):
            rel = f.relative_to(checkout).as_posix()
            if f.is_file() and note_for(repo, rel) is not None:
                found.add(rel)
    return sorted(found)


# ---------------------------------------------------------------- links

FENCE = re.compile(r"^\s*(```+|~~~+)(.*)$")
TABLE_DELIMITER = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)+\|?\s*$|^\s*\|\s*:?-+:?\s*\|\s*$")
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
    """Yield (line, in_fence) for every line.

    A fence closes only on a line of the same character, at least as long as the opening, with nothing
    after it (CommonMark), so a ```` fence can show a ``` fence inside it.
    """
    fence = None
    for line in markdown.split("\n"):
        m = FENCE.match(line)
        if m:
            marker, rest = m.group(1), m.group(2)
            if fence is None:
                fence = marker
                yield line, True
                continue
            if marker[0] == fence[0] and len(marker) >= len(fence) and not rest.strip():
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
    repo: Repo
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
            return f"[{text}]({ctx.blob_base}/{ctx.source_path}#{anchor})"
        return _wikilink("", heading, text, in_table)

    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(ctx.source_path), path))
    if resolved == ".." or resolved.startswith("../") or resolved.startswith("/"):
        ctx.warnings.append(f"{ctx.source_path}: link {target} leaves the repo")
        return None

    note = note_for(ctx.repo, resolved)
    if note is None:
        suffix = f"#{anchor}" if anchor else ""
        return f"[{text}]({ctx.blob_base}/{resolved}{suffix})"

    heading = None
    if anchor:
        heading = ctx.headings.get(resolved, {}).get(anchor.lower())
        if heading is None:
            ctx.warnings.append(f"{ctx.source_path}: no heading for #{anchor} in {resolved}")
    if text.strip("`") in (posixpath.basename(resolved), path):  # link text is just the file name
        text = f"{note[0]}#{heading}" if heading else note[0]
    return _wikilink(note[0], heading, text, in_table)


def _rewrite_line(line: str, ctx: LinkContext, in_table: bool) -> str:
    spans = [m.span() for m in CODE_SPAN.finditer(line)]
    in_table = in_table or line.lstrip().startswith("|")

    def replace(m):
        start = m.start()
        if any(a < start < b for a, b in spans):
            return m.group(0)
        new = _rewrite_one(m.group(1), m.group(2), ctx, in_table)
        return m.group(0) if new is None else new

    return MD_LINK.sub(replace, line)


def rewrite_links(markdown: str, ctx: LinkContext) -> str:
    """Rewrite every Markdown link outside code into a wikilink or a GitHub URL."""
    lines = list(_outside_fences(markdown))
    rows = _table_rows(lines)
    out = []
    for i, (line, in_fence) in enumerate(lines):
        out.append(line if in_fence else _rewrite_line(line, ctx, i in rows))
    return "\n".join(out)


def _table_rows(lines) -> set:
    """Indexes of lines in a GFM table, found by its delimiter row, so rows without a leading | count."""
    rows = set()
    for i in range(1, len(lines)):
        line, in_fence = lines[i]
        header, header_fenced = lines[i - 1]
        if in_fence or header_fenced or "|" not in header or not TABLE_DELIMITER.match(line):
            continue
        rows.update((i - 1, i))
        j = i + 1
        while j < len(lines) and not lines[j][1] and lines[j][0].strip() and "|" in lines[j][0]:
            rows.add(j)
            j += 1
    return rows


# ---------------------------------------------------------------- sync

SECRET_NAME = re.compile(r"secret|api_key", re.I)
SECRET_BODY = [
    # Placeholders (<…>, {…}, $var, …), flags and a PowerShell prompt for the value are not secrets.
    re.compile(
        r"\b(?:password|pwd)\s*=\s*[\"']?"
        r"(?!<|\{|\$|…|\.\.\.|(?:true|false|null|Read-Host)\b)"
        r"[^;\s\"'<>`…]{3,}",
        re.I,
    ),
    # A key header alone is prose; a header followed by a base64 body is a key, also on one line,
    # JSON-escaped (\n), indented or quoted.
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:\\n|[\s>\"'|]){1,12}[A-Za-z0-9+/=]{40,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
]


SECRET_KINDS = ["password assignment", "private key", "Google API key"]  # the message never quotes the match


class SyncError(Exception):
    """The sync found a reason to stop before writing anything."""


@dataclass
class RepoInfo:
    url: str  # https://github.com/<org>/<repo>, no .git
    commit: str  # full SHA


@dataclass
class SyncResult:
    added: List[str] = field(default_factory=list)
    changed: List[str] = field(default_factory=list)
    removed: List[str] = field(default_factory=list)
    unchanged: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def _git(checkout: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(checkout), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def repo_info(checkout: Path) -> RepoInfo:
    url = _git(checkout, "remote", "get-url", "origin")
    url = re.sub(r"^git@github\.com:", "https://github.com/", url)
    url = re.sub(r"\.git$", "", url)
    return RepoInfo(url, _git(checkout, "rev-parse", "HEAD"))


def doc_commit(checkout: Path, rel_path: str) -> str:
    """The last commit that touched rel_path, or "" when the checkout has no git history for it."""
    try:
        return _git(checkout, "log", "-1", "--format=%H", "--", rel_path)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def find_secrets(note_name: str, body: str, check_name: bool = True) -> List[str]:
    """Reasons this note must not reach the vault; empty when it is clean."""
    reasons = []
    if check_name and SECRET_NAME.search(note_name):
        reasons.append(f"{note_name}: name contains 'secret' or 'api_key' (git-ignored)")
    for kind, pattern in zip(SECRET_KINDS, SECRET_BODY):
        m = pattern.search(body)
        if m:
            line = body.count("\n", 0, m.start()) + 1
            reasons.append(f"{note_name}: looks like a {kind} on line {line} of the source doc")
    return reasons


def render_note(project: Project, repo: Repo, rel_path: str, body: str, info: RepoInfo, created: str, synced: str) -> str:
    name = repo.name
    tags = ", ".join([project.tag] + ([name] if name != project.tag else []) + ["mirror"])
    source = f"{info.url}/blob/{info.commit}/{rel_path}"
    return (
        "---\n"
        f"created: {created}\n"
        f"synced: {synced}\n"
        f"tags: [{tags}]\n"
        "status: mirror\n"
        f"source: {source}\n"
        "---\n\n"
        f"> [!info] Mirrored from [{rel_path}]({source}) at `{info.commit[:7]}`. "
        f"Edit the repo, not this note; the next sync overwrites it. Back to [[{name}]].\n\n"
        f"{body}"
    )


def _frontmatter(text: str) -> Dict[str, str]:
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        return {}
    meta = {}
    for line in lines[1:]:
        if line == "---":
            break
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    return meta


def _without_synced(text: str) -> str:
    return re.sub(r"^synced: .*\n", "", text, count=1, flags=re.M)


def sync(project: Project, checkouts: Dict[str, Path], infos: Dict[str, RepoInfo], project_dir: Path, today: str) -> SyncResult:
    """Mirror every doc of the given checkouts into project_dir. Writes nothing if it finds a reason to stop."""
    result = SyncResult()
    planned = []  # (path, repo, rel_path, body, RepoInfo pinned to the doc's commit)
    problems: List[str] = []

    for repo_key, checkout in checkouts.items():
        repo = project.repo(repo_key)
        info = infos[repo_key]
        repo_name = repo.name
        if not info.url.rstrip("/").lower().endswith("/" + repo_name):
            problems.append(f"{checkout} is {info.url}, not {repo_name}: check the --{repo.key} path")
            continue
        sources = list_sources(repo, checkout)
        if not sources:
            problems.append(f"{checkout} has no {repo_name} docs to mirror: check the --{repo.key} path")
            continue
        texts = {rel: (checkout / rel).read_text(encoding="utf-8") for rel in sources}
        headings = {rel: heading_index(text) for rel, text in texts.items()}
        for rel in sources:
            name, subdir = note_for(repo, rel)
            # Pin each note to the last commit that touched its doc, so a code-only commit changes no note.
            doc_info = RepoInfo(info.url, doc_commit(checkout, rel) or info.commit)
            ctx = LinkContext(repo, rel, f"{doc_info.url}/blob/{doc_info.commit}", headings, [])
            body = rewrite_links(texts[rel], ctx)
            result.warnings.extend(ctx.warnings)
            problems.extend(find_secrets(name, texts[rel], check_name=not rule_for(repo, rel).secret_word_ok))
            path = project_dir / repo.folder / subdir / f"{name}.md"
            if path.exists() and _frontmatter(path.read_text(encoding="utf-8")).get("status") != "mirror":
                problems.append(f"{path.relative_to(project_dir)}: exists and is not a mirrored note")
            planned.append((path, repo, rel, body, doc_info))

    if problems:
        raise SyncError("\n".join(problems))

    written = set()
    for path, repo, rel, body, doc_info in planned:
        written.add(path)
        shown = str(path.relative_to(project_dir))
        if path.exists():
            old = path.read_text(encoding="utf-8")
            created = _frontmatter(old).get("created", today)
            new = render_note(project, repo, rel, body, doc_info, created, today)
            if _without_synced(old) == _without_synced(new):
                result.unchanged.append(shown)
                continue
            result.changed.append(shown)
        else:
            new = render_note(project, repo, rel, body, doc_info, today, today)
            result.added.append(shown)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")

    # Sweep only the folders the rules write to, so a copy kept elsewhere (Research/) and hand-made folders stay.
    for repo_key in checkouts:
        repo = project.repo(repo_key)
        repo_dir = project_dir / repo.folder
        for folder in [repo_dir] + sorted({repo_dir / r.subdir for r in repo.rules if r.subdir}):
            if not folder.is_dir():
                continue
            for f in sorted(folder.glob("*.md")):
                if f not in written and _frontmatter(f.read_text(encoding="utf-8")).get("status") == "mirror":
                    f.unlink()
                    result.removed.append(str(f.relative_to(project_dir)))
            if folder != repo_dir and not any(folder.iterdir()):
                folder.rmdir()
    return result


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Mirror a project's repo docs into the vault.")
    projects = parser.add_subparsers(dest="project", required=True)
    for p in PROJECTS.values():
        sub = projects.add_parser(p.key, help=f"mirror the {p.folder} repos")
        for r in p.repos:
            sub.add_argument(f"--{r.key}", required=True, type=Path, help=f"checkout of {r.name}")
    args = parser.parse_args(argv)
    project = PROJECTS[args.project]

    vault = Path(__file__).resolve().parent.parent
    project_dir = vault / "01_Projects" / project.folder
    checkouts = {r.key: getattr(args, r.key).resolve() for r in project.repos}
    infos = {key: repo_info(co) for key, co in checkouts.items()}
    for key, co in checkouts.items():
        if not _git(co, "branch", "-r", "--contains", "HEAD"):
            print(f"warning: {repo_config(project.key, key).name} HEAD is not pushed; its GitHub links will 404 until it is")

    try:
        result = sync(project, checkouts, infos, project_dir, date.today().isoformat())
    except SyncError as e:
        print(f"sync stopped, nothing written:\n{e}", file=sys.stderr)
        return 1

    for label, paths in (("added", result.added), ("changed", result.changed), ("removed", result.removed)):
        for p in paths:
            print(f"{label}: {p}")
    for w in result.warnings:
        print(f"warning: {w}")
    print(
        f"added {len(result.added)}, changed {len(result.changed)}, "
        f"removed {len(result.removed)}, unchanged {len(result.unchanged)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

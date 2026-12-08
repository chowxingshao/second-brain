"""Tests for .scripts/sync_cloudverification_docs.py.

Run from the vault root: python3 -m unittest discover -s .scripts/tests -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sync_cloudverification_docs import list_sources, note_for  # noqa: E402


class NoteForTests(unittest.TestCase):
    def test_api_guide(self):
        self.assertEqual(
            note_for("api", "Docs/error-handling-and-logging.md"),
            ("cloudverification-api - Error Handling and Logging", ""),
        )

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
        self.assertEqual(
            note_for("api", "Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md"),
            ("cloudverification-api Spec - 2026-12-02 Server Settings from GitHub", ""),
        )

    def test_api_roadmaps(self):
        self.assertEqual(
            note_for("api", "Docs/superpowers/login-load-roadmap.md")[0], "cloudverification-api Roadmap - Login Load"
        )
        self.assertEqual(
            note_for("api", "Docs/superpowers/server-setup-check.md")[0],
            "cloudverification-api Roadmap - Server Setup Check",
        )

    def test_web_spec_strips_repo_name(self):
        self.assertEqual(
            note_for("web", "docs/superpowers/specs/2026-11-18-cloudverification-web-rebuild-design.md"),
            ("cloudverification-web Spec - 2026-11-18 Rebuild", "Specs"),
        )

    def test_web_spec_id(self):
        self.assertEqual(
            note_for("web", "docs/superpowers/specs/2026-11-27-staff-id-and-no-forced-password-change-design.md")[0],
            "cloudverification-web Spec - 2026-11-27 Staff ID and No Forced Password Change",
        )

    def test_web_roadmap_in_specs(self):
        self.assertEqual(
            note_for("web", "docs/superpowers/polish-roadmap.md"), ("cloudverification-web Roadmap - Polish", "Specs")
        )

    def test_web_rules(self):
        self.assertEqual(note_for("web", "docs/rules/icons.md")[0], "cloudverification-web - Rules - Icons")

    def test_overrides_and_acronyms(self):
        self.assertEqual(note_for("web", "docs/deployment-iis.md")[0], "cloudverification-web - IIS Deployment")
        self.assertEqual(note_for("web", "docs/pwa-and-push.md")[0], "cloudverification-web - PWA and Push")
        self.assertEqual(note_for("web", "docs/i18n.md")[0], "cloudverification-web - i18n")
        self.assertEqual(
            note_for("web", "docs/starting-a-new-project.md")[0], "cloudverification-web - Starting a New Project"
        )

    def test_sign_in_titles_hyphenated(self):
        self.assertEqual(
            note_for("web", "docs/superpowers/specs/2026-11-26-sign-in-page-design.md")[0],
            "cloudverification-web Spec - 2026-11-26 Sign-in Page",
        )
        self.assertEqual(
            note_for("web", "docs/superpowers/specs/2026-11-26-separate-sign-ins-design.md")[0],
            "cloudverification-web Spec - 2026-11-26 Separate Sign-ins",
        )

    def test_changelog(self):
        self.assertEqual(note_for("api", "CHANGELOG.md"), ("cloudverification-api - Changelog", ""))


def make_files(root, paths, text="# x\n"):
    for p in paths:
        f = Path(root) / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)


class ListSourcesTests(unittest.TestCase):
    def test_counts_against_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_files(tmp, [
                "Docs/a.md",
                "Docs/README.md",
                "Docs/superpowers/x-roadmap.md",
                "Docs/superpowers/specs/2026-01-01-y-design.md",
                "Docs/superpowers/plans/2026-01-01-y.md",
                "CHANGELOG.md",
                "README.md",
            ])
            self.assertEqual(
                list_sources("api", Path(tmp)),
                sorted([
                    "CHANGELOG.md",
                    "Docs/a.md",
                    "Docs/superpowers/specs/2026-01-01-y-design.md",
                    "Docs/superpowers/x-roadmap.md",
                ]),
            )


from sync_cloudverification_docs import LinkContext, _outside_fences, github_slug, heading_index, rewrite_links  # noqa: E402

API_BLOB = "https://github.com/greenstem-web/cloudverification-api/blob/abc123"


def ctx(source="Docs/architecture.md", headings=None):
    return LinkContext(
        "api",
        source,
        API_BLOB,
        headings or {"Docs/authentication.md": heading_index("## `AuthenticationMiddleware`\n## Web sessions\n")},
        [],
    )


class SlugTests(unittest.TestCase):
    def test_github_slug_strips_code_and_punctuation(self):
        self.assertEqual(
            github_slug("Staff login `POST /api/web/auth/staff/login` (`[EnableRateLimiting]`)"),
            "staff-login-post-apiwebauthstafflogin-enableratelimiting",
        )

    def test_duplicate_headings_get_suffix(self):
        idx = heading_index("## Notes\n## Notes\n")
        self.assertIn("notes", idx)
        self.assertIn("notes-1", idx)

    def test_headings_in_code_fences_ignored(self):
        self.assertEqual(heading_index("```\n# not a heading\n```\n"), {})


class RewriteTests(unittest.TestCase):
    def test_doc_link_with_anchor(self):
        self.assertEqual(
            rewrite_links("See [auth](authentication.md#authenticationmiddleware).", ctx()),
            "See [[cloudverification-api - Authentication#AuthenticationMiddleware|auth]].",
        )

    def test_alias_dropped_when_same_as_name(self):
        self.assertEqual(
            rewrite_links("[cloudverification-api - Authentication](authentication.md)", ctx()),
            "[[cloudverification-api - Authentication]]",
        )

    def test_filename_as_text_drops_alias(self):
        self.assertEqual(
            rewrite_links("in [authentication.md](authentication.md#web-sessions)", ctx()),
            "in [[cloudverification-api - Authentication#Web sessions]]",
        )

    def test_table_row_escapes_pipe(self):
        self.assertEqual(
            rewrite_links("| [auth](authentication.md) | x |", ctx()),
            "| [[cloudverification-api - Authentication\\|auth]] | x |",
        )

    def test_missing_anchor_warns(self):
        c = ctx()
        self.assertEqual(
            rewrite_links("[a](authentication.md#nope)", c), "[[cloudverification-api - Authentication|a]]"
        )
        self.assertEqual(len(c.warnings), 1)

    def test_unmirrored_file_goes_to_github(self):
        self.assertEqual(rewrite_links("[readme](../README.md)", ctx()), f"[readme]({API_BLOB}/README.md)")

    def test_plan_goes_to_github(self):
        self.assertEqual(
            rewrite_links("[p](superpowers/plans/2026-12-02-x.md)", ctx()),
            f"[p]({API_BLOB}/Docs/superpowers/plans/2026-12-02-x.md)",
        )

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
        c = LinkContext(
            "web",
            "docs/forms.md",
            "https://github.com/greenstem-web/cloudverification-web/blob/def456",
            {"docs/rules/forms.md": {}},
            [],
        )
        self.assertEqual(rewrite_links("[rules](rules/forms.md)", c), "[[cloudverification-web - Rules - Forms|rules]]")

    def test_escape_repo_root_unchanged_with_warning(self):
        c = ctx()
        s = "[x](../../other/thing.md)"
        self.assertEqual(rewrite_links(s, c), s)
        self.assertEqual(len(c.warnings), 1)


import subprocess  # noqa: E402

from sync_cloudverification_docs import RepoInfo, SyncError, find_secrets, repo_info, sync  # noqa: E402

INFO = RepoInfo("https://github.com/greenstem-web/cloudverification-api", "abc1234def")


class SyncTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.co = root / "checkout"
        self.proj = root / "project"
        self.proj.mkdir()
        make_files(self.co, ["Docs/authentication.md"], "# Authentication\n## Web sessions\nSee [arch](architecture.md).\n")
        make_files(self.co, ["Docs/architecture.md"], "# Architecture\n")
        make_files(self.co, ["CHANGELOG.md"], "# Changelog\n")
        self.repo_dir = self.proj / "cloudverification-api"
        self.note = self.repo_dir / "cloudverification-api - Authentication.md"

    def tearDown(self):
        self._tmp.cleanup()

    def run_sync(self, today="2026-12-08"):
        return sync({"api": self.co}, {"api": INFO}, self.proj, today)

    def test_first_sync_adds_notes(self):
        r = self.run_sync()
        self.assertEqual(len(r.added), 3)
        text = self.note.read_text()
        self.assertTrue(text.startswith("---\ncreated: 2026-12-08\nsynced: 2026-12-08\n"))
        self.assertIn("status: mirror", text)
        self.assertIn(
            "source: https://github.com/greenstem-web/cloudverification-api/blob/abc1234def/Docs/authentication.md",
            text,
        )
        self.assertIn("at `abc1234`.", text)
        self.assertIn("[[cloudverification-api - Architecture|arch]]", text)
        self.assertIn("Back to [[cloudverification-api]].", text)

    def test_resync_next_day_unchanged_writes_nothing(self):
        self.run_sync("2026-12-08")
        before = self.note.read_text()
        r = self.run_sync("2026-12-09")
        self.assertEqual(r.changed, [])
        self.assertEqual(len(r.unchanged), 3)
        self.assertEqual(self.note.read_text(), before)

    def test_changed_source_keeps_created_bumps_synced(self):
        self.run_sync("2026-12-08")
        (self.co / "Docs/authentication.md").write_text("# Authentication\nNew text.\n")
        r = self.run_sync("2026-12-09")
        self.assertEqual(len(r.changed), 1)
        text = self.note.read_text()
        self.assertIn("created: 2026-12-08", text)
        self.assertIn("synced: 2026-12-09", text)
        self.assertIn("New text.", text)

    def test_removed_source_deletes_mirror_only(self):
        self.run_sync()
        (self.co / "Docs/architecture.md").unlink()
        hand = self.repo_dir / "cloudverification-api.md"
        hand.write_text("---\nstatus: active\n---\n# hub\n")
        r = self.run_sync()
        self.assertEqual(len(r.removed), 1)
        self.assertFalse((self.repo_dir / "cloudverification-api - Architecture.md").exists())
        self.assertTrue(hand.exists())

    def test_refuses_to_overwrite_hand_written_note(self):
        self.repo_dir.mkdir()
        old = self.repo_dir / "cloudverification-api - Architecture.md"
        old.write_text("---\nstatus: active\n---\nold\n")
        with self.assertRaises(SyncError):
            self.run_sync()
        self.assertEqual(old.read_text(), "---\nstatus: active\n---\nold\n")
        self.assertFalse(self.note.exists())

    def test_secret_stops_sync_before_writing(self):
        (self.co / "Docs/architecture.md").write_text("Server=x;Password=hunter22;\n")
        with self.assertRaises(SyncError):
            self.run_sync()
        self.assertFalse(self.repo_dir.exists())

    def test_placeholder_password_is_not_a_secret(self):
        self.assertEqual(find_secrets("n", "Password=<your password>;"), [])

    def test_password_flag_is_not_a_secret(self):
        self.assertEqual(find_secrets("n", "row `Active` with `MustChangePassword = false`, deletes"), [])
        self.assertEqual(find_secrets("n", "Password = null"), [])

    def test_real_connection_string_password_is_a_secret(self):
        self.assertTrue(find_secrets("n", "Server=db;User Id=sa;Password=S3cr3t!;"))

    def test_secret_in_name(self):
        self.assertTrue(find_secrets("cloudverification-api - Secrets", ""))


class RepoInfoTests(unittest.TestCase):
    def test_normalises_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True)
            git("init", "-q")
            git("remote", "add", "origin", "git@github.com:greenstem-web/x.git")
            make_files(tmp, ["a.md"])
            git("add", ".")
            git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "x")
            info = repo_info(Path(tmp))
            self.assertEqual(info.url, "https://github.com/greenstem-web/x")
            self.assertEqual(len(info.commit), 40)


from sync_cloudverification_docs import doc_commit  # noqa: E402


def git_repo(path, remote):
    def git(*args):
        return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("remote", "add", "origin", remote)
    return git


def commit_all(git, msg):
    git("add", "-A")
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", msg)


class ReviewFixTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.proj = self.root / "project"
        self.proj.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_swapped_checkout_stops_sync(self):
        web = self.root / "web"
        make_files(web, ["docs/auth.md", "CHANGELOG.md"])
        git = git_repo(web, "https://github.com/greenstem-web/cloudverification-web.git")
        commit_all(git, "x")
        with self.assertRaises(SyncError):
            sync({"api": web}, {"api": repo_info(web)}, self.proj, "2026-12-08")
        self.assertFalse((self.proj / "cloudverification-api").exists())

    def test_checkout_without_docs_stops_sync(self):
        api = self.root / "api"
        make_files(api, ["src/x.cs"])
        git = git_repo(api, "https://github.com/greenstem-web/cloudverification-api.git")
        commit_all(git, "x")
        with self.assertRaises(SyncError):
            sync({"api": api}, {"api": repo_info(api)}, self.proj, "2026-12-08")

    def test_code_only_commit_changes_no_note(self):
        api = self.root / "api"
        make_files(api, ["Docs/architecture.md", "CHANGELOG.md"])
        git = git_repo(api, "https://github.com/greenstem-web/cloudverification-api.git")
        commit_all(git, "docs")
        first = doc_commit(api, "Docs/architecture.md")
        sync({"api": api}, {"api": repo_info(api)}, self.proj, "2026-12-08")
        make_files(api, ["Program.cs"], "// code\n")
        commit_all(git, "code only")
        r = sync({"api": api}, {"api": repo_info(api)}, self.proj, "2026-12-09")
        self.assertEqual(r.changed, [])
        note = (self.proj / "cloudverification-api" / "cloudverification-api - Architecture.md").read_text()
        self.assertIn(f"/blob/{first}/Docs/architecture.md", note)


if __name__ == "__main__":
    unittest.main()


class DeferredFixTests(unittest.TestCase):
    """Fixes from the 2026-12-08 review: long fences, pipe-less tables, missing same-note anchors, secret messages."""

    def test_four_backtick_fence_holds_a_three_backtick_fence(self):
        s = "````md\n```\n[a](authentication.md)\n```\n[b](authentication.md)\n````\nafter"
        self.assertEqual(rewrite_links(s, ctx()), s)

    def test_heading_inside_long_fence_ignored(self):
        self.assertEqual(heading_index("````\n```\n# not a heading\n```\n````\n# Real\n"), {"real": "Real"})

    def test_shorter_fence_does_not_close_longer(self):
        lines = [in_fence for _, in_fence in _outside_fences("````\n```\nx\n````\ny")]
        self.assertEqual(lines, [True, True, True, True, False])

    def test_table_without_leading_pipe_escapes_alias(self):
        s = "Note | Covers\n--- | ---\n[auth](authentication.md) | login"
        self.assertEqual(
            rewrite_links(s, ctx()).split("\n")[2],
            "[[cloudverification-api - Authentication\\|auth]] | login",
        )

    def test_pipe_in_prose_is_not_a_table(self):
        self.assertEqual(
            rewrite_links("a | b and [auth](authentication.md)", ctx()),
            "a | b and [[cloudverification-api - Authentication|auth]]",
        )

    def test_table_ends_at_blank_line(self):
        s = "a | b\n--- | ---\nx | y\n\n[auth](authentication.md) | not a table"
        self.assertEqual(
            rewrite_links(s, ctx()).split("\n")[4],
            "[[cloudverification-api - Authentication|auth]] | not a table",
        )

    def test_missing_same_note_anchor_goes_to_github(self):
        c = ctx(source="Docs/authentication.md")
        self.assertEqual(rewrite_links("[up](#nope)", c), f"[up]({API_BLOB}/Docs/authentication.md#nope)")
        self.assertEqual(len(c.warnings), 1)

    def test_secret_message_does_not_quote_the_secret(self):
        reasons = find_secrets("n", "intro\nServer=db;Password=S3cr3t!;\n")
        self.assertEqual(len(reasons), 1)
        self.assertNotIn("S3c", reasons[0])
        self.assertIn("line 2", reasons[0])

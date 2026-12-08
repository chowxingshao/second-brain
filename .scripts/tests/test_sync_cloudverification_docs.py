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


from sync_cloudverification_docs import LinkContext, github_slug, heading_index, rewrite_links  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()

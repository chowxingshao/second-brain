"""Tests for .scripts/sync_cloudverification_docs.py.

Run from the vault root: python3 -m unittest discover -s .scripts/tests -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sync_repo_docs import PROJECTS, list_sources, main, note_for, repo_config  # noqa: E402

API = repo_config("cloud-verification", "api")
WEB = repo_config("cloud-verification", "web")
CV = PROJECTS["cloud-verification"]


class NoteForTests(unittest.TestCase):
    def test_api_guide(self):
        self.assertEqual(
            note_for(API, "Docs/error-handling-and-logging.md"),
            ("cloudverification-api - Error Handling and Logging", ""),
        )

    def test_api_reference_acronym(self):
        self.assertEqual(note_for(API, "Docs/api-reference.md")[0], "cloudverification-api - API Reference")

    def test_docs_index_skipped(self):
        self.assertIsNone(note_for(API, "Docs/README.md"))

    def test_plans_skipped(self):
        self.assertIsNone(note_for(WEB, "docs/superpowers/plans/2026-11-25-app-shell.md"))

    def test_readme_and_claude_skipped(self):
        self.assertIsNone(note_for(WEB, "README.md"))
        self.assertIsNone(note_for(API, "CLAUDE.md"))

    def test_specs_skipped(self):
        self.assertIsNone(note_for(API, "Docs/superpowers/specs/2026-12-02-server-settings-from-github-design.md"))
        self.assertIsNone(note_for(WEB, "docs/superpowers/specs/2026-11-18-cloudverification-web-rebuild-design.md"))

    def test_api_roadmaps(self):
        self.assertEqual(
            note_for(API, "Docs/superpowers/login-load-roadmap.md")[0], "cloudverification-api Roadmap - Login Load"
        )
        self.assertEqual(
            note_for(API, "Docs/superpowers/server-setup-check.md")[0],
            "cloudverification-api Roadmap - Server Setup Check",
        )

    def test_web_roadmap_beside_guides(self):
        self.assertEqual(
            note_for(WEB, "docs/superpowers/polish-roadmap.md"), ("cloudverification-web Roadmap - Polish", "")
        )

    def test_web_rules(self):
        self.assertEqual(note_for(WEB, "docs/rules/icons.md")[0], "cloudverification-web - Rules - Icons")

    def test_overrides_and_acronyms(self):
        self.assertEqual(note_for(WEB, "docs/deployment-iis.md")[0], "cloudverification-web - IIS Deployment")
        self.assertEqual(note_for(WEB, "docs/pwa-and-push.md")[0], "cloudverification-web - PWA and Push")
        self.assertEqual(note_for(WEB, "docs/i18n.md")[0], "cloudverification-web - i18n")
        self.assertEqual(
            note_for(WEB, "docs/starting-a-new-project.md")[0], "cloudverification-web - Starting a New Project"
        )

    def test_changelog(self):
        self.assertEqual(note_for(API, "CHANGELOG.md"), ("cloudverification-api - Changelog", ""))


def make_files(root, paths, text="# x\n"):
    for p in paths:
        f = Path(root) / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)


class ConfigTests(unittest.TestCase):
    def test_repo_config_finds_both_cloud_verification_repos(self):
        self.assertEqual(API.name, "cloudverification-api")
        self.assertEqual(WEB.folder, "cloudverification-web")

    def test_cli_takes_project_then_repo_flags(self):
        with self.assertRaises(SystemExit):
            main(["cloud-verification", "--api", "x"])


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
                list_sources(API, Path(tmp)),
                sorted([
                    "CHANGELOG.md",
                    "Docs/a.md",
                    "Docs/superpowers/x-roadmap.md",
                ]),
            )


from sync_repo_docs import LinkContext, _outside_fences, github_slug, heading_index, rewrite_links  # noqa: E402

API_BLOB = "https://github.com/greenstem-web/cloudverification-api/blob/abc123"


def ctx(source="Docs/architecture.md", headings=None):
    return LinkContext(
        API,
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

    def test_spec_goes_to_github(self):
        self.assertEqual(
            rewrite_links("[s](superpowers/specs/2026-12-02-x-design.md)", ctx()),
            f"[s]({API_BLOB}/Docs/superpowers/specs/2026-12-02-x-design.md)",
        )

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
            WEB,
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

from sync_repo_docs import RepoInfo, SyncError, find_secrets, repo_info, sync  # noqa: E402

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
        return sync(CV, {"api": self.co}, {"api": INFO}, self.proj, today)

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


from sync_repo_docs import doc_commit  # noqa: E402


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
            sync(CV, {"api": web}, {"api": repo_info(web)}, self.proj, "2026-12-08")
        self.assertFalse((self.proj / "cloudverification-api").exists())

    def test_checkout_without_docs_stops_sync(self):
        api = self.root / "api"
        make_files(api, ["src/x.cs"])
        git = git_repo(api, "https://github.com/greenstem-web/cloudverification-api.git")
        commit_all(git, "x")
        with self.assertRaises(SyncError):
            sync(CV, {"api": api}, {"api": repo_info(api)}, self.proj, "2026-12-08")

    def test_code_only_commit_changes_no_note(self):
        api = self.root / "api"
        make_files(api, ["Docs/architecture.md", "CHANGELOG.md"])
        git = git_repo(api, "https://github.com/greenstem-web/cloudverification-api.git")
        commit_all(git, "docs")
        first = doc_commit(api, "Docs/architecture.md")
        sync(CV, {"api": api}, {"api": repo_info(api)}, self.proj, "2026-12-08")
        make_files(api, ["Program.cs"], "// code\n")
        commit_all(git, "code only")
        r = sync(CV, {"api": api}, {"api": repo_info(api)}, self.proj, "2026-12-09")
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


from sync_repo_docs import Project, Repo, Rule  # noqa: E402


class ModulithSecretTests(unittest.TestCase):
    """Placeholder passwords, PowerShell prompts, prose key headers and decision-record titles (2026-12-08)."""

    def test_ellipsis_placeholder_password_is_not_a_secret(self):
        self.assertEqual(find_secrets("n", "for example `localhost:6379,password=…,ssl=true`"), [])

    def test_powershell_password_from_a_command_is_not_a_secret(self):
        self.assertEqual(find_secrets("n", "$password = Read-Host -AsSecureString"), [])

    def test_powershell_password_literal_is_a_secret(self):
        self.assertTrue(find_secrets("n", '$password = "Hunter22!"'))

    def test_private_key_header_in_prose_is_not_a_secret(self):
        self.assertEqual(find_secrets("n", "The output (`-----BEGIN PRIVATE KEY-----` ...) is the PEM"), [])

    def test_private_key_with_body_is_a_secret(self):
        pem = "-----BEGIN PRIVATE KEY-----\nMIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQg" + "A" * 20 + "\n"
        self.assertTrue(find_secrets("n", pem))

    def test_name_check_can_be_skipped(self):
        self.assertEqual(
            find_secrets("modulith-backend ADR 0020 - Secrets in Cross Module Events", "", check_name=False), []
        )

    def test_secret_word_only_allowed_for_adr_rule(self):
        adr = Rule("docs/adr/*.md", "{repo} ADR {number} - {title}", subdir="Decisions", numbered=True, secret_word_ok=True)
        guide = Rule("docs/*.md", "{repo} - {title}")
        project = Project("demo", "demo", "demo", (Repo("repo", "demo", "", (adr, guide)),))
        info = {"repo": RepoInfo("https://github.com/x/demo", "abc1234def")}
        with tempfile.TemporaryDirectory() as tmp:
            co, proj = Path(tmp) / "co", Path(tmp) / "proj"
            proj.mkdir()
            make_files(co, ["docs/adr/0020-secrets-in-events.md"], "# Secrets in events\n")
            sync(project, {"repo": co}, info, proj, "2026-12-08")
            self.assertTrue((proj / "Decisions" / "demo ADR 0020 - Secrets in Events.md").exists())
            make_files(co, ["docs/secrets.md"], "# Secrets\n")
            with self.assertRaises(SyncError) as e:
                sync(project, {"repo": co}, info, proj, "2026-12-08")
            self.assertIn("demo - Secrets", str(e.exception))


from sync_repo_docs import render_note  # noqa: E402


class ModulithNamesTests(unittest.TestCase):
    def setUp(self):
        self.M = repo_config("modulith-backend", "repo")

    def test_adr_name_and_folder(self):
        self.assertEqual(
            note_for(self.M, "docs/adr/0004-sql-server-ordered-sequential-guids.md"),
            ("modulith-backend ADR 0004 - SQL Server Ordered Sequential GUIDs", "Decisions"),
        )

    def test_adr_acronyms_and_overrides(self):
        self.assertEqual(
            note_for(self.M, "docs/adr/0015-es256-jwt-with-configured-signing-keys.md")[0],
            "modulith-backend ADR 0015 - ES256 JWT with Configured Signing Keys",
        )
        self.assertEqual(
            note_for(self.M, "docs/adr/0043-version-1-0-and-what-the-package-promises.md")[0],
            "modulith-backend ADR 0043 - Version 1.0 and What the Package Promises",
        )
        self.assertEqual(
            note_for(self.M, "docs/adr/0041-phone-number-sign-in.md")[0], "modulith-backend ADR 0041 - Phone Number Sign-in"
        )

    def test_module_in_modules_folder(self):
        self.assertEqual(note_for(self.M, "docs/modules/auth.md"), ("modulith-backend Module - Auth", "Modules"))

    def test_fixed_titles(self):
        self.assertEqual(note_for(self.M, "docs/architecture/overview.md")[0], "modulith-backend - Architecture")
        self.assertEqual(note_for(self.M, "docs/services/api.md")[0], "modulith-backend - API Service")
        self.assertEqual(note_for(self.M, "CONTRIBUTING.md")[0], "modulith-backend - Contributing")
        self.assertEqual(note_for(self.M, "CHANGELOG.md")[0], "modulith-backend - Changelog")

    def test_deployment_readme_is_deployment(self):
        self.assertEqual(note_for(self.M, "docs/deployment/README.md"), ("modulith-backend - Deployment", ""))
        self.assertEqual(note_for(self.M, "docs/deployment/iis.md")[0], "modulith-backend Deployment - IIS")

    def test_families(self):
        self.assertEqual(
            note_for(self.M, "docs/building-blocks/shared-kernel.md")[0], "modulith-backend Building Block - Shared Kernel"
        )
        self.assertEqual(note_for(self.M, "docs/runbooks/lost-mfa-device.md")[0], "modulith-backend Runbook - Lost MFA Device")
        self.assertEqual(note_for(self.M, "docs/coding-conventions.md")[0], "modulith-backend - Coding Conventions")

    def test_skipped(self):
        for p in (
            "docs/README.md", "docs/runbooks/README.md", "docs/modules/_template.md", "docs/blueprint-review.md",
            "README.md", "CLAUDE.md", "BACKEND_TEMPLATE_BLUEPRINT.md", "docs/superpowers/specs/x-design.md",
        ):
            self.assertIsNone(note_for(self.M, p), p)

    def test_guides_glob_is_not_recursive(self):
        self.assertIsNone(note_for(self.M, "docs/superpowers/index/MAP.md"))

    def test_tags_not_repeated_for_single_repo_project(self):
        note = render_note(PROJECTS["modulith-backend"], self.M, "docs/releasing.md", "# x\n", INFO, "2026-12-08", "2026-12-08")
        self.assertIn("tags: [modulith-backend, mirror]\n", note)

    def test_single_repo_cleanup_keeps_hand_written_notes(self):
        info = {"repo": RepoInfo("https://github.com/x/modulith-backend", "abc1234def")}
        with tempfile.TemporaryDirectory() as tmp:
            co, proj = Path(tmp) / "co", Path(tmp) / "proj"
            make_files(co, ["docs/releasing.md"], "# Releasing\n")
            make_files(proj, ["modulith-backend.md", "Research/plan.md"], "---\nstatus: active\n---\n")
            make_files(proj, ["Decisions/modulith-backend ADR 0099 - Old.md"], "---\nstatus: mirror\n---\n")
            r = sync(PROJECTS["modulith-backend"], {"repo": co}, info, proj, "2026-12-08")
            self.assertEqual(r.removed, ["Decisions/modulith-backend ADR 0099 - Old.md"])
            self.assertTrue((proj / "modulith-backend.md").exists())
            self.assertTrue((proj / "Research" / "plan.md").exists())
            self.assertFalse((proj / "Decisions").exists())
            self.assertTrue((proj / "modulith-backend - Releasing.md").exists())


class FinalReviewFixTests(unittest.TestCase):
    """Findings from the 2026-12-08 whole-change review."""

    def test_convertto_securestring_literal_is_a_secret(self):
        self.assertTrue(find_secrets("n", '$password = ConvertTo-SecureString "P@ssw0rd!" -AsPlainText -Force'))

    def test_one_line_private_key_is_a_secret(self):
        self.assertTrue(find_secrets("n", 'PrivateKeyPem="-----BEGIN PRIVATE KEY----- MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQg"'))

    def test_json_escaped_private_key_is_a_secret(self):
        self.assertTrue(find_secrets("n", '"Pem": "-----BEGIN PRIVATE KEY-----\\nMIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQg"'))

    def test_indented_private_key_is_a_secret(self):
        self.assertTrue(find_secrets("n", "key: |\n  -----BEGIN PRIVATE KEY-----\n  MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQg\n"))

    def test_unnumbered_adr_folder_files_are_not_decision_records(self):
        M = repo_config("modulith-backend", "repo")
        self.assertIsNone(note_for(M, "docs/adr/README.md"))
        self.assertIsNone(note_for(M, "docs/adr/secrets-handling-guide.md"))

    def test_cleanup_keeps_mirror_copies_and_folders_outside_rule_folders(self):
        info = {"repo": RepoInfo("https://github.com/x/modulith-backend", "abc1234def")}
        with tempfile.TemporaryDirectory() as tmp:
            co, proj = Path(tmp) / "co", Path(tmp) / "proj"
            make_files(co, ["docs/releasing.md"], "# Releasing\n")
            make_files(proj, ["Research/annotated copy.md"], "---\nstatus: mirror\n---\nmy notes\n")
            (proj / "Chats").mkdir(parents=True)
            r = sync(PROJECTS["modulith-backend"], {"repo": co}, info, proj, "2026-12-08")
            self.assertEqual(r.removed, [])
            self.assertTrue((proj / "Research" / "annotated copy.md").exists())
            self.assertTrue((proj / "Chats").is_dir())

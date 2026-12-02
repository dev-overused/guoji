from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from guoji.cli import main


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class FakeTty(io.StringIO):
    def isatty(self) -> bool:
        return True


class GuojiTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._cwd = os.getcwd()
        os.chdir(self.root)

        (self.root / "src").mkdir()
        (self.root / "src" / "app.txt").write_text("one\n", encoding="utf-8")
        (self.root / "README.md").write_text("readme\n", encoding="utf-8")
        (self.root / "node_modules").mkdir()
        (self.root / "node_modules" / "dep.js").write_text("dep\n", encoding="utf-8")
        (self.root / ".git").mkdir()
        (self.root / ".git" / "HEAD").write_text("ref\n", encoding="utf-8")

    def tearDown(self):
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def start(self, *extra):
        code, out, err = run_cli(["start", *extra])
        self.assertEqual(code, 0, err or out)
        return out

    def test_start_copies_sources_and_skips_ignored_dirs(self):
        self.start()
        baseline = self.root / ".guoji" / "baseline"

        self.assertTrue((self.root / ".guoji" / "manifest.json").is_file())
        self.assertTrue((baseline / "src" / "app.txt").is_file())
        self.assertFalse((baseline / "node_modules").exists())
        self.assertFalse((baseline / ".git").exists())

    def test_status_reports_added_modified_deleted(self):
        self.start()
        (self.root / "src" / "app.txt").write_text("two\n", encoding="utf-8")
        (self.root / "new.txt").write_text("new\n", encoding="utf-8")
        (self.root / "README.md").unlink()

        code, out, err = run_cli(["status"])

        self.assertEqual(code, 0, err)
        self.assertIn("A new.txt", out)
        self.assertIn("M src/app.txt", out)
        self.assertIn("D README.md", out)

    def test_status_errors_without_sandbox(self):
        code, out, err = run_cli(["status"])

        self.assertEqual(code, 1)
        self.assertIn("sandbox is not running", err)

    def test_diff_shows_unified_patch(self):
        self.start()
        (self.root / "src" / "app.txt").write_text("two\n", encoding="utf-8")

        code, out, err = run_cli(["diff"])

        self.assertEqual(code, 0, err)
        self.assertIn("--- a/src/app.txt", out)
        self.assertIn("+++ b/src/app.txt", out)
        self.assertIn("-one", out)
        self.assertIn("+two", out)

    def test_restore_discard_restores_everything(self):
        self.start()
        (self.root / "src" / "app.txt").write_text("two\n", encoding="utf-8")
        (self.root / "README.md").unlink()
        (self.root / "src" / "deep").mkdir()
        (self.root / "src" / "deep" / "new.py").write_text("print(1)\n", encoding="utf-8")

        code, out, err = run_cli(["restore", "--discard"])

        self.assertEqual(code, 0, err)
        self.assertEqual((self.root / "src" / "app.txt").read_text(encoding="utf-8"), "one\n")
        self.assertEqual((self.root / "README.md").read_text(encoding="utf-8"), "readme\n")
        self.assertFalse((self.root / "src" / "deep").exists())
        self.assertFalse((self.root / ".guoji").exists())

    def test_restore_apply_keeps_changes(self):
        self.start()
        (self.root / "src" / "app.txt").write_text("two\n", encoding="utf-8")
        (self.root / "new.txt").write_text("new\n", encoding="utf-8")

        code, out, err = run_cli(["restore", "--apply"])

        self.assertEqual(code, 0, err)
        self.assertEqual((self.root / "src" / "app.txt").read_text(encoding="utf-8"), "two\n")
        self.assertTrue((self.root / "new.txt").exists())
        self.assertFalse((self.root / ".guoji").exists())

    def test_restore_needs_decision_when_not_interactive(self):
        self.start()
        (self.root / "src" / "app.txt").write_text("two\n", encoding="utf-8")

        with mock.patch.object(sys, "stdin", io.StringIO("")):
            code, out, err = run_cli(["restore"])

        self.assertEqual(code, 2)
        self.assertIn("--apply", err)
        self.assertTrue((self.root / ".guoji").exists())

    def test_restore_interactive_discard(self):
        self.start()
        (self.root / "src" / "app.txt").write_text("two\n", encoding="utf-8")

        with mock.patch.object(sys, "stdin", FakeTty("d\n")):
            code, out, err = run_cli(["restore"])

        self.assertEqual(code, 0, err)
        self.assertEqual((self.root / "src" / "app.txt").read_text(encoding="utf-8"), "one\n")
        self.assertFalse((self.root / ".guoji").exists())

    def test_start_twice_is_an_error(self):
        self.start()

        code, out, err = run_cli(["start"])

        self.assertEqual(code, 1)
        self.assertIn("already running", err)

    def test_start_force_rebases_snapshot(self):
        self.start()
        (self.root / "src" / "app.txt").write_text("two\n", encoding="utf-8")

        code, out, err = run_cli(["start", "--force"])
        self.assertEqual(code, 0, err)

        code, out, err = run_cli(["status"])
        self.assertEqual(code, 0, err)
        self.assertIn("No changes", out)

    def test_start_adds_sandbox_to_existing_gitignore(self):
        gitignore = self.root / ".gitignore"
        gitignore.write_text("node_modules\n", encoding="utf-8")

        out = self.start()

        self.assertIn("Added `.guoji/` to .gitignore.", out)
        self.assertEqual(
            gitignore.read_text(encoding="utf-8"), "node_modules\n.guoji/\n"
        )
        self.assertTrue((self.root / ".guoji" / "baseline" / ".gitignore").is_file())

        code, status_out, err = run_cli(["status"])
        self.assertEqual(code, 0, err)
        self.assertIn("No changes", status_out)

    def test_start_does_not_duplicate_gitignore_rule(self):
        gitignore = self.root / ".gitignore"
        gitignore.write_text(".guoji/\n", encoding="utf-8")

        out = self.start()

        self.assertEqual(gitignore.read_text(encoding="utf-8"), ".guoji/\n")
        self.assertNotIn("Added", out)

    def test_start_does_not_create_gitignore(self):
        self.start()

        self.assertFalse((self.root / ".gitignore").exists())

    def test_start_preserves_gitignore_line_endings(self):
        gitignore = self.root / ".gitignore"
        gitignore.write_bytes(b"node_modules\r\n")

        self.start()

        self.assertEqual(gitignore.read_bytes(), b"node_modules\r\n.guoji/\r\n")

    def test_default_ignore_skips_build_artifacts(self):
        artifacts = (
            "dist/pkg-0.1.0.tar.gz",
            "build/lib/app.py",
            "demo.egg-info/PKG-INFO",
            ".coverage",
            "htmlcov/index.html",
            "coverage.xml",
        )
        for relative in artifacts:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("generated\n", encoding="utf-8")

        self.start()

        baseline = self.root / ".guoji" / "baseline"
        for relative in artifacts:
            self.assertFalse((baseline / relative).exists(), relative)
        self.assertTrue((baseline / "src" / "app.txt").is_file())

    def test_guoji_json_extends_ignore(self):
        (self.root / "guoji.json").write_text('{"ignore": ["*.log"]}', encoding="utf-8")
        (self.root / "debug.log").write_text("log\n", encoding="utf-8")

        self.start()

        baseline = self.root / ".guoji" / "baseline"
        self.assertFalse((baseline / "debug.log").exists())
        self.assertTrue((baseline / "guoji.json").exists())

    def test_restore_without_changes_closes_sandbox(self):
        self.start()

        code, out, err = run_cli(["restore", "--dry-run"])
        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / ".guoji").exists())

        code, out, err = run_cli(["restore"])
        self.assertEqual(code, 0, err)
        self.assertFalse((self.root / ".guoji").exists())

    def test_install_writes_command(self):
        code, out, err = run_cli(["install"])
        self.assertEqual(code, 0, err)

        target = self.root / ".opencode" / "commands" / "guoji.md"
        self.assertTrue(target.is_file())
        text = target.read_text(encoding="utf-8")
        self.assertIn("/guoji", text)
        self.assertIn("restore", text)

        code, out, err = run_cli(["install"])
        self.assertEqual(code, 0, err)
        self.assertIn("already installed", out)

    def test_init_installs_claude_command(self):
        code, out, err = run_cli(["init", "--agent", "claude"])

        self.assertEqual(code, 0, err)
        target = self.root / ".claude" / "commands" / "guoji.md"
        self.assertTrue(target.is_file())
        text = target.read_text(encoding="utf-8")
        self.assertIn("argument-hint", text)
        self.assertIn("restore --apply", text)

    def test_init_adds_sandbox_to_gitignore(self):
        gitignore = self.root / ".gitignore"
        gitignore.write_text("dist\n", encoding="utf-8")

        code, out, err = run_cli(["init", "--agent", "opencode"])

        self.assertEqual(code, 0, err)
        self.assertEqual(gitignore.read_text(encoding="utf-8"), "dist\n.guoji/\n")

    def test_init_installs_codex_skill(self):
        code, out, err = run_cli(["init", "--agent", "codex"])

        self.assertEqual(code, 0, err)
        target = self.root / ".codex" / "skills" / "guoji" / "SKILL.md"
        self.assertTrue(target.is_file())
        text = target.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: guoji"))
        self.assertIn("restore --discard", text)

    def test_init_all_agents(self):
        code, out, err = run_cli(["init", "--all"])

        self.assertEqual(code, 0, err)
        for relative in (
            (".opencode", "commands", "guoji.md"),
            (".claude", "commands", "guoji.md"),
            (".codex", "skills", "guoji", "SKILL.md"),
        ):
            self.assertTrue(self.root.joinpath(*relative).is_file(), relative)

    def test_init_accepts_comma_separated_agents(self):
        code, out, err = run_cli(["init", "--agent", "opencode,claude"])

        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / ".opencode" / "commands" / "guoji.md").is_file())
        self.assertTrue((self.root / ".claude" / "commands" / "guoji.md").is_file())
        self.assertFalse((self.root / ".codex").exists())

    def test_init_rejects_unknown_agent(self):
        code, out, err = run_cli(["init", "--agent", "nope"])

        self.assertEqual(code, 1)
        self.assertIn("unknown agent", err)

    def test_init_needs_agent_when_not_interactive(self):
        with mock.patch.object(sys, "stdin", io.StringIO("")):
            code, out, err = run_cli(["init"])

        self.assertEqual(code, 2)
        self.assertIn("--agent", err)

    def test_init_wizard_selects_agent(self):
        with mock.patch.object(sys, "stdin", FakeTty("2\np\n")):
            code, out, err = run_cli(["init"])

        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / ".claude" / "commands" / "guoji.md").is_file())
        self.assertFalse((self.root / ".opencode" / "commands" / "guoji.md").exists())


if __name__ == "__main__":
    unittest.main()

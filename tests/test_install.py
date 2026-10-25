"""Installation and packaging checks in isolated homes; no real user changes."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="thanos-install-test-")
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.env = dict(os.environ, HOME=str(self.home))
        self.env.pop("CODEX_HOME", None)

    def run_installer(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "install.py"), *args],
                              env=self.env, capture_output=True, text=True)

    def test_fresh_install_idempotency_and_uninstall_preserve_unrelated_data(self):
        unrelated = self.home / ".codex/skills/example/SKILL.md"
        unrelated.parent.mkdir(parents=True)
        unrelated.write_text("Keep this skill")
        report = self.home / ".local/state/cross-review/example/report.md"
        report.parent.mkdir(parents=True)
        report.write_text("Private review")
        self.assertEqual(self.run_installer().returncode, 0)
        runner = self.home / "bin/cross-review"
        self.assertEqual(runner.read_bytes(), (ROOT / "bin/cross-review").read_bytes())
        self.assertTrue(os.access(runner, os.X_OK))
        self.assertIn("already up to date", self.run_installer().stdout)
        self.assertEqual(self.run_installer("--uninstall").returncode, 0)
        self.assertFalse(runner.exists())
        self.assertFalse((self.home / ".codex/skills/thanos").exists())
        self.assertEqual(unrelated.read_text(), "Keep this skill")
        self.assertEqual(report.read_text(), "Private review")

    def test_preflight_refuses_collisions_before_any_install_and_replace_backs_up(self):
        skill = self.home / ".codex/skills/thanos/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("My local changes")
        result = self.run_installer()
        self.assertEqual(result.returncode, 1)
        self.assertFalse((self.home / "bin/cross-review").exists())
        self.assertEqual(skill.read_text(), "My local changes")
        self.assertEqual(self.run_installer("--replace").returncode, 0)
        backups = list((self.home / ".local/state/thanos/backups").glob("*/skills/thanos/SKILL.md"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "My local changes")

    def test_custom_codex_home_and_modified_uninstall_are_preserved(self):
        self.env["CODEX_HOME"] = str(self.home / "custom codex")
        self.assertEqual(self.run_installer().returncode, 0)
        skill = self.home / "custom codex/skills/thanos/SKILL.md"
        skill.write_text("Customized skill")
        self.assertEqual(self.run_installer("--uninstall").returncode, 1)
        self.assertEqual(skill.read_text(), "Customized skill")
        self.assertFalse((self.home / "bin/cross-review").exists())

    def test_symlink_file_is_not_followed_even_with_replace(self):
        external = self.home / "original.py"
        external.write_text("Untouched source")
        runner = self.home / "bin/cross-review"
        runner.parent.mkdir()
        runner.symlink_to(external)
        self.assertEqual(self.run_installer("--replace").returncode, 1)
        self.assertEqual(external.read_text(), "Untouched source")

    def test_linked_skill_folder_is_not_followed(self):
        external = self.home / "source-skill"
        external.mkdir()
        original = (ROOT / "skills/thanos/SKILL.md").read_bytes()
        (external / "SKILL.md").write_bytes(original)
        (external / "agents").mkdir()
        skill = self.home / ".codex/skills/thanos"
        skill.parent.mkdir(parents=True)
        skill.symlink_to(external)
        self.assertEqual(self.run_installer("--replace").returncode, 1)
        self.assertEqual((external / "SKILL.md").read_bytes(), original)
        self.assertFalse((self.home / "bin/cross-review").exists())
        self.assertEqual(self.run_installer("--uninstall").returncode, 1)
        self.assertEqual((external / "SKILL.md").read_bytes(), original)
        self.assertTrue((external / "agents").is_dir())

    def test_archive_is_allowlisted_reproducible_and_extracts_with_valid_checksum(self):
        archives = []
        for output in (self.home / "package-one", self.home / "package-two"):
            result = subprocess.run([sys.executable, str(ROOT / "scripts/package.py"),
                                     "--output", str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            archive = next(output.glob("*.zip"))
            archives.append(archive.read_bytes())
            checksum = next(output.glob("*.sha256")).read_text().split()[0]
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), checksum)
            with zipfile.ZipFile(archive) as bundle:
                self.assertEqual(len(bundle.namelist()), 14)
                self.assertIsNone(bundle.testzip())
                self.assertFalse(any("__pycache__" in name or "reports/" in name for name in bundle.namelist()))
                bundle.extractall(output)
            extracted = output / "thanos-0.1.0"
            check = subprocess.run([sys.executable, str(extracted / "bin/cross-review"), "run", "--help"],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            install = subprocess.run([sys.executable, str(extracted / "install.py")],
                                     env=self.env, capture_output=True, text=True)
            self.assertEqual(install.returncode, 0, install.stderr)
        self.assertEqual(archives[0], archives[1])


if __name__ == "__main__":
    unittest.main()

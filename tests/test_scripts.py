import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


class LibraryTest(unittest.TestCase):
    """Runs the commands against a throwaway library and home folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "repo"
        self.home = self.root / "home"
        self.home.mkdir()
        shutil.copytree(SCRIPTS, self.repo / "scripts")

    def add_skill(self, category, name, front_name=None):
        folder = self.repo / "categories" / category / "skills" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {front_name or name}\ndescription: Test.\n---\n\nBody.\n"
        )
        return folder

    def run_script(self, script, *args):
        return subprocess.run(
            [sys.executable, str(self.repo / "scripts" / script), *args],
            env={**os.environ, "HOME": str(self.home)},
            capture_output=True,
            text=True,
        )


class LinkTest(LibraryTest):
    def test_links_category_for_both_locations(self):
        skill = self.add_skill("ai", "alpha")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.home / ".agents/skills/alpha").resolve(), skill)
        self.assertEqual(
            (self.home / ".claude/skills/black-ai").resolve(), self.repo / "categories/ai"
        )

    def test_never_overwrites_a_skill_already_there(self):
        self.add_skill("ai", "alpha")
        beta = self.add_skill("ai", "beta")
        theirs = self.home / ".agents/skills/alpha"
        theirs.mkdir(parents=True)
        (theirs / "SKILL.md").write_text("theirs")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 1)
        self.assertIn(str(theirs), result.stderr)
        self.assertFalse(theirs.is_symlink())
        self.assertEqual((theirs / "SKILL.md").read_text(), "theirs")
        self.assertEqual((self.home / ".agents/skills/beta").resolve(), beta)

    def test_running_it_again_succeeds(self):
        self.add_skill("ai", "alpha")
        self.run_script("link.py", "ai")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_an_unknown_category_links_nothing(self):
        result = self.run_script("link.py", "nope")

        self.assertEqual(result.returncode, 1)
        self.assertIn("nope", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])


class CheckTest(LibraryTest):
    def test_passes_when_names_are_unique(self):
        self.add_skill("ai", "alpha")
        self.add_skill("cloud", "beta")

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_a_name_used_in_two_categories(self):
        self.add_skill("ai", "alpha")
        self.add_skill("cloud", "alpha")

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 1)
        self.assertIn("categories/ai/skills/alpha", result.stderr)
        self.assertIn("categories/cloud/skills/alpha", result.stderr)

    def test_rejects_a_name_that_differs_from_its_folder(self):
        self.add_skill("ai", "alpha")
        self.add_skill("cloud", "beta", front_name="alpha")

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 1)
        self.assertIn("categories/cloud/skills/beta", result.stderr)

    def test_linking_is_refused_while_names_clash(self):
        self.add_skill("ai", "alpha")
        self.add_skill("cloud", "alpha")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(list(self.home.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "categories/ai/skills/skill-builder/scripts/docs.py"


def run(folder, *args):
    return subprocess.run([sys.executable, str(SCRIPT), str(folder), *args], capture_output=True, text=True)


class Docs(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.page("README.md", "# Docs\n\n[One](one/README.md) and [Two](two/README.md)\n")
        self.page("one/README.md", "# One\n\n[How](how-to.md), see [Two](../two/README.md)\n")
        self.page("one/how-to.md", "# Use one\n")
        self.page("two/README.md", "# Two\n")

    def page(self, name, text):
        path = self.folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, "utf-8")

    def text(self, name):
        return (self.folder / name).read_text("utf-8")

    def test_navigation_follows_the_links_top_and_bottom(self):
        self.assertEqual(run(self.folder).returncode, 0)
        how = self.text("one/how-to.md")
        steps = "← [One](README.md) · [Two →](../two/README.md)"
        crumbs = "[Docs](../README.md) › [One](README.md) › **Use one**"
        self.assertEqual(how.count(f"{steps}\n\n{crumbs}"), 2)
        self.assertTrue(how.startswith("<!-- nav -->"))
        self.assertTrue(how.endswith("<!-- /nav -->\n"))

    def test_writing_twice_changes_nothing_and_the_check_passes(self):
        run(self.folder)
        first = self.text("one/README.md")
        run(self.folder)
        self.assertEqual(self.text("one/README.md"), first)
        self.assertEqual(run(self.folder, "--check").returncode, 0)

    def test_check_fails_without_changing_a_file(self):
        result = run(self.folder, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("navigation is out of date", result.stderr)
        self.assertNotIn("<!-- nav -->", self.text("README.md"))

    def test_broken_link_and_unlinked_page_are_reported(self):
        self.page("two/README.md", "# Two\n\n[gone](gone.md) `[not a link](nor.md)`\n")
        self.page("two/lost.md", "# Lost\n")
        run(self.folder)
        result = run(self.folder, "--check")
        self.assertIn("missing file: gone.md", result.stderr)
        self.assertIn("lost.md: not linked", result.stderr)
        self.assertNotIn("nor.md", result.stderr)

    def test_titled_link_is_checked_and_navigation_at_the_end_is_not_doubled(self):
        self.page("two/README.md", '# Two\n\n[gone](gone.md "Gone")\n')
        run(self.folder)
        self.page("two/README.md", self.text("two/README.md").rstrip("\n"))
        result = run(self.folder)
        self.assertIn("missing file: gone.md", result.stderr)
        self.assertEqual(self.text("two/README.md").count("<!-- nav -->"), 2)

    def test_the_library_documentation_is_up_to_date(self):
        result = run(REPO / "docs/skills", "--check")
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()

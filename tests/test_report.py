import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "categories/ai/skills/skill-report/scripts/report.py"
spec = importlib.util.spec_from_file_location("report", SCRIPT)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


class Report(unittest.TestCase):
    def test_version_of_each_installed_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            for place, number in ((".agents/skills/demo", "1.0.0"),
                                  (".claude/plugins/cache/blackskills/black-ai/0.1.0/skills/demo", "1.2.0")):
                (home / place).mkdir(parents=True)
                (home / place / "SKILL.md").write_text(
                    f'---\nname: demo\nmetadata:\n  version: "{number}"\n---\n', "utf-8")
            self.assertEqual(report.installed("demo", home), ["1.0.0", "1.2.0"])
            self.assertEqual(report.installed("other", home), [])

    def test_only_skills_of_the_library(self):
        paths = ["categories/ai/skills/demo/SKILL.md", "docs/skills/other/SKILL.md"]
        self.assertTrue(report.in_library("demo", paths))
        self.assertFalse(report.in_library("other", paths))

    def test_reports_match_on_the_title(self):
        issues = [{"title": "demo: wrong order"}, {"title": "demo-two: wrong"}, {"title": "other: demo"}]
        self.assertEqual(report.reports_of("demo", issues), issues[:1])


if __name__ == "__main__":
    unittest.main()

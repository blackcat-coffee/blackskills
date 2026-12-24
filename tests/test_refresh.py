import json
import subprocess
import sys
import unittest

from test_scripts import LibraryTest

URL = "https://github.com/someone/skills"
LICENCE = "MIT License\n\nCopyright (c) Someone\n"
UPSTREAM = "---\nname: thing\n---\n\n# Thing\n\nFirst rule.\n\nKeep.\n\nKeep too.\n\nLast rule.\n"

# A stand-in for gh. It logs each call and reports the open PRs it was given.
FAKE_GH = """#!{python}
import json, os, sys
args = sys.argv[1:]
body = sys.stdin.read() if "--body-file" in args else ""
with open({log!r}, "a") as log:
    log.write(json.dumps({{"args": args, "body": body}}) + "\\n")
if args[:2] == ["pr", "list"]:
    print(os.environ.get("OPEN_PRS", "[]"))
elif args[:2] == ["pr", "create"]:
    if os.environ.get("GH_FAILS"):
        sys.exit("gh: no")
    print("https://github.com/me/library/pull/1")
"""


class RefreshTest(LibraryTest):
    """A library with an origin, borrowing from a local stand-in for GitHub."""

    def setUp(self):
        super().setUp()
        self.log = self.root / "gh-calls"
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH.format(python=sys.executable, log=str(self.log)))
        gh.chmod(0o755)
        (self.home / ".gitconfig").write_text(
            "[user]\n\tname = t\n\temail = t@example.com\n"
            "[init]\n\tdefaultBranch = main\n"
            f'[url "{self.root}/github/"]\n\tinsteadOf = https://github.com/\n'
        )
        self.upstream = self.root / "github/someone/skills.git"
        self.upstream.mkdir(parents=True)
        self.git(self.upstream, "init")
        self.base = self.publish({"LICENSE": LICENCE, "skills/thing/SKILL.md": UPSTREAM})

    def git(self, repo, *args):
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            env=self.environment(), check=True, capture_output=True, text=True,
        )
        return result.stdout

    def publish(self, files, repo=None):
        """Commit these files upstream, deleting the ones that are None."""
        repo = repo or self.upstream
        for name, text in files.items():
            path = repo / name
            if text is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-m", "change")
        return self.git(repo, "rev-parse", "HEAD").strip()

    def borrow(self, skill="alpha", body=None, sources=("skills/thing/SKILL.md",), name="thing.md"):
        folder = self.repo / "categories/ai/skills" / skill
        if not folder.exists():
            self.add_skill("ai", skill)
        folder = folder / "references/someone"
        folder.mkdir(parents=True, exist_ok=True)
        urls = [f"{URL}/blob/{self.base}/{source}" for source in sources]
        source = urls[0] if len(urls) == 1 else "".join(f"\n  - {url}" for url in urls)
        credit = f"source: {source}\ncommit: {self.base}\nlicence: MIT, see LICENSE in this folder"
        body = UPSTREAM.split("---\n\n", 1)[1] if body is None else body
        (folder / name).write_text(f"---\n{credit}\n---\n\n{body}")
        (folder / "LICENSE").write_text(LICENCE)
        return f"categories/ai/skills/{skill}/references/someone/{name}"

    def start(self):
        """Publish the library to its origin."""
        self.origin = self.root / "origin.git"
        self.git(self.root, "init", "--bare", str(self.origin))
        (self.repo / ".gitignore").write_text(".worktrees/\n__pycache__/\n")
        self.git(self.repo, "init")
        self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-m", "start")
        self.git(self.repo, "remote", "add", "origin", str(self.origin))
        self.git(self.repo, "push", "-u", "origin", "main")

    def refresh(self, *args, code=0, **env):
        result = self.run_script("refresh.py", *args, env=env)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def gh_calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def created(self):
        calls = [c for c in self.gh_calls() if c["args"][:2] == ["pr", "create"]]
        self.assertEqual(len(calls), 1)
        return calls[0]

    def branches(self):
        return self.git(self.origin, "branch", "--format=%(refname:short)").split()

    def pushed(self, path):
        return self.git(self.origin, "show", f"refresh/borrowed-work:{path}")

    def assert_left_alone(self):
        """The main checkout stays on main, with nothing left behind."""
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), "")
        self.assertEqual(self.git(self.repo, "branch", "--format=%(refname:short)").split(), ["main"])
        self.assertEqual(len(self.git(self.repo, "worktree", "list").splitlines()), 1)

    def test_nothing_newer_means_no_pr(self):
        self.borrow()
        self.start()
        self.publish({"README.md": "Unrelated.\n"})

        result = self.refresh()

        self.assertIn("Nothing newer", result.stdout)
        self.assertEqual(self.branches(), ["main"])
        self.assertNotIn("create", [c["args"][1] for c in self.gh_calls()])
        self.assert_left_alone()

    def test_opens_a_pr_that_applies_the_change_and_keeps_local_edits(self):
        body = UPSTREAM.split("---\n\n", 1)[1].replace("Last rule.", "Last rule, our way.")
        path = self.borrow(body=body)
        self.start()
        head = self.publish({"skills/thing/SKILL.md": UPSTREAM.replace("First rule.", "First rule, improved.")})

        result = self.refresh()

        self.assertIn("pull/1", result.stdout)
        text = self.pushed(path)
        self.assertIn("First rule, improved.", text)
        self.assertIn("Last rule, our way.", text)
        self.assertIn(f"commit: {head}\n", text)
        self.assertIn(f"blob/{head}/skills/thing/SKILL.md", text)
        self.assertNotIn(self.base, text)
        pr = self.created()
        self.assertNotIn("--draft", pr["args"])
        self.assertIn("-First rule.\n+First rule, improved.", pr["body"])
        self.assertIn(f"{URL}/compare/{self.base}...{head}", pr["body"])
        self.assert_left_alone()

    def test_covers_every_copy_and_shows_each_change_once(self):
        first, second = self.borrow("alpha"), self.borrow("beta")
        self.start()
        head = self.publish({"skills/thing/SKILL.md": UPSTREAM + "\nNew rule.\n"})

        self.refresh()

        for path in (first, second):
            self.assertIn("New rule.", self.pushed(path))
            self.assertIn(f"commit: {head}", self.pushed(path))
            self.assertIn(path, self.created()["body"])
        self.assertEqual(self.created()["body"].count("+New rule."), 1)

    def test_updates_the_commit_list_of_a_copy_from_two_repositories(self):
        other = self.root / "github/other/skills.git"
        other.mkdir(parents=True)
        self.git(other, "init")
        theirs = self.publish({"SKILL.md": "Show it.\n"}, repo=other)
        path = self.borrow()
        file = self.repo / path
        first = f"{URL}/blob/{self.base}/skills/thing/SKILL.md"
        second = f"https://github.com/other/skills/blob/{theirs}/SKILL.md"
        text = file.read_text().replace(f"source: {first}", f"source:\n  - {first}\n  - {second}")
        file.write_text(text.replace(f"commit: {self.base}", f"commit:\n  - {self.base}\n  - {theirs}"))
        self.start()
        head = self.publish({"SKILL.md": "Show it well.\n"}, repo=other)

        self.refresh()

        self.assertIn(f"commit:\n  - {self.base}\n  - {head}\n", self.pushed(path))
        self.assertIn(f"other/skills/blob/{head}/SKILL.md", self.pushed(path))
        self.assertIn(first, self.pushed(path))

    def test_a_change_that_clashes_is_left_to_a_person_in_a_draft(self):
        path = self.borrow(body="Only an excerpt of our own.\n")
        self.start()
        head = self.publish({"skills/thing/SKILL.md": UPSTREAM.replace("First rule.", "New first rule.")})

        self.refresh()

        text = self.pushed(path)
        self.assertIn("Only an excerpt of our own.", text)
        self.assertNotIn("<<<<<<<", text)
        self.assertIn(f"commit: {head}", text)
        pr = self.created()
        self.assertIn("--draft", pr["args"])
        self.assertIn("by hand", pr["body"])
        self.assertIn("+New first rule.", pr["body"])

    def test_follows_a_renamed_source(self):
        path = self.borrow()
        self.start()
        head = self.publish({"skills/thing/SKILL.md": None, "skills/renamed/SKILL.md": UPSTREAM + "\nNew rule.\n"})

        self.refresh()

        self.assertIn(f"blob/{head}/skills/renamed/SKILL.md", self.pushed(path))
        self.assertIn("New rule.", self.pushed(path))
        self.assertIn("skills/renamed/SKILL.md", self.created()["body"])

    def test_points_out_a_deleted_source_and_keeps_its_commit(self):
        path = self.borrow()
        self.start()
        self.publish({"skills/thing/SKILL.md": None})

        self.refresh()

        self.assertIn(f"commit: {self.base}", self.pushed(path))
        pr = self.created()
        self.assertIn("--draft", pr["args"])
        self.assertIn("removed upstream", pr["body"])

    def test_a_removed_source_does_not_hide_the_changes_to_its_neighbours(self):
        self.base = self.publish({"skills/other/SKILL.md": "Other.\n"})
        path = self.borrow(sources=("skills/thing/SKILL.md", "skills/other/SKILL.md"))
        self.start()
        self.publish({"skills/other/SKILL.md": None, "skills/thing/SKILL.md": UPSTREAM + "\nNew rule.\n"})

        self.refresh()

        body = self.created()["body"]
        self.assertIn(f"`{path}`: apply the change to `skills/thing/SKILL.md` by hand", body)
        self.assertIn("`skills/other/SKILL.md` was removed upstream", body)
        self.assertIn("until then every refresh reports it", body)

    def test_an_edited_notice_is_left_to_a_person(self):
        path = self.borrow()
        notice = (self.repo / path).parent / "LICENSE"
        notice.write_text("Our own wording.\n")
        self.start()
        self.publish({"LICENSE": "All rights reserved.\n"})

        self.refresh()

        body = self.created()["body"]
        self.assertIn(f"`{path}`: update the notice for `LICENSE` by hand", body)
        self.assertIn(f"[Compare]({URL}/compare/", body)

    def test_a_commit_that_disagrees_with_its_source_is_an_error(self):
        path = self.borrow()
        file = self.repo / path
        file.write_text(file.read_text().replace(f"commit: {self.base}", f"commit: {'0' * 40}"))
        self.start()

        result = self.refresh(code=1)

        self.assertIn(f"{path}: `commit:`", result.stderr)

    def test_points_out_a_changed_licence_and_updates_the_notice(self):
        path = self.borrow()
        self.start()
        head = self.publish({"LICENSE": "All rights reserved.\n"})

        self.refresh()

        notice = path.rsplit("/", 1)[0] + "/LICENSE"
        self.assertEqual(self.pushed(notice), "All rights reserved.\n")
        self.assertIn(f"commit: {head}", self.pushed(path))
        pr = self.created()
        self.assertIn("--draft", pr["args"])
        self.assertIn("Licence changed", pr["body"])
        self.assertIn("+All rights reserved.", pr["body"])

    def test_points_out_a_new_licence_beside_the_borrowed_folder(self):
        self.borrow()
        self.start()
        self.publish({"skills/thing/LICENSE.txt": "Other terms.\n"})

        self.refresh()

        self.assertIn("skills/thing/LICENSE.txt", self.created()["body"])
        self.assertIn("--draft", self.created()["args"])

    def test_a_dry_run_shows_the_pr_and_changes_nothing(self):
        self.borrow()
        self.start()
        self.publish({"skills/thing/SKILL.md": UPSTREAM + "\nNew rule.\n"})

        result = self.refresh("--dry-run")

        self.assertIn("+New rule.", result.stdout)
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(self.gh_calls(), [])
        self.assert_left_alone()

    def test_an_open_pr_is_not_overwritten(self):
        self.borrow()
        self.start()
        self.publish({"skills/thing/SKILL.md": UPSTREAM + "\nNew rule.\n"})

        result = self.refresh(code=1, OPEN_PRS='[{"url": "https://github.com/me/library/pull/7"}]')

        self.assertIn("pull/7", result.stderr)
        self.assertEqual(self.branches(), ["main"])

    def test_a_branch_left_on_origin_is_not_overwritten(self):
        self.borrow()
        self.start()
        self.git(self.repo, "push", "origin", "main:refresh/borrowed-work")
        self.publish({"skills/thing/SKILL.md": UPSTREAM + "\nNew rule.\n"})

        result = self.refresh(code=1)

        self.assertIn("refresh/borrowed-work", result.stderr)
        self.assert_left_alone()

    def test_a_pr_that_cannot_be_opened_leaves_nothing_behind(self):
        self.borrow()
        self.start()
        self.publish({"skills/thing/SKILL.md": UPSTREAM + "\nNew rule.\n"})

        self.refresh(code=1, GH_FAILS="1")

        self.assertEqual(self.branches(), ["main"])
        self.assert_left_alone()

    def test_a_source_it_cannot_follow_is_an_error(self):
        path = self.borrow()
        file = self.repo / path
        file.write_text(file.read_text().replace(URL, "https://example.com"))
        self.start()

        result = self.refresh(code=1)

        self.assertIn(path, result.stderr)
        self.assert_left_alone()


if __name__ == "__main__":
    unittest.main()

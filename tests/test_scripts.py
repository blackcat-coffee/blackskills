import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

BODY = """# Test

## Goal

A result.

## Steps

### 1. Look

Done when: seen.

### 2. Clarify

Done when: asked.

### 3. Do

Done when: done.

### 4. Check

Done when: proven.

### 5. Report

Done when: answered.

## Rules

- One.
"""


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
        self.bin = self.root / "bin"
        self.bin.mkdir()

    def add_skill(self, category, name, front_name=None, front=None, body=BODY):
        folder = self.repo / "categories" / category / "skills" / name
        folder.mkdir(parents=True)
        if front is None:
            front = f'name: {front_name or name}\ndescription: Test.\nmetadata:\n  version: "1.0.0"'
        (folder / "SKILL.md").write_text(f"---\n{front}\n---\n\n{body}")
        return folder

    def environment(self):
        """Outside any agent session, so that no test calls a real agent."""
        keep = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "OPENCODE", "COPILOT_CLI")}
        return {**keep, "HOME": str(self.home), "PATH": f"{self.bin}{os.pathsep}{keep['PATH']}"}

    def run_script(self, script, *args, env={}):
        return subprocess.run(
            [sys.executable, str(self.repo / "scripts" / script), *args],
            env={**self.environment(), **env},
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

    def test_shared_skill_folder_gets_each_skill_once(self):
        self.add_skill("ai", "alpha")
        (self.home / ".agents/skills").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        (self.home / ".claude/skills").symlink_to(self.home / ".agents/skills")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.listdir(self.home / ".agents/skills"), ["alpha"])
        self.assertIn("without the black-ai: prefix", result.stdout)

    def test_running_again_succeeds_when_a_skill_folder_is_a_link(self):
        real = self.root / "elsewhere"
        self.add_skill("ai", "alpha").rename(real)
        (self.repo / "categories/ai/skills/alpha").symlink_to(real)
        self.run_script("link.py", "ai")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_an_unusable_location_is_reported_and_the_rest_linked(self):
        skill = self.add_skill("ai", "alpha")
        (self.home / ".claude").mkdir()
        (self.home / ".claude/skills").write_text("not a folder")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 1)
        self.assertIn(".claude/skills/black-ai", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual((self.home / ".agents/skills/alpha").resolve(), skill)

    def test_links_only_folders_that_hold_a_skill(self):
        self.add_skill("ai", "alpha")
        (self.repo / "categories/ai/skills/.DS_Store").write_text("")
        (self.repo / "categories/ai/skills/draft").mkdir()

        self.run_script("link.py", "ai")

        self.assertEqual(os.listdir(self.home / ".agents/skills"), ["alpha"])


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

    def test_accepts_a_quoted_name(self):
        self.add_skill("ai", "alpha", front_name='"alpha"')

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_linking_is_refused_while_names_clash(self):
        self.add_skill("ai", "alpha")
        self.add_skill("cloud", "alpha")

        result = self.run_script("link.py", "ai")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(list(self.home.iterdir()), [])

    def assert_fails(self, *expected):
        result = self.run_script("check.py")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        for text in expected:
            self.assertIn(text, result.stderr)

    def test_rejects_front_matter_without_a_description_or_version(self):
        self.add_skill("ai", "alpha", front="name: alpha")

        self.assert_fails("skills/alpha/SKILL.md", "description", "metadata.version")

    def test_rejects_an_unquoted_description_that_is_not_yaml(self):
        front = 'name: alpha\ndescription: Does this: that.\nmetadata:\n  version: "1.0.0"'
        self.add_skill("ai", "alpha", front=front)

        self.assert_fails("skills/alpha/SKILL.md", "quote")

    def test_rejects_a_link_to_a_file_that_is_not_there(self):
        folder = self.add_skill("ai", "alpha")
        (folder / "references").mkdir()
        (folder / "references/more.md").write_text("See [the rules](rules.md#top).\n")

        self.assert_fails("skills/alpha/references/more.md", "rules.md")

    def test_rejects_a_link_out_of_the_skill_folder(self):
        self.add_skill("ai", "beta")
        self.add_skill("ai", "alpha", body=BODY + "\n[beta](../beta/SKILL.md)\n")

        self.assert_fails("skills/alpha/SKILL.md", "../beta/SKILL.md", "outside")

    def test_ignores_web_links_anchors_and_examples_in_code(self):
        examples = "[web](https://example.com) [here](#goal) `[a](no.md)`\n\n```\n[b](no.md)\n```\n"
        self.add_skill("ai", "alpha", body=BODY + examples)

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 0, result.stderr)

    def add_borrowed(self, credit, notices=("LICENSE",), where="references/someone"):
        folder = self.add_skill("ai", "alpha") / where
        folder.mkdir(parents=True)
        (folder / "borrowed.md").write_text(f"---\n{credit}\n---\n\nBorrowed.\n")
        for notice in notices:
            (folder / notice).write_text("MIT License\n")

    def test_accepts_borrowed_work_with_its_credit_and_notices(self):
        credit = "source:\n  - https://x/a\ncommit: abc\nlicence: MIT, see LICENSE and LICENSE-other in this folder"
        self.add_borrowed(credit, notices=("LICENSE", "LICENSE-other"))

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_borrowed_work_without_its_credit(self):
        self.add_borrowed("title: Borrowed")

        self.assert_fails("references/someone/borrowed.md", "source", "commit", "licence")

    def test_rejects_a_missing_licence_notice(self):
        credit = "source: https://x/a\ncommit: abc\nlicence: MIT, see LICENSE and LICENSE-other in this folder"
        self.add_borrowed(credit)

        self.assert_fails("references/someone/borrowed.md", "LICENSE-other")

    def test_rejects_a_licence_line_that_names_no_notice(self):
        self.add_borrowed("source: https://x/a\ncommit: abc\nlicence: MIT")

        self.assert_fails("references/someone/borrowed.md", "notice")

    def test_checks_a_credit_wherever_the_file_is(self):
        self.add_borrowed("source: https://x/a", where="extra")

        self.assert_fails("extra/borrowed.md", "commit", "licence")

    def test_rejects_a_skill_without_the_template_parts(self):
        self.add_skill("ai", "alpha", body="# Alpha\n\nDo it.\n")

        self.assert_fails("skills/alpha/SKILL.md", "## Goal", "### 5. Report", "## Rules")

    def test_rejects_template_parts_out_of_order(self):
        body = BODY.replace("## Goal\n\nA result.\n\n", "") + "\n## Goal\n\nA result.\n"
        self.add_skill("ai", "alpha", body=body)

        self.assert_fails("skills/alpha/SKILL.md", "in this order")

    def test_rejects_a_step_without_a_done_when_line(self):
        self.add_skill("ai", "alpha", body=BODY.replace("Done when: asked.", "Ask."))

        self.assert_fails("skills/alpha/SKILL.md", "### 2. Clarify", "Done when")

    def test_rejects_front_matter_that_only_looks_filled_in(self):
        version = 'metadata:\n  version: "1.0.0"'
        cases = {
            "trailing": (f"description: Use when:\n{version}", "quote"),
            "unclosed": (f'description: "abc\n{version}', "quote"),
            "block": (f"description: >\n{version}", "needs a description"),
            "empty": ('description: Test.\nmetadata:\n  version: ""', "metadata.version"),
            "nested": ('description: Test.\nmetadata:\n  x:\n    version: "1.0.0"', "metadata.version"),
        }
        for name, (front, _) in cases.items():
            self.add_skill("ai", name, front=f"name: {name}\n{front}")

        self.assert_fails(*(f"skills/{name}/SKILL.md: " for name in cases))
        stderr = self.run_script("check.py").stderr
        for name, (_, expected) in cases.items():
            self.assertRegex(stderr, f"skills/{name}/SKILL.md: .*{expected}")

    def test_accepts_valid_front_matter_over_several_lines(self):
        front = 'name: alpha\ndescription:\n  Does this\n  and that.\nmetadata:\n  other: x\n\n  version: "1.0.0"'
        self.add_skill("ai", "alpha", front=front)

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_a_reference_style_link_to_a_missing_file(self):
        self.add_skill("ai", "alpha", body=BODY + "\n[rules]: gone.md\n")

        self.assert_fails("gone.md")

    def test_accepts_links_with_spaces_and_code_in_double_backticks(self):
        body = BODY.replace("Done when: seen.", "Done when: `make test`")
        folder = self.add_skill("ai", "alpha", body=body + "[a](my%20f.md) [b](<my f.md>) ``[c](no.md)``\n")
        (folder / "my f.md").write_text("Here.\n")

        result = self.run_script("check.py")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_borrowed_script_needs_only_the_notice(self):
        credit = "source: https://x/a\ncommit: abc\nlicence: MIT, see LICENSE"
        self.add_borrowed(credit)
        script = self.repo / "categories/ai/skills/alpha/references/someone/run.sh"
        script.write_text("echo\n")

        self.assertEqual(self.run_script("check.py").returncode, 0)
        (script.parent / "borrowed.md").unlink()
        (script.parent / "LICENSE").unlink()
        self.assert_fails("references/someone/run.sh", "LICENSE")

    def test_survives_a_file_that_is_not_utf8(self):
        folder = self.add_skill("ai", "alpha")
        (folder / "latin.md").write_bytes(b"caf\xe9 [a](no.md)\n")

        self.assert_fails("latin.md", "no.md")


# Stand-ins for the agents. One word is one token, on top of 500 for the agent itself.
FAKE = """#!{python}
import json, os, sys
text = sys.stdin.read()
with open({log!r}, "a") as log:
    deny = open("opencode.json").read() if os.path.exists("opencode.json") else ""
    log.write(json.dumps({{"args": sys.argv[1:], "stdin": text, "config": deny}}) + "\\n")
tokens = 500 + len(text.split())
{reply}
"""
REPLIES = {
    "claude": 'print(json.dumps({"is_error": False, "usage": {"input_tokens": 2,'
    ' "cache_creation_input_tokens": tokens - 2, "cache_read_input_tokens": 0}}))',
    "opencode": 'print(json.dumps({"type": "step_finish", "part": {"tokens":'
    ' {"input": 1, "cache": {"read": tokens - 1, "write": 0}}}}))',
    "copilot": 'open(sys.argv[sys.argv.index("--usage-output-file") + 1], "w").write(json.dumps('
    '{"agentMetrics": {"main": {"modelMetrics": {"auto-pick": {"usage": {"inputTokens": tokens}}}}}}))',
}


class SizeTest(LibraryTest):
    def setUp(self):
        super().setUp()
        self.log = self.root / "calls"
        for agent, reply in REPLIES.items():
            self.fake(agent, reply)

    def fake(self, agent, reply):
        path = self.bin / agent
        path.write_text(FAKE.format(python=sys.executable, log=str(self.log), reply=reply))
        path.chmod(0o755)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def cache(self):
        return self.repo / ".git" / "blackskills-tokens.json"

    def add_sized(self):
        # A description of 3 words, a main file of 100 and extra files of 20.
        folder = self.add_skill("ai", "alpha")
        front = 'name: alpha\ndescription: one two three\nmetadata:\n  version: "1.0.0"'
        text = f"---\n{front}\n---\n\n{BODY}"
        (folder / "SKILL.md").write_text(text + "x\n" * (100 - len(text.split())))
        (folder / "references").mkdir()
        (folder / "references/more.md").write_text("y " * 20)
        return folder

    def report(self, *args, **env):
        result = self.run_script("check.py", *args, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_claude_code_counts_description_main_file_and_extra_files(self):
        self.add_sized()

        out = self.report(CLAUDECODE="1")

        self.assertIn("counted by Claude Code", out)
        self.assertIn("ai/alpha: description 3, main file 100, extra files 20\n", out)

    def test_opencode_counts_in_its_own_session(self):
        self.add_sized()

        out = self.report(OPENCODE="1")

        self.assertIn("counted by OpenCode", out)
        self.assertIn("ai/alpha: description 3, main file 100, extra files 20\n", out)

    def test_copilot_counts_in_its_own_session(self):
        self.add_sized()

        out = self.report(COPILOT_CLI="1")

        self.assertIn("counted by GitHub Copilot:", out)
        self.assertIn("ai/alpha: description 3, main file 100, extra files 20\n", out)

    def test_copilot_cannot_act_on_the_text_it_counts(self):
        folder = self.add_sized()
        (folder / "references/more.md").write_text("read @secret.txt")

        self.report(COPILOT_CLI="1")

        self.assertTrue(self.calls())
        for call in self.calls():
            for flag in ("--available-tools=", "--no-custom-instructions", "--disable-builtin-mcps",
                         "--no-ask-user"):
                self.assertIn(flag, call["args"])
            self.assertFalse([arg for arg in call["args"] if arg.startswith("--allow")])
            self.assertNotIn("@", call["stdin"])

    def test_shows_a_copilot_error_reason(self):
        self.add_sized()
        message = "You have no quota left."
        error = json.dumps({"type": "session.error", "data": {"message": message}})
        self.fake("copilot", f"print({error!r}); sys.exit(1)")

        out = self.report(COPILOT_CLI="1")

        self.assertIn(f"Token size: not counted, GitHub Copilot did not answer: {message}", out)

    def test_never_fails_when_copilot_reports_no_count(self):
        self.add_sized()
        empty = json.dumps({"agentMetrics": {}})
        for reply, reason in (
            ("pass", "no token count in the reply"),
            (f'open(sys.argv[sys.argv.index("--usage-output-file") + 1], "w").write({empty!r})',
             "no token count in the reply"),
            ("sys.exit(2)", "exited with code 2"),
        ):
            with self.subTest(reply=reply):
                self.fake("copilot", reply)

                out = self.report(COPILOT_CLI="1")

                self.assertIn(f"Token size: not counted, GitHub Copilot did not answer: {reason}", out)

    def test_opencode_counts_with_the_hosted_model_by_default(self):
        self.add_sized()

        out = self.report(OPENCODE="1")

        model = "opencode/deepseek-v4.1-flash-free"
        self.assertIn(f"Token size, counted by OpenCode ({model}):", out)
        self.assertTrue(self.calls())
        for call in self.calls():
            args = call["args"]
            self.assertEqual(args[args.index("--model") + 1], model)

    def test_model_overrides_the_default_for_opencode(self):
        self.add_sized()

        out = self.report("--count", "opencode", "--model", "anthropic/claude")

        self.assertIn("counted by OpenCode (anthropic/claude):", out)
        self.assertTrue(self.calls())
        for call in self.calls():
            args = call["args"]
            self.assertEqual(args[args.index("--model") + 1], "anthropic/claude")

    def test_the_model_is_not_passed_to_claude_code(self):
        self.add_sized()

        out = self.report(CLAUDECODE="1", *["--model", "anthropic/claude"])

        self.assertIn("counted by Claude Code:", out)
        for call in self.calls():
            self.assertNotIn("--model", call["args"])

    def test_counts_are_kept_per_opencode_model(self):
        self.add_sized()
        self.commit_on_main()
        self.report("--count", "opencode")
        self.log.unlink()

        out = self.report("--count", "opencode", "--model", "anthropic/claude")

        self.assertIn("ai/alpha: description 3, main file 100, extra files 20\n", out)
        self.assertTrue(self.calls())
        for call in self.calls():
            args = call["args"]
            self.assertEqual(args[args.index("--model") + 1], "anthropic/claude")

    def test_the_agent_can_be_named(self):
        self.add_sized()

        self.assertIn("counted by OpenCode", self.report("--count", "opencode"))

    def test_the_agent_cannot_act_on_the_text_it_counts(self):
        self.add_sized()

        self.report(CLAUDECODE="1")
        claude = self.calls()[0]["args"]
        self.log.unlink()
        self.report(OPENCODE="1")

        self.assertEqual(claude[claude.index("--tools") + 1], "")
        self.assertIn("--strict-mcp-config", claude)
        for call in self.calls():
            self.assertEqual(json.loads(call["config"]), {"permission": {"*": "deny"}})

    def test_counts_a_large_file_in_pieces_a_small_model_can_hold(self):
        folder = self.add_sized()
        (folder / "references/more.md").write_text("word\n" * 5000)

        out = self.report(OPENCODE="1")

        self.assertIn("extra files 5000\n", out)
        self.assertLess(max(len(call["stdin"]) for call in self.calls()), 7000)

    def test_counts_nothing_outside_an_agent_session(self):
        self.add_sized()

        out = self.report()

        self.assertIn("Token size: not counted", out)
        self.assertEqual(self.calls(), [])

    def test_never_fails_when_the_agent_does(self):
        self.add_sized()
        self.fake("claude", "sys.exit(1)")

        out = self.report(CLAUDECODE="1")

        self.assertIn("Token size: not counted, Claude Code did not answer: exited with code 1", out)

    def test_never_fails_when_the_agent_is_not_installed(self):
        self.add_sized()

        out = self.report("--count", "claude", PATH=str(self.root))

        self.assertIn("Token size: not counted, Claude Code did not answer: not installed", out)

    def test_shows_an_opencode_error_reason(self):
        self.add_sized()
        message = "Free usage limit reached. Try again later."
        error = json.dumps({"type": "error", "error": {"type": "provider.free-limit", "message": message}})
        self.fake("opencode", f"print({error!r}); sys.exit(1)")

        out = self.report(OPENCODE="1")

        self.assertIn(f"Token size: not counted, OpenCode did not answer: {message}", out)

    def test_shows_a_claude_code_error_reason(self):
        self.add_sized()
        message = "You have reached your limit."
        reply = json.dumps({"is_error": True, "result": message})
        self.fake("claude", f"print({reply!r}); sys.exit(1)")

        out = self.report(CLAUDECODE="1")

        self.assertIn(f"Token size: not counted, Claude Code did not answer: {message}", out)

    def test_shows_a_short_reason_for_a_long_error(self):
        self.add_sized()
        error = json.dumps({"type": "error", "error": {"message": "Too long: " + "x" * 400}})
        self.fake("opencode", f"print({error!r}); sys.exit(1)")

        out = self.report(OPENCODE="1")

        line = next(line for line in out.splitlines() if line.startswith("Token size: not counted"))
        self.assertTrue(line.endswith("..."))
        self.assertLessEqual(len(line), len("Token size: not counted, OpenCode did not answer: ") + 200)

    def git(self, *args):
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(self.repo), *who, *args], check=True, capture_output=True)

    def commit_on_main(self):
        self.git("init", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-m", "start")
        self.git("checkout", "-b", "work")

    def test_points_out_growth_compared_with_main(self):
        folder = self.add_sized()
        self.commit_on_main()
        (folder / "references/new.md").write_text("z " * 10)
        self.add_skill("ai", "beta")

        out = self.report(CLAUDECODE="1")

        self.assertIn("description 3, main file 100, extra files 30 (+10 since main)", out)
        self.assertRegex(out, "ai/beta: .*new since main")

    def test_says_when_there_is_no_main_to_compare_with(self):
        self.add_sized()

        self.assertIn("no main branch to compare with", self.report(CLAUDECODE="1"))

    def test_compares_with_the_remote_main_in_a_clone_without_one(self):
        folder = self.add_sized()
        self.commit_on_main()
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("branch", "-D", "main")
        (folder / "references/new.md").write_text("z " * 10)

        self.assertIn("extra files 30 (+10 since origin/main)", self.report(CLAUDECODE="1"))

    def test_counts_a_linked_file_once_and_reports_no_growth_for_it(self):
        folder = self.add_sized()
        (folder / "references/link.md").symlink_to("more.md")
        self.commit_on_main()

        self.assertIn("extra files 20\n", self.report(CLAUDECODE="1"))

    def test_leaves_out_files_git_ignores(self):
        folder = self.add_sized()
        (self.repo / ".gitignore").write_text("*.bak\n")
        self.commit_on_main()
        (folder / "references/more.md.bak").write_text("y " * 20)

        self.assertIn("extra files 20\n", self.report(CLAUDECODE="1"))

    def test_reports_no_growth_when_git_cannot_read_main(self):
        folder = self.add_sized()
        self.commit_on_main()
        blob = subprocess.run(
            ["git", "-C", str(self.repo), "hash-object", str(folder / "SKILL.md")],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        (self.repo / ".git/objects" / blob[:2] / blob[2:]).unlink()

        out = self.report(CLAUDECODE="1")

        self.assertIn("extra files 20 (could not compare with main)", out)
        self.assertNotIn("+", out)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs a file that cannot be read")
    def test_never_fails_on_a_file_it_cannot_read(self):
        folder = self.add_sized()
        (folder / "references/locked.txt").write_text("y")
        (folder / "references/locked.txt").chmod(0)

        self.report(CLAUDECODE="1")

    def test_an_unexpected_reply_does_not_fail_the_check(self):
        self.add_sized()
        self.fake("claude", 'print("[]")')

        self.assertIn("did not answer", self.report(CLAUDECODE="1"))

    def test_stops_counting_when_its_time_is_up(self):
        self.add_sized()
        self.fake("claude", "import time; time.sleep(20)")
        start = time.monotonic()

        out = self.report("--seconds", "1", CLAUDECODE="1")

        self.assertIn("did not answer: time limit ran out; raise --seconds", out)
        self.assertLess(time.monotonic() - start, 10)

    def test_stops_asking_after_the_first_failure(self):
        self.add_sized()
        # Answers for the empty text only.
        self.fake("opencode", f"if len(text.split()) > 12: sys.exit(1)\n{REPLIES['opencode']}")

        out = self.report(OPENCODE="1")

        self.assertIn("main file ?", out)
        self.assertEqual(len(self.calls()), 2)

    def test_a_partly_failed_count_shows_the_reason(self):
        self.add_sized()
        error = json.dumps({"type": "error", "error": {"message": "Free usage limit reached."}})
        self.fake("opencode", f"if 'y y y' in text: print({error!r}); sys.exit(1)\n{REPLIES['opencode']}")

        out = self.report(OPENCODE="1")

        self.assertIn("description 3, main file 100, extra files ?", out)
        self.assertIn("Missing counts: Free usage limit reached.", out)
        self.assertNotIn("did not answer", out)

    def test_a_file_mention_in_a_skill_is_never_sent_as_one(self):
        folder = self.add_sized()
        (folder / "references/more.md").write_text("see @/etc/hostname and @~/notes.md")

        self.report(CLAUDECODE="1")

        self.assertNotIn("@", "".join(call["stdin"] for call in self.calls()))

    def test_saves_each_piece_count_in_gits_common_directory(self):
        self.add_sized()
        self.commit_on_main()

        self.report(CLAUDECODE="1")

        saved = json.loads(self.cache().read_text())
        self.assertEqual(sorted(saved.values()), [3, 20, 100])

    def test_a_second_run_with_nothing_changed_makes_no_calls(self):
        self.add_sized()
        self.commit_on_main()
        self.report(CLAUDECODE="1")
        self.log.unlink()

        out = self.report(CLAUDECODE="1")

        self.assertIn("ai/alpha: description 3, main file 100, extra files 20\n", out)
        self.assertEqual(self.calls(), [])

    def test_a_changed_piece_is_counted_without_counting_the_others(self):
        folder = self.add_sized()
        self.commit_on_main()
        self.report(CLAUDECODE="1")
        (folder / "references/more.md").write_text("y " * 20 + "z " * 10)
        self.log.unlink()

        out = self.report(CLAUDECODE="1")

        self.assertIn("extra files 30 (+10 since main)", out)
        calls = self.calls()
        self.assertEqual(len(calls), 2)
        self.assertIn("z", calls[1]["stdin"])

    def test_counts_from_before_a_failure_are_saved(self):
        self.add_sized()
        self.commit_on_main()
        self.fake("opencode", f"if 'y y y' in text: sys.exit(1)\n{REPLIES['opencode']}")

        out = self.report(OPENCODE="1")

        self.assertIn("description 3, main file 100, extra files ?\n", out)
        self.fake("opencode", REPLIES["opencode"])
        self.log.unlink()
        out = self.report(OPENCODE="1")
        self.assertIn("description 3, main file 100, extra files 20\n", out)
        self.assertEqual(len(self.calls()), 2)

    def test_a_damaged_cache_is_ignored_and_rebuilt(self):
        self.add_sized()
        self.commit_on_main()
        self.cache().write_text("not json")

        out = self.report(CLAUDECODE="1")

        self.assertIn("ai/alpha: description 3, main file 100, extra files 20\n", out)
        self.assertEqual(sorted(json.loads(self.cache().read_text()).values()), [3, 20, 100])

    def test_an_unusable_cache_never_fails_the_check(self):
        self.add_sized()
        self.commit_on_main()
        self.cache().mkdir()

        out = self.report(CLAUDECODE="1")

        self.assertIn("ai/alpha: description 3, main file 100, extra files 20\n", out)

    def test_worktrees_share_the_cache(self):
        self.add_sized()
        self.commit_on_main()
        self.report(CLAUDECODE="1")
        other = self.root / "other"
        self.git("worktree", "add", "-b", "other", str(other))
        self.log.unlink()

        result = subprocess.run(
            [sys.executable, str(other / "scripts/check.py")],
            env={**self.environment(), "CLAUDECODE": "1"},
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("description 3, main file 100, extra files 20\n", result.stdout)
        self.assertEqual(self.calls(), [])

    def test_nothing_is_cached_outside_a_git_repository(self):
        self.add_sized()
        self.report(CLAUDECODE="1")
        self.log.unlink()

        self.report(CLAUDECODE="1")

        self.assertTrue(self.calls())

    def test_counts_are_kept_per_agent(self):
        self.add_sized()
        self.commit_on_main()
        self.report(CLAUDECODE="1")
        self.log.unlink()

        self.report(OPENCODE="1")

        self.assertTrue(self.calls())

    def test_failure_with_nothing_cached_still_says_did_not_answer(self):
        self.add_sized()
        self.commit_on_main()
        self.fake("claude", "sys.exit(1)")

        self.assertIn("Token size: not counted, Claude Code did not answer", self.report(CLAUDECODE="1"))

    def test_failure_with_a_full_cache_still_reports_the_cached_counts(self):
        folder = self.add_sized()
        self.commit_on_main()
        self.report(CLAUDECODE="1")
        (folder / "references/more.md").write_text("y " * 20 + "z " * 10)
        self.fake("claude", "sys.exit(1)")

        out = self.report(CLAUDECODE="1")

        self.assertIn("description 3, main file 100, extra files ?", out)
        self.assertNotIn("did not answer", out)


if __name__ == "__main__":
    unittest.main()

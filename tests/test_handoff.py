import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AI = Path(__file__).resolve().parent.parent / "categories/ai"
HANDOFF = AI / "skills/wrap/scripts/handoff.py"
LATEST = AI / "skills/resume/scripts/latest.py"
HOOK = AI / "hooks/suggest_wrap.py"
FOREMAN = Path(__file__).resolve().parent.parent / "categories/engineering/skills/foreman/scripts/foreman.py"


def reply(number, context, output=100, **extra):
    usage = {"input_tokens": 10, "cache_read_input_tokens": context - 10, "output_tokens": output}
    return {"type": "assistant", "message": {"id": f"m{number}", "usage": usage}, **extra}


class HandoffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.transcripts = self.root / "claude/projects/repo"
        self.transcripts.mkdir(parents=True)
        self.env = {
            k: v for k, v in os.environ.items()
            if not k.startswith(("CLAUDE", "GIT_", "BLACK_"))
        }
        self.env.update(
            HOME=str(self.root), CLAUDE_CONFIG_DIR=str(self.root / "claude"), TMPDIR=str(self.root),
            GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@e",
        )

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", *args], cwd=cwd or self.repo, env=self.env, check=True, capture_output=True, text=True
        ).stdout

    def init(self):
        self.git("init", "-b", "main")
        self.git("commit", "--allow-empty", "-m", "start")

    def run_script(self, script, *args, cwd=None, input=None, code=0, **env):
        result = subprocess.run(
            [sys.executable, str(script), *args], cwd=cwd or self.repo, input=input,
            env={**self.env, **env}, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def transcript(self, *entries, name="abc.jsonl"):
        path = self.transcripts / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(e) + "\n" for e in entries))
        return path

    def new_path(self, **kwargs):
        out = self.run_script(HANDOFF, **kwargs).stdout
        return Path(out.split("path: ")[1].splitlines()[0])


class NewHandoffTest(HandoffTest):
    def test_names_a_file_in_the_worktree_and_keeps_git_from_seeing_it(self):
        self.init()
        (self.repo / "sub").mkdir()

        path = self.new_path(cwd=self.repo / "sub")

        self.assertEqual(path.parent, self.repo / ".handoff")
        self.assertRegex(path.name, r"^\d{4}-\d\d-\d\d-\d{6}\.md$")
        path.write_text("state")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.new_path()
        exclude = (self.repo / ".git/info/exclude").read_text()
        self.assertEqual(exclude.count(".handoff/"), 1)

    def test_never_names_a_file_that_is_there(self):
        first = self.new_path()
        first.write_text("one")

        second = self.new_path()

        self.assertNotEqual(first, second)
        self.assertLess(first.name, second.name)

    def test_works_without_git_in_the_folder_given(self):
        folder = self.root / "plain"
        folder.mkdir()

        self.assertEqual(self.new_path(cwd=folder).parent, folder / ".handoff")

    def test_reports_the_context_and_the_session_total(self):
        self.transcript(reply(1, 1000), reply(2, 5000), reply(2, 5000), reply(9, 9, isSidechain=True))
        self.transcript(reply(3, 300, isSidechain=True), name="abc/subagents/agent-1.jsonl")

        out = self.run_script(HANDOFF, CLAUDE_CODE_SESSION_ID="abc").stdout

        self.assertIn("context: 5000 tokens\n", out)
        self.assertIn("window: unknown\n", out)
        self.assertIn("session total: 6709 tokens, each reply's re-reading included\n", out)

    def test_finds_the_last_reply_behind_a_very_large_result(self):
        self.transcript(reply(1, 5000), {"type": "user", "content": "x" * 1_500_000})

        out = self.run_script(HANDOFF, CLAUDE_CODE_SESSION_ID="abc").stdout

        self.assertIn("context: 5000 tokens\n", out)

    def test_says_unknown_outside_claude_code(self):
        out = self.run_script(HANDOFF).stdout

        self.assertIn("context: unknown\n", out)
        self.assertIn("session total: unknown\n", out)


class LatestHandoffTest(HandoffTest):
    def write(self, folder, name, text="state"):
        (folder / ".handoff").mkdir(exist_ok=True)
        (folder / ".handoff" / name).write_text(text)
        return folder / ".handoff" / name

    def test_takes_the_newest_from_any_worktree(self):
        self.init()
        other = self.root / "other tree"
        self.git("worktree", "add", "-b", "other", str(other))
        self.write(self.repo, "2026-01-01-100000.md")
        newest = self.write(other, "2026-01-02-090000.md")
        self.write(self.repo, "2026-01-03-000000.md", text="")

        out = self.run_script(LATEST).stdout

        self.assertIn(f"path: {newest}\n", out)
        self.assertIn(f"folder: {other}\n", out)

    def test_works_without_git(self):
        path = self.write(self.repo, "2026-01-01-100000.md")

        self.assertIn(f"path: {path}\n", self.run_script(LATEST).stdout)

    def test_says_when_there_is_none(self):
        self.assertIn("No handoff", self.run_script(LATEST, code=1).stderr)


class SuggestTest(HandoffTest):
    def hook(self, context, event="PostToolUse", **data):
        path = self.transcript(reply(1, context))
        data = {"session_id": "abc", "transcript_path": str(path), "hook_event_name": event, **data}
        return self.run_script(HOOK, input=json.dumps(data)).stdout

    def test_silent_below_the_threshold(self):
        self.assertEqual(self.hook(199_000), "")

    def test_suggests_once_and_again_after_each_further_50k(self):
        said = json.loads(self.hook(205_000, "UserPromptSubmit"))["hookSpecificOutput"]

        self.assertEqual(said["hookEventName"], "UserPromptSubmit")
        self.assertIn("205K", said["additionalContext"])
        self.assertIn("wrap", said["additionalContext"])
        self.assertEqual(self.hook(240_000), "")
        self.assertNotEqual(self.hook(251_000), "")
        self.assertEqual(self.hook(260_000), "")

    def test_suggests_again_after_the_context_was_compacted(self):
        self.hook(205_000)
        self.hook(50_000)

        self.assertNotEqual(self.hook(205_000), "")

    def test_leaves_sub_agents_alone(self):
        self.assertEqual(self.hook(205_000, agent_id="a1"), "")

    def test_the_threshold_can_be_changed(self):
        path = self.transcript(reply(1, 30_000))
        data = json.dumps({"session_id": "abc", "transcript_path": str(path), "hook_event_name": "PostToolUse"})

        self.assertNotEqual(self.run_script(HOOK, input=data, BLACK_WRAP_AT="20000").stdout, "")

    def test_never_gets_in_the_way(self):
        self.run_script(HOOK, input="not json")
        self.run_script(HOOK, input=json.dumps({"session_id": "x", "transcript_path": "/no/such"}))


class PruneHandoffTest(HandoffTest):
    def handoff(self, folder, name, text="state"):
        path = folder / ".handoff" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def test_deletes_older_handoffs_next_to_the_path(self):
        keep = self.handoff(self.repo, "2026-01-02-100000.md")
        old = self.handoff(self.repo, "2026-01-01-100000.md")
        older = self.handoff(self.repo, "2025-12-31-235959_2.md")
        later = self.handoff(self.repo, "2026-01-03-100000.md")
        note = self.handoff(self.repo, "note.md")
        (self.repo / ".handoff" / "scratch.tmp").write_text("x")

        result = self.run_script(HANDOFF, "--prune", str(keep))

        self.assertFalse(old.exists())
        self.assertFalse(older.exists())
        self.assertTrue(keep.exists())
        self.assertTrue(later.exists())
        self.assertTrue(note.exists())
        self.assertTrue((self.repo / ".handoff" / "scratch.tmp").exists())
        self.assertEqual(result.stdout.splitlines(), [str(older), str(old)])

    def test_prints_one_line_for_each_deleted_file(self):
        keep = self.handoff(self.repo, "2026-01-02-100000.md")
        old = self.handoff(self.repo, "2026-01-01-100000.md")

        result = self.run_script(HANDOFF, "--prune", str(keep))

        self.assertEqual(result.stdout, str(old) + "\n")

    def test_leaves_other_worktrees_alone(self):
        keep = self.handoff(self.repo, "2026-01-02-100000.md")
        self.handoff(self.repo, "2026-01-01-100000.md")
        other = self.root / "other"
        other_keep = self.handoff(other, "2026-01-02-100000.md")
        other_old = self.handoff(other, "2026-01-01-100000.md")

        self.run_script(HANDOFF, "--prune", str(keep))

        self.assertTrue(other_keep.exists())
        self.assertTrue(other_old.exists())

    def test_rejects_a_missing_path(self):
        old = self.handoff(self.repo, "2026-01-01-100000.md")
        missing = self.repo / ".handoff" / "2026-01-02-100000.md"

        result = self.run_script(HANDOFF, "--prune", str(missing), code=1)

        self.assertTrue(old.exists())
        self.assertNotEqual(result.stderr.strip(), "")
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_an_empty_path(self):
        empty = self.handoff(self.repo, "2026-01-02-100000.md", text="")
        old = self.handoff(self.repo, "2026-01-01-100000.md")
        older = self.handoff(self.repo, "2025-12-31-235959.md")

        result = self.run_script(HANDOFF, "--prune", str(empty), code=1)

        self.assertTrue(empty.exists())
        self.assertTrue(old.exists())
        self.assertTrue(older.exists())
        self.assertEqual(result.stdout, "")
        self.assertNotEqual(result.stderr.strip(), "")
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_an_empty_argument(self):
        old = self.handoff(self.repo, "2026-01-01-100000.md")

        result = self.run_script(HANDOFF, "--prune", "", code=1)

        self.assertTrue(old.exists())
        self.assertNotEqual(result.stderr.strip(), "")
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_a_name_new_path_does_not_make(self):
        folder = self.repo / ".handoff"
        folder.mkdir()
        bad = folder / "note.md"
        bad.write_text("x")
        old = self.handoff(self.repo, "2026-01-01-100000.md")

        result = self.run_script(HANDOFF, "--prune", str(bad), code=1)

        self.assertTrue(old.exists())
        self.assertTrue(bad.exists())
        self.assertNotEqual(result.stderr.strip(), "")
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_a_path_outside_a_handoff_folder(self):
        folder = self.repo / "notes"
        folder.mkdir()
        bad = folder / "2026-01-02-100000.md"
        bad.write_text("x")
        old = self.handoff(self.repo, "2026-01-01-100000.md")

        result = self.run_script(HANDOFF, "--prune", str(bad), code=1)

        self.assertTrue(old.exists())
        self.assertTrue(bad.exists())
        self.assertNotEqual(result.stderr.strip(), "")
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_a_missing_prune_argument(self):
        old = self.handoff(self.repo, "2026-01-01-100000.md")

        result = self.run_script(HANDOFF, "--prune", code=1)

        self.assertTrue(old.exists())
        self.assertNotEqual(result.stderr.strip(), "")
        self.assertNotIn("Traceback", result.stderr)


class ForemanHandoffTest(HandoffTest):
    def supervise(self, fake_claude, **job):
        bin_dir = self.root / "bin"
        bin_dir.mkdir(exist_ok=True)
        claude = bin_dir / "claude"
        claude.write_text(fake_claude)
        claude.chmod(0o755)
        base = self.root / "run"
        data = {
            "provider": "claude", "model": "fake-model", "prompt": "original prompt", "cwd": str(self.repo),
            "tests": [], "read_only": False, "issue": 2, "parent": 1,
            "max_s": 60, "silence_s": 60, "command_s": 60, "handoff_tokens": 0, "max_handoffs": 2,
            "log": f"{base}.log", "errors": f"{base}.err", "result_file": f"{base}.result.json",
            **job,
        }
        path = self.root / "run.job.json"
        path.write_text(json.dumps(data))
        self.run_script(FOREMAN, "_supervise", str(path), FOREMAN_POLL="0.1",
                        PATH=f"{bin_dir}{os.pathsep}{self.env['PATH']}")
        return json.loads(Path(data["result_file"]).read_text())

    def test_the_next_worker_does_not_re_read_the_previous_workers_last_lines(self):
        self.init()
        result = self.supervise('''#!/usr/bin/env python3
import json, signal, sys, time
prompt = sys.argv[sys.argv.index("-p") + 1]
def say(event):
    print(json.dumps(event), flush=True)
say({"type": "system", "subtype": "init", "model": "fake-model"})
if "carrying on earlier work" in prompt:
    say({"type": "assistant", "message": {"id": "m3", "usage": {"input_tokens": 10, "output_tokens": 1},
         "content": [{"type": "text", "text": "finished"}]}})
    say({"type": "result", "result": "finished"})
    sys.exit(0)
def stop(*_):
    say({"type": "assistant", "message": {"id": "m2", "usage": {"input_tokens": 5, "output_tokens": 1},
         "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "sleep 99"}}]}})
    sys.exit(0)
signal.signal(signal.SIGTERM, stop)
say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 500, "output_tokens": 1},
     "content": [{"type": "text", "text": "halfway"}]}})
time.sleep(30)
''', handoff_tokens=100)

        self.assertEqual(result["outcome"], "done")
        self.assertEqual(result["handoffs"], 1)
        self.assertEqual(result["tokens"], 501 + 6 + 11)

    def test_the_handoff_lists_only_commits_made_on_the_issue_branch(self):
        self.init()
        self.git("commit", "--allow-empty", "-m", "ancient history")
        self.git("branch", "feat/1-make-files")
        self.git("checkout", "feat/1-make-files")
        self.git("commit", "--allow-empty", "-m", "feature branch work")
        self.git("checkout", "-b", "issue/1-2")
        result = self.supervise('''#!/usr/bin/env python3
import json, subprocess, sys
prompt = sys.argv[sys.argv.index("-p") + 1]
def say(event):
    print(json.dumps(event), flush=True)
if "carrying on earlier work" in prompt:
    open("handoff_prompt.txt", "w").write(prompt)
    say({"type": "assistant", "message": {"id": "m2", "usage": {"input_tokens": 10, "output_tokens": 1},
         "content": [{"type": "text", "text": "task 1: done\\ntask 2: done"}]}})
    say({"type": "result", "result": "task 1: done\\ntask 2: done"})
    sys.exit(0)
open("work.txt", "w").write("done")
subprocess.run(["git", "add", "work.txt"], check=True)
subprocess.run(["git", "commit", "-qm", "worker commit"], check=True)
say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 1},
     "content": [{"type": "text", "text": "task 1: done"}]}})
say({"type": "result", "result": "task 1: done"})
''', tasks=[{"n": 1, "text": "one"}, {"n": 2, "text": "two"}])

        self.assertEqual(result["outcome"], "done")
        prompt = (self.repo / "handoff_prompt.txt").read_text()
        self.assertIn("worker commit", prompt)
        self.assertIn("task 2", prompt)
        self.assertNotIn("feature branch work", prompt)
        self.assertNotIn("ancient history", prompt)


if __name__ == "__main__":
    unittest.main()

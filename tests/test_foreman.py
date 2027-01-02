import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
import unittest.mock
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "categories/engineering/skills/foreman/scripts"
sys.path.insert(0, str(SCRIPTS))

# A foreman worker disables pushes through GIT_CONFIG_*; tests may push to their own temp repos.
os.environ.pop("GIT_CONFIG_COUNT", None)
for variable in [name for name in os.environ if name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))]:
    os.environ.pop(variable)

FAKE_GH = '''#!/usr/bin/env python3
import json, os, sys, time
path = os.environ["FAKE_ISSUES"]
data = json.load(open(path))
args = sys.argv[1:]
DEFAULT_LABELS = ["in-progress", "merged", "failed", "work-breakdown"]
def option(name):
    return [args[i + 1] for i, a in enumerate(args) if a == name]
if args[:2] == ["issue", "view"]:
    issue = data["issues"][args[2]]
    print(json.dumps({**issue, "number": int(args[2]), "comments": []}))
elif args[:2] == ["label", "create"]:
    labels = data.setdefault("labels", list(DEFAULT_LABELS))
    if args[2] not in labels:
        labels.append(args[2])
elif args[:2] == ["issue", "edit"]:
    issue = data["issues"][args[2]]
    known = set(data.get("labels", DEFAULT_LABELS))
    for name in option("--remove-label") + option("--add-label"):
        if name not in known:
            print(f"label '{name}' not found", file=sys.stderr)
            sys.exit(1)
    issue["labels"] = sorted(set(issue.get("labels", [])) - set(option("--remove-label")) | set(option("--add-label")))
elif args[0] == "api":
    number = args[2].split("/")[-2]
    print("\\n".join(str(n) for n in data["subs"].get(number, [])))
elif args[:2] == ["issue", "list"]:
    print(json.dumps([{"number": int(n)} for n, i in data["issues"].items()
                      if i["state"] == "OPEN" and "work-breakdown" in i.get("labels", [])]))
elif args[:2] == ["pr", "list"]:
    pause = os.environ.get("FAKE_GH_PAUSE")
    if pause and os.path.exists(pause):
        os.unlink(pause)
        open(os.environ["FAKE_GH_SEEN"], "w").write("")
        release = os.environ["FAKE_GH_RELEASE"]
        for _ in range(500):
            if os.path.exists(release):
                break
            time.sleep(0.02)
    if os.environ.get("FAKE_GH_FAIL") == "pr-list":
        sys.exit(1)
    prs = data.get("prs", [])
    heads = option("--head")
    states = option("--state")
    if heads:
        h = heads[0]
        prs = [p for p in prs if p.get("headRefName", h) == h]
    if states:
        s = states[0].upper()
        prs = [p for p in prs if p.get("state", s).upper() == s]
    print(json.dumps(prs))
json.dump(data, open(path, "w"))
'''

# A worker whose behaviour is the first word of the issue's Goal.
FAKE_CLAUDE = '''#!/usr/bin/env python3
import json, os, re, subprocess, sys, time
prompt = sys.argv[sys.argv.index("-p") + 1]
number = re.search(r"# Issue #(\\d+)", prompt)
act = re.search(r"## Goal\\n(\\w+)", prompt)
act = act[1] if act else "review"
def say(event):
    print(json.dumps(event), flush=True)
say({"type": "system", "subtype": "init", "model": "fake-model"})
if act == "handoff":
    if "carrying on earlier work" in prompt:
        open("handoff_prompt.txt", "w").write(prompt)
        act = "good"
    else:
        open("wip.txt", "w").write("wip")
        subprocess.run(["git", "add", "wip.txt"], check=True)
        subprocess.run(["git", "commit", "-qm", "wip"], check=True)
        open("dirty.txt", "w").write("dirty")
        say({"type": "assistant", "message": {"id": "big", "usage": {"input_tokens": 500, "output_tokens": 1},
             "content": [{"type": "text", "text": "halfway there"}]}})
        time.sleep(60)
if act == "stuckhandoff":
    say({"type": "assistant", "message": {"id": "big", "usage": {"input_tokens": 500, "output_tokens": 1},
         "content": [{"type": "text", "text": "working"}]}})
    time.sleep(60)
if act == "tasksmiss":
    if "carrying on earlier work" in prompt:
        open("handoff_prompt.txt", "w").write(prompt)
        name = f"file{number[1]}.txt"
        open(name, "w").write("done")
        subprocess.run(["git", "add", name], check=True)
        subprocess.run(["git", "commit", "-qm", "task2"], check=True)
        say({"type": "assistant", "message": {"id": "m2", "usage": {"input_tokens": 10, "output_tokens": 10},
             "content": [{"type": "text", "text": "task 1: done\\ntask 2: done"}]}})
        say({"type": "result", "result": "task 1: done\\ntask 2: done"})
        sys.exit(0)
    else:
        open("task1.txt", "w").write("done")
        subprocess.run(["git", "add", "task1.txt"], check=True)
        subprocess.run(["git", "commit", "-qm", "task1"], check=True)
        say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 10},
             "content": [{"type": "text", "text": "task 1: done"}]}})
        say({"type": "result", "result": "task 1: done"})
        sys.exit(0)
if act == "taskstuck":
    if "carrying on earlier work" not in prompt:
        open("task1.txt", "w").write("done")
        subprocess.run(["git", "add", "task1.txt"], check=True)
        subprocess.run(["git", "commit", "-qm", "task1"], check=True)
    say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 10},
         "content": [{"type": "text", "text": "task 1: done"}]}})
    say({"type": "result", "result": "task 1: done"})
    sys.exit(0)
if act == "tasksearly":
    if "carrying on earlier work" in prompt:
        open("handoff_prompt.txt", "w").write(prompt)
        name = f"file{number[1]}.txt"
        open(name, "w").write("done")
        subprocess.run(["git", "add", name], check=True)
        subprocess.run(["git", "commit", "-qm", "task2"], check=True)
        say({"type": "assistant", "message": {"id": "m2", "usage": {"input_tokens": 10, "output_tokens": 10},
             "content": [{"type": "text", "text": "task 1: done\\ntask 2: done"}]}})
        say({"type": "result", "result": "task 1: done\\ntask 2: done"})
        sys.exit(0)
    else:
        open("task1.txt", "w").write("done")
        subprocess.run(["git", "add", "task1.txt"], check=True)
        subprocess.run(["git", "commit", "-qm", "task1"], check=True)
        say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 10},
             "content": [{"type": "text", "text": "task 1: done"}]}})
        say({"type": "assistant", "message": {"id": "m2", "usage": {"input_tokens": 10, "output_tokens": 10},
             "content": [{"type": "text", "text": "working on task 2"}]}})
        say({"type": "result", "result": "working on task 2"})
        sys.exit(0)
if act in ("tasksgood", "tasksleft", "tasksfail", "taskslimit"):
    name = f"file{number[1]}.txt"
    open(name, "w").write("done")
    subprocess.run(["git", "add", name], check=True)
    subprocess.run(["git", "commit", "-qm", "work"], check=True)
    report = "task 1: done\\ntask 2: done" if act == "tasksgood" else "task 1: done"
    say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 10},
         "content": [{"type": "text", "text": report}]}})
    if act == "tasksgood":
        say({"type": "result", "result": "task 1: done\\ntask 2: done"})
        sys.exit(0)
    if act == "tasksfail":
        say({"type": "result", "is_error": True, "result": "could not finish"})
        sys.exit(1)
    if act == "taskslimit":
        say({"type": "result", "is_error": True, "result": "You've hit your usage limit"})
        sys.exit(1)
    time.sleep(60)
if act == "silent":
    time.sleep(60)
if act == "crash":
    open("worker.pid", "w").write(str(os.getpid()))
    time.sleep(2)  # after `dispatch` has read the log
    say({"type": "assistant", "message": "not an object"})
    time.sleep(60)
if act == "scope":
    text = "I cannot finish within ## Files.\\nblocked: src/main.cpp, src/other.cpp"
    say({"type": "result", "result": text})
    sys.exit(0)
if act == "moved":
    open("prompt.txt", "w").write(prompt)
    name = "new_name.txt"
    open(name, "a").write("changed\\n")
    subprocess.run(["git", "add", name], check=True)
    subprocess.run(["git", "commit", "-qm", "work"], check=True)
    say({"type": "result", "result": "done"})
    sys.exit(0)
if act == "command":
    say({"type": "assistant", "message": {"id": "c", "content": [
        {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "slow test"}}]}})
    time.sleep(3)
    say({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1"}]}})
    act = "good"
if act == "limit":
    say({"type": "result", "is_error": True, "result": "You've hit your usage limit"})
    sys.exit(1)
if act == "review":
    say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 500, "output_tokens": 10},
         "content": [{"type": "text", "text": "Blocking: none"}]}})
    say({"type": "result", "result": "Blocking: none"})
    sys.exit(0)
if act in ("good", "stray"):
    name = f"file{number[1]}.txt" if act == "good" else "other.txt"
    open(name, "w").write("done")
    subprocess.run(["git", "add", name], check=True)
    subprocess.run(["git", "commit", "-qm", "work"], check=True)
say({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 990},
     "content": [{"type": "text", "text": "Blocking: none"}]}})
say({"type": "result", "result": "Blocking: none"})
'''

FAKE_OPENCODE = '''#!/usr/bin/env python3
import json, os, re, subprocess, sys, time
if sys.argv[1:2] == ["models"]:
    mode = os.environ.get("FAKE_OPENCODE_MODE", "ok")
    if mode == "fail":
        sys.exit(1)
    if mode == "empty":
        sys.exit(0)
    if mode == "slow":
        time.sleep(10)
    print(os.environ.get("FAKE_OPENCODE", ""))
    sys.exit(0)
prompt = sys.argv[-1]
number = re.search(r"# Issue #(\\d+)", prompt)
act = re.search(r"## Goal\\n(\\w+)", prompt)
act = act[1] if act else "review"
def say(event):
    print(json.dumps(event), flush=True)
if act == "good":
    name = f"file{number[1]}.txt"
    open(name, "w").write("done")
    subprocess.run(["git", "add", name], check=True)
    subprocess.run(["git", "commit", "-qm", "work"], check=True)
say({"type": "step_finish", "part": {"id": "m1", "tokens": {"input": 900, "output": 100}}})
say({"type": "text", "part": {"text": "Blocking: none"}})
'''

FAKE_HERDR = '''#!/usr/bin/env python3
import json, os, signal, sys, time
log = os.environ["FAKE_HERDR_LOG"]
state = os.environ["FAKE_HERDR_STATE"]
args = sys.argv[1:]
with open(log, "a") as f:
    f.write(json.dumps(args) + "\\n")
s = json.loads(open(state).read()) if os.path.exists(state) else {"next": 1, "dead": []}
if args[:2] == ["pane", "split"]:
    pause = os.environ.get("FAKE_HERDR_PAUSE")
    if pause and os.path.exists(pause):
        os.unlink(pause)
        open(os.environ["FAKE_HERDR_SEEN"], "w").write("")
        release = os.environ["FAKE_HERDR_RELEASE"]
        for _ in range(500):
            if os.path.exists(release):
                break
            time.sleep(0.02)
    pane = f"pane-{s.get('next', 1)}"
    s["next"] = s.get("next", 1) + 1
    open(state, "w").write(json.dumps(s))
    print(json.dumps({"result": {"pane": {"pane_id": pane}}}))
elif args[:2] == ["pane", "get"]:
    if args[2] in s.get("dead", []):
        sys.exit(1)
    print(json.dumps({"pane_id": args[2]}))
elif args[:2] in (["pane", "send-text"], ["pane", "send-keys"]):
    sys.exit(0)
elif args[:2] == ["pane", "close"]:
    if os.environ.get("FAKE_HERDR_ORDER_LOG"):
        with open(os.environ["FAKE_HERDR_ORDER_LOG"], "a") as f:
            f.write(json.dumps([args[2], os.path.exists(os.environ["FAKE_HERDR_STATE_FILE"])]) + "\\n")
    if os.environ.get("FAKE_HERDR_KILL_VIEW"):
        os.kill(os.getppid(), signal.SIGKILL)
    sys.exit(0)
else:
    sys.exit(1)
'''


def opencode_catalog():
    catalog = tomllib.loads((SCRIPTS / "models.toml").read_text())
    return "\n".join(model["model"] for model in catalog["models"].values() if model["provider"] == "opencode")


def body(act, number, blocked="None", agent="claude-sonnet-medium", sensitive="no (code only)",
         complexity="no (routine file change)"):
    return (f"## Goal\n{act}\n\n## Files\n- file{number}.txt (new)\n\n## Test\n`test -f file{number}.txt`\n\n"
            f"## Blocked by\n{blocked}\n\n## Worker\n- tier: M\n- sensitive: {sensitive}\n"
            f"- complex: {complexity}\n- agent: {agent}\n")


def task_body(act, tasks=("Make task one", "Make task two"), files=("file2.txt", "task1.txt")):
    task_lines = "\n".join(f"{n}. {text}" for n, text in enumerate(tasks, 1))
    file_lines = "\n".join(f"- {f} (new)" for f in files)
    return (f"## Goal\n{act}\n\n## Tasks\n{task_lines}\n\n## Files\n{file_lines}\n\n"
            f"## Test\n`test -f file2.txt`\n\n## Blocked by\nNone\n\n## Worker\n- tier: M\n"
            f"- sensitive: no (code only)\n- complex: no (routine file change)\n"
            f"- agent: claude-sonnet-medium\n")


class ForemanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        self.bin_dir = bin_dir
        for name, source in (("gh", FAKE_GH), ("claude", FAKE_CLAUDE), ("opencode", FAKE_OPENCODE), ("herdr", FAKE_HERDR)):
            (bin_dir / name).write_text(source)
            (bin_dir / name).chmod(0o755)
        self.issues = self.root / "issues.json"
        self.herdr_log = self.root / "herdr.log"
        self.herdr_state = self.root / "herdr.json"
        self.herdr_log.write_text("")
        self.herdr_state.write_text(json.dumps({"next": 1, "dead": []}))
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("GIT_", "FOREMAN_", "XDG_", "HERDR"))}
        self.env.update(
            HOME=str(self.root), PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", FAKE_ISSUES=str(self.issues),
            GH_BIN=str(bin_dir / "gh"), FOREMAN_POLL="0.1", FAKE_OPENCODE=opencode_catalog(),
            FOREMAN_CACHE=str(self.root / ".cache/foreman"),
            FAKE_HERDR_LOG=str(self.herdr_log), FAKE_HERDR_STATE=str(self.herdr_state),
            GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@e")
        self.git("init", "-qb", "main")
        self.git("commit", "-qm", "start", "--allow-empty")
        self.configure()

    def configure(self, extra="", providers=("claude",), limits=None):
        path = self.root / ".config/foreman/workers.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        values = {"max_paid": 3, "silence_min": 0.02, "test_timeout_min": 0.2, **(limits or {})}
        path.write_text("[limits]\n" + "".join(f"{k} = {v}\n" for k, v in values.items())
                        + extra
                        + "".join(f"[providers.{provider}]\n" for provider in providers))

    def plan_issues(self, *subs, parent_blocked="None"):
        issues = {"1": {"title": "Make files", "state": "OPEN", "body":
                        f"## Goal\nFiles.\n\n## Full tests\n`true`\n\n## Blocked by\n{parent_blocked}\n"},
                  "99": {"title": "Earlier work", "state": "OPEN", "body": ""}}
        for number, text in enumerate(subs, start=2):
            issues[str(number)] = {"title": f"File {number}", "state": "OPEN", "body": text}
        self.issues.write_text(json.dumps({"issues": issues, "subs": {"1": list(range(2, 2 + len(subs)))}}))

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env, check=True,
                              capture_output=True, text=True).stdout

    def foreman(self, *args, code=0):
        result = subprocess.run([sys.executable, str(SCRIPTS / "foreman.py"), *map(str, args)], cwd=self.repo,
                                env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def labels(self, number):
        return json.loads(self.issues.read_text())["issues"][str(number)].get("labels", [])

    def run_worker(self, number=2):
        self.foreman("start", 1)
        self.foreman("dispatch", 1, number)
        return self.foreman("wait", 1, "--timeout", 40)

    def job_files(self):
        runs = self.root / ".cache/foreman/runs"
        return sorted(runs.rglob("*.job.json")) if runs.exists() else []


class FlowTest(ForemanTest):
    def test_builds_merges_and_cleans_up_in_blocking_order(self):
        self.plan_issues(body("good", 2), body("good", 3, blocked="#2"))

        self.assertIn("waits=#2", self.foreman("plan", 1))
        self.foreman("start", 1)
        self.foreman("dispatch", 1, 3, code=5)
        self.foreman("dispatch", 1, 2)
        self.assertIn("#2 done", self.foreman("wait", 1, "--timeout", 40))
        self.assertIn("merged", self.foreman("merge", 1, 2))
        self.foreman("dispatch", 1, 3)
        self.foreman("wait", 1, "--timeout", 40)
        self.foreman("merge", 1, 3)

        self.foreman("dispatch", 1, 3, code=5)
        self.assertEqual(self.labels(3), ["merged"])
        self.assertIn("#2 merged", self.foreman("plan", 1))
        self.assertIn("file3.txt", self.git("ls-tree", "--name-only", "feat/1-make-files"))
        self.assertIn("| #2 | fake-model | 1 | 1,000 |", self.foreman("report", 1))
        self.foreman("cleanup", 1, code=3)
        head = self.git("rev-parse", "feat/1-make-files").strip()
        data = json.loads(self.issues.read_text())
        self.issues.write_text(json.dumps({**data, "prs": [{"number": 5, "headRefOid": head}]}))
        self.foreman("cleanup", 1)
        self.assertNotIn("feat/1", self.git("branch", "--list"))

    def test_merged_issue_has_only_merged_when_a_state_label_is_missing(self):
        self.plan_issues(body("good", 2))
        data = json.loads(self.issues.read_text())
        data["labels"] = ["in-progress", "merged", "work-breakdown"]
        self.issues.write_text(json.dumps(data))

        self.run_worker()
        self.assertEqual(self.labels(2), ["in-progress"])
        self.foreman("merge", 1, 2)

        self.assertEqual(self.labels(2), ["merged"])

    def test_reviews_only_with_a_read_only_worker_and_reports_the_file(self):
        self.plan_issues(body("good", 2))
        self.run_worker()
        self.foreman("merge", 1, 2)

        self.foreman("review", 1, "--agent", "claude-opus-high")
        output = self.foreman("wait", 1, "--timeout", 40)

        self.assertIn("review1 done", output)
        report = Path(output.split("report: ")[1].splitlines()[0])
        self.assertEqual(report.read_text(), "Blocking: none")


class OutcomeTest(ForemanTest):
    def test_stops_a_silent_worker_at_once_and_says_what_next(self):
        self.plan_issues(body("silent", 2, agent="claude-haiku-high"))
        began = time.monotonic()

        self.assertIn("#2 stalled", self.run_worker())

        self.assertLess(time.monotonic() - began, 30)
        self.assertIn("retry claude-haiku-high", self.foreman("fail", 1, 2))
        self.foreman("dispatch", 1, 2)
        self.foreman("wait", 1, "--timeout", 40)
        self.assertIn("escalate claude-sonnet-medium", self.foreman("fail", 1, 2))

    def test_a_running_command_is_not_silence(self):
        self.plan_issues(body("command", 2))
        self.assertIn("#2 done", self.run_worker())

    def test_a_usage_limit_is_marked_and_not_a_failure(self):
        self.plan_issues(body("limit", 2))

        self.assertIn("#2 limit", self.run_worker())

        self.assertIn("provider:claude", self.foreman("limits", "list"))
        self.assertIn("wait:", self.foreman("fail", 1, 2))
        self.assertFalse((self.root / ".cache/foreman/worker-history.jsonl").exists())

    def test_refuses_files_the_issue_does_not_list(self):
        self.plan_issues(body("stray", 2))
        self.run_worker()

        self.assertIn("does not list: other.txt", self.foreman("merge", 1, 2, code=6))
        self.foreman("dispatch", 1, 2, code=5)

    def test_keeps_a_stalled_attempt_until_it_is_failed(self):
        self.plan_issues(body("silent", 2))
        self.run_worker()

        self.assertIn("earlier attempt", self.foreman("dispatch", 1, 2, code=5))

    def test_undoes_a_merge_when_the_full_tests_fail(self):
        self.plan_issues(body("good", 2))
        self.run_worker()
        before = self.git("rev-parse", "feat/1-make-files")

        self.assertIn("is undone", self.foreman("merge", 1, 2, "--full-test", "false", code=6))

        self.assertEqual(self.git("rev-parse", "feat/1-make-files"), before)

    def test_refuses_blocked_parents_and_sensitive_issues_for_retaining_models(self):
        self.plan_issues(body("good", 2, sensitive="yes (reads a token)"), parent_blocked="#99")
        self.assertIn("BLOCKED until merged: #99", self.foreman("plan", 1))
        self.foreman("start", 1, code=5)

        self.plan_issues(body("good", 2, sensitive="yes (reads a token)"))
        self.foreman("start", 1)
        self.assertIn("is sensitive", self.foreman("dispatch", 1, 2, code=2))

    def test_lists_what_a_hand_written_issue_lacks(self):
        self.plan_issues("Please make a file.")
        self.assertIn("MISSING=tier,sensitive,complex,agent,files,test", self.foreman("plan", 1))


class GoneModelTest(ForemanTest):
    def offers(self, *models):
        self.env["FAKE_OPENCODE"] = "\n".join(models)

    def test_route_skips_a_gone_model_and_says_why(self):
        self.configure(providers=("opencode",))
        self.offers("opencode/hy4-flash-free")

        output = self.foreman("route", "--tier", "M")

        self.assertIn("skipped builder-deepseek: opencode/deepseek-v4.1-flash-free is no longer offered", output)
        self.assertNotIn("builder-deepseek\t", output)
        self.assertIn("builder-hy4", output)

    def test_an_unreadable_list_changes_nothing(self):
        self.configure(providers=("opencode",))
        for mode in ("fail", "empty"):
            with self.subTest(mode=mode):
                self.env["FAKE_OPENCODE_MODE"] = mode
                output = self.foreman("route", "--tier", "M")
                self.assertNotIn("no longer offered", output)
                self.assertTrue(output.splitlines()[0].startswith("builder-deepseek\t"))

    def test_dispatch_switches_from_a_gone_model_to_an_unpaid_worker(self):
        self.configure(providers=("opencode",))
        self.plan_issues(body("good", 2, agent="builder-deepseek"))
        self.offers("opencode/hy4-flash-free")
        self.foreman("start", 1)

        output = self.foreman("dispatch", 1, 2)

        self.assertIn("builder-deepseek uses opencode/deepseek-v4.1-flash-free, which is no longer offered", output)
        self.assertIn("using builder-hy4", output)
        self.assertIn("#2 done (builder-hy4)", self.foreman("wait", 1, "--timeout", 40))
        self.foreman("merge", 1, 2)
        history = (self.root / ".cache/foreman/worker-history.jsonl").read_text()
        self.assertIn('"agent": "builder-hy4"', history)
        self.assertNotIn("builder-deepseek", history)

    def test_dispatch_stops_when_only_paid_workers_fit(self):
        self.configure(providers=("opencode", "claude"))
        self.plan_issues(body("good", 2))
        self.offers("opencode/something-else")
        self.foreman("start", 1)

        output = self.foreman("dispatch", 1, 2, "--agent", "builder-deepseek", code=2)

        self.assertIn("builder-deepseek uses opencode/deepseek-v4.1-flash-free, which is no longer offered", output)
        self.assertIn("claude-haiku-high", output)
        self.assertIn("claude-sonnet-medium", output)
        self.assertIn("--agent", output)
        self.assertFalse((self.repo / ".worktrees/issue-2").exists())

    def test_review_refuses_a_gone_worker_and_starts_nothing(self):
        self.configure(providers=("opencode",))
        self.plan_issues(body("good", 2))
        self.offers("opencode/hy4-flash-free")
        self.foreman("start", 1)

        output = self.foreman("review", 1, "--agent", "builder-deepseek", code=2)

        self.assertIn("builder-deepseek uses opencode/deepseek-v4.1-flash-free, which is no longer offered", output)
        self.assertEqual(self.job_files(), [])

    def test_resolve_refuses_a_gone_worker_and_starts_nothing(self):
        self.configure(providers=("opencode",))
        self.plan_issues(body("good", 2))
        self.offers("opencode/hy4-flash-free")
        self.foreman("start", 1)
        feature = self.repo / ".worktrees/feat-1"
        (feature / "conflict.txt").write_text("feature\n")
        self.git("add", "conflict.txt", cwd=feature)
        self.git("commit", "-qm", "feature", cwd=feature)
        (self.repo / "conflict.txt").write_text("main\n")
        self.git("add", "conflict.txt")
        self.git("commit", "-qm", "main")
        merge = subprocess.run(["git", "merge", "main"], cwd=feature, env=self.env,
                               capture_output=True, text=True)
        self.assertNotEqual(merge.returncode, 0)

        output = self.foreman("resolve", 1, "--agent", "builder-deepseek", code=2)

        self.assertIn("builder-deepseek uses opencode/deepseek-v4.1-flash-free, which is no longer offered", output)
        self.assertEqual(self.job_files(), [])


class ReviewerTest(ForemanTest):
    def add_lines(self, count):
        feature = self.repo / ".worktrees/feat-1"
        path = feature / "change.txt"
        path.write_text((path.read_text() if path.exists() else "")
                        + "".join(f"line {i}\n" for i in range(count)))
        self.git("add", "change.txt", cwd=feature)
        self.git("commit", "-qm", f"add {count} lines", cwd=feature)
        return self.git("rev-parse", "HEAD", cwd=feature).strip()

    def job(self, name):
        path = next((self.root / ".cache/foreman/runs").glob(f"*/1/{name}-*.job.json"))
        return json.loads(path.read_text())

    def test_route_applies_the_table_to_lines_and_complexity(self):
        cases = [(0, True, "claude-opus-high"), (150, True, "claude-opus-high"),
                 (151, True, "claude-opus-medium"), (400, True, "claude-opus-medium"),
                 (401, True, "claude-sonnet-high"), (10, False, "claude-sonnet-medium"),
                 (1000, False, "claude-sonnet-medium")]
        for lines, is_complex, expected in cases:
            args = ["route", "--review", "--lines", lines]
            if is_complex:
                args.append("--complex")
            with self.subTest(lines=lines, complex=is_complex):
                self.assertIn(expected, self.foreman(*args).splitlines()[0])
        self.assertIn("no worker fits: ask the user", self.foreman("route", "--review", "--sensitive", code=3))

    def test_reviewer_uses_shortstat_since_and_issue_complexity(self):
        self.plan_issues(body("good", 2, complexity="yes (careful logic)"))
        self.run_worker()
        self.foreman("merge", 1, 2)

        sha1 = self.add_lines(100)
        self.assertIn("claude-opus-high", self.foreman("route", "--review", 1).splitlines()[0])
        self.foreman("review", 1)
        self.assertIn("review1 done (claude-opus-high)", self.foreman("wait", 1, "--timeout", 40))

        sha2 = self.add_lines(100)
        self.assertIn("claude-opus-medium", self.foreman("route", "--review", 1).splitlines()[0])
        self.assertIn("claude-opus-high", self.foreman("route", "--review", 1, "--since", sha1).splitlines()[0])
        self.foreman("review", 1)
        self.assertIn("review2 done (claude-opus-medium)", self.foreman("wait", 1, "--timeout", 40))
        command = self.job("review2")["command"]
        self.assertIn("claude-opus-5-6", command)
        self.assertEqual(command[command.index("--effort") + 1], "medium")

        self.add_lines(250)
        self.assertIn("claude-sonnet-high", self.foreman("route", "--review", 1).splitlines()[0])
        self.assertIn("claude-opus-medium", self.foreman("route", "--review", 1, "--since", sha2).splitlines()[0])
        self.foreman("review", 1, "--agent", "claude-opus-high")
        self.assertIn("review3 done (claude-opus-high)", self.foreman("wait", 1, "--timeout", 40))

        data = json.loads(self.issues.read_text())
        data["issues"]["2"]["body"] = data["issues"]["2"]["body"].replace(
            "complex: yes (careful logic)", "complex: no (routine file change)")
        self.issues.write_text(json.dumps(data))
        self.assertIn("claude-sonnet-medium", self.foreman("route", "--review", 1).splitlines()[0])

    def test_sensitive_changes_still_ask_for_a_zero_retention_reviewer(self):
        self.plan_issues(body("good", 2, sensitive="yes (reads a token)",
                              complexity="yes (careful logic)"))
        self.foreman("start", 1)
        self.add_lines(10)
        self.assertIn("no worker fits: ask the user", self.foreman("route", "--review", 1, code=3))
        self.assertIn("no reviewer fits: ask the user", self.foreman("review", 1, code=2))
        self.assertIn("keeps data: ask the user", self.foreman("review", 1, "--agent", "claude-opus-high", code=2))
        self.foreman("review", 1, "--allow-retained")
        self.assertIn("review1 done (claude-opus-high)", self.foreman("wait", 1, "--timeout", 40))


class QueueTest(ForemanTest):
    def parents(self, blocked=None, subs=None, prs=()):
        blocked = blocked or {}
        issues = {str(n): {"title": f"Feature {n}", "state": "OPEN", "labels": ["work-breakdown"],
                           "body": f"## Goal\nx\n\n## Blocked by\n{blocked.get(n, 'None')}\n"}
                  for n in (1, 2, 3)}
        self.issues.write_text(json.dumps({
            "issues": issues, "subs": {"1": [11], "2": [12], "3": [13]} if subs is None else subs,
            "prs": list(prs)}))

    def pr(self, parent, *files, draft=False, lines=10):
        return {"number": parent + 100, "url": f"https://pr/{parent}", "headRefName": f"feat/{parent}-x",
                "isDraft": draft, "additions": lines, "deletions": 0, "files": [{"path": f} for f in files]}

    def test_queues_open_parents_and_skips_blocked_and_finished_ones(self):
        self.parents(blocked={1: "#2"}, prs=[self.pr(3, "a")])
        output = self.foreman("queue")
        self.assertIn("run: #2 Feature 2", output)
        self.assertIn("skip: #1 Feature 1 (waits for #2)", output)
        self.assertIn("skip: #3 Feature 3 (has PR https://pr/3)", output)

    def test_runs_first_what_others_wait_for(self):
        self.parents(blocked={1: "#3"})
        runs = [line for line in self.foreman("queue").splitlines() if line.startswith("run:")]
        self.assertEqual([line.split()[1] for line in runs], ["#3", "#2"])

    def test_named_issues_without_sub_issues_are_loose(self):
        self.parents(subs={})
        self.assertIn("loose issues", self.foreman("queue", 1, 2))
        self.parents(subs={"1": [11]})
        self.assertIn("mixed", self.foreman("queue", 1, 2, code=2))

    def test_orders_merges_by_who_waits_then_size_of_overlapping_prs(self):
        self.parents(blocked={3: "#2"}, prs=[self.pr(1, "shared", lines=5), self.pr(2, "shared", lines=50)])
        lines = self.foreman("merge-order", 1, 2).splitlines()
        self.assertIn("1. https://pr/2", lines[0])
        self.assertIn("#3 waits for it", lines[0])
        self.assertIn("2. https://pr/1", lines[1])
        self.assertIn("update", lines[1])

    def test_merge_order_leaves_independent_prs_free_and_drafts_last(self):
        self.parents(prs=[self.pr(1, "a"), self.pr(2, "b", draft=True)])
        output = self.foreman("merge-order", 1, 2)
        self.assertIn("any time: https://pr/1", output)
        self.assertIn("not ready (draft): https://pr/2", output)


    def test_merge_order_sees_a_wait_between_two_prs_and_names_a_missing_one(self):
        self.parents(blocked={1: "#2"}, prs=[self.pr(1, "a"), self.pr(2, "b")])
        lines = self.foreman("merge-order", 1, 2, 3).splitlines()
        self.assertIn("1. https://pr/2", lines[0])
        self.assertIn("#1 waits for it", lines[0])
        self.assertIn("no open PR: #3", lines)


class PaneTest(ForemanTest):
    def herdr_calls(self):
        return [json.loads(line) for line in self.herdr_log.read_text().splitlines() if line]

    def set_pane_dead(self, pane_id):
        state = json.loads(self.herdr_state.read_text())
        state.setdefault("dead", []).append(pane_id)
        self.herdr_state.write_text(json.dumps(state))

    def foreman_herdr(self, *args, code=0, tab="tab1"):
        env = dict(self.env)
        env["HERDR_ENV"] = "1"
        if tab is not None:
            env["HERDR_TAB_ID"] = tab
        result = subprocess.run([sys.executable, str(SCRIPTS / "foreman.py"), *map(str, args)], cwd=self.repo,
                                env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def pane_state_path(self, tab="tab1"):
        from jobs import hash_path
        name = f"{self.repo.name}-{hash_path(self.repo)}"
        return self.root / ".cache/foreman/panes" / name / f"{tab}.json"

    def pane_state(self, tab="tab1"):
        return json.loads(self.pane_state_path(tab).read_text())

    @contextlib.contextmanager
    def paused_watch(self, path, **extra):
        pause, seen, release = (self.root / name for name in ("gh.pause", "gh.seen", "gh.release"))
        pause.write_text("")
        env = dict(self.env, FOREMAN_PANE_MERGE_POLL="0.1", FAKE_GH_PAUSE=str(pause),
                   FAKE_GH_SEEN=str(seen), FAKE_GH_RELEASE=str(release), **extra)
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)],
                                cwd=self.repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 10
            while not seen.exists() and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(seen.exists(), "watch did not reach gh")
            yield release, proc
        finally:
            release.write_text("")
            if proc.poll() is None:
                proc.terminate()
            out, err = proc.communicate(timeout=10)
            self.assertEqual(err, "")
            self.assertNotIn("Traceback", out + err)

    def test_opens_one_pane_and_adds_parents_to_it(self):
        self.plan_issues(body("good", 2))
        out = self.foreman_herdr("status", 1, "--pane")
        self.assertIn("live table in pane pane-1", out)
        calls = self.herdr_calls()
        self.assertEqual([c[:2] for c in calls].count(["pane", "split"]), 1)
        self.assertTrue(any(c[:2] == ["pane", "send-text"] and c[2] == "pane-1" for c in calls))
        self.assertTrue(any(c[:2] == ["pane", "send-keys"] and c[2] == "pane-1" for c in calls))

        out = self.foreman_herdr("status", 2, "--pane")
        self.assertIn("live table in pane pane-1", out)
        calls = self.herdr_calls()
        self.assertEqual([c[:2] for c in calls].count(["pane", "split"]), 1)
        self.assertEqual(self.pane_state()["parents"], [1, 2])

        out = self.foreman_herdr("status", 2, "--pane")
        self.assertIn("live table in pane pane-1", out)
        self.assertEqual(self.pane_state()["parents"], [1, 2])

    def test_dead_pane_is_forgotten_and_replaced(self):
        self.plan_issues(body("good", 2))
        self.foreman_herdr("status", 1, "--pane")
        self.set_pane_dead("pane-1")
        out = self.foreman_herdr("status", 1, "--pane")
        self.assertIn("live table in pane pane-2", out)
        self.assertEqual([c[:2] for c in self.herdr_calls()].count(["pane", "split"]), 2)

    def test_dead_pane_replacement_keeps_saved_parents_and_branches(self):
        self.plan_issues(body("good", 2), body("good", 3))
        self.foreman("start", 1)
        self.foreman("start", 3)
        self.foreman_herdr("status", 1, "--pane")
        self.foreman_herdr("status", 3, "--pane")
        before = self.pane_state()
        self.assertEqual(before["parents"], [1, 3])
        self.assertTrue(before["branches"]["1"].startswith("feat/1-"))
        self.assertTrue(before["branches"]["3"].startswith("feat/3-"))
        self.set_pane_dead(before["pane_id"])

        self.foreman_herdr("dispatch", 1, 2)
        self.assertIn("#2 done", self.foreman("wait", 1, "--timeout", 40))
        after = self.pane_state()
        self.assertEqual(after["pane_id"], "pane-2")
        self.assertEqual(after["parents"], [1, 3])
        self.assertEqual(after["branches"], before["branches"])
        self.assertEqual([c[:2] for c in self.herdr_calls()].count(["pane", "split"]), 2)

    def test_dead_view_process_opens_new_pane_without_touching_old(self):
        self.plan_issues(body("good", 2))
        self.foreman_herdr("status", 1, "--pane")
        state = self.pane_state()
        state["pid"] = 999999999
        self.pane_state_path().write_text(json.dumps(state))
        before = len(self.herdr_calls())
        out = self.foreman_herdr("status", 1, "--pane")
        self.assertIn("live table in pane pane-2", out)
        new_calls = self.herdr_calls()[before:]
        self.assertFalse(any(c[:2] == ["pane", "send-text"] and c[2] == "pane-1" for c in new_calls))
        self.assertFalse(any(c[:2] == ["pane", "send-keys"] and c[2] == "pane-1" for c in new_calls))
        self.assertFalse(any(c[:2] == ["pane", "close"] for c in new_calls))

    def test_new_pane_without_pid_yet_counts_as_live(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "opened_at": time.time()}))
        state = json.loads(self.herdr_state.read_text())
        state["next"] = 2
        self.herdr_state.write_text(json.dumps(state))
        out = self.foreman_herdr("status", 2, "--pane")
        self.assertIn("live table in pane pane-1", out)
        self.assertEqual([c[:2] for c in self.herdr_calls()].count(["pane", "split"]), 0)
        self.assertEqual(self.pane_state()["parents"], [1, 2])

    def test_watch_renders_all_parents_and_no_workers(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1, 2], "opened_at": time.time()}))
        env = dict(self.env)
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)], cwd=self.repo,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            time.sleep(1)
            proc.terminate()
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
        self.assertEqual(err, "")
        self.assertIn("#1", out)
        self.assertIn("#2", out)
        self.assertIn("(no workers)", out)

    def test_watch_drops_merged_parent_and_closes_pane(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "branches": {"1": "feat/1-make-files"},
                                    "opened_at": time.time()}))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "MERGED"}]
        self.issues.write_text(json.dumps(data))
        env = dict(self.env)
        env["FOREMAN_PANE_MERGE_POLL"] = "0.1"
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)], cwd=self.repo,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
        self.assertEqual(err, "")
        self.assertEqual(proc.returncode, 0)
        self.assertFalse(path.exists())
        self.assertIn(["pane", "close", "pane-1"], self.herdr_calls())

    def test_watch_keeps_parent_when_pr_not_merged(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "branches": {"1": "feat/1-make-files"},
                                    "opened_at": time.time()}))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "OPEN"}]
        self.issues.write_text(json.dumps(data))
        env = dict(self.env)
        env["FOREMAN_PANE_MERGE_POLL"] = "0.1"
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)], cwd=self.repo,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            time.sleep(0.5)
            proc.terminate()
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
        self.assertEqual(err, "")
        self.assertIn("#1", out)
        self.assertTrue(path.exists())
        self.assertNotIn(["pane", "close", "pane-1"], self.herdr_calls())

    def test_watch_keeps_parent_when_pr_closed_not_merged(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "branches": {"1": "feat/1-make-files"},
                                    "opened_at": time.time()}))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "CLOSED"}]
        self.issues.write_text(json.dumps(data))
        env = dict(self.env)
        env["FOREMAN_PANE_MERGE_POLL"] = "0.1"
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)], cwd=self.repo,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            time.sleep(0.5)
            proc.terminate()
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
        self.assertEqual(err, "")
        self.assertIn("#1", out)
        self.assertTrue(path.exists())

    def test_watch_keeps_parent_when_gh_fails(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "branches": {"1": "feat/1-make-files"},
                                    "opened_at": time.time()}))
        env = dict(self.env)
        env["FOREMAN_PANE_MERGE_POLL"] = "0.1"
        env["FAKE_GH_FAIL"] = "pr-list"
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)], cwd=self.repo,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            time.sleep(0.5)
            proc.terminate()
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
        self.assertEqual(err, "")
        self.assertIn("#1", out)
        self.assertTrue(path.exists())

    def test_watch_keeps_parent_with_no_branch_yet(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "opened_at": time.time()}))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "MERGED"}]
        self.issues.write_text(json.dumps(data))
        env = dict(self.env)
        env["FOREMAN_PANE_MERGE_POLL"] = "0.1"
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)], cwd=self.repo,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            time.sleep(0.5)
            proc.terminate()
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
        self.assertEqual(err, "")
        self.assertIn("#1", out)
        self.assertTrue(path.exists())

    def test_watch_uses_remembered_branch_after_cleanup(self):
        self.plan_issues(body("good", 2))
        self.foreman("start", 1)
        self.foreman_herdr("status", 1, "--pane")
        state = self.pane_state()
        self.assertEqual(state["branches"]["1"], "feat/1-make-files")
        self.git("worktree", "remove", "--force", str(self.repo / ".worktrees/feat-1"))
        self.git("branch", "-D", "feat/1-make-files")
        import shutil
        shutil.rmtree(self.root / ".cache/foreman/runs", ignore_errors=True)
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "MERGED"}]
        self.issues.write_text(json.dumps(data))
        path = self.pane_state_path()
        env = dict(self.env)
        env["FOREMAN_PANE_MERGE_POLL"] = "0.1"
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)], cwd=self.repo,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
        self.assertEqual(err, "")
        self.assertEqual(proc.returncode, 0)
        self.assertFalse(path.exists())
        self.assertIn(["pane", "close", "pane-1"], self.herdr_calls())

    def test_status_pane_drops_merged_parents_first(self):
        self.plan_issues(body("good", 2))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "MERGED"}]
        self.issues.write_text(json.dumps(data))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "branches": {"1": "feat/1-make-files"},
                                    "opened_at": time.time()}))
        out = self.foreman_herdr("status", 2, "--pane")
        self.assertIn("live table in pane pane-1", out)
        self.assertEqual(self.pane_state()["parents"], [2])
        self.assertEqual([c[:2] for c in self.herdr_calls()].count(["pane", "split"]), 0)

    def test_status_pane_drops_only_merged_parents(self):
        self.plan_issues(body("good", 2))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "MERGED"}]
        self.issues.write_text(json.dumps(data))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1, 2],
                                    "branches": {"1": "feat/1-make-files", "2": "feat/2-other"},
                                    "opened_at": time.time()}))
        out = self.foreman_herdr("status", 3, "--pane")
        self.assertIn("live table in pane pane-1", out)
        self.assertEqual(self.pane_state()["parents"], [2, 3])

    def test_watch_keeps_a_parent_added_while_it_checks_merged(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1],
                                    "branches": {"1": "feat/1-make-files"}, "opened_at": time.time()}))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "MERGED"}]
        self.issues.write_text(json.dumps(data))

        with self.paused_watch(path) as (release, proc):
            out = self.foreman_herdr("status", 2, "--pane")
            release.write_text("")
            time.sleep(0.5)

        self.assertIn("live table in pane pane-1", out)
        self.assertTrue(path.exists())
        self.assertEqual(self.pane_state()["parents"], [2])
        self.assertNotIn(["pane", "close", "pane-1"], self.herdr_calls())
        self.assertEqual([c[:2] for c in self.herdr_calls()].count(["pane", "split"]), 0)

    def test_watch_keeps_a_parent_added_while_it_saves_a_branch(self):
        self.plan_issues(body("good", 2))
        self.foreman("start", 1)
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1], "opened_at": time.time()}))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "OPEN"}]
        self.issues.write_text(json.dumps(data))

        with self.paused_watch(path) as (release, proc):
            self.foreman_herdr("status", 2, "--pane")
            release.write_text("")
            time.sleep(0.5)

        self.assertEqual(self.pane_state()["parents"], [1, 2])
        self.assertEqual(self.pane_state()["branches"]["1"], "feat/1-make-files")
        self.assertNotIn(["pane", "close", "pane-1"], self.herdr_calls())

    def test_concurrent_status_pane_calls_split_one_pane_and_keep_both_parents(self):
        self.plan_issues(body("good", 2))
        pause, seen, release = (self.root / name for name in ("herdr.pause", "herdr.seen", "herdr.release"))
        pause.write_text("")
        env = dict(self.env, HERDR_ENV="1", HERDR_TAB_ID="tab1",
                   FAKE_HERDR_PAUSE=str(pause), FAKE_HERDR_SEEN=str(seen), FAKE_HERDR_RELEASE=str(release))

        def start(number):
            return subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "status", str(number), "--pane"],
                                    cwd=self.repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        first = start(1)
        second = None
        try:
            deadline = time.monotonic() + 10
            while not seen.exists() and first.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(seen.exists(), "first call did not reach herdr")
            second = start(2)
            release.write_text("")
            out1, err1 = first.communicate(timeout=30)
            out2, err2 = second.communicate(timeout=30)
        finally:
            release.write_text("")
            for proc in (first, second):
                if proc and proc.poll() is None:
                    proc.kill()
                    proc.communicate(timeout=5)

        self.assertEqual(err1, "")
        self.assertEqual(err2, "")
        self.assertIn("live table in pane pane-1", out1)
        self.assertIn("live table in pane pane-1", out2)
        self.assertEqual([c[:2] for c in self.herdr_calls()].count(["pane", "split"]), 1)
        self.assertEqual(self.pane_state()["parents"], [1, 2])

    def test_watch_removes_state_before_closing_its_pane(self):
        self.plan_issues(body("good", 2))
        path = self.pane_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pane_id": "pane-1", "parents": [1],
                                    "branches": {"1": "feat/1-make-files"}, "opened_at": time.time()}))
        data = json.loads(self.issues.read_text())
        data["prs"] = [{"number": 5, "headRefName": "feat/1-make-files", "state": "MERGED"}]
        self.issues.write_text(json.dumps(data))
        order = self.root / "close-order.jsonl"
        env = dict(self.env, FOREMAN_PANE_MERGE_POLL="0.1", FAKE_HERDR_KILL_VIEW="1",
                   FAKE_HERDR_ORDER_LOG=str(order), FAKE_HERDR_STATE_FILE=str(path))
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "foreman.py"), "_pane", str(path)],
                                cwd=self.repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            out, err = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)

        self.assertEqual(err, "")
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse(path.exists())
        self.assertIn(["pane", "close", "pane-1"], self.herdr_calls())
        self.assertEqual([json.loads(line) for line in order.read_text().splitlines()], [["pane-1", False]])

    def test_dispatch_opens_one_pane_and_adds_another_parent(self):
        self.plan_issues(body("good", 2), body("good", 3))
        self.foreman("start", 1)
        self.foreman_herdr("dispatch", 1, 2)
        self.assertEqual(self.pane_state()["parents"], [1])
        self.assertIn("#2 done", self.foreman("wait", 1, "--timeout", 40))

        self.foreman("start", 3)
        self.foreman_herdr("dispatch", 3, 3)
        self.assertIn("#3 done", self.foreman("wait", 3, "--timeout", 40))
        self.assertEqual(self.pane_state()["parents"], [1, 3])
        calls = self.herdr_calls()
        self.assertEqual([c[:2] for c in calls].count(["pane", "split"]), 1)
        self.assertTrue(any(c[:2] == ["pane", "send-text"] and c[2] == "pane-1" for c in calls))
        self.assertTrue(any(c[:2] == ["pane", "send-keys"] and c[2] == "pane-1" for c in calls))

    def test_review_and_resolve_open_pane_automatically_and_reopen_it_when_dead(self):
        self.plan_issues(body("good", 2))
        self.foreman("start", 1)
        self.foreman_herdr("review", 1, "--agent", "claude-opus-high")
        self.assertIn("review1 done", self.foreman("wait", 1, "--timeout", 40))
        self.assertEqual(self.pane_state()["parents"], [1])

        self.set_pane_dead("pane-1")
        feature = self.repo / ".worktrees/feat-1"
        (feature / "conflict.txt").write_text("feature\n")
        self.git("add", "conflict.txt", cwd=feature)
        self.git("commit", "-qm", "feature", cwd=feature)
        (self.repo / "conflict.txt").write_text("main\n")
        self.git("add", "conflict.txt")
        self.git("commit", "-qm", "main")
        merge = subprocess.run(["git", "merge", "main"], cwd=feature, env=self.env,
                               capture_output=True, text=True)
        self.assertNotEqual(merge.returncode, 0)

        self.foreman_herdr("resolve", 1, "--agent", "claude-sonnet-medium")
        self.assertIn("resolve done", self.foreman("wait", 1, "--timeout", 40))
        self.assertEqual(self.pane_state()["pane_id"], "pane-2")
        self.assertEqual(self.pane_state()["parents"], [1])
        self.assertEqual([c[:2] for c in self.herdr_calls()].count(["pane", "split"]), 2)

    def test_pane_failures_do_not_stop_workers_or_change_exit_code(self):
        self.plan_issues(body("good", 2), body("good", 3), body("good", 4))
        self.foreman("start", 1)
        herdr = self.bin_dir / "herdr"
        original = herdr.read_text()
        variants = (
            ("missing", None),
            ("fails", "#!/usr/bin/env python3\nimport sys\nsys.exit(1)\n"),
            ("unexpected", "#!/usr/bin/env python3\nprint('not json')\n"),
        )
        try:
            for number, (name, script) in enumerate(variants, start=2):
                with self.subTest(name=name):
                    if script is None:
                        safe = self.root / "safe-bin"
                        safe.mkdir(exist_ok=True)
                        for tool in ("python3", "git", "bash"):
                            link = safe / tool
                            if not link.exists():
                                link.symlink_to(shutil.which(tool))
                        herdr.unlink()
                        path = self.env["PATH"]
                        self.env["PATH"] = f"{safe}{os.pathsep}{self.bin_dir}"
                    else:
                        herdr.write_text(script)
                        herdr.chmod(0o755)
                    try:
                        self.foreman_herdr("dispatch", 1, number)
                        self.assertIn(f"#{number} done", self.foreman("wait", 1, "--timeout", 40))
                    finally:
                        if script is None:
                            herdr.write_text(original)
                            herdr.chmod(0o755)
                            self.env["PATH"] = path
        finally:
            herdr.write_text(original)
            herdr.chmod(0o755)

    def test_missing_tab_id_does_not_stop_dispatch(self):
        self.plan_issues(body("good", 2))
        self.foreman("start", 1)
        self.foreman_herdr("dispatch", 1, 2, tab=None)
        self.assertIn("#2 done", self.foreman("wait", 1, "--timeout", 40))
        self.assertEqual(self.herdr_calls(), [])
        self.assertFalse(self.pane_state_path().exists())

    def test_outside_herdr_dispatch_does_not_touch_pane(self):
        self.plan_issues(body("good", 2))
        self.foreman("start", 1)
        self.foreman("dispatch", 1, 2)
        self.assertIn("#2 done", self.foreman("wait", 1, "--timeout", 40))
        self.assertEqual(self.herdr_calls(), [])
        self.assertFalse((self.root / ".cache/foreman/panes").exists())


class ReportedFaultTest(ForemanTest):
    """The faults of issue #98."""

    def test_a_crashing_supervisor_stops_its_worker_and_says_so(self):
        self.configure(limits={"silence_min": 0.2})
        self.plan_issues(body("crash", 2))

        output = self.run_worker()

        self.assertIn("#2 failed", output)
        self.assertIn("the supervisor crashed", output)
        pid = int((self.repo / ".worktrees/issue-2/worker.pid").read_text())
        for _ in range(100):
            if not Path(f"/proc/{pid}").exists() or "State:\tZ" in Path(f"/proc/{pid}/status").read_text():
                return
            time.sleep(0.05)
        self.fail("the worker is still running")

    def test_a_scope_block_is_its_own_outcome_and_no_failure(self):
        self.plan_issues(body("scope", 2))

        output = self.run_worker()

        self.assertIn("#2 blocked", output)
        self.assertIn("src/main.cpp, src/other.cpp", output)
        self.assertIn("report: ", output)
        self.assertEqual(len(self.job_files()), 1)
        self.assertIn("blocked", self.foreman("merge", 1, 2, code=6))
        self.assertIn("retry claude-sonnet-medium", self.foreman("fail", 1, 2))
        self.assertFalse((self.root / ".cache/foreman/worker-history.jsonl").exists())

    def test_a_renamed_file_is_followed_in_the_prompt_and_the_merge_check(self):
        (self.repo / "old_name.txt").write_text("one\ntwo\nthree\n")
        self.git("add", "old_name.txt")
        self.git("commit", "-qm", "add")
        self.git("mv", "old_name.txt", "new_name.txt")
        self.git("commit", "-qm", "rename")
        self.plan_issues(body("moved", 2).replace("file2.txt (new)", "old_name.txt (edit)")
                         .replace("test -f file2.txt", "true"))

        self.run_worker()

        prompt = (self.repo / ".worktrees/issue-2/prompt.txt").read_text()
        self.assertIn("`old_name.txt` is now `new_name.txt`", prompt)
        (self.repo / ".worktrees/issue-2/prompt.txt").unlink()
        self.assertIn("merged", self.foreman("merge", 1, 2))

    def test_a_limit_never_suggests_a_worker_out_of_attempts(self):
        self.configure(limits={"max_attempts": 1})
        self.plan_issues(body("silent", 2, agent="claude-haiku-high"))
        self.run_worker()
        self.foreman("fail", 1, 2)
        self.plan_issues(body("limit", 2))
        self.foreman("dispatch", 1, 2, "--agent", "claude-sonnet-medium")
        self.foreman("wait", 1, "--timeout", 40)
        self.foreman("limits", "clear", "claude")

        answer = self.foreman("fail", 1, 2)

        self.assertIn("switch ", answer)
        self.assertNotIn("claude-haiku-high", answer)

    def test_wait_does_not_report_a_merged_or_failed_job(self):
        self.plan_issues(body("good", 2), body("stray", 3))
        self.foreman("start", 1)
        for number in (2, 3):
            self.foreman("dispatch", 1, number)
        deadline = time.monotonic() + 30
        while len(list((self.root / ".cache/foreman/runs").rglob("*.result.json"))) < 2:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.1)

        self.foreman("merge", 1, 2)
        self.foreman("fail", 1, 3)

        self.assertIn("no worker is running", self.foreman("wait", 1, "--timeout", 5, code=3))

    def test_a_limit_handled_by_fail_is_marked_and_not_reported_again(self):
        self.plan_issues(body("limit", 2))
        self.foreman("start", 1)
        self.foreman("dispatch", 1, 2)
        deadline = time.monotonic() + 30
        while not list((self.root / ".cache/foreman/runs").rglob("*.result.json")):
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.1)

        self.foreman("fail", 1, 2)

        self.assertIn("provider:claude", self.foreman("limits", "list"))
        self.assertIn("no worker is running", self.foreman("wait", 1, "--timeout", 5, code=3))

    def test_blocked_on_nothing_is_not_a_block(self):
        import jobs

        self.assertIsNone(jobs.blocked_on("Blocked: none."))
        self.assertIsNone(jobs.blocked_on("blocked: nothing"))
        self.assertEqual(jobs.blocked_on("done\nblocked: src/a.py"), "src/a.py")

    def test_a_copilot_tool_with_string_arguments_is_read(self):
        import agents

        progress = agents.Progress("copilot")
        progress.feed({"type": "tool.execution_start",
                       "data": {"toolCallId": "1", "toolName": "apply_patch", "arguments": "*** Begin Patch"}})
        self.assertEqual(progress.last, "apply_patch")

    def test_the_test_script_is_run_by_its_path(self):
        self.plan_issues(body("good", 2))
        self.run_worker()
        job = json.loads(self.job_files()[0].read_text())
        self.assertEqual(job["tests"], ["./.foreman-test.sh"])
        script = self.repo / ".worktrees/issue-2/.foreman-test.sh"
        self.assertTrue(os.access(script, os.X_OK))
        self.assertEqual(subprocess.run(["./.foreman-test.sh"], cwd=script.parent).returncode, 0)


class RepeatedTestTest(ForemanTest):
    """Issue #100: the same tests ran twice when merging a sub-issue."""

    COUNT = "echo run >> ../runs.txt"

    def finish(self, test, *sections):
        self.plan_issues(body("good", 2).replace("`test -f file2.txt`", "".join([f"`{test}`", *sections])))
        self.run_worker()

    def runs(self):
        path = self.repo / ".worktrees/runs.txt"
        return len(path.read_text().split()) if path.exists() else 0

    def test_merge_runs_a_test_that_is_the_full_test_once(self):
        self.finish(self.COUNT)
        self.foreman("merge", 1, 2, "--full-test", self.COUNT)
        self.assertEqual(self.runs(), 1)

    def test_check_still_runs_the_issue_test(self):
        self.finish(self.COUNT)
        self.foreman("check", 1, 2)
        self.assertEqual(self.runs(), 1)

    def test_merge_still_runs_a_test_the_full_test_may_not_cover(self):
        self.finish("false")
        before = self.git("rev-parse", "feat/1-make-files")
        self.assertIn("test failed: false", self.foreman("merge", 1, 2, "--full-test", "true", code=6))
        self.assertEqual(self.git("rev-parse", "feat/1-make-files"), before)

    def test_a_quick_test_is_a_second_command_of_the_worker(self):
        self.finish("test -f file2.txt", "\n\n## Quick test\n`echo quick >> ../runs.txt`")
        job = json.loads(self.job_files()[0].read_text())
        self.assertEqual(job["tests"], ["./.foreman-test.sh", "./.foreman-quick-test.sh"])
        self.assertIn("./.foreman-quick-test.sh", job["prompt"])
        worktree = self.repo / ".worktrees/issue-2"
        self.assertEqual(subprocess.run(["./.foreman-quick-test.sh"], cwd=worktree).returncode, 0)
        self.assertNotIn("foreman-quick-test", self.git("status", "--porcelain", cwd=worktree))
        self.foreman("merge", 1, 2)
        self.assertEqual(self.runs(), 1)


class HandoffTest(ForemanTest):
    def test_hands_off_a_large_context_worker_and_continues(self):
        self.configure(extra="handoff_tokens = 100\nmax_handoffs = 2\n")
        self.plan_issues(body("handoff", 2))

        output = self.run_worker()

        self.assertIn("#2 done", output)
        result = [json.loads(p.read_text()) for p in (self.root / ".cache/foreman/runs").rglob("2-*.result.json")][0]
        self.assertEqual(result["outcome"], "done")
        self.assertEqual(result["handoffs"], 1)
        self.assertGreaterEqual(result["tokens"], 1500)
        worktree = self.repo / ".worktrees/issue-2"
        self.assertTrue((worktree / "wip.txt").exists())
        self.assertTrue((worktree / "dirty.txt").exists())
        prompt = (worktree / "handoff_prompt.txt").read_text()
        self.assertIn("carrying on earlier work", prompt)
        self.assertIn("wip", prompt)
        self.assertIn("dirty.txt", prompt)
        self.assertIn("halfway there", prompt)

    def test_stops_when_handoffs_are_exhausted(self):
        self.configure(extra="handoff_tokens = 100\nmax_handoffs = 1\n")
        self.plan_issues(body("stuckhandoff", 2))

        output = self.run_worker()

        self.assertIn("#2 handoffs", output)
        result = [json.loads(p.read_text()) for p in (self.root / ".cache/foreman/runs").rglob("2-*.result.json")][0]
        self.assertEqual(result["outcome"], "handoffs")
        self.assertEqual(result["handoffs"], 1)
        self.assertIn("ran out of handoffs", self.foreman("check", 1, 2, code=6))
        self.assertIn("ran out of handoffs", self.foreman("merge", 1, 2, code=6))
        self.assertIn("retry", self.foreman("fail", 1, 2))

    def test_review_is_never_handed_off(self):
        self.configure(extra="handoff_tokens = 100\nmax_handoffs = 2\n")
        self.plan_issues(body("good", 2))
        self.run_worker()
        self.foreman("merge", 1, 2)

        self.foreman("review", 1, "--agent", "claude-opus-high")
        output = self.foreman("wait", 1, "--timeout", 40)

        self.assertIn("review1 done", output)
        result = [json.loads(p.read_text()) for p in (self.root / ".cache/foreman/runs").rglob("review1-*.result.json")][0]
        self.assertEqual(result["outcome"], "done")
        self.assertEqual(result.get("handoffs", 0), 0)

    def test_hands_off_when_a_task_is_left_undone(self):
        issue = (f"## Goal\ntasksmiss\n\n## Tasks\n1. Make task one\n2. Make task two\n\n"
                 f"## Files\n- file2.txt (new)\n- task1.txt (new)\n\n## Test\n`test -f file2.txt`\n\n"
                 f"## Blocked by\nNone\n\n## Worker\n- tier: M\n- sensitive: no (code only)\n"
                 f"- complex: no (routine file change)\n- agent: claude-sonnet-medium\n")
        self.plan_issues(issue)

        output = self.run_worker()

        self.assertIn("#2 done", output)
        result = [json.loads(p.read_text()) for p in (self.root / ".cache/foreman/runs").rglob("2-*.result.json")][0]
        self.assertEqual(result["outcome"], "done")
        self.assertEqual(result["handoffs"], 1)
        worktree = self.repo / ".worktrees/issue-2"
        self.assertTrue((worktree / "task1.txt").exists())
        self.assertTrue((worktree / "file2.txt").exists())
        prompt = (worktree / "handoff_prompt.txt").read_text()
        self.assertIn("carrying on earlier work", prompt)
        self.assertIn("task 2", prompt)
        self.assertIn("Make task two", prompt)

    def test_hands_off_without_listing_tasks_reported_earlier(self):
        self.plan_issues(task_body("tasksearly"))

        output = self.run_worker()

        self.assertIn("#2 done", output)
        worktree = self.repo / ".worktrees/issue-2"
        prompt = (worktree / "handoff_prompt.txt").read_text()
        self.assertIn("- task 2: Make task two", prompt)
        self.assertNotIn("- task 1: Make task one", prompt)

    def test_task_handoff_exhaustion_blocks_merge(self):
        issue = (f"## Goal\ntaskstuck\n\n## Tasks\n1. Make task one\n2. Make task two\n\n"
                 f"## Files\n- file2.txt (new)\n- task1.txt (new)\n\n## Test\n`test -f file2.txt`\n\n"
                 f"## Blocked by\nNone\n\n## Worker\n- tier: M\n- sensitive: no (code only)\n"
                 f"- complex: no (routine file change)\n- agent: claude-sonnet-medium\n")
        self.configure(extra="max_handoffs = 1\n")
        self.plan_issues(issue)

        output = self.run_worker()

        self.assertIn("#2 handoffs", output)
        result = [json.loads(p.read_text()) for p in (self.root / ".cache/foreman/runs").rglob("2-*.result.json")][0]
        self.assertEqual(result["outcome"], "handoffs")
        self.assertEqual(result["handoffs"], 1)
        self.assertIn("ran out of handoffs", self.foreman("check", 1, 2, code=6))
        self.assertIn("ran out of handoffs", self.foreman("merge", 1, 2, code=6))


class TaskCheckTest(ForemanTest):
    def assert_refuses_for_tasks_left(self, outcome, act="tasksleft", limits=None,
                                      left=("task 2: Make task two",), reported=("task 1: Make task one",)):
        self.configure(limits=limits)
        self.plan_issues(task_body(act))
        self.foreman("start", 1)
        self.foreman("dispatch", 1, 2)
        if outcome == "stopped":
            deadline = time.monotonic() + 20
            while not (self.repo / ".worktrees/issue-2/file2.txt").exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.foreman("stop", 1, 2)
        output = self.foreman("wait", 1, "--timeout", 40)

        self.assertIn(f"#2 {outcome}", output)
        check = self.foreman("check", 1, 2, code=6)
        for item in left:
            self.assertIn(item, check)
        for item in reported:
            self.assertNotIn(item, check)
        self.assertNotIn("test failed", check)
        self.assertIn("task 2: Make task two", self.foreman("merge", 1, 2, code=6))

    def test_stalled_worker_with_tasks_left_cannot_be_merged(self):
        self.assert_refuses_for_tasks_left("stalled")

    def test_overtime_worker_with_tasks_left_cannot_be_merged(self):
        self.assert_refuses_for_tasks_left("overtime", limits={"silence_min": 10, "max_min_M": 0.02})

    def test_stopped_worker_with_tasks_left_cannot_be_merged(self):
        self.assert_refuses_for_tasks_left("stopped", limits={"silence_min": 10})

    def test_failed_worker_with_tasks_left_cannot_be_merged(self):
        self.assert_refuses_for_tasks_left("failed", act="tasksfail")

    def test_limited_worker_with_tasks_left_cannot_be_merged(self):
        self.assert_refuses_for_tasks_left("limit", act="taskslimit")

    def test_completed_tasks_can_be_merged(self):
        self.plan_issues(task_body("tasksgood"))
        self.run_worker()

        self.foreman("merge", 1, 2)

    def test_outcomes_without_tasks_still_merge_when_commits_pass(self):
        self.plan_issues(body("tasksleft", 2), body("tasksfail", 3))
        self.foreman("start", 1)
        self.foreman("dispatch", 1, 2)
        self.assertIn("#2 stalled", self.foreman("wait", 1, "--timeout", 40))
        self.foreman("dispatch", 1, 3)
        self.assertIn("#3 failed", self.foreman("wait", 1, "--timeout", 40))

        self.foreman("check", 1, 2)
        self.foreman("merge", 1, 2)
        self.foreman("check", 1, 3)
        self.foreman("merge", 1, 3)


class UnitTest(unittest.TestCase):
    def test_commits_keep_the_users_name_when_opencode_gets_an_empty_home(self):
        import agents
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            for key, value in (("name", "Someone"), ("email", "s@e")):
                subprocess.run(["git", "-C", tmp, "config", f"user.{key}", value], check=True)
            with unittest.mock.patch.dict(os.environ, {"FOREMAN_CACHE": tmp}):
                for key in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
                    os.environ.pop(key, None)
                env = agents.worker_env("opencode", tmp)
        self.assertEqual((env["GIT_AUTHOR_NAME"], env["GIT_COMMITTER_EMAIL"]), ("Someone", "s@e"))

    def test_workers_may_not_push_on_any_cli(self):
        import agents
        for provider in agents.PROVIDERS:
            args, env = agents.command(provider, "m", None, "p", ["make test"])
            self.assertIn("git push", " ".join(args) + json.dumps(env))
            self.assertIn("make test", " ".join(args) + json.dumps(env))

    def test_workers_may_delete_and_move_files_on_any_cli(self):
        import agents
        for provider in agents.PROVIDERS:
            args, env = agents.command(provider, "m", None, "p", [])
            allowed = " ".join(args) + json.dumps(env)
            self.assertIn("git rm", allowed)
            self.assertIn("git mv", allowed)
            args, env = agents.command(provider, "m", None, "p", [], read_only=True)
            self.assertNotIn("git rm", " ".join(args) + json.dumps(env))

    def test_a_limit_is_read_from_errors_not_from_the_work(self):
        import agents
        progress = agents.Progress("copilot")
        progress.feed({"type": "assistant.message", "data": {"content": "add a rate limit"}})
        self.assertIsNone(agents.limit_in(progress, ""))
        progress.feed({"type": "session.error", "data": {"errorCode": "quota_exceeded", "message": "over"}})
        self.assertIn("quota_exceeded", agents.limit_in(progress, ""))

    def test_claude_context_is_latest_step_without_subagents(self):
        import agents
        progress = agents.Progress("claude")
        self.assertEqual(progress.context, 0)
        progress.feed({"type": "assistant", "message": {"id": "a1", "usage": {
            "input_tokens": 10, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 30, "output_tokens": 40},
            "content": []}})
        self.assertEqual(progress.context, 60)
        self.assertEqual(progress.tokens, 100)
        progress.feed({"type": "assistant", "parent_tool_use_id": "toolu_1", "message": {"id": "a2", "usage": {
            "input_tokens": 1, "cache_creation_input_tokens": 2, "cache_read_input_tokens": 3, "output_tokens": 4},
            "content": []}})
        self.assertEqual(progress.context, 60)
        progress.feed({"type": "assistant", "message": {"id": "a3", "usage": {
            "input_tokens": 5, "cache_creation_input_tokens": 6, "cache_read_input_tokens": 7, "output_tokens": 8},
            "content": []}})
        self.assertEqual(progress.context, 18)
        self.assertEqual(progress.tokens, 136)

    def test_opencode_context_is_latest_step_finish(self):
        import agents
        progress = agents.Progress("opencode")
        self.assertEqual(progress.context, 0)
        progress.feed({"type": "step_finish", "part": {"id": "s1", "tokens": {
            "input": 10, "output": 40, "cache": {"read": 20, "write": 30}}}})
        self.assertEqual(progress.context, 60)
        self.assertEqual(progress.tokens, 100)
        progress.feed({"type": "step_finish", "part": {"id": "s2", "tokens": {
            "input": 1, "output": 2, "cache": {"read": 3, "write": 4}}}})
        self.assertEqual(progress.context, 8)
        self.assertEqual(progress.tokens, 110)

    def test_copilot_context_is_latest_input_tokens(self):
        import agents
        progress = agents.Progress("copilot")
        self.assertEqual(progress.context, 0)
        progress.feed({"type": "assistant.usage", "id": "u1", "data": {"inputTokens": 500, "outputTokens": 50}})
        self.assertEqual(progress.context, 500)
        self.assertEqual(progress.tokens, 550)
        progress.feed({"type": "assistant.usage", "id": "u2", "data": {"inputTokens": 120, "outputTokens": 10}})
        self.assertEqual(progress.context, 120)
        self.assertEqual(progress.tokens, 680)

    def test_handoff_limits_have_defaults_and_can_be_overridden(self):
        import common
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            own = root / "workers.toml"
            own.write_text("[limits]\nhandoff_tokens = 9000\nmax_handoffs = 7\n")
            with unittest.mock.patch.object(common, "user_config_path", return_value=root / "none.toml"):
                cfg = common.config(root)
        self.assertEqual(common.LIMITS["handoff_tokens"], 150000)
        self.assertEqual(common.LIMITS["max_handoffs"], 3)
        self.assertEqual(cfg["limits"]["handoff_tokens"], 9000)
        self.assertEqual(cfg["limits"]["max_handoffs"], 7)

    def test_task_done_is_kept_from_every_message_of_a_run(self):
        import agents, jobs
        tasks = [{"n": 1, "text": "first"}, {"n": 2, "text": "second"}]
        events = {
            "claude": [
                {"type": "assistant", "message": {"id": "m1", "content": [
                    {"type": "text", "text": "task 1: done"}]}},
                {"type": "assistant", "message": {"id": "m2", "content": [
                    {"type": "text", "text": "working on task 2"}]}},
                {"type": "result", "is_error": True, "result": "You've hit your usage limit"},
            ],
            "opencode": [
                {"type": "text", "part": {"text": "task 1: done"}},
                {"type": "text", "part": {"text": "working on task 2"}},
                {"type": "error", "error": {"message": "usage limit"}},
            ],
            "copilot": [
                {"type": "assistant.message", "data": {"content": "task 1: done"}},
                {"type": "assistant.message", "data": {"content": "working on task 2"}},
                {"type": "session.error", "data": {"errorCode": "quota_exceeded", "message": "usage limit"}},
            ],
        }
        for provider, feed in events.items():
            with self.subTest(provider=provider):
                progress = agents.Progress(provider)
                for event in feed:
                    progress.feed(event)
                self.assertEqual(jobs.task_status("\n".join(progress.texts), tasks), [tasks[1]])

    def test_result_tasks_left_falls_back_to_the_final_report(self):
        import jobs
        tasks = [{"n": 1, "text": "first"}, {"n": 2, "text": "second"}]
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "final.md"
            report.write_text("task 1: done\n")
            self.assertEqual(jobs.result_tasks_left({"final": str(report)}, tasks), [tasks[1]])
            self.assertEqual(jobs.result_tasks_left({}, tasks), tasks)
            self.assertEqual(jobs.result_tasks_left({"tasks_left": []}, tasks), [])


if __name__ == "__main__":
    unittest.main()

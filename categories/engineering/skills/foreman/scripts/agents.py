"""The three CLIs: how to start a restricted headless worker, and how to read its events.

A worker may read, edit inside its worktree, run its test, delete or move files with git, and commit. Each CLI enforces a
different part of that; docs/skills says which.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from common import cache_dir

PROVIDERS = ("opencode", "copilot", "claude")
GIT_COMMANDS = ("git add", "git rm", "git mv", "git commit", "git status", "git diff", "git log", "git show")
READ_COMMANDS = ("git status", "git diff", "git log", "git show")
LIMIT_TEXT = re.compile(
    r"usage limit|free[- ]limit|quota[ _]exceeded|exceeded your[a-z ]*quota|rate[ _-]?limit(ed)?\b|"
    r"hit your[a-z ]*limit|out of (ai )?credits", re.IGNORECASE)


def installed():
    return [name for name in PROVIDERS if shutil.which(name)]


_UNREAD = object()
_offered_models = _UNREAD


def opencode_models():
    """The model ids `opencode models` offers, or None when the list cannot be read."""
    global _offered_models
    if _offered_models is _UNREAD:
        try:
            result = subprocess.run(["opencode", "models"], capture_output=True, text=True,
                                    errors="replace", timeout=5)
            lines = {line.strip() for line in result.stdout.splitlines() if line.strip()}
            _offered_models = lines if result.returncode == 0 and lines else None
        except (OSError, subprocess.TimeoutExpired):
            _offered_models = None
    return _offered_models


def model_gone(model):
    """Whether an OpenCode model is no longer listed by `opencode models`."""
    if model.get("provider") != "opencode":
        return False
    offered = opencode_models()
    return offered is not None and model.get("model") not in offered


def worker_env(provider, worktree):
    """The environment of a worker: no push, no GitHub login, none of the user's instructions."""
    env = dict(os.environ)
    for name in ("CLAUDECODE", "GH_TOKEN", "GITHUB_TOKEN", "OPENCODE"):
        env.pop(name, None)
    empty = cache_dir() / "empty"
    empty.mkdir(parents=True, exist_ok=True)
    env["GH_CONFIG_DIR"] = str(empty)
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "remote.origin.pushurl"
    env["GIT_CONFIG_VALUE_0"] = "disabled-for-workers"
    # Read before the home is swapped below, or the worker's commits have no author.
    for key in ("name", "email"):
        found = subprocess.run(["git", "config", f"user.{key}"], cwd=worktree, capture_output=True, text=True)
        if value := found.stdout.strip():
            env.setdefault(f"GIT_AUTHOR_{key.upper()}", value)
            env.setdefault(f"GIT_COMMITTER_{key.upper()}", value)
    home = Path(os.path.expanduser("~"))
    if provider == "opencode":
        # OpenCode reads ~/.claude and ~/.agents too, so it gets an empty home. Its login stays.
        fresh = cache_dir() / "opencode"
        (fresh / "home").mkdir(parents=True, exist_ok=True)
        (fresh / "config").mkdir(parents=True, exist_ok=True)
        env.setdefault("XDG_DATA_HOME", str(home / ".local" / "share"))
        env["HOME"] = str(fresh / "home")
        env["XDG_CONFIG_HOME"] = str(fresh / "config")
    if provider == "copilot":
        env["COPILOT_HOME"] = str(copilot_home(home / ".copilot", worktree))
    return env


def copilot_home(real, worktree):
    """A Copilot folder with the login but no instructions or skills, trusting the worktree."""
    # One folder per worktree: parallel workers would overwrite each other's trust.
    own = cache_dir() / "copilot" / re.sub(r"\W+", "-", str(worktree)).strip("-")
    own.mkdir(parents=True, exist_ok=True)
    skip = {"copilot-instructions.md", "skills", "config.json", "session-state", "logs", "chats",
            "session-store.db", "session-store.db-shm", "session-store.db-wal", "mcp-config.json"}
    if real.is_dir():
        for entry in real.iterdir():
            link = own / entry.name
            if entry.name not in skip and not link.exists() and not link.is_symlink():
                link.symlink_to(entry)
    settings = {}
    try:
        text = re.sub(r"^\s*//.*$", "", (real / "config.json").read_text(), flags=re.MULTILINE)
        settings = json.loads(text)
    except (OSError, json.JSONDecodeError):
        pass
    settings["trustedFolders"] = [str(worktree)]
    (own / "config.json").write_text(json.dumps(settings))
    return own


def command(provider, model, effort, prompt, tests, read_only=False):
    """The command line and extra environment of one headless worker."""
    commands = list(READ_COMMANDS if read_only else GIT_COMMANDS)
    commands += [t.strip() for test in tests for t in test.split("&&")]
    if provider == "claude":
        allowed = ["Read", "Glob", "Grep"] + ([] if read_only else ["Edit", "Write"])
        for item in commands:
            allowed += [f"Bash({item})", f"Bash({item}:*)"]
        args = ["claude", "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose",
                "--include-partial-messages", "--safe-mode", "--setting-sources", "", "--strict-mcp-config",
                "--permission-mode", "default" if read_only else "acceptEdits",
                "--allowedTools", ",".join(allowed), "--disallowedTools", "Bash(git push:*),WebFetch,WebSearch"]
        return args + (["--effort", effort] if effort else []), {}
    if provider == "opencode":
        shell = {"*": "deny"}
        for item in commands:
            shell[item] = shell[f"{item} *"] = "allow"
        shell["git push*"] = "deny"
        rules = {"*": "deny", "read": "allow", "glob": "allow", "grep": "allow", "list": "allow",
                 "edit": "deny" if read_only else "allow", "shell": shell, "bash": shell,
                 "external_directory": "deny"}
        args = ["opencode", "run", "--standalone", "--format", "json", "--model", model, prompt]
        return args, {"OPENCODE_CONFIG_CONTENT": json.dumps({"permission": rules})}
    args = ["copilot", "-p", prompt, "--model", model, "--output-format", "json", "--no-ask-user",
            "--disable-builtin-mcps", "--deny-tool", "shell(git push)"]
    for item in commands:
        args += ["--allow-tool", f"shell({item}:*)"]
    if not read_only:
        args += ["--allow-tool", "write"]
    return args, {}


def events(path):
    """The JSON events of a worker's log. Other lines are skipped."""
    try:
        with open(path, errors="replace") as handle:
            for line in handle:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(event, dict):
                    yield event
    except OSError:
        return


class Progress:
    """What a log says so far: last action, commands running, tokens, model, errors, all text."""

    def __init__(self, provider):
        self.provider = provider
        self.last, self.model, self.text, self.error = "starting", "", "", ""
        self.texts, self.running, self.usage = [], set(), {}
        self.context = 0

    @property
    def tokens(self):
        return sum(self.usage.values()) or None

    def feed(self, event):
        getattr(self, self.provider)(event)

    def act(self, tool, detail):
        detail = str(detail or "").replace("\n", " ")
        self.last = f"{tool} {detail}".strip()[:60]

    def says(self, text):
        self.text = text
        self.texts.append(text)

    def claude(self, event):
        kind, message = event.get("type"), event.get("message") or {}
        if kind == "system" and event.get("subtype") == "init":
            self.model = event.get("model", "")
        elif kind == "assistant":
            usage = message.get("usage") or {}
            self.usage[message.get("id")] = sum(usage.get(key) or 0 for key in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
            if not event.get("parent_tool_use_id"):
                self.context = sum(usage.get(key) or 0 for key in (
                    "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
            for block in message.get("content") or []:
                if block.get("type") == "tool_use":
                    given = block.get("input") or {}
                    self.running.add(block.get("id"))
                    self.act(block.get("name"), given.get("file_path") or given.get("command") or given.get("pattern"))
                elif block.get("type") == "text" and block.get("text", "").strip():
                    self.says(block["text"])
                    self.act("says", block["text"])
        elif kind == "user" and isinstance(message.get("content"), list):
            for block in message["content"]:
                self.running.discard(block.get("tool_use_id"))
        elif kind == "result":
            if event.get("result"):
                self.says(event["result"])
            if event.get("is_error"):
                self.error = str(event.get("result") or event.get("subtype"))
        elif kind == "rate_limit_event":
            if (event.get("rate_limit_info") or {}).get("status") == "rejected":
                self.error = "usage limit reached"

    def opencode(self, event):
        kind, part = event.get("type"), event.get("part") or {}
        if kind == "tool_use":
            given = (part.get("state") or {}).get("input") or {}
            self.act(part.get("tool"), given.get("path") or given.get("command") or given.get("pattern"))
        elif kind == "text" and part.get("text", "").strip():
            self.says(part["text"])
            self.act("says", part["text"])
        elif kind == "step_finish":
            used = part.get("tokens") or {}
            cache = used.get("cache") or {}
            self.usage[part.get("id")] = sum((used.get("input") or 0, used.get("output") or 0,
                                              cache.get("read") or 0, cache.get("write") or 0))
            self.context = sum((used.get("input") or 0, cache.get("read") or 0, cache.get("write") or 0))
        elif kind == "error":
            self.error = json.dumps(event.get("error") or event)[:400]

    def copilot(self, event):
        kind, data = event.get("type", ""), event.get("data") or {}
        if kind.startswith("tool.execution_start"):
            self.running.add(data.get("toolCallId"))
            given = data.get("arguments")
            if not isinstance(given, dict):  # `apply_patch` sends its patch as one string
                given = {}
            self.act(data.get("toolName"), given.get("path") or given.get("command"))
        elif kind.startswith("tool.execution_complete"):
            self.running.discard(data.get("toolCallId"))
        elif kind == "assistant.message" and data.get("content"):
            self.says(data["content"])
            self.act("says", data["content"])
        elif kind == "session.auto_mode_resolved":
            self.model = data.get("chosenModel") or data.get("model") or ""
        elif kind == "assistant.usage":
            self.usage[event.get("id")] = (data.get("inputTokens") or 0) + (data.get("outputTokens") or 0)
            self.context = data.get("inputTokens") or 0
        elif kind == "session.error":
            self.error = f"{data.get('errorCode') or ''} {data.get('message') or ''}".strip()


def limit_in(progress, stderr):
    """The usage limit a failed worker ran into, or None. Only errors count, never its own text."""
    for text in (progress.error, stderr[-1000:]):
        if text and LIMIT_TEXT.search(text):
            return " ".join(text.split())[:120]
    return None

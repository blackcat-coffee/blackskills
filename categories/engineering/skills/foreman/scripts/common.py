"""Shared by the foreman command: paths, config, git, gh and issue text."""

import json
import os
import re
import subprocess
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIERS = ("S", "M", "L")
# Minutes a worker may run per tier, unless workers.toml says otherwise.
LIMITS = {"max_parallel": 3, "max_paid": 1, "max_attempts": 2, "silence_min": 3, "test_timeout_min": 5,
          "max_min_S": 15, "max_min_M": 30, "max_min_L": 60, "max_min_review": 30,
          "handoff_tokens": 150000, "max_handoffs": 3}


class Fail(Exception):
    """A message for the user and the exit code to end with."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return Path(os.environ.get("FOREMAN_CACHE") or os.path.join(base, "foreman"))


def user_config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return Path(base) / "foreman" / "workers.toml"


def run(args, cwd=None, check=True, timeout=None):
    try:
        result = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True,
                                errors="replace", timeout=timeout)
    except FileNotFoundError:
        raise Fail(f"{args[0]} is not installed", 2)
    if check and result.returncode:
        raise Fail(f"`{' '.join(map(str, args[:4]))}` failed: {result.stderr.strip()[-400:]}", 3)
    return result


def git(*args, cwd=None, check=True):
    return run(["git", *args], cwd=cwd, check=check).stdout.strip()


def diff_lines(base, cwd=None):
    """Insertions plus deletions of `git diff --shortstat base...HEAD`."""
    stat = git("diff", "--shortstat", f"{base}...HEAD", cwd=cwd)
    return sum(int(n) for n in re.findall(r"(\d+) (?:insertions?\(\+\)|deletions?\(-\))", stat))


def gh(*args, cwd=None, check=True):
    return run([os.environ.get("GH_BIN", "gh"), *args], cwd=cwd or repo_root(), check=check).stdout


def repo_root():
    """The main checkout, also when called from a worktree."""
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).parent


def read_toml(path):
    try:
        with open(path, "rb") as handle:
            return tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise Fail(f"cannot read {path}: {error}", 2)


def config_files(root=None):
    """The config files that exist, the user's first so the repo's overrides it."""
    paths = [user_config_path()]
    if root:
        paths.append(root / "workers.toml")
    return [p for p in paths if p.is_file()]


def config(root=None):
    """Limits, providers and models: the catalog with the user's and the repo's changes."""
    catalog = read_toml(os.environ.get("FOREMAN_MODELS") or HERE / "models.toml")
    merged = {"limits": dict(LIMITS), "providers": {}, "escalation": catalog.get("escalation", [])}
    models = {name: dict(model) for name, model in catalog.get("models", {}).items()}
    for path in config_files(root):
        own = read_toml(path)
        merged["limits"].update(own.get("limits", {}))
        merged["providers"].update(own.get("providers", {}))
        merged["escalation"] = own.get("escalation", merged["escalation"])
        for name, change in own.get("models", {}).items():
            models[name] = {**models.get(name, {}), **change}
    merged["models"] = {name: model for name, model in models.items()
                        if model.get("enabled", True) and model.get("provider") in merged["providers"]}
    return merged


def sections(body):
    """An issue body's `## ` sections, by lower-case heading."""
    found, current = {}, None
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        if heading := re.match(r"##\s+(.+?)\s*$", line):
            current = heading[1].lower()
            found[current] = []
        elif current:
            found[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in found.items()}


def command_in(text):
    """The command of a section: its code block, its first `code`, or its first line."""
    if block := re.search(r"```[\w-]*\n(.*?)```", text, re.DOTALL):
        return " && ".join(line for line in block[1].strip().split("\n") if line)
    if inline := re.search(r"`([^`]+)`", text):
        return inline[1]
    first = text.strip().split("\n")[0].strip()
    return "" if first.lower().rstrip(".") in ("", "none") else first


def numbers_in(text):
    return [int(n) for n in re.findall(r"#(\d+)", text or "")]


def tasks_in(text):
    found = []
    for line in (text or "").split("\n"):
        if item := re.match(r"\s*(\d+)[.)]\s+(.+?)\s*$", line):
            found.append({"n": int(item[1]), "text": item[2].strip()})
    return found


def parse_issue(data):
    """The fields foreman needs from an issue, and which of them are missing."""
    parts = sections(data.get("body"))
    worker = dict(re.findall(r"^[-*]\s*(tier|sensitive|complex|agent)\s*:\s*(.+?)\s*$", parts.get("worker", ""),
                             re.MULTILINE | re.IGNORECASE))
    worker = {key.lower(): value.strip("`") for key, value in worker.items()}
    files = []
    for line in parts.get("files", "").split("\n"):
        if item := re.match(r"\s*[-*]\s+`?([^`\s]+)`?", line):
            files.append(item[1])
    sensitive = worker.get("sensitive", "").lower()
    complexity = worker.get("complex", "").lower()
    issue = {
        "number": data["number"], "title": data.get("title", ""), "body": data.get("body") or "",
        "state": data.get("state", "OPEN").upper(),
        "tier": worker.get("tier", "").upper()[:1],
        "sensitive": True if sensitive.startswith("yes") else False if sensitive.startswith("no") else None,
        "complex": True if complexity.startswith("yes") else False if complexity.startswith("no") else None,
        "agent": worker.get("agent", ""),
        "files": files,
        "test": command_in(parts.get("test", "")),
        "blocked_by": numbers_in(parts.get("blocked by", "")),
        "full_test": command_in(parts.get("full tests", "")),
        "tasks": tasks_in(parts.get("tasks", "")),
    }
    issue["missing"] = [name for name, absent in (
        ("tier", issue["tier"] not in TIERS), ("sensitive", issue["sensitive"] is None),
        ("complex", issue["complex"] is None), ("agent", not issue["agent"]),
        ("files", not files), ("test", not issue["test"])) if absent]
    return issue


def view_issue(number):
    return parse_issue(json.loads(gh("issue", "view", str(number), "--json", "number,title,body,state,comments")))


def sub_issue_numbers(parent):
    """The parent's sub-issues. Empty where it has none or GitHub offers no sub-issues."""
    result = run([os.environ.get("GH_BIN", "gh"), "api", "--paginate",
                  f"repos/{{owner}}/{{repo}}/issues/{parent}/sub_issues", "--jq", ".[].number"],
                 cwd=repo_root(), check=False)
    if result.returncode and "404" not in result.stderr:
        raise Fail(f"cannot list the sub-issues of #{parent}: {result.stderr.strip()[-300:]}", 3)
    return [int(n) for n in result.stdout.split()] if result.returncode == 0 else []


COLORS = {"in-progress": "FBCA04", "merged": "8250DF", "failed": "D73A4A", "work-breakdown": "0E8A16"}


def set_state(number, state):
    """Put one state label on an issue and take the others off."""
    gh("label", "create", state, "--color", COLORS[state], "--force")
    args = ["issue", "edit", str(number), "--add-label", state]
    for other in ("in-progress", "merged", "failed"):
        if other != state:
            args += ["--remove-label", other]
    # Removing a label the repository has never had fails, so add and remove separately then.
    if run([os.environ.get("GH_BIN", "gh"), *args], cwd=repo_root(), check=False).returncode:
        gh("issue", "edit", str(number), "--add-label", state)

"""A Herdr pane that shows the live status of several parents.

The pane runs a foreman internal command that rereads the state file on every refresh, so adding a parent only
updates that file.
"""

import contextlib
import fcntl
import json
import os
import shlex
import sys
import time
from pathlib import Path

from common import Fail, cache_dir, gh, repo_root, run
from jobs import alive, feature_branch, hash_path, read_json, write_json

GRACE_S = 30
MERGE_POLL_S = 60


@contextlib.contextmanager
def locked(path):
    with open(f"{path}.lock", "a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def state_path(tab_id):
    root = repo_root()
    folder = cache_dir() / "panes" / f"{root.name}-{hash_path(root)}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{tab_id}.json"


def pane_live(state):
    pane = state.get("pane_id")
    if not pane:
        return False
    got = run(["herdr", "pane", "get", pane], check=False)
    if got.returncode != 0:
        return False
    pid = state.get("pid")
    if pid is None:
        return time.time() - state.get("opened_at", 0) < GRACE_S
    return alive(pid)


def merged_parent(parent, branch=None):
    if not branch:
        try:
            branch = feature_branch(parent)
        except Fail:
            return False, None
    if not branch:
        return False, None
    try:
        prs = json.loads(gh("pr", "list", "--head", branch, "--state", "merged", "--json", "number"))
    except (Fail, ValueError):
        return False, branch
    return bool(prs), branch


def drop_merged(parents, branches):
    kept = []
    known = {str(k): v for k, v in (branches or {}).items()}
    changed = False
    for parent in parents:
        key = str(parent)
        merged, branch = merged_parent(parent, known.get(key))
        if branch and known.get(key) != branch:
            known[key] = branch
            changed = True
        if merged:
            changed = True
        else:
            kept.append(parent)
    return kept, known, changed


def close_pane(state):
    pane = state.get("pane_id")
    if pane:
        run(["herdr", "pane", "close", pane], check=False)


def render(parents, one_table):
    blocks = []
    for parent in parents:
        text = one_table(parent)
        lines = text.split("\n")
        if len(lines) == 1:
            text = text + "\n(no workers)"
        blocks.append(f"#{parent}\n{text}")
    return "\n\n".join(blocks)


def watch(path, one_table):
    path = Path(path)
    with locked(path):
        state = read_json(path) or {}
        state["pid"] = os.getpid()
        write_json(path, state)
    last_check = 0.0
    interval = float(os.environ.get("FOREMAN_PANE_MERGE_POLL", str(MERGE_POLL_S)))
    while True:
        with locked(path):
            state = read_json(path) or {}
        parents = state.get("parents") or []
        branches = state.get("branches") or {}
        now = time.time()
        if now - last_check >= interval:
            kept, known, changed = drop_merged(parents, branches)
            last_check = now
            if changed:
                with locked(path):
                    current = read_json(path) or {}
                    if not current:
                        return
                    removed = {str(p) for p in parents} - {str(p) for p in kept}
                    parents = [p for p in (current.get("parents") or []) if str(p) not in removed]
                    branches = {**(current.get("branches") or {}), **known}
                    if not parents:
                        path.unlink(missing_ok=True)
                        close_pane(current)
                        return
                    current["parents"] = parents
                    current["branches"] = branches
                    write_json(path, current)
        text = render(parents, one_table)
        print(f"\033[2J\033[Hforeman  {time.strftime('%H:%M:%S')}  (Ctrl-C to close)\n\n{text}", flush=True)
        time.sleep(2)


def follow(parent):
    """Open or update the live pane without letting a failure stop the worker."""
    if not os.environ.get("HERDR_ENV"):
        return
    try:
        open_pane(parent, quiet=True)
    except Exception:
        pass


def open_pane(parent, quiet=False):
    if not os.environ.get("HERDR_ENV"):
        raise Fail("not inside Herdr: run `status --watch` in any terminal", 2)
    tab_id = os.environ.get("HERDR_TAB_ID")
    if not tab_id:
        raise Fail("HERDR_TAB_ID is missing: run `status --watch` in any terminal", 2)
    path = state_path(tab_id)
    with locked(path):
        state = read_json(path) or {}
    parents, branches, _ = drop_merged(state.get("parents") or [], state.get("branches") or {})
    merged, branch = merged_parent(parent, branches.get(str(parent)))
    if branch:
        branches[str(parent)] = branch
    with locked(path):
        current = read_json(path) or {}
        removed = {str(p) for p in (state.get("parents") or [])} - {str(p) for p in parents}
        kept = [p for p in (current.get("parents") or []) if str(p) not in removed]
        known = {**(current.get("branches") or {}), **branches}
        if pane_live(current):
            if not kept:
                kept = [parent]
            elif parent not in kept:
                kept.append(parent)
                if merged:
                    kept = [p for p in kept if p != parent]
            else:
                branch = known.get(str(parent)) or feature_branch(parent)
                if branch:
                    known[str(parent)] = branch
            current["parents"] = kept
            current["branches"] = known
            write_json(path, current)
            if not quiet:
                print(f"live table in pane {current['pane_id']}")
            return
        state = {"parents": [parent], "branches": {}}
        if branch:
            state["branches"][str(parent)] = branch
        args = ["herdr", "pane", "split", "--current", "--direction", "down", "--no-focus"]
        reply = json.loads(run(args).stdout)
        pane = reply["result"]["pane"]["pane_id"]
        state["pane_id"] = pane
        state["opened_at"] = time.time()
        write_json(path, state)
        command = shlex.join([sys.executable, str(Path(__file__).resolve().parent / "foreman.py"), "_pane", str(path)])
        run(["herdr", "pane", "send-text", pane, f"cd {shlex.quote(str(repo_root()))} && {command}"])
        run(["herdr", "pane", "send-keys", pane, "Enter"])
        if not quiet:
            print(f"live table in pane {pane}")

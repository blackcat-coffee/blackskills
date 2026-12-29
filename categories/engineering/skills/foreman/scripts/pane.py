"""A Herdr pane that shows the live status of several parents.

The pane runs a foreman internal command that rereads the state file on every refresh, so adding a parent only
updates that file.
"""

import json
import os
import shlex
import sys
import time
from pathlib import Path

from common import Fail, cache_dir, repo_root, run
from jobs import alive, hash_path, read_json, write_json

GRACE_S = 30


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
    state = read_json(path) or {}
    state["pid"] = os.getpid()
    write_json(path, state)
    while True:
        state = read_json(path) or {}
        parents = state.get("parents") or []
        text = render(parents, one_table)
        print(f"\033[2J\033[Hforeman  {time.strftime('%H:%M:%S')}  (Ctrl-C to close)\n\n{text}", flush=True)
        time.sleep(2)


def open_pane(parent):
    if not os.environ.get("HERDR_ENV"):
        raise Fail("not inside Herdr: run `status --watch` in any terminal", 2)
    tab_id = os.environ.get("HERDR_TAB_ID")
    if not tab_id:
        raise Fail("HERDR_TAB_ID is missing: run `status --watch` in any terminal", 2)
    path = state_path(tab_id)
    state = read_json(path) or {}
    if pane_live(state):
        parents = state.get("parents") or []
        if parent not in parents:
            parents.append(parent)
            state["parents"] = parents
            write_json(path, state)
        print(f"live table in pane {state['pane_id']}")
        return
    state = {"parents": [parent], "opened_at": time.time()}
    args = ["herdr", "pane", "split", "--current", "--direction", "down", "--no-focus"]
    reply = json.loads(run(args).stdout)
    pane = reply["result"]["pane"]["pane_id"]
    state["pane_id"] = pane
    write_json(path, state)
    command = shlex.join([sys.executable, str(Path(__file__).resolve().parent / "foreman.py"), "_pane", str(path)])
    run(["herdr", "pane", "send-text", pane, f"cd {shlex.quote(str(repo_root()))} && {command}"])
    run(["herdr", "pane", "send-keys", pane, "Enter"])
    print(f"live table in pane {pane}")

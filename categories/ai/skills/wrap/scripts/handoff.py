#!/usr/bin/env python3
"""Name the next handoff file, and give the token figures to put in it."""

import re
import subprocess
import sys
import time
from pathlib import Path

from usage import session

HANDOFF_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{6}(_\d+)?\.md$")


def git(*args):
    """Git's answer, or None outside a repository or without git."""
    try:
        result = subprocess.run(["git", *args], capture_output=True, text=True)
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def hide_from_git():
    """Handoffs are never committed, and .gitignore is left alone."""
    shared = git("rev-parse", "--git-common-dir")
    exclude = Path(shared, "info/exclude")
    text = exclude.read_text("utf-8") if exclude.exists() else ""
    if ".handoff/" not in text.splitlines():
        exclude.parent.mkdir(parents=True, exist_ok=True)
        gap = "" if not text or text.endswith("\n") else "\n"
        exclude.write_text(f"{text}{gap}.handoff/\n", "utf-8")


def new_path(folder):
    """A file that is not there yet, whose name sorts after the earlier ones."""
    stamp = time.strftime("%Y-%m-%d-%H%M%S")
    path, number = folder / f"{stamp}.md", 1
    while path.exists():
        number += 1
        path = folder / f"{stamp}_{number}.md"
    return path


def prune(path_text):
    """Delete older handoffs next to this one."""
    if not path_text:
        sys.exit("missing handoff path")
    path = Path(path_text)
    if not HANDOFF_NAME.fullmatch(path.name) or path.parent.name != ".handoff":
        sys.exit("not a handoff: " + path_text)
    if not path.is_file():
        sys.exit("missing handoff: " + path_text)
    if path.stat().st_size == 0:
        sys.exit("empty handoff: " + path_text)
    for other in sorted(path.parent.iterdir()):
        if other.is_file() and HANDOFF_NAME.fullmatch(other.name) and other.name < path.name:
            other.unlink()
            print(other)


def main():
    args = sys.argv[1:]
    if args[:1] == ["--prune"]:
        prune(args[1] if len(args) > 1 else "")
        return
    root = git("rev-parse", "--show-toplevel")
    if root:
        hide_from_git()
    folder = Path(root or Path.cwd(), ".handoff")
    folder.mkdir(exist_ok=True)
    context, total = session()
    print(f"path: {new_path(folder)}")
    print(f"context: {f'{context} tokens' if context else 'unknown'}")
    # Claude Code's record of a session does not say how large the window is.
    print("window: unknown")
    summed = f"{total} tokens, each reply's re-reading included" if total else "unknown"
    print(f"session total: {summed}")


if __name__ == "__main__":
    main()

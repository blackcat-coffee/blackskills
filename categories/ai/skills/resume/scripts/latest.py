#!/usr/bin/env python3
"""Find the newest handoff in this repository's worktrees, or in this folder."""

import subprocess
import sys
from pathlib import Path


def folders():
    try:
        result = subprocess.run(["git", "worktree", "list", "--porcelain"], capture_output=True, text=True)
    except OSError:
        return [Path.cwd()]
    trees = [Path(line[9:]) for line in result.stdout.splitlines() if line.startswith("worktree ")]
    return trees or [Path.cwd()]


def main():
    # The names are the times of writing. An empty file was never written.
    found = [
        (path.name, path.stat().st_mtime, path, folder)
        for folder in folders()
        for path in folder.glob(".handoff/*.md")
        if path.stat().st_size
    ]
    if not found:
        sys.exit("No handoff found. Run wrap in the session you want to carry on.")
    *_, path, folder = max(found)
    print(f"path: {path}")
    print(f"folder: {folder}")


if __name__ == "__main__":
    main()

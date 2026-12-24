#!/usr/bin/env python3
"""Reject skill names that clash: outside Claude Code there is no prefix."""

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def name_problems():
    """A skill's name must equal its folder, and be used in one category only."""
    problems = []
    folders = {}
    for skill in sorted(REPO.glob("categories/*/skills/*/SKILL.md")):
        folder = skill.parent
        path = folder.relative_to(REPO)
        front = re.match(r"---\n(.*?)\n---\n", skill.read_text(), re.DOTALL)
        name = front and re.search(r"^name:[ \t]*(\S+)[ \t]*$", front[1], re.MULTILINE)
        if not name or name[1] != folder.name:
            problems.append(f"{path}: front matter needs `name: {folder.name}`")
        folders.setdefault(folder.name, []).append(str(path))
    for name, paths in folders.items():
        if len(paths) > 1:
            problems.append(f"duplicate skill name {name}: {', '.join(paths)}")
    return problems


def main():
    problems = name_problems()
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

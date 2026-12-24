#!/usr/bin/env python3
"""Reject skill names that clash: outside Claude Code there is no prefix."""

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def skill_folders(category="*"):
    """The folders that hold a skill, in one category or in all of them."""
    return [f.parent for f in sorted(REPO.glob(f"categories/{category}/skills/*/SKILL.md"))]


def name_problems():
    """A skill's name must equal its folder, and be used in one category only."""
    problems = []
    paths_by_name = {}
    for folder in skill_folders():
        path = folder.relative_to(REPO)
        front = re.match(r"---\n(.*?)\n---\n", (folder / "SKILL.md").read_text("utf-8-sig"), re.DOTALL)
        name = front and re.search(r"^name:[ \t]*(\S+)[ \t]*$", front[1], re.MULTILINE)
        if not name or name[1].strip("\"'") != folder.name:
            problems.append(f"{path}: front matter needs `name: {folder.name}`")
        paths_by_name.setdefault(folder.name, []).append(str(path))
    for name, paths in paths_by_name.items():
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

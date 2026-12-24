#!/usr/bin/env python3
"""Link a category's skills into the agent skill folders, for live editing."""

import sys
from pathlib import Path

from check import name_problems

REPO = Path(__file__).resolve().parent.parent


def link(target, source):
    """Make target a link to source. Returns False if something else is there."""
    if target.is_symlink() and target.resolve() == source:
        return True
    if target.exists() or target.is_symlink():
        print(f"skipped, already there: {target}", file=sys.stderr)
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(source)
    print(f"linked {target}")
    return True


def main(args):
    if len(args) != 1 or not (REPO / "categories" / args[0] / "skills").is_dir():
        print(f"usage: link.py <category>, got: {' '.join(args)}", file=sys.stderr)
        return 1
    if problems := name_problems():
        print("\n".join(problems), file=sys.stderr)
        return 1
    category = args[0]
    folder = REPO / "categories" / category
    linked = [
        link(Path.home() / ".agents/skills" / skill.name, skill)
        for skill in sorted((folder / "skills").iterdir())
    ]
    linked.append(link(Path.home() / ".claude/skills" / f"black-{category}", folder))
    return 0 if all(linked) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Look up a skill of the library before reporting it: is it there, which version, open reports."""

import argparse
import json
import re
import subprocess
from pathlib import Path

REPO = "blackcat-coffee/blackskills"
# Where agents keep installed skills, under the home folder.
INSTALLED = (
    ".claude/skills/{}",
    ".claude/skills/*/skills/{}",
    ".claude/plugins/cache/blackskills/**/skills/{}",
    ".agents/skills/{}",
    ".copilot/installed-plugins/**/skills/{}",
)


def version(folder):
    skill = Path(folder) / "SKILL.md"
    if not skill.is_file():
        return None
    front = skill.read_text("utf-8").split("\n---", 1)[0]
    found = re.search(r'^\s+version:\s*"?([^"\s]+)', front, re.MULTILINE)
    return found.group(1) if found else None


def installed(name, home):
    folders = (f for pattern in INSTALLED for f in home.glob(pattern.format(name)))
    return sorted({v for v in map(version, folders) if v})


def gh(*args):
    done = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise OSError(done.stderr.strip())
    return done.stdout


def in_library(name, paths):
    pattern = re.compile(rf"categories/[^/]+/skills/{re.escape(name)}/SKILL\.md")
    return any(pattern.fullmatch(p) for p in paths)


def reports_of(name, issues):
    return [i for i in issues if i["title"].lower().startswith(name.lower() + ":")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill")
    parser.add_argument("--path", help="folder of the copy that ran")
    args = parser.parse_args()
    name = args.skill.lstrip("/").split(":")[-1]

    found = [version(args.path)] if args.path else installed(name, Path.home())
    print("version:", ", ".join(v for v in found if v) or "unknown")
    try:
        paths = gh("api", f"repos/{REPO}/git/trees/main?recursive=1", "-q", ".tree[].path")
        if not in_library(name, paths.splitlines()):
            print("library: no")
            return
        print("library: yes")
        issues = json.loads(gh("issue", "list", "-R", REPO, "--label", "improvement", "--state", "open",
                               "--limit", "200", "--json", "number,title,url"))
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"gh failed: {error}")
        return
    reports = reports_of(name, issues)
    print("open reports:", "" if reports else "none")
    for issue in reports:
        print(f"  #{issue['number']} {issue['title']} {issue['url']}")


if __name__ == "__main__":
    main()

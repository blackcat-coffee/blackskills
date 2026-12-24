#!/usr/bin/env python3
"""Check every skill's mechanical rules."""

import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parent.parent


def skill_folders(category="*"):
    """The folders that hold a skill, in one category or in all of them."""
    return [f.parent for f in sorted(REPO.glob(f"categories/{category}/skills/*/SKILL.md"))]


STEPS = ["### 1. Look", "### 2. Clarify", "### 3. Do", "### 4. Check", "### 5. Report"]
TEMPLATE = ["## Goal", "## Steps", *STEPS, "## Rules"]


def read(path):
    return path.read_text("utf-8-sig", errors="replace")


def front_matter(text):
    """The front matter and the body after it. Empty front matter if none."""
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    return (match[1], text[match.end():]) if match else ("", text)


def fields(front):
    """Each top-level key's inline value and the indented lines under it."""
    found, lines = {}, []
    for line in front.splitlines():
        if key := re.match(r"([\w-]+):(.*)", line):
            lines = []
            found[key[1]] = (key[2].strip(), lines)
        else:
            lines.append(line)
    return found


def description_problem(inline, lines):
    block = inline.startswith((">", "|"))
    value = " ".join(line.strip() for line in ([] if block else [inline]) + lines).strip()
    if not value.strip("\"' "):
        return "front matter needs a description"
    if block:
        return None
    if value[0] in "\"'":
        return None if value[1:].endswith(value[0]) else "the description's quote is not closed"
    if re.search(r":(\s|$)| #", value):
        return "quote the description: `: ` or ` #` in it breaks the YAML"
    return None


def has_version(lines):
    """A non-empty `version:` directly under `metadata:`, not deeper."""
    lines = [line for line in lines if line.strip()]
    indent = re.match(r"[ \t]*", lines[0])[0] if lines else ""
    version = [re.match(rf"{indent}version:(.*)", line) for line in lines]
    return bool(indent) and any(v and v[1].strip("\"' \t") for v in version)


def front_matter_problems(folder):
    """A description to start the skill by, and a version to update it from."""
    path = folder / "SKILL.md"
    front = fields(front_matter(read(path))[0])
    problems = []
    if problem := description_problem(*front.get("description", ("", []))):
        problems.append(problem)
    if not has_version(front.get("metadata", ("", []))[1]):
        problems.append("front matter needs metadata.version")
    return [f"{path.relative_to(REPO)}: {problem}" for problem in problems]


def without_fences(text):
    """Markdown without its code blocks, where headings are only examples."""
    return re.sub(r"^[ \t]*(```+|~~~+).*?^[ \t]*\1[ \t]*$", "", text, flags=re.DOTALL | re.MULTILINE)


def link_targets(text):
    """The targets of inline and reference-style links that are not in code."""
    text = re.sub(r"(`+)[^\n]+?\1", "", without_fences(text))
    pattern = r"(?:\]\(|^[ \t]*\[[^\]\n]+\]:[ \t]+)(?:<([^>\n]*)>|([^)\s]+))"
    return [angled or bare for angled, bare in re.findall(pattern, text, re.MULTILINE)]


def link_problems(folder):
    """Every link leads to a file inside the skill: only its folder is linked."""
    problems = []
    for path in sorted(folder.rglob("*.md")):
        for target in link_targets(read(path)):
            file = unquote(target.split("#")[0])
            if not file or re.match(r"[a-z][a-z0-9+.-]*:", target):
                continue
            where = path.relative_to(REPO)
            if not os.path.normpath(path.parent / file).startswith(f"{folder}{os.sep}"):
                problems.append(f"{where}: link leads outside the skill folder: {target}")
            elif not (path.parent / file).exists():
                problems.append(f"{where}: link to a missing file: {target}")
    return problems


def credit_problems(folder):
    """Borrowed work says where it came from and ships its licence notice (ADR 0001).

    Borrowed: a file with a `source:`, or in a `references/<owner>/` folder.
    """
    problems = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        parts = path.relative_to(folder).parts
        borrowed = len(parts) > 2 and parts[0] == "references" and not path.name.startswith("LICENSE")
        if borrowed and path.suffix != ".md":
            # No front matter to credit it in, so only the notice can be checked.
            if not any(path.parent.glob("LICENSE*")):
                problems.append(f"{path.relative_to(REPO)}: missing licence notice LICENSE")
            continue
        front = front_matter(read(path))[0] if path.suffix == ".md" else ""
        if not borrowed and not re.search(r"^source:", front, re.MULTILINE):
            continue
        where = path.relative_to(REPO)
        for key in ("source", "commit", "licence"):
            if not re.search(rf"^{key}:", front, re.MULTILINE):
                problems.append(f"{where}: borrowed work needs `{key}:` in its front matter")
        licence = re.search(r"^licence:(.*)$", front, re.MULTILINE)
        if licence:
            notices = re.findall(r"LICENSE(?:[-.]\w+)*", licence[1])
            if not notices:
                problems.append(f"{where}: `licence:` must name the notice file, such as LICENSE")
            for notice in notices:
                if not (path.parent / notice).is_file():
                    problems.append(f"{where}: missing licence notice {notice}")
    return problems


def template_problems(folder):
    """The standard template: its headings in order, and a way to end each step."""
    path = folder / "SKILL.md"
    body = without_fences(front_matter(read(path))[1])
    parts = re.split(r"^(###? .+?)[ \t]*$", body, flags=re.MULTILINE)
    headings = parts[1::2]
    problems = [f"missing heading `{h}`" for h in TEMPLATE if h not in headings]
    if not problems and headings != TEMPLATE:
        problems.append(f"the headings must be these, in this order: {', '.join(TEMPLATE)}")
    for heading, text in zip(headings, parts[2::2]):
        if heading in STEPS and not re.search(r"^Done when:[ \t]*\S", text, re.MULTILINE):
            problems.append(f"`{heading}` needs a `Done when:` line")
    return [f"{path.relative_to(REPO)}: {problem}" for problem in problems]


def name_problems():
    """A skill's name must equal its folder, and be used in one category only."""
    problems = []
    paths_by_name = {}
    for folder in skill_folders():
        path = folder.relative_to(REPO)
        front = front_matter(read(folder / "SKILL.md"))[0]
        name = re.search(r"^name:[ \t]*(\S+)[ \t]*$", front, re.MULTILINE)
        if not name or name[1].strip("\"'") != folder.name:
            problems.append(f"{path}: front matter needs `name: {folder.name}`")
        paths_by_name.setdefault(folder.name, []).append(str(path))
    for name, paths in paths_by_name.items():
        if len(paths) > 1:
            problems.append(f"duplicate skill name {name}: {', '.join(paths)}")
    return problems


def main():
    problems = name_problems()
    for folder in skill_folders():
        for check in (front_matter_problems, link_problems, credit_problems, template_problems):
            problems += check(folder)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

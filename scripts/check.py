#!/usr/bin/env python3
"""Check every skill's mechanical rules, and report its token size."""

import os
import re
import subprocess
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


def description_value(inline, lines):
    """The description as written, without the marker of a block."""
    if inline.startswith((">", "|")):
        inline = ""
    return " ".join(line.strip() for line in [inline, *lines]).strip()


def description_problem(inline, lines):
    block = inline.startswith((">", "|"))
    value = description_value(inline, lines)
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


def tokens(text):
    """An estimate, at 4 characters a token: counting exactly needs a model's tokenizer."""
    return (len(text) + 3) // 4


def sizes(files):
    """The token size of a skill's parts, from its files' texts by their path inside it."""
    main_file = files.get("SKILL.md", "")
    front = fields(front_matter(main_file)[0])
    description = description_value(*front.get("description", ("", []))).strip("\"'")
    extra = sum(tokens(text) for path, text in files.items() if path != "SKILL.md")
    return {"description": tokens(description), "main file": tokens(main_file), "extra files": extra}


def normalise(data):
    """A file's text as counted, the same from the working tree and from git."""
    if b"\0" in data:
        return ""  # binary: nobody reads it as tokens
    return data.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")


def working_files(folder):
    """The skill's files that git would keep, or all of them outside a repository.

    Links are left out: what they point at is counted where it is.
    """
    listed = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", folder_in_repo(folder))
    paths = folder.rglob("*") if listed is None else (REPO / path for path in git_paths(listed))
    files = {}
    for path in paths:
        if path.is_symlink() or not path.is_file() or "__pycache__" in path.parts:
            continue
        try:
            files[path.relative_to(folder).as_posix()] = normalise(path.read_bytes())
        except OSError:
            continue  # the size report never fails a check
    return files


def folder_in_repo(folder):
    return f"{folder.relative_to(REPO).as_posix()}/"


def git_paths(listed):
    """The entries of a `-z` listing."""
    return [entry for entry in listed.decode(errors="surrogateescape").split("\0") if entry]


def git(*args):
    """A git command's output in the library, or None where it fails."""
    try:
        result = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True)
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def main_ref():
    """`main`, or the remote's in a clone without one. None where there is neither."""
    for ref in ("main", "origin/main"):
        if git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") is not None:
            return ref
    return None


def committed_files(ref, folder):
    """The skill's files as they are on `ref`: empty if it is not there, None if git fails."""
    listed = git("ls-tree", "-r", "-z", ref, "--", folder_in_repo(folder))
    if listed is None:
        return None
    inside = folder_in_repo(folder)
    files = {}
    for entry in git_paths(listed):
        about, path = entry.split("\t", 1)
        if about.startswith("120000"):  # a link, left out as in the working tree
            continue
        data = git("cat-file", "blob", about.split()[2])
        if data is None:
            return None
        files[path[len(inside):]] = normalise(data)
    return files


def size_line(ref, folder):
    before_files = committed_files(ref, folder) if ref else {}
    is_new = before_files == {}
    before = sizes(before_files or {})
    parts = []
    for part, size in sizes(working_files(folder)).items():
        grown = size - before[part]
        note = f" (+{grown} since {ref})" if before_files and grown > 0 else ""
        parts.append(f"{part} {size}{note}")
    line = f"  {folder.parts[-3]}/{folder.name}: {', '.join(parts)}"
    if ref and before_files is None:
        line += f" (could not compare with {ref})"
    elif ref and is_new:
        line += f" (new since {ref})"
    return line


def size_report():
    """Every skill's token size, and its growth since `main`. There is no limit."""
    ref = main_ref()
    heading = "Token size (estimated, 4 characters a token):"
    if not ref:
        heading += " no main branch to compare with"
    return "\n".join([heading, *(size_line(ref, folder) for folder in skill_folders())])


def main():
    problems = name_problems()
    for folder in skill_folders():
        for check in (front_matter_problems, link_problems, credit_problems, template_problems):
            problems += check(folder)
    print(size_report())
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

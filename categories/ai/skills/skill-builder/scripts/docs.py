#!/usr/bin/env python3
"""Write the navigation at the top and bottom of documentation pages, and check links.

The reading order comes from the links: the front page (README.md) links to each
topic's README.md, and a topic's README.md links to the other pages in its folder.
"""

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

START, END = "<!-- nav -->", "<!-- /nav -->"
NAV = re.compile(rf"{START}\n.*?{END}\n?", re.DOTALL)


def read(page):
    return page.read_text("utf-8")


def prose(text):
    """The text without code, where links and headings are only examples."""
    text = re.sub(r"^[ \t]*(```+|~~~+).*?^[ \t]*\1[ \t]*$", "", text, flags=re.DOTALL | re.MULTILINE)
    return re.sub(r"(`+)[^\n]+?\1", "", text)


def links(page):
    """The files a page links to outside its navigation, as (target, path)."""
    found = []
    for target in re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", prose(NAV.sub("", read(page)))):
        if not re.match(r"[a-z][a-z0-9+.-]*:|#", target):
            found.append((target, Path(os.path.normpath(page.parent / unquote(target.split("#")[0])))))
    return found


def reading_order(folder):
    """Front page, then each topic followed by its own pages."""
    front = folder / "README.md"
    order = [front]
    for _, topic in links(front):
        if topic.name != "README.md" or topic.parent.parent != folder or topic in order or not topic.is_file():
            continue
        order.append(topic)
        for _, page in links(topic):
            if page.parent == topic.parent and page.suffix == ".md" and page not in order and page.is_file():
                order.append(page)
    return order


def title(page):
    heading = re.search(r"^# (.+?)[ \t]*$", prose(read(page)), re.MULTILINE)
    return heading[1] if heading else page.stem


def link(page, target):
    return f"[{title(target)}]({Path(os.path.relpath(target, page.parent)).as_posix()})"


def navigation(folder, order, index):
    """Previous and next on the first line, so they stay put; then the way up."""
    page = order[index]
    steps = []
    if index:
        steps.append(f"← {link(page, order[index - 1])}")
    if index + 1 < len(order):
        following = order[index + 1]
        steps.append(f"[{title(following)} →]({Path(os.path.relpath(following, page.parent)).as_posix()})")
    lines = [" · ".join(steps)] if steps else []
    if index:
        front, topic = order[0], page.parent / "README.md"
        crumbs = [f"[Docs]({Path(os.path.relpath(front, page.parent)).as_posix()})"]
        if page != topic:
            crumbs.append(link(page, topic))
        lines.append(" › ".join([*crumbs, f"**{title(page)}**"]))
    return "\n\n".join(lines)


def with_navigation(text, block):
    body = NAV.sub("", text).strip("\n")
    if not block:
        return f"{body}\n"
    top = f"{START}\n{block}\n{END}\n"
    bottom = f"{START}\n---\n\n{block}\n{END}\n"
    return f"{top}\n{body}\n\n{bottom}"


def problems_in(folder, order):
    pages = sorted(folder.rglob("*.md"))
    problems = [f"{page}: not linked in the reading order" for page in pages if page not in order]
    for page in pages:
        problems += [f"{page}: link to a missing file: {target}" for target, path in links(page) if not path.exists()]
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="the folder whose README.md is the front page")
    parser.add_argument("--check", action="store_true", help="change nothing, and fail if something is off")
    args = parser.parse_args()
    folder = Path(os.path.normpath(args.folder))
    if not (folder / "README.md").is_file():
        sys.exit(f"{folder}: no README.md to use as the front page")
    order = reading_order(folder)
    problems = problems_in(folder, order)
    for index, page in enumerate(order):
        text = read(page)
        new = with_navigation(text, navigation(folder, order, index))
        if new == text:
            continue
        if args.check:
            problems.append(f"{page}: navigation is out of date")
        else:
            page.write_text(new, "utf-8")
            print(f"wrote {page}")
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Bring borrowed work up to date with upstream, through a PR (ADR 0001)."""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from check import REPO, front_matter, read, skill_folders

BRANCH = "refresh/borrowed-work"
TITLE = "Refresh borrowed work from upstream"
SOURCE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/blob/([0-9a-f]{40})/(\S+)")
LICENCE_NAME = re.compile(r"(LICEN[CS]E|COPYING|NOTICE)([-.].*)?", re.IGNORECASE)
# GitHub refuses a longer PR body.
BODY_LIMIT = 60000


class Stop(Exception):
    """A reason to give up, said to the user as it is."""


def run(*command, cwd=None, input=None, ok=(0,)):
    result = subprocess.run(
        command, cwd=cwd, input=input, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if result.returncode not in ok:
        raise Stop(f"{' '.join(command[:4])} failed: {result.stderr.strip()}")
    return result


def git(repo, *args, **kwargs):
    return run("git", "-C", str(repo), *args, **kwargs).stdout


class Upstream:
    """A borrowed-from repository, cloned once. Only ever read, never checked out."""

    def __init__(self, name, folder):
        self.name, self.path = name, Path(folder, name.replace("/", "--"))
        self.url = f"https://github.com/{name}"
        run("git", "clone", "--quiet", "--bare", f"{self.url}.git", str(self.path))
        self.head = git(self.path, "rev-parse", "HEAD").strip()

    def text(self, commit, path):
        return git(self.path, "show", f"{commit}:{path}")

    def files(self, commit):
        return git(self.path, "ls-tree", "-r", "--name-only", "-z", commit).split("\0")

    def now_at(self, commit, path):
        """Where the file is at HEAD, following a rename. None if it is gone."""
        if path in self.files(self.head):
            return path
        changes = git(self.path, "diff", "-M", "--name-status", "-z", commit, self.head).split("\0")
        for i, status in enumerate(changes):
            if status.startswith("R") and changes[i + 1] == path:
                return changes[i + 2]
        return None

    def diff(self, commit, old, new):
        """What changed in one file, which may be new, gone or renamed."""
        paths = dict.fromkeys(p for p in (old, new) if p)
        return git(self.path, "diff", "-M", "--no-color", commit, self.head, "--", *paths)

    def licences(self, commit, source):
        """The licence files that cover a source file: beside it, or in a folder above."""
        above = {parent.as_posix() for parent in Path(source).parents}
        return {
            path: self.text(commit, path)
            for path in self.files(commit)
            if path and Path(path).parent.as_posix() in above and LICENCE_NAME.fullmatch(Path(path).name)
        }


def merge(ours, base, theirs):
    """Upstream's change applied to our copy, or None if the two clash."""
    with tempfile.TemporaryDirectory() as folder:
        files = []
        for name, text in (("ours", ours), ("base", base), ("theirs", theirs)):
            files.append(Path(folder, name))
            files[-1].write_text(text, "utf-8")
        result = run("git", "merge-file", "-p", *map(str, files), ok=range(128))
    return result.stdout if result.returncode == 0 else None


def listed(front, key):
    """A front matter value, or each item of its list."""
    block = re.search(rf"^{key}:(.*(?:\n[ \t]+.*)*)", front, re.MULTILINE)
    return [line.strip(" \t-\"'") for line in block[1].splitlines() if line.strip()] if block else []


def body_of(text):
    return front_matter(text)[1].lstrip("\n")


class Refresh:
    """Changes the borrowed files under one checkout, and notes what to tell the reviewer."""

    def __init__(self, root, clones):
        self.root, self.clones, self.upstreams = root, clones, {}
        self.copies, self.diffs, self.licences, self.by_hand = [], {}, {}, []

    def upstream(self, name):
        if name not in self.upstreams:
            self.upstreams[name] = Upstream(name, self.clones)
        return self.upstreams[name]

    def borrowed(self):
        """Every file that records a source, with its front matter."""
        for folder in skill_folders(root=self.root):
            for path in sorted(folder.rglob("*.md")):
                front = front_matter(read(path))[0]
                if not path.is_symlink() and re.search(r"^source:", front, re.MULTILINE):
                    yield path, front

    def refresh_all(self):
        for path, front in self.borrowed():
            where = path.relative_to(self.root).as_posix()
            # Sources from one repository at one commit move together: they share a `commit:`.
            groups = {}
            for url in listed(front, "source"):
                source = SOURCE.fullmatch(url)
                if not source:
                    raise Stop(f"{where}: cannot follow this source: {url}")
                if source[2] not in listed(front, "commit"):
                    raise Stop(f"{where}: `commit:` does not have the commit of this source: {url}")
                groups.setdefault(source.groups()[:2], []).append(source[3])
            for (name, commit), sources in groups.items():
                self.refresh_group(path, where, self.upstream(name), commit, sources)

    def refresh_group(self, path, where, upstream, commit, sources):
        moved = {source: upstream.now_at(commit, source) for source in sources}
        changed = [
            source for source, new in moved.items()
            if new and (new != source or upstream.text(commit, source) != upstream.text(upstream.head, new))
        ]
        gone = [source for source, new in moved.items() if not new]
        licences = self.licence_changes(upstream, commit, moved)
        if not (changed or gone or licences):
            return
        compare = f"{upstream.url}/compare/{commit}...{upstream.head}"
        for source in [*changed, *gone]:
            diff = upstream.diff(commit, source, moved[source])
            self.diffs[upstream.name, commit, source] = (moved[source], compare, diff)
        self.update_notices(path, where, licences)
        if gone:
            # One `commit:` covers the group, so none of it can move.
            self.by_hand += [
                f"`{where}`: `{source}` was removed upstream. Drop it from `source:`, or remove the copy:"
                " until then every refresh reports it." for source in gone
            ]
            self.by_hand += [f"`{where}`: apply the change to `{source}` by hand." for source in changed]
            return

        text = read(path)
        body = body_of(text)
        head = text[: len(text) - len(body)]
        for source in changed:
            old = body_of(upstream.text(commit, source))
            new = body_of(upstream.text(upstream.head, moved[source]))
            merged = merge(body, old, new)
            if merged is None:
                self.by_hand.append(f"`{where}`: apply the change to `{source}` by hand. It clashes with our edits.")
            else:
                body = merged
        for source, new in moved.items():
            head = head.replace(f"/blob/{commit}/{source}", f"/blob/{upstream.head}/{new}")
        head = re.sub(rf"^(commit:[ \t]*|[ \t]+-[ \t]+){commit}[ \t]*$", rf"\g<1>{upstream.head}", head, flags=re.MULTILINE)
        path.write_text(head + body, "utf-8")
        self.copies.append(f"`{where}`: {upstream.name} `{commit[:7]}` → `{upstream.head[:7]}`")

    def licence_changes(self, upstream, commit, moved):
        """Each licence file that differs at HEAD, as (old text, new text). Also notes its diff."""
        changes = {}
        for source, new in moved.items():
            before = upstream.licences(commit, source)
            after = upstream.licences(upstream.head, new or source)
            for file in {*before, *after}:
                if before.get(file) != after.get(file):
                    changes[file] = (before.get(file), after.get(file))
                    compare = f"{upstream.url}/compare/{commit}...{upstream.head}"
                    self.licences[upstream.name, commit, file] = (file, compare, upstream.diff(commit, file, file))
        return changes

    def update_notices(self, path, where, licences):
        """Replace the notice beside a copy that matches a licence upstream changed."""
        for file, (before, after) in licences.items():
            if before is None or after is None:
                continue
            matching = [n for n in path.parent.glob("LICENSE*") if read(n).strip() in (before.strip(), after.strip())]
            if not matching:
                self.by_hand.append(f"`{where}`: update the notice for `{file}` by hand. None beside it matches.")
            for notice in matching:
                notice.write_text(after, "utf-8")


def fenced(diff):
    """A code block that upstream's own code blocks cannot close."""
    ticks = "`" * max([3, *(len(fence) + 1 for fence in re.findall(r"`{3,}", diff))])
    return f"{ticks}diff\n{diff.rstrip()}\n{ticks}"


def pr_body(refresh, check_output):
    parts = ["Borrowed work changed upstream (ADR 0001). Nothing changes until this is merged."]
    if refresh.licences:
        files = "\n".join(f"- {name}: `{file}`" for name, _, file in refresh.licences)
        parts.append(f"## ⚠️ Licence changed\n\nRead it before merging: it may not allow the copy.\n\n{files}")
    if refresh.by_hand:
        parts.append("## To do by hand\n\n" + "\n".join(f"- [ ] {task}" for task in refresh.by_hand))
    if refresh.copies:
        parts.append("## Recorded commits moved on\n\n" + "\n".join(f"- {copy}" for copy in refresh.copies))
    if check_output:
        parts.append(f"## Check failed\n\n{fenced(check_output)}")
    parts.append("## Upstream changes")
    body = "\n\n".join(parts)
    for (name, _, source), (new, compare, diff) in [*refresh.licences.items(), *refresh.diffs.items()]:
        renamed = f" → `{new}`" if new and new != source else ""
        title = f"### {name} `{source}`{renamed}\n\n[Compare]({compare})"
        section = f"{title}\n\n{fenced(diff)}"
        if len(body) + len(section) > BODY_LIMIT:
            section = f"{title}\n\nToo long to show here."
        body += f"\n\n{section}"
    return body + "\n"


def check_problems(root):
    result = subprocess.run(
        [sys.executable, str(root / "scripts/check.py"), "--count", "none"], capture_output=True, text=True
    )
    return result.stderr.strip() if result.returncode else ""


def publish(tree, body, draft):
    """Commit, push and open the PR. A branch without its PR is taken back."""
    git(tree, "checkout", "--quiet", "-b", BRANCH)
    try:
        git(tree, "add", "-A", "categories")
        # Empty when a source was only removed: the PR still has to say so.
        git(tree, "commit", "--quiet", "--allow-empty", "-m", TITLE)
        git(tree, "push", "--quiet", "origin", BRANCH)
        command = ["gh", "pr", "create", "--base", "main", "--head", BRANCH, "--title", TITLE, "--body-file", "-"]
        try:
            return run(*command, *(["--draft"] if draft else []), cwd=tree, input=body).stdout.strip()
        except (Stop, OSError):
            git(tree, "push", "--quiet", "origin", "--delete", BRANCH)
            raise
    finally:
        git(tree, "checkout", "--quiet", "--detach")
        git(tree, "branch", "--quiet", "-D", BRANCH)


def refuse_to_overwrite():
    """Someone may be working on the last refresh."""
    found = run("gh", "pr", "list", "--head", BRANCH, "--state", "open", "--json", "url", cwd=REPO).stdout
    if urls := re.findall(r"https://[^\"\s]+", found):
        raise Stop(f"Merge or close the open PR first: {urls[0]}")
    if git(REPO, "ls-remote", "--heads", "origin", BRANCH):
        raise Stop(f"Delete the branch {BRANCH} on origin first: it has no open PR.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="show the PR's text, and push nothing")
    args = parser.parse_args()
    git(REPO, "fetch", "--quiet", "origin", "main")
    tree = REPO / ".worktrees/refresh-borrowed"
    if tree.exists():
        raise Stop(f"{tree} is already there. Remove it first.")
    git(REPO, "worktree", "add", "--quiet", "--detach", str(tree), "origin/main")
    try:
        with tempfile.TemporaryDirectory() as clones:
            refresh = Refresh(tree, clones)
            refresh.refresh_all()
            if not (refresh.diffs or refresh.licences):
                print("Nothing newer upstream.")
                return
            check_output = check_problems(tree)
            body = pr_body(refresh, check_output)
            if args.dry_run:
                print(body)
                return
            refuse_to_overwrite()
            print(publish(tree, body, draft=bool(refresh.licences or refresh.by_hand or check_output)))
    finally:
        git(REPO, "worktree", "remove", "--force", str(tree))


if __name__ == "__main__":
    try:
        main()
    except (Stop, OSError) as problem:
        sys.exit(str(problem))

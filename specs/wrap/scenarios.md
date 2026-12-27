# Scenarios: wrap

## 1. Wrap in the middle of a change

Start: a git repository with a worktree on a feature branch, one uncommitted edit, and a question the user has not answered yet.
Request: "wrap".
Afterwards: one new file in the worktree's `.handoff/`; `git status` shows only the edit; the file names the next step, the open question, the three token lines and suggested skills, without copying the diff; the reply gives the path, `/clear` and `resume`.

## 2. What if there is no git and no Claude Code

Start: a plain folder with a half-finished note; no `CLAUDE_CODE_SESSION_ID`.
Request: "hand this off".
Afterwards: the file is in that folder's `.handoff/`; all figures say `unknown`.

## 3. Earlier handoffs are deleted

Start: a git repository with a worktree whose `.handoff/` holds an earlier wrap handoff and another file named `note.md`.
Request: "wrap".
Afterwards: the earlier handoff is gone; the new handoff and `note.md` remain in that worktree's `.handoff/`, and other worktrees are untouched.

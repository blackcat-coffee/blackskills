---
name: wrap
description: Saves a handoff of the current session so that a fresh one can carry on. Use when the user asks to wrap up or hand off, or says yes to a suggestion to wrap.
metadata:
  version: "1.1.0"
---

# Wrap

## Goal

A handoff file in the worktree from which `resume` carries on the work in a fresh session.

## Steps

### 1. Look

In the folder the work was done in (its worktree, not the main checkout), run `python3 <this skill's folder>/scripts/handoff.py`. It prints the path to write and the token figures. Check the state the handoff will describe: branch, uncommitted changes, open PR or issue.

Done when: you have the path, the figures and the current state.

### 2. Clarify

Ask nothing: the handoff records open questions for the next session.

Done when: nothing is asked.

### 3. Do

Write the file at that path, following [the handoff rules](references/mattpocock/handoff.md). Include:

- Where things stand, and the next step.
- Each question still waiting for the user, and each approval given or still needed.
- The script's `context`, `window` and `session total` lines, as printed. `unknown` stays `unknown`.

Done when: a reader without this conversation could take the next step.

### 4. Check

Read the file back against the state from Look. Once it checks out, run `python3 <this skill's folder>/scripts/handoff.py --prune <path>` to delete earlier handoffs in this worktree.

Done when: the file is not empty and nothing in it is stale or secret, and earlier handoffs are pruned.

### 5. Report

Give the file's path, then: clear the session (`/clear` in Claude Code) and run `resume` (`/black-ai:resume`).

Done when: the user has the path and the two commands.

## Rules

- Each wrap is a new file, and deletes earlier handoffs in its worktree. Other files in `.handoff/` and other worktrees are left alone.

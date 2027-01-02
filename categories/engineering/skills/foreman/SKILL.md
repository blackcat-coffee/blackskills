---
name: foreman
description: Run cheaper coding agents on the sub-issues of one or more parent GitHub issues, merge their work and open a PR per parent.
disable-model-invocation: true
metadata:
  version: "1.7.0"
---

# Foreman

## Goal

One PR that holds the whole work of a parent issue, built by cheaper coding agents (workers) and reviewed, with little of your own context spent.

`$F` below is `python3 <this skill's folder>/scripts/foreman.py`. Run it in the repository. It keeps state in GitHub and git, so a fresh session carries on by running `plan` again.

## Steps

### 1. Look

No issue named, or more than one: follow [the queue](references/queue.md), which runs these steps once per parent.

`$F config`, then `$F plan <parent>` (or `plan <issue>...` for loose issues). If the plan shows a feature branch or merged issues, this is a resume: continue where it stands. `done` issues are merged, failed ones go to `fail`.

Done when: you have each issue's state and what it lacks.

### 2. Clarify

Ask once, in one message, only what applies:

- No config: which of the installed CLIs may be used. Then `$F config --write a,b`.
- `MISSING` fields: propose each (tier, sensitive with a reason, complex with a reason, agent from `$F route --tier T [--sensitive]`, files, test), and the full test command. Write the answer into the issue body in the format `work-breakdown` uses.
- `BLOCKED`: stop, and name the blocker.

Sensitive means secrets, credentials, personal data or what the user marks confidential.

Done when: `plan` shows nothing missing.

### 3. Do

1. `$F start <parent>`.
2. `$F dispatch <parent> <issue>` for every unblocked issue until it reports the limit (exit 5). If the planned agent is busy, take another from `route --busy`, without paying for one unless no unpaid one is as suitable. A paid worker the user has not seen in a plan needs their yes. If `dispatch` switches away from a gone model, tell the user which worker was gone and which one it uses.
3. `$F wait <parent>`, in the background where you can. It returns as soon as a worker ends; on exit 4 run it again.
4. `done`: `$F merge <parent> <issue>`, one at a time, in the background where you can: it runs the full tests. Anything else: see [failures](references/failures.md).
5. Run `plan` again, so added sub-issues are picked up, and repeat from 2.
6. When all are merged, follow [finishing](references/finish.md): merge main, review, one fix round, PR.

Outside Herdr, offer the live table once: give the user the `$F status <parent> --watch` command, written out in full. Inside Herdr the live pane opens by itself whenever a worker starts.

Done when: the PR is open, or you have stopped to ask.

### 4. Check

`$F plan <parent>` shows every issue merged, and `$F update <parent>` passes.

Done when: both hold, or the PR is a draft that says what does not.

### 5. Report

The PR link first, then what failed or stays open, in a few lines. The user reviews and merges; after they say it is merged, `$F cleanup <parent>`. Then, if `gh issue list --label roadmap --state open` shows a roadmap, run the `next-up` skill: once, however many merges they report at once.

Done when: the user has the link.

## Rules

- Workers write the code. You never edit it, not even to fix a small thing.
- Judge workers by the command's output. Never read their logs or full diffs: that fills your context.
- Push only the feature branch, at the end. Never merge a PR.
- If your context passes about 40% of its window, finish the current step, then tell the user to continue in a fresh session with `foreman <parent>`.

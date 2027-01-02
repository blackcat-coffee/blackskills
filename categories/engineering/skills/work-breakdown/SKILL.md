---
name: work-breakdown
description: Turns a request into a parent GitHub issue with small sub-issues that coding agents can build. Use when the user asks to break down, plan or slice work into issues, or to add sub-issues to a planned parent.
metadata:
  version: "1.3.0"
---

# Work breakdown

## Goal

A parent issue and sub-issues so clear that a cheap coding agent can build each one without asking, ready for the `foreman` skill. Both need a GitHub repository and a logged-in `gh`.

## Steps

### 1. Look

- The request, and the issue it came from if there is one.
- The repository's instructions, the files near the change, and how its tests run.
- Open parents: `gh issue list --label work-breakdown --state open`. They are not merged yet, so read any that may touch the same ground.
- The roadmap, which `next-up` keeps: `gh issue list --label roadmap --state open --json number,title,body`, and the item this request matches.
- `python3 <the foreman skill's folder>/scripts/foreman.py config`. `foreman` is installed beside this skill.

Done when: you know the files, the test command and the open parents that overlap.

### 2. Clarify

Ask about the request in rounds, as in [grilling](references/mattpocock/grilling.md). Cover the goal as observable behaviour, what is out of scope, acceptance criteria that a command or a visible result can check, and what is sensitive. Look facts up yourself.

With no config, ask which of the installed CLIs may be used, then `config --write a,b`.

Adding to an existing parent: read it and its sub-issues, and ask only about the addition.

Done when: no question is open and the user has confirmed the goal and criteria.

### 3. Do

Cut the work into sub-issues of about 20 minutes each. Give each:

- **tier**: `S` mechanical, `M` ordinary, `L` design-heavy or across many files
- **sensitive**: `yes` or `no`, always with a reason. Secrets, credentials and personal data are; code is not.
- **complex**: `yes` or `no`, always with a reason. `yes` when the logic needs careful review (subtle algorithms, state, security, concurrency); `no` for routine or mechanical code.
- **agent**: the first line of `foreman.py route --tier T [--sensitive]`. A paid one says why. Add `--no-trial` after the first trial.
- **tasks**: a numbered list, each something the worker can finish and commit.
- **quick test**: where the tests can be filtered to what the sub-issue changes, the narrow command, for the worker to run while it works. Otherwise no section.
- the files it changes, one test command, and what blocks it. Two sub-issues that change the same file block one another.

Show one table: title, tier, sensitive, complex, agent and why, files, test, blocked by. Below it, name each open parent this work overlaps with or builds on: it becomes "blocked by". Above about 15 sub-issues, propose several parents; the user may decline. Create nothing until the user approves.

A matching roadmap item: below the table, also show the change to the roadmap issue, so one approval covers both:

- the new parent, linked on the item
- each decision settled while planning, with the roadmap's decisions
- an issue the parent replaces, noted as replaced

Its ticks, order, `(next)` and `Checked against` stay as they are: those are `next-up`'s. No roadmap issue: skip all of this silently. A roadmap with no matching item: say in one line that this is not on the roadmap and that `next-up` can add it.

Then create them in the format of [the issue templates](references/issues.md), the parent first. Then `gh issue edit` the roadmap with the approved change, each new parent's number filled in.

Done when: every row of the approved table is an issue under the parent, and the roadmap reads as approved.

### 4. Check

`foreman.py plan <parent>` shows every sub-issue, with nothing `MISSING`.

Done when: it does.

### 5. Report

The parent's link, the number of sub-issues and what blocks them, then: run `foreman <parent>` in a fresh session.

Done when: the user has the link and the command.

## Rules

- Plain words in issues. A worker sees only its own sub-issue and the repository, so each stands on its own.
- An open question is the user's to answer before the issues exist, never a line in an issue.

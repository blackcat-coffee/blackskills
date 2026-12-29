# A queue of parents

Several parents, one PR each, without waiting for merges. You keep the queue; a fresh sub-agent builds each parent, so your context stays small.

## 1. List

`$F config`, then `$F queue` (every open `work-breakdown` parent) or `$F queue <parent>...`. `run:` lines are in running order. `loose issues`: this is no queue, so go on with step 1 of the skill. `mixed`: ask which the user meant.

## 2. Ask once

`$F plan <parent>` for each `run:` parent. Then one message: the list and order, what is skipped and why, and everything step 2 of the skill would ask for any of them, including paid workers and, for a sensitive change, a reviewer that keeps data. Start after the user confirms, with the answers written into the issues as step 2 says.

## 3. Run

One parent at a time. Inside Herdr (`HERDR_ENV=1`), offer the live pane once, then run `$F status <n> --pane` for each parent as you start it (this works before the feature branch exists). Start a sub-agent and wait for its report before the next:

> Run the `foreman` skill for parent #<n>, from step 3; its file is `<path to SKILL.md>`.
> Already agreed: <the answers that apply>.
>
> - You cannot ask anyone: where the skill would ask, stop and report the question.
> - Stay in your turn while a worker runs: call `$F wait <n> --timeout 170` until it ends.
> - Offer no live table.
> - Report in a few lines: the PR link and whether it is a draft, or what stopped you, or `LIMIT` with the reset time when no suitable worker or reviewer is left.

- A question or failure: note it for the report and take the next parent.
- `LIMIT`: stop the queue.
- No sub-agents in your agent: run the parent yourself, and past about 40% of your context stop between parents and tell the user to run `foreman` again.

## 4. Report

`$F merge-order <parent>...` for the parents that got a PR. Give the user:

- **Merge in this order**: its numbered lines with their reasons, then the `any time` and draft ones.
- **Skipped**: each parent and what it waits for.
- **Waiting for you**: each stopped parent with its question.
- After a `LIMIT`: when it resets. Running `foreman` again carries on.

After a merge the user reports: `$F cleanup <parent>`, then `$F update <next>` and `git push` in `.worktrees/feat-<next>` where the order says to. Then step 5's `next-up`, in this session and never in a sub-agent: it needs the user's approval.

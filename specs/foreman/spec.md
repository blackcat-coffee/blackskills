# Spec: foreman

Runs cheaper coding agents on the sub-issues of one or more parents and opens a PR per parent. Source: issue #34 and the Builder's interview of 2026-12-27. [work-breakdown](../work-breakdown/spec.md) makes its issues. It replaces `foreman` in the old repository, which stays until this one has run a real feature.

## Goal

A finished, reviewed PR with little of the session's context and no babysitting. The occasions: the old skill mostly worked but was one long text and many scripts; the user often had to tell it that a worker had finished or was stuck; a session with it felt full early.

## Decisions

- Takes a parent, one issue or loose issues; asks once for anything missing (including `complex: yes/no` with a reason) and writes the answer into the issue.
- Workers run headless in their own worktree. Herdr is not needed; inside it (`HERDR_ENV` set), starting any worker (`dispatch`, `resolve`, `review`) opens the shared live pane or adds the parent to the one already there, with no separate command. Any failure to open it changes neither the worker nor the exit code. One live pane per repository per Herdr tab: merged parents (PR merged into main) drop off and the pane closes when none is left. Outside Herdr nothing changes and `status --watch` still shows the table ([#66](https://github.com/blackcat-coffee/blackskills/issues/66), [#83](https://github.com/blackcat-coffee/blackskills/issues/83)).
- A supervisor process per worker reports the moment the process exits, whatever the worker says. It stops a worker silent for 3 minutes with no command running, or past S 15, M 30, L 60 minutes (guesses). OpenCode reports a command only when it ends, so its silence limit is at least the test limit (5 minutes, guess).
- A worker whose context passes `handoff_tokens` (150,000, `[limits]` in `workers.toml`, a guess) or who finishes with a task under `## Tasks` not done is replaced by a fresh worker in the same worktree. A worker writes `task N: done` when it commits a task and still lists every task in its final answer. The supervisor keeps those lines from every message of every run, including failed and limit runs, so a handoff lists only the tasks still left. At most `max_handoffs` (3, a guess) per job; needing one more ends it with the outcome `handoffs`, a failed attempt. Review and conflict workers are never handed off ([#70](https://github.com/blackcat-coffee/blackskills/issues/70)).
- Workers may edit their worktree, delete and move files with `git rm` and `git mv` (without them a worker could only empty a file, seen in a real run), run their test and commit. No push, no GitHub login, none of the user's instructions or skills. The test runs as `.foreman-test.sh`, because a command with a pipe never matches an allow-list (seen in a real run). The git identity is passed in, because an empty home hides it (seen).
- The command checks files, commit and test, then merges and runs the full tests; a failing merge is undone.
- A sub-issue that fails for good: finish the independent ones, stop and ask, no PR.
- No cap on sub-issues. `max_parallel` 3 and `max_paid` 1 by default.
- A blocked parent is not started.
- Finish: merge main, one review by the model the next decision picks, one fix round with all findings in one sub-issue, one PR, a draft if blockers remain. Never merge. Later work gets a review of the new changes only.
- The reviewer's model and effort come from the diff's changed lines (`git diff --shortstat`, insertions plus deletions, on what the review covers including `--since`) and whether any issue of the run is `complex: yes`: up to 150 and complex -> Opus high; 151 to 400 and complex -> Opus medium; over 400 and complex -> Sonnet high; otherwise -> Sonnet medium. Opus only for a small, complex diff. The 150 and 400 limits are guesses. Where a user's config gives two models the same place in the table, one that wrote none of the code goes first. A diff reviewed in parts (over about 2000 lines) uses the whole diff's size, so every part gets Sonnet. The user may ask for a specific reviewer on a run.
- A sensitive change is not sent to a reviewer that keeps data without the user's yes (guess: added at build). With that yes, the table picks as usual.
- Context: stay below about 40% of the window where possible. `SKILL.md` under 2,000 tokens, one command with short output, logs and full diffs never read, a 4-issue run adds at most 30k tokens (guess, unmeasured).
- Config in `~/.config/foreman/workers.toml`, a repo's `workers.toml` overrides it. The model catalog ships with the skill; the worker history carries over from the old skill.
- OpenCode models are checked once per run against `opencode models`. A model whose id is not listed is gone: `route`, the switch after a usage limit and escalation skip it and say `<name>: <model> is no longer offered`. `dispatch` given a gone worker starts the next suitable unpaid worker from `rank` for the issue's tier and sensitivity with no trial, says which worker was gone and which it uses, and records nothing against the gone one. If only paid workers fit or none do, `dispatch` starts nothing and names the gone model and the paid choices so the user can pass `--agent`. `resolve` and `review` given a gone worker start nothing and fail with `<name> uses <model>, which is no longer offered`. If the list cannot be read (missing CLI, non-zero exit, timeout or empty output), no model is gone and everything works as before.
- Token and time report covers workers, not the session itself.
- Copilot is built from its documentation and untested: its monthly quota was used up.
- Only the user starts it, because it pushes and opens PRs.
- After a reported merge it runs `next-up` where there is a roadmap, so the finished item is ticked and the next one proposed ([#64](https://github.com/blackcat-coffee/blackskills/issues/64)). Not when the PR opens: an unmerged item is not done and may be rejected. A normal run, not a tick-only mode; once for merges reported together; never in a queue's sub-agent, which cannot ask.

## The queue (issue #35, interview of 2026-12-28)

The queue has not been run for real: the occasion and these choices are guesses until it has.

- Occasion: two or three approved features, start `foreman` once, walk away, find a PR for each.
- No issue named: every open `work-breakdown` parent without an open PR. Named issues with no sub-issues are loose issues, as before; a mix is asked about.
- The list, the order and every foreseeable question come once, before the first parent starts, so the user can leave.
- One parent at a time, so they do not compete for model limits. No waiting for merges. A parent blocked by an unmerged one is skipped.
- A stuck parent is set aside and listed at the end; one problem must not hold up the rest.
- All suitable workers or reviewers at their limit: stop, say when it resets. Waiting hours in a session is fragile.
- A fresh sub-agent per parent, so quality does not drop as the session fills and the queue runs unattended. Chosen over stopping at 40% context (queue stays unfinished) and a separate headless session per parent (more to build, needs its own right to push). Without sub-agents, the session runs each parent itself and stops between parents at about 40% context. Tested with stand-ins: a sub-agent reached a PR; the shell moves a command to the background after about 3 minutes, so it calls `wait --timeout 170` and keeps its turn.
- The report numbers the merge order with reasons: PRs a skipped parent waits for first, then the smaller of PRs that change the same files; others any time; drafts last. A command works it out (`merge-order`), from each PR's files.

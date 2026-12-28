# Spec: foreman

Runs cheaper coding agents on the sub-issues of a parent and opens one PR. Source: issue #34 and the Builder's interview of 2026-12-27. [work-breakdown](../work-breakdown/spec.md) makes its issues. It replaces `foreman` in the old repository, which stays until this one has run a real feature.

## Goal

A finished, reviewed PR with little of the session's context and no babysitting. The occasions: the old skill mostly worked but was one long text and many scripts; the user often had to tell it that a worker had finished or was stuck; a session with it felt full early.

## Decisions

- Takes a parent, one issue or loose issues; asks once for anything missing (including `complex: yes/no` with a reason) and writes the answer into the issue.
- Workers run headless in their own worktree. Herdr is not needed; inside it, an optional pane shows the live table.
- A supervisor process per worker reports the moment the process exits, whatever the worker says. It stops a worker silent for 3 minutes with no command running, or past S 15, M 30, L 60 minutes (guesses). OpenCode reports a command only when it ends, so its silence limit is at least the test limit (5 minutes, guess).
- Workers may edit their worktree, run their test and commit. No push, no GitHub login, none of the user's instructions or skills. The test runs as `.foreman-test.sh`, because a command with a pipe never matches an allow-list (seen in a real run). The git identity is passed in, because an empty home hides it (seen).
- The command checks files, commit and test, then merges and runs the full tests; a failing merge is undone.
- A sub-issue that fails for good: finish the independent ones, stop and ask, no PR.
- No cap on sub-issues. `max_parallel` 3 and `max_paid` 1 by default.
- A blocked parent is not started.
- Finish: merge main, one review by the model the next decision picks, one fix round with all findings in one sub-issue, one PR, a draft if blockers remain. Never merge. Later work gets a review of the new changes only.
- The reviewer's model and effort come from the diff's changed lines (`git diff --shortstat`, insertions plus deletions, on what the review covers including `--since`) and whether any issue of the run is `complex: yes`: up to 150 and complex -> Opus high; 151 to 400 and complex -> Opus medium; over 400 and complex -> Sonnet high; otherwise -> Sonnet medium. Opus only for a small, complex diff. The 150 and 400 limits are guesses. Where a user's config gives two models the same place in the table, one that wrote none of the code goes first. A diff reviewed in parts (over about 2000 lines) uses the whole diff's size, so every part gets Sonnet. The user may ask for a specific reviewer on a run.
- A sensitive change is not sent to a reviewer that keeps data without the user's yes (guess: added at build). With that yes, the table picks as usual.
- Context: stay below about 40% of the window where possible. `SKILL.md` under 2,000 tokens, one command with short output, logs and full diffs never read, a 4-issue run adds at most 30k tokens (guess, unmeasured).
- Config in `~/.config/foreman/workers.toml`, a repo's `workers.toml` overrides it. The model catalog ships with the skill; the worker history carries over from the old skill.
- Token and time report covers workers, not the session itself.
- Copilot is built from its documentation and untested: its monthly quota was used up.
- Only the user starts it, because it pushes and opens PRs.

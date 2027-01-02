<!-- nav -->
← [How to use them](how-to.md) · [Hatch →](../hatch/README.md)

[Docs](../README.md) › [Work breakdown and foreman](README.md) › **Reference**
<!-- /nav -->

# Reference

## Settings

In `~/.config/foreman/workers.toml`; a `workers.toml` in a repository overrides it.

```toml
[limits]
max_parallel = 3

[providers.claude]
[providers.opencode]
```

| Setting | What it does | Default |
| --- | --- | --- |
| `[providers.opencode]`, `.copilot`, `.claude` | Which CLIs may run workers | none |
| `limits.max_parallel` | Workers at once | 3 |
| `limits.max_paid` | Paid workers at once | 1 |
| `limits.max_attempts` | Tries before a stronger model | 2 |
| `limits.silence_min` | Minutes without output before a worker is stopped | 3 |
| `limits.test_timeout_min` | Longest test run | 5 |
| `limits.max_min_S`, `_M`, `_L` | Longest worker run, in minutes | 15, 30, 60 |
| `limits.max_min_review` | Longest review | 30 |
| `limits.handoff_tokens` | Context size that hands the work to a fresh worker | 150000 |
| `limits.max_handoffs` | Hand-offs before the job fails | 3 |
| `models.<name>.enabled`, `.fit` | Turn a model off, or rate it per tier | the catalog's |
| `escalation` | Order of stronger models after failures | the catalog's |

The models themselves are in the skill's `scripts/models.toml`.

## What a worker may do

Edit its worktree, delete and move files with `git rm` and `git mv`, run its tests, commit. It gets no GitHub login, `git push` is refused, and your own instructions and skills are not loaded.

| CLI | How it is held to that | Gap |
| --- | --- | --- |
| Claude Code | An allow-list of tools and commands, safe mode | The test script can run anything, and the worker can edit it |
| OpenCode | Permissions: everything denied except the list, nothing outside the folder | Same |
| Copilot CLI | `--allow-tool` and `--deny-tool` | Same as Claude Code. Checked on Copilot CLI 1.0.129 |

It is a guard rail, not a sandbox. `foreman` checks which files changed and runs the tests when it merges.

## Tests

A sub-issue's test is under `## Test`. The parent's full test, under `## Full tests`, runs after each merge, and a failing run undoes the merge.

| Sub-issue | What happens |
| --- | --- |
| `## Test` is the full test | `merge` runs it once, after merging |
| `## Test` is another command | `merge` runs it on the issue's branch, then the full test |
| Has `## Quick test` | The worker uses that narrow command while working, and runs `## Test` before it finishes |

`work-breakdown` writes `## Quick test` when your tests can be filtered.

## Outcomes

`wait` names how each worker ended.

| Outcome | What it means |
| --- | --- |
| `done` | Ready to check and merge |
| `blocked` | It needs a file the issue does not list; you decide whether to add it |
| `failed`, `stalled`, `overtime`, `handoffs` | The attempt failed; `foreman` retries or picks a stronger worker |
| `limit` | The provider's usage limit; `foreman` switches worker |
| `stopped` | Stopped on request |

## Commands

The skill runs these; you rarely need them. They are subcommands of `scripts/foreman.py`.

| Command | What it does |
| --- | --- |
| `status <parent> [--watch] [--pane]` | Table of workers: stage, time, tokens, last action |
| `stop <parent> <issue>` | Stop a worker |
| `limits list`, `limits clear <provider>` | Usage limits it knows of |
| `plan <parent>` | Each issue's state |
| `queue [parent...]` | Which parents a queue runs, in order, and which it skips |
| `merge-order <parent...>` | The order to merge a queue's pull requests in |

Inside Herdr, a live pane for this repository and tab opens by itself when a worker starts (`dispatch`, `resolve`, `review`), adding the parent to it; `status <parent> --pane` opens or updates it too. A parent drops off when its pull request is merged, and the pane closes when none are left. Outside Herdr, `--pane` does nothing.

Run state and worker logs are in `~/.cache/foreman/`. In your repository it adds `.worktrees/`, `.foreman-test.sh` and `.foreman-quick-test.sh` to `.git/info/exclude`.

Token counts include what a worker re-reads on every turn, so they are far higher than the text it wrote.

## Handoffs

A worker can run out of room before it finishes. When its context passes `handoff_tokens`, or when it ends but a task in `## Tasks` is still not done, `foreman` starts a fresh worker in the same worktree to carry on. This can happen at most `max_handoffs` times for one job; if it needs one more, the job ends with the outcome `handoffs`. Review and conflict workers are never handed off.

## Coming from the old foreman

- `workers.toml` keeps its `[providers]`; `[agents]` and `[prices]` are no longer read.
- The worker history carries over.
- The report gives tokens and time, not costs.
- If the old skill is still linked under `~/.agents/skills/foreman`, OpenCode and Copilot see that one. Use Claude Code, or remove the old link.

<!-- nav -->
---

← [How to use them](how-to.md) · [Hatch →](../hatch/README.md)

[Docs](../README.md) › [Work breakdown and foreman](README.md) › **Reference**
<!-- /nav -->

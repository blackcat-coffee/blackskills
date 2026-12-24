# The draft

A long interview outlives its session. The draft is what a fresh session, in any agent, carries on from, so it holds everything settled, in plain Markdown, in the repo.

## Where

`specs/<name>/draft.md` in a git worktree. A build of several skills keeps one, under the first name. Create both when the first answers come in, with a working name taken from the request: `git worktree add .worktrees/<name> -b skill/<name>`, with `.worktrees/` ignored by git. Without a git repository, use `specs/<name>/draft.md` in the current folder.

## When

- As soon as answers arrive, before doing anything with them.
- Before asking, add the questions under Open.
- After each later step, note it under Progress.

It stays until the user says yes to the report.

## What

- **Request:** the user's own words.
- **Template:** [the template](template.md), filled in as far as the answers reach.
- **Settled:** name, category, and whether the agent may start the skill.
- **Issue:** its number, or that there is no tracker.
- **Interview:** the account, timeline and decision points, and each answer with its question and reason. Mark guesses.
- **Open:** the questions about to be asked, with their recommended answers.
- **Confirmed:** no, until the user confirms the summary. Then yes, and whether that allowed the review sub-agent and the PR.
- **Progress:** the steps finished, review findings, scenario results and the PR's link.

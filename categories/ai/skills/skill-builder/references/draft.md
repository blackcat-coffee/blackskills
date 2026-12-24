# The draft

A long interview outlives its session. The draft is what a fresh session, in any agent, carries on from, so it holds everything settled, in plain Markdown, in the repo.

## Where

`specs/<name>/draft.md` in a git worktree. Create both when the first answers come in, with a working name taken from the request: `git worktree add .worktrees/<name> -b skill/<name>`, with `.worktrees/` ignored by git. Without a git repository, ask where to work.

## When

After every round: once the answers are in and the next round is worked out, write the draft, then ask.

## What

- **Request:** the user's own words.
- **Template:** [the template](template.md), filled in as far as the answers reach.
- **Interview:** the account, timeline and decision points, and each answer with its question and reason. Mark guesses.
- **Open:** the questions about to be asked, with their recommended answers.
- **Confirmed:** no, until the user confirms the summary.

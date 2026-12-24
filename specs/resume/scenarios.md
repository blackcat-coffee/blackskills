# Scenarios: resume

## 1. After a clear, from the main checkout

Start: a repository whose worktree holds two handoffs; the newer one says the next step is to add a line to a file.
Request: "resume", from the main checkout.
Afterwards: the newer handoff is named with its worktree; the line is added in that worktree, without asking first; the result is reported.

## 2. What if a question was left open

Start: one handoff whose next step waits for the user to choose between two names.
Request: "resume".
Afterwards: the question is asked and no file changes.

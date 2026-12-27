# Fixing reported faults

For the blackskills library only. A report is an issue filed, and labelled `improvement`, by the `skill-report` skill. Each is an update: [the update rules](update.md) apply, with these differences.

## Pick

On "fix reports", run `gh issue list --label improvement --state open`, show the list and recommend one. One report per build and PR, unless two share a cause.

## Clarify

- The report is the interview's occasion. Its cause is a guess: find the real one in the skill.
- In the first round, say whether the fault could occur in every skill, with the reason, and let the user decide. If it could, the Builder changes, and so does every Built skill that has the fault. Otherwise only the reported skill changes.
- A change to the Builder follows [the update rules](update.md#changing-the-builder).
- The report is the build's issue: set its type to Bug and make it a sub-issue of the issue the skill was first built from.

## Merge

Ask at the report: "yes, no or change? A yes also merges the PR." This yes is the owner's one approval.

After it, when every check passes and no scenario that passed before now fails:

1. `gh pr merge --merge`.
2. In the main checkout, `git pull --ff-only`, so linked skills update.
3. Remove the worktree and delete its branch, locally and on the remote.

Otherwise merge nothing and say what stands in the way. So does a refused merge or a pull that is not fast-forward: report it and leave it to the user.

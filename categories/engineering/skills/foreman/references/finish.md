# Finishing

## 1. Merge main

`$F update <parent>`. Also run it when the user asks to update an open PR, then push.

On a conflict (exit 7): `$F route --tier M`, `$F resolve <parent> --agent <strongest listed>`, `wait`, then `update` again. A conflict still there after one resolver goes to the user.

Failing tests (exit 6): the merge stays. Make them a task of the fix round below.

## 2. Review

`$F route --review <parent> --writers <agents that wrote code, comma-separated> [--since <sha>] [--sensitive]`, then `$F review <parent> --agent <first> [--since <sha>]` and `wait`.

`route --review` applies the table to the diff's changed lines (`git diff --shortstat`, insertions plus deletions) and whether any issue of the run is `complex: yes`:

| Changed lines | Complex logic | Reviewer |
| --- | --- | --- |
| up to 150 | yes | Opus, high effort |
| 151 to 400 | yes | Opus, medium effort |
| over 400 | yes | Sonnet, high effort |
| any size | no | Sonnet, medium effort |

Opus is used only for a small, complex diff.

- Nothing listed, or a sensitive change and the reviewer keeps data: ask the user. After their yes to a reviewer that keeps data, `$F review <parent> --allow-retained` picks by the table.
- If the user asks for a specific reviewer, pass `--agent <name>` to `review` instead of the table.
- `plan` shows `reviewed up to: <sha>`: pass `--since <sha>` to both, so only new work is reviewed.
- More than about 2000 changed lines: review in parts with `--paths`. The table still uses the whole diff, so every part gets Sonnet.

Read the report file `wait` names. Then `$F reviewed <parent>`.

## 3. One fix round

Put **all** findings in one new sub-issue of the parent ([how](mattpocock/sub-issues.md)), titled `Review fixes for #<parent>`, with the blocking ones as its tasks. Sections: `## Goal`, `## Files`, `## Test` (the full test command), `## Blocked by` (None), `## Worker` (tier, sensitive, complex, agent). Dispatch and merge it like any other.

No blocking findings: no issue. There is no second round, and no second review of the fix.

## 4. PR

Push the feature branch and `gh pr create` without asking. Write the body as [the PR body rules](mattpocock/pr.md) say, and add:

- **Review**: what was fixed, and the notes left as they are.
- **Workers**: the output of `$F report <parent>`.
- `Closes #<parent>` and a `Closes #<n>` for each sub-issue.

Blocking findings left after the fix round, or the fix failed: open it with `--draft`, and put them at the top.

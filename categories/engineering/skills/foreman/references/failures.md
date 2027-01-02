# When a worker does not deliver

`wait` names the outcome: `failed`, `stalled`, `overtime`, `limit`, `stopped`, `handoffs` or `blocked`. A `merge` that refuses (exit 6) is a failure too.

Run `$F fail <parent> <issue>`. It removes the attempt and answers:

| Answer | Do |
| --- | --- |
| `retry <agent>` | `dispatch` with `--agent <agent>` |
| `escalate <agent>` | the same; tell the user if it is paid |
| `switch <agent>` | a usage limit, not a failure: `dispatch` with it and tell the user |
| `wait: …` | `$F limits list`, tell the user when it resets |
| `give-up` | keep working on the issues that do not depend on it, then stop and ask. No PR. |

- `blocked` outcome: not a failure. Ask the user whether to add the named files to `## Files`, without running `fail` first. Yes: add them, `fail`, then `dispatch` with the `retry` agent. No: `fail --impossible`.
- `handoffs` outcome: the job used every handoff and still is not done; treat it as a failed attempt.
- The worker says the issue cannot be done: `fail --impossible`, then ask the user. Do not retry.
- Listed files that git saw renamed are followed by `dispatch` and `merge`.
- A refused merge for files outside the list: if the file plainly belongs to the issue, ask the user before adding it to `## Files`.
- Merge conflict (exit 7 from `merge`): `fail`, then `dispatch` again: the new worktree starts from the merged branch.
- The user says a provider is at its limit: `$F limits mark <provider>`. `limits clear` undoes it.
- The user says a worker is stuck: `$F stop <parent> <issue>`.

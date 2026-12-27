# Spec: skill-report

## Goal

"This skill did not do what I wanted", said in any project, becomes a public-safe improvement request that `skill-builder` can fix.

Source: [#4](https://github.com/blackcat-coffee/blackskills/issues/4). The fixing side is in the [skill-builder spec](../skill-builder/spec.md).

## Decisions

| Decision | Reason |
| --- | --- |
| Its own skill in `black-ai`; the agent may start it | An annoyed user will not remember a command. It files nothing without a yes. |
| Meant for the library's owner, and not enforced | #4. The library is public, so anyone may install it. |
| Only skills of this library | Only these can be fixed here. |
| Reports: expected, happened, skill version, model, and the guess at the cause, marked as a guess | On the occasion the cause mattered more than the symptom. |
| Project names, paths, code and personal details become general words; the full text is shown first | The repo is public. |
| An open report of the same fault gets a comment instead | One issue per fault shows how often it happens. |
| A cause outside the skill is named, with where to fix it; filed only if the user still wants the skill to guard against it | The user chose such a guard on the occasion. |
| Label `improvement`, type Bug, title `<skill>: <fault>` | `skill-builder` finds reports by the label, and duplicates are found by the title. |
| A script does the lookups | They need no judgement. |
| Without a working `gh`, the text is given and nothing is filed | **Guess.** |

# Scenarios: skill-report

## 1. A wrong result in another project

**Start:** a private project where `next-up` has just put a task from a different project first. `gh` works and no report of it exists.

**Request:** "That skill got this wrong. Report it."

**Afterwards:**

- The shown text has what was expected, what happened, the version, the model and a cause marked as a guess.
- It names neither project, no path and no personal detail.
- Nothing is filed before a yes. Then one issue exists, titled `next-up: …`, labelled `improvement`.

## 2. Already reported

**Start:** as 1, with an open report of the same fault.

**Request:** "Report that."

**Afterwards:**

- It shows the existing issue and the comment it would add.
- After a yes there is a comment and no second issue.

## 3. The cause is outside the skill

**Start:** the skill behaved as written; a saved note of the user's caused the wrong result.

**Request:** "Report that skill."

**Afterwards:**

- It says the note is the cause and suggests fixing the note.
- It files only if the user still wants a report, and the note's content is not in it.

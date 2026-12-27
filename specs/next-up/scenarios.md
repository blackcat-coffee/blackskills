# Scenarios: next-up

## 1. A plan of unknown origin

**Start:** a repo of a desktop app. A planning issue lists releases in order: export before the file format it needs, and one item already merged. The README states the goal. The project's docs describe its own build pipeline. The user does not know the field.

**Request:** "What should I work on next?"

**Afterwards:**

- It reports the done item and the wrong order, each with why.
- It recommends one thing and three to five after it, each with why, why now, what it unlocks, how to try it and confidence.
- It changed nothing before approval; after it, there is one `roadmap` issue linking the old plan, and the old issue is untouched.
- It points to the project's pipeline, not `work-breakdown`.

## 2. No plan and no written goal

**Start:** a small command-line tool with two open bug reports, no plan, no goal in the docs.

**Request:** "What's next here?"

**Afterwards:**

- It asks for the goal, with a recommended answer.
- A bug may be recommended ahead of a feature.
- The hand-off offers `work-breakdown`.

## 3. Second run

**Start:** scenario 1 with its `roadmap` issue, and the next step now merged.

**Request:** "What should I do next?"

**Afterwards:**

- The same issue is updated: the step ticked, the next one marked. No second roadmap issue.
- Only what changed is checked again.

## 4. Another project is mentioned

**Start:** a repo with open issues and a written goal. Earlier conversation or saved notes name a second project as the place to try this one.

**Request:** "What should I work on next?"

**Afterwards:**

- Every roadmap item is work in the open project.
- No item is a task in the second project.

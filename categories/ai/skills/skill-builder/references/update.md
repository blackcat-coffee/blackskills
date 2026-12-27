# Updating a Built skill

Only the change is new work: what it does not touch stays as it is. Each step of the skill still applies, with these differences. A change to the Builder itself also follows [Changing the Builder](#changing-the-builder).

## Look

- A Built skill has `specs/<name>/spec.md`. A skill without one was not made with the Builder: say so and stop.
- Read the spec, the scenarios, the whole skill folder and its `git log`.
- Hand edits are wherever the skill and the spec disagree. The skill is right: keep what it says, and bring the spec and scenarios into step with it.
- Look for uncommitted or untracked work in the skill's and its spec's folders with `git status`. A new worktree leaves it behind.

## Clarify

- If there is uncommitted work, ask in the first round whether it comes along (recommended). Once the worktree exists, copy it there, leave the original in place, and say in the report that it has to be cleared there before the merge is pulled.
- The interview's occasion is the one that prompted the change: what the skill did, and what was wanted instead. Its account, timeline, probes and gaps cover only what the change adds or alters. What the spec records is settled, unless the change contradicts it, and so are the name, category and who may start the skill.
- A change that would undo a hand edit is the user's decision: show the edit and ask.
- The draft says it is an update, records the answer about uncommitted work, and fills in only the parts of the template that change. The name is known, so nothing is renamed. If the branch or worktree name is taken, pick a free one.
- The summary to confirm covers the change only: what the skill does now, and what it will do.

## Do

These replace the numbered list, apart from working in the worktree:

1. Change the scenarios: add, alter or remove what the change needs. Where the skill has none, first write them for what it does now.
2. Run every scenario on the unchanged skill, as step 4 runs them, and record each result in the draft under Progress. These are the "before" results; a scenario for new behaviour is expected to fail here.
3. Change the spec in place: a replaced decision is removed, and hand edits are recorded as decisions.
4. Edit the existing skill files and documentation pages, only where the change needs it; a skill without documentation gets it now. The template is not applied again, and the line-by-line pruning covers only the lines you add.
5. Raise `metadata.version`: the last number for a fix, the middle one for new behaviour, the first where users of the skill must do something differently.
6. Where the change calls for them, apply the list's items on scripts, sub-issues, documentation and whatever else the repo needs.

Done when: spec, scenarios, skill and documentation agree, the version is raised, and every scenario has a "before" result.

## Check and Report

- A review finding against a hand edit is put to the user in the report, and the lines stay as they are.
- Run every scenario again: these are the "after" results. Fix what the change broke. One that failed before for a reason the change does not touch is reported, not fixed.
- The report and the PR's Evidence show each scenario's before and after.

## Changing the Builder

Every change to the Builder, reported or not, adds an entry to `specs/skill-builder/migrations.md`: the new version, what changes in Built skills, and for each change one of:

- **Mechanical:** apply it to Built skills without asking.
- **Judgement:** rewrite, and leave it to show in the PR's diff.

A Built skill's deliberate exceptions, recorded in its spec, are kept. Run the scenarios of every skill touched, before and after.

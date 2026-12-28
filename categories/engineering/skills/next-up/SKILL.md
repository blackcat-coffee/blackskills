---
name: next-up
description: "Says what to work on next in an open project, in what order and why, and keeps that plan in one GitHub issue. Use when the user asks what to build, fix or do next in a project, or wants its roadmap or existing plan ordered or checked."
metadata:
  version: "1.1.0"
---

# Next up

## Goal

The next thing to do in this project and what follows it, with reasons someone new to the field can follow, saved where the next session finds it.

## Steps

### 1. Look

- The saved plan: `gh issue list --label roadmap --state open --json number,title,body`.
- Any other plan: planning issues, milestones, roadmap files.
- The project's goal, its instructions and how it builds things.
- The code, tests, recent history, open and closed issues and pull requests.
- The kind of project (app, library, tool, course, documents), which decides what "usable" and "try it" mean.

With a saved plan, check again only what changed since its `Checked against` line: `git log <commit>..HEAD`, and the issues and pull requests updated since that date. That limit is for the plan: read every open issue that is not on it, however old (sub-issues of a listed item are on it).

Done when: you can say what exists, what is planned and what the goal is, or which of these is not written down.

### 2. Clarify

First validate any plan, by the code and issues rather than by its own claims:

- done or out of date
- ordered before something it depends on
- no longer serving the goal
- something missing
- a claim nothing supports

Then ask only what you cannot find out, as in [grilling](references/mattpocock/grilling.md), such as a goal that is not written down. Each disagreement with an earlier decision is its own question: what was decided, what is wrong with it, what you would do instead.

Done when: the goal is known and every disagreement is decided. With no plan and a written goal, ask nothing.

### 3. Do

Order the work by, in turn: what other things depend on; what gives something usable soonest; what serves the goal. An item may be a feature, bug fix, cleanup, decision, research or prototype.

For what you claim about the field, such as what users expect or how comparable products do it, search and link the source.

An open bug or improvement that is not on the plan goes ahead of the next item when it breaks something in use, the next item depends on it, or both change the same files: make it an item, with that as its Why now, and move `(next)` to it. Name the others in one line as able to wait.

Show **one next thing** and the three to five after it. Show the full roadmap when asked, or when the order of everything is the open question. For each item, in plain words, with terms explained when first used:

```markdown
- [ ] **<item>** (next)
  - Why: <what it is for>
  - Why now: <why before the others>
  - Unlocks: <what you or later items can do after it>
  - Try it: <how you would check it yourself>
  - Confidence: <high, medium or low, and what would change it>
```

`(next)` marks one item only.

Done when: every item has all five lines and the user agrees with the order.

### 4. Check

Before saving:

- No item comes before something it depends on.
- Nothing listed is already done.
- Each item with an issue of its own links it.

Show the plan issue as it will be. After approval:

- `gh label create roadmap --force`
- A saved plan: `gh issue edit` that issue with the approved changes: tick what is done, move `(next)`, and add, remove or reorder items. Keep its decisions.
- Otherwise: `gh issue create --label roadmap`, titled `Roadmap: <project>`, with the goal, the items, a link to each older plan and the decisions carried over from them.

Either way the issue ends with `Checked against: <commit> on <date>`.

Read it back with `gh issue view`. Without a working `gh`, give the plan as text and say why.

Done when: the issue reads as approved, or you have said why there is none.

### 5. Report

The next thing and why, the issue link, then how to start: the project's own way of building if it has one written down, otherwise offer the `work-breakdown` skill.

Done when: the user has the next step and how to start it.

## Rules

- You decide with the user *what* and in what order; *how* it is built stays the project's.
- The roadmap holds only the open project's own work; a project mentioned as a place to try things is not an item.
- Change, close or create nothing on GitHub before the user approves it. Older plans stay as they are unless the user says otherwise.
- State as fact only what you checked; mark the rest as a guess.
- Outside a project, with nothing to build on yet, this is not the skill: that is `hatch`.

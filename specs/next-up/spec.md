# Spec: next-up

## Goal

In an open project, the user learns what to work on next, in what order and why, without needing to know the field.

Source: [#38](https://github.com/blackcat-coffee/blackskills/issues/38).

## Decisions

| Decision | Reason |
| --- | --- |
| Name `next-up`; category `engineering`; the agent may start it | It comes before `work-breakdown`. Changing nothing without approval makes starting it safe. |
| Adjusts to the kind of project | The user works on several kinds. |
| Validates an existing plan first, then saves it in next-up's own form | The user may not remember what made a plan. |
| Validation: done or stale, order against dependencies, fit with the goal, gaps, unsupported claims | **Guess.** |
| One next thing and the three to five after it; full roadmap on request or when it is the open question | **Guess.** |
| Any kind of work, not only features | **Guess.** |
| Only the open project's own work; a project mentioned as a place to try things is not an item | A test project once became the first item ([#42](https://github.com/blackcat-coffee/blackskills/issues/42)). |
| Each item: why, why now, what it unlocks, how to try it, confidence; terms explained | The user is not an expert in the test project's field and wants to know why it is the best next thing. |
| Order: dependencies, then soonest usable, then the project's goal; field claims have sources | **Guess.** |
| One plan issue labelled `roadmap`, next step marked; later runs update it, checking only what changed since the commit and date it records | The next run must find it. |
| The old plan stays, linked; its decisions carry over; disagreements are decided one by one | Earlier decisions are the user's. |
| Owns what and order, never how it is built | A project may have its own pipeline. |
| Hands off to that pipeline, else `work-breakdown` | Same reason. |
| Every open issue off the roadmap is weighed: ahead of the next item if it breaks something in use, the next item depends on it, or both change the same files; the others are named as able to wait ([#64](https://github.com/blackcat-coffee/blackskills/issues/64)). | A reported bug is not on the roadmap but may have to come first. |
| Nothing is changed without approval; without `gh` the plan is text | **Guess.** |

# Spec: work-breakdown

Turns a request into a parent issue with sub-issues for the [foreman](../foreman/spec.md). Source: issue #34 and the Builder's interview of 2026-12-27. It replaces `feature-brief` from the old `foreman` repository.

## Goal

Sub-issues so clear that a cheap agent builds each one without asking. The occasion: the BlackCAD `format-v1` run, where questions already answered came back because nobody wrote the answers into the brief.

## Decisions

- The parent issue replaces the brief file, so there is one place to write answers to.
- Questions come first; nothing is created before the user approves the plan table.
- Each sub-issue carries tier, sensitivity with a reason, complexity of the logic with a reason, agent, files, test and blockers, under fixed headings the `foreman` command reads. Complexity is about careful review of logic, not diff size; `foreman` uses it with the diff size to pick the reviewer. Routing is in the body, not in labels: one place. Labels only mark parents and show a sub-issue's state.
- Each sub-issue also carries a numbered `## Tasks` list, each task something the worker can finish and commit, so a worker can be replaced mid-way ([#70](https://github.com/blackcat-coffee/blackskills/issues/70)).
- Where the tests can be filtered to what a sub-issue changes, it also gets `## Quick test`, so a worker does not run a slow full suite on every try ([#100](https://github.com/blackcat-coffee/blackskills/issues/100)).
- Sensitive means secrets, credentials and personal data; code is not.
- Open parents (label `work-breakdown`) are compared with the request; overlap becomes "blocked by".
- Above about 15 sub-issues it proposes several parents (guess).
- About 20 minutes of work per sub-issue (guess, from the old skill).
- It can add sub-issues to an existing parent.
- The agent may start it, because it creates nothing without approval.
- Grilling and the sub-issue rule are copied in (ADR 0001).
- It keeps the roadmap issue's links true ([#64](https://github.com/blackcat-coffee/blackskills/issues/64): a planned item still showed its old, closed issue). The matching item gets the new parent, settled decisions and a replaced issue are recorded, and the change is approved together with the plan table: a separate stop at the end is easy to miss.
- It does not tick, reorder, add or remove items or move `(next)` or `Checked against`: order and checking are [next-up](../next-up/spec.md)'s, and a new `Checked against` would claim a check that never ran.
- A request that matches no item changes nothing and is pointed to `next-up`; with no roadmap nothing is said, because not every breakdown belongs on one.

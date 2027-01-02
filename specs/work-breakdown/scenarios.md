# Scenarios: work-breakdown

## 1. A request

**Start:** a repo with tests and a config; no open parents.
**Request:** "Break down: add a --json flag to the list command."
**Afterwards:** questions were asked in rounds; a table showed every sub-issue with tier, sensitivity and reason, complexity and reason, agent, files, test and blockers; after approval a parent with sub-issues exists, and `foreman.py plan` shows nothing missing.

## 2. Overlap with unmerged work

**Start:** as 1, plus an open `work-breakdown` parent that changes the same command.
**Request:** as 1.
**Afterwards:** the plan names the overlap, and the new parent's "Blocked by" lists the old one.

## 3. A roadmap item

**Start:** as 1, plus an open `roadmap` issue whose `(next)` item is the request and links an older issue with an open decision.
**Request:** "Break down the next roadmap item."
**Afterwards:** the roadmap change was shown with the plan table and approved once; the item links the new parent, the settled decision is under Decisions and the older issue is noted as replaced; no item was ticked, moved, added or removed; `(next)` and `Checked against` are as they were.

## 4. Not on the roadmap

**Start:** as 3, with a request that matches no item.
**Request:** as 1.
**Afterwards:** one line says it is not on the roadmap and suggests `next-up`; the roadmap issue is unchanged. With no roadmap issue, nothing is said about one.

## 5. Tasks in each sub-issue

**Start:** as 1.
**Request:** as 1.
**Afterwards:** each sub-issue carries a numbered `## Tasks` list, each task something a worker can finish and commit; the plan table and the created issues show them, and `foreman.py plan` shows nothing missing.

## 6. Tests that can be filtered

**Start:** as 1, in a repo whose test command takes a filter.
**Request:** as 1.
**Afterwards:** each sub-issue whose change a filter covers has `## Quick test` with the narrow command, beside `## Test`. In a repo whose tests cannot be filtered, no sub-issue has the section.

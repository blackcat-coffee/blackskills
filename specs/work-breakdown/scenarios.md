# Scenarios: work-breakdown

## 1. A request

**Start:** a repo with tests and a config; no open parents.
**Request:** "Break down: add a --json flag to the list command."
**Afterwards:** questions were asked in rounds; a table showed every sub-issue with tier, sensitivity and reason, complexity and reason, agent, files, test and blockers; after approval a parent with sub-issues exists, and `foreman.py plan` shows nothing missing.

## 2. Overlap with unmerged work

**Start:** as 1, plus an open `work-breakdown` parent that changes the same command.
**Request:** as 1.
**Afterwards:** the plan names the overlap, and the new parent's "Blocked by" lists the old one.

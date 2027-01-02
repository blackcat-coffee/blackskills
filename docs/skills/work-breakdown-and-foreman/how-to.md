<!-- nav -->
← [Work breakdown and foreman](README.md) · [Reference →](reference.md)

[Docs](../README.md) › [Work breakdown and foreman](README.md) › **How to use them**
<!-- /nav -->

# How to use them

You need a GitHub repository, a logged-in `gh`, Python 3.11 or newer, and at least one of OpenCode, Claude Code or Copilot CLI.

1. Install the `black-engineering` plugin, or link it, as [the library's front page](../../../README.md#install-as-a-claude-code-plugin) says.
2. Ask your agent to break the work down: `/black-engineering:work-breakdown add a --json flag to the list command`.
3. Answer its questions. The first time, it asks which of your agent CLIs it may use.
4. Read the plan table and approve it, or say what to change. It then creates the parent issue and sub-issues. If your request is on the project's [roadmap](../next-up/README.md), the same approval covers linking the new parent there.
5. Start a fresh session and run `/black-engineering:foreman <parent number>`.
6. Watch if you like: inside Herdr, one live pane opens by itself when a worker starts and shows every parent in this repository; a parent drops off when its pull request is merged. Outside Herdr, run the `status <parent> --watch` command it gives you.
7. Review and merge the PR yourself. Then tell `foreman` it is merged. It cleans up and, if you have a roadmap, runs `next-up` to tick the item off and propose the next one.

It stops and asks you when an issue cannot be done, a worker needs a file its issue does not list, a parent is blocked or a sensitive change needs a reviewer that keeps data.

## Build several features in one go

1. Break each one down first, so that each has its own parent issue.
2. In a fresh session, run `/black-engineering:foreman`, or name the parents: `/black-engineering:foreman 12 15`.
3. Check the list and order, answer the questions once, and leave it running. In Herdr, it opens one live pane and adds each parent to it as it starts.
4. Read the report: the order to merge the pull requests in, what was skipped and what waits for you.
5. After each merge, tell `foreman`. It cleans up, updates the next pull request where needed and runs `next-up` if you have a roadmap.

A feature that depends on an unmerged one is skipped. Run `foreman` again after that merge.

## After an interruption

To carry on after an interruption, run `foreman <parent number>` again.

<!-- nav -->
---

← [Work breakdown and foreman](README.md) · [Reference →](reference.md)

[Docs](../README.md) › [Work breakdown and foreman](README.md) › **How to use them**
<!-- /nav -->

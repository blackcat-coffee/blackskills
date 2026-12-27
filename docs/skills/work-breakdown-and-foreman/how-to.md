<!-- nav -->
← [Work breakdown and foreman](README.md) · [Reference →](reference.md)

[Docs](../README.md) › [Work breakdown and foreman](README.md) › **How to use them**
<!-- /nav -->

# How to use them

You need a GitHub repository, a logged-in `gh`, Python 3.11 or newer, and at least one of OpenCode, Claude Code or Copilot CLI.

1. Install the `black-engineering` plugin, or link it, as [the library's front page](../../../README.md#install-as-a-claude-code-plugin) says.
2. Ask your agent to break the work down: `/black-engineering:work-breakdown add a --json flag to the list command`.
3. Answer its questions. The first time, it asks which of your agent CLIs it may use.
4. Read the plan table and approve it, or say what to change. It then creates the parent issue and sub-issues.
5. Start a fresh session and run `/black-engineering:foreman <parent number>`.
6. Watch if you like: run the `status --watch` command it gives you, or accept the Herdr pane.
7. Review and merge the PR yourself. Then tell `foreman` it is merged, and it cleans up.

It stops and asks you when an issue cannot be done, a parent is blocked or a sensitive change needs a reviewer that keeps data.

To carry on after an interruption, run `foreman <parent number>` again.

<!-- nav -->
---

← [Work breakdown and foreman](README.md) · [Reference →](reference.md)

[Docs](../README.md) › [Work breakdown and foreman](README.md) › **How to use them**
<!-- /nav -->

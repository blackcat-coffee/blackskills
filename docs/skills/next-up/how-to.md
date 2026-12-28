<!-- nav -->
← [Next up](README.md) · [Skill report →](../skill-report/README.md)

[Docs](../README.md) › [Next up](README.md) › **How to find the next step**
<!-- /nav -->

# How to find the next step

You need the `black-engineering` plugin [installed or linked](../../../README.md#install-as-a-claude-code-plugin), a project with a GitHub repository and a logged-in `gh`.

1. In your project, ask: `What should I work on next?`
2. If you have a plan, it first shows what is done, out of order or missing. Decide each disagreement.
3. It asks only what it can't find out, such as the goal if none is written down.
4. Read the proposed order. Each item looks something like this example:

   ```text
   - [ ] **Save files** (next)
     - Why: your work has to survive closing the app.
     - Why now: export reads the saved file, so it comes after.
     - Unlocks: export, undo across sessions.
     - Try it: make something, save, reopen.
     - Confidence: high.
   ```

5. Approve it, or say what to change. It then creates or updates the `roadmap` issue.
6. Start the next item the way your project builds things, or with `work-breakdown`.

After you finish a step, ask again. It ticks the step off and marks the next one.

It also looks at open issues that aren't on the roadmap. A bug or improvement goes first if it breaks something in use, the next item depends on it or both change the same files; the rest are named as able to wait.

<!-- nav -->
---

← [Next up](README.md) · [Skill report →](../skill-report/README.md)

[Docs](../README.md) › [Next up](README.md) › **How to find the next step**
<!-- /nav -->

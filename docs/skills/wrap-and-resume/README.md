<!-- nav -->
← [Build or change a skill](../skill-builder/how-to.md) · [Move your work to a fresh session →](how-to.md)

[Docs](../README.md) › **Wrap and resume**
<!-- /nav -->

# Wrap and resume

**In short:** `wrap` writes down where your work stands, and `resume` picks it up in a fresh session.

**Try it:** [move your work to a fresh session](how-to.md)

## The idea

A long session gets slower and costlier, because the agent re-reads all of it each time. A short written note, the handoff, lets you start clean without explaining everything again.

```mermaid
flowchart LR
    A["Long session"] -->|wrap| B["Handoff file"]
    B -->|clear, then resume| C["Fresh session"]
```

## When to use it

- The session has grown long and there is more to do.
- You want to stop now and carry on later.

In Claude Code you also get a suggestion to wrap when a session grows large. [Change when that happens](reference.md).

## Common mistakes

- **Clearing before wrapping.** There is then nothing to resume.
- **Treating an approval in a handoff as given.** Anything destructive or visible to others is asked again.

<!-- nav -->
---

← [Build or change a skill](../skill-builder/how-to.md) · [Move your work to a fresh session →](how-to.md)

[Docs](../README.md) › **Wrap and resume**
<!-- /nav -->

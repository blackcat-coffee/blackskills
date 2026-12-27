<!-- nav -->
← [blackskills](../README.md) · [Build or change a skill →](how-to.md)

[Docs](../README.md) › **Skill builder**
<!-- /nav -->

# Skill builder

**In short:** you say what you want a skill to do, answer a few questions, and get a tested skill in a pull request.

**Try it:** [build or change a skill](how-to.md)

## The idea

The builder looks up what it can, and asks you only what is yours to decide. Each question comes with a suggested answer and the reason for it.

```mermaid
flowchart LR
    A["You ask<br>for a skill"] --> B["Questions<br>in rounds"]
    B --> C["Summary<br>you say yes"]
    C --> D["Skill, tests<br>and documentation"]
    D --> E["Pull request<br>you decide to merge"]
```

## When to use it

- You do a task often and want the agent to do it your way.
- A skill did not do what you wanted. [Report it](../skill-report/README.md) if you're working somewhere else.
- You want to carry on with a skill you did not finish.

## What you get

- The skill itself.
- A short record of what was decided and why, with test situations.
- Pages like this one.
- A GitHub issue that follows the work, where the project has an issue tracker.

## Common mistakes

- **Describing the task only in general.** One real time you did it tells the builder far more.
- **Accepting a suggested account without reading it.** If it guessed wrong about what happened, the skill will be wrong too.
- **Asking for unrelated skills at once.** Skills are built together only when one needs the other.

<!-- nav -->
---

← [blackskills](../README.md) · [Build or change a skill →](how-to.md)

[Docs](../README.md) › **Skill builder**
<!-- /nav -->

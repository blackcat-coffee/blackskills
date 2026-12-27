<!-- nav -->
← [Reference](../hatch/reference.md) · [How to find the next step →](how-to.md)

[Docs](../README.md) › **Next up**
<!-- /nav -->

# Next up

`next-up` tells you what to work on next in a project, in what order and why, even if you don't know the field.

To try it, follow the [how-to](how-to.md).

## The idea

The agent reads your project, checks any plan you already have and proposes an order. You agree or push back, and it keeps the result in one GitHub issue.

```mermaid
flowchart LR
    P[Your project and any plan] --> V[Check the plan]
    V --> O[One next thing, then 3 to 5 more]
    O --> A{You agree?}
    A -- no --> O
    A -- yes --> I[Roadmap issue]
    I --> B[Build it your project's way]
```

Each item says why it matters, why now, what it unlocks, how you can try it and how sure the agent is.

## When to use it

- You don't know what to do next, or in what order.
- You have a plan you no longer trust or remember.
- You finished a step and want the next one.

It decides *what* comes next, not how you build it. With no project yet, use [hatch](../hatch/README.md).

## Common mistakes

- Agreeing to an order you don't understand. Ask it to explain.
- Editing the old plan by hand and expecting the roadmap issue to follow. Ask `next-up` again.

<!-- nav -->
---

← [Reference](../hatch/reference.md) · [How to find the next step →](how-to.md)

[Docs](../README.md) › **Next up**
<!-- /nav -->

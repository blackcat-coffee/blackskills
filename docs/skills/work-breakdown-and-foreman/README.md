<!-- nav -->
← [Wrap and resume settings](../wrap-and-resume/reference.md) · [How to use them →](how-to.md)

[Docs](../README.md) › **Work breakdown and foreman**
<!-- /nav -->

# Work breakdown and foreman

`work-breakdown` turns a request into GitHub issues; `foreman` has cheaper coding agents build them and opens one pull request per feature. It can work through several features in a row.

To try it, follow the [how-to](how-to.md). Settings, commands and limits are in the [reference](reference.md).

## The idea

Your main session plans and judges. **Workers**, cheaper agents, write the code, each on one small issue in its own git worktree.

```mermaid
flowchart LR
    R[Your request] --> B[work-breakdown]
    B --> I[Parent issue and sub-issues]
    I --> F[foreman]
    F --> W[Workers]
    W --> F
    F --> V[Review by a strong model]
    V --> P[One PR for you to merge]
```

## When to use it

- A feature that splits into pieces with a test each.
- You want to save your main model's usage and context.

Skip it for a one-line fix: the issues cost more than the change.

## Common mistakes

- A sub-issue without a test that runs on its own. `foreman` cannot check it.
- Sharing sensitive data: mark the sub-issue sensitive, so only models that keep nothing get it.
- Running `foreman` in the session where you broke the work down. A fresh session has more room.

<!-- nav -->
---

← [Wrap and resume settings](../wrap-and-resume/reference.md) · [How to use them →](how-to.md)

[Docs](../README.md) › **Work breakdown and foreman**
<!-- /nav -->

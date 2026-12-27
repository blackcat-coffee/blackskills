<!-- nav -->
← [Move your work to a fresh session](how-to.md) · [Work breakdown and foreman →](../work-breakdown-and-foreman/README.md)

[Docs](../README.md) › [Wrap and resume](README.md) › **Wrap and resume settings**
<!-- /nav -->

# Wrap and resume settings

| Setting | What it does | Values | Default |
|---|---|---|---|
| `BLACK_WRAP_AT` | How large a session gets before a wrap is suggested | a number of tokens | 200000 |

- The suggestion comes again after each further 50,000 tokens. It is only in Claude Code, and needs `python3`.
- Handoffs are saved in `.handoff/` in your project. A wrap deletes the earlier handoffs in that worktree; other files in `.handoff/` stay. Git ignores that folder.

<!-- nav -->
---

← [Move your work to a fresh session](how-to.md) · [Work breakdown and foreman →](../work-breakdown-and-foreman/README.md)

[Docs](../README.md) › [Wrap and resume](README.md) › **Wrap and resume settings**
<!-- /nav -->

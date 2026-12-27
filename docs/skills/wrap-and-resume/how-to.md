<!-- nav -->
← [Wrap and resume](README.md) · [Wrap and resume settings →](reference.md)

[Docs](../README.md) › [Wrap and resume](README.md) › **Move your work to a fresh session**
<!-- /nav -->

# Move your work to a fresh session

This example is a real run in a small project with one unfinished task in its README.

## 1. Wrap

Say what the next session should do. You can leave that out.

```text
/black-ai:wrap Next I want to do the TODO in README.md.
```

The reply names the file it wrote and what comes next:

```text
The handoff is saved to `…/.handoff/2026-12-24-205729.md`. It points the next
session at the README TODO: adding a `--shout` option to `greet.py` and
documenting it.
```

Wrap deletes the earlier handoffs in that worktree; other files in `.handoff/` stay.

## 2. Clear

```text
/clear
```

## 3. Resume

```text
/black-ai:resume
```

It finds the newest handoff itself and carries on:

```text
`greet.py` now has a `--shout` option, and `README.md` documents it in place of
the TODO.
[...]
The changes are uncommitted. Should I commit them?
```

<!-- nav -->
---

← [Wrap and resume](README.md) · [Wrap and resume settings →](reference.md)

[Docs](../README.md) › [Wrap and resume](README.md) › **Move your work to a fresh session**
<!-- /nav -->

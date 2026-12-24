# Spec: resume

Carry on from the latest handoff. Source: issue #3 and the Builder's interview of 2026-12-24. Its partner is [wrap](../wrap/spec.md).

## Goal

After clearing, the user types one command and the work carries on.

## Decisions

- Only the user starts it.
- It takes the newest handoff across all worktrees: the last one has the most relevant summary, and several unread ones are not realistic. So nothing marks a handoff as read.
- It says which handoff it loaded, where things stand and what is next, then carries on without asking.
- It stops for a question the handoff left for the user, or state that no longer matches (guess).
- An approval written in a handoff is not an approval for something destructive or outward-facing (guess).

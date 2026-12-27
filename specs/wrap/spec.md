# Spec: wrap

Save a handoff so that a fresh session can carry on. Source: issue #3 and the Builder's interview of 2026-12-24. Its partner is [resume](../resume/spec.md).

## Goal

The user moves work to a fresh session without copying a path or summary. The occasion: with Matt Pocock's `handoff` the file went to `/tmp`, the path was copied by hand, the clipboard got overwritten before the clear, and the path had to be dug out of the session output.

## Decisions

- The handoff goes to `.handoff/<date>-<time>.md` in the worktree the work was done in, so `resume` finds it by itself.
- Once the new file is checked, wrap deletes only its own older handoffs in that worktree. Other files in `.handoff/` and other worktrees are left alone. `resume` deletes nothing, so a resumed session that dies before the next wrap can still be resumed.
- `.handoff/` is excluded through git's local exclude file: nothing is committed and `.gitignore` is not touched.
- The agent may start it, but only suggests it and waits for a yes.
- Writing rules are borrowed from Matt Pocock's `handoff` (ADR 0001), without the temporary directory.
- It records context tokens (what the model holds now) and the session total (every reply's input and output added up, sub-agents included, so mostly re-reading). The window size is not in Claude Code's session record, so it says "unknown"; so does every figure in other agents. Nothing is estimated.
- Both skills are in `black-ai`, not `black-productivity` as #3 says: they improve AI efficiency.
- The suggestion is a Claude Code hook in the plugin (`categories/ai/hooks/`), silent below 200,000 tokens, speaking once and again after each further 50,000. An instruction line cannot do this: current models are not told their token use. Other agents come later.
- 200K is the user's choice (guess that it is right: of 84 sessions measured, one reached it). It replaces #3's three tiers, and ignores Haiku 5.5's higher price above 100K. `BLACK_WRAP_AT` changes it (guess).
- The hook reads the session record, because its input gives only the window size (tried). The record can be a reply behind, so nothing is suggested on a session's first turn. Tried with real `claude -p` sessions: `--plugin-dir` and a folder linked into `~/.claude/skills` both load the hook.

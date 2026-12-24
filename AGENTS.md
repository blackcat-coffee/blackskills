# blackskills

Instructions for any coding agent working in this repo (OpenCode, Copilot, Claude Code and others).

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues (`blackcat-coffee/blackskills`), managed with the `gh` CLI. Read `docs/agents/issue-tracker.md` before creating, reading or updating issues.

### Triage labels

The default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. Read `docs/agents/domain.md` before exploring the codebase.

## Worktrees

Always work in a git worktree under `.worktrees/`. The main checkout stays on `main`.

After merging a PR, remove its worktree and delete its branch, locally and on the remote, without asking. If there is uncommitted or unmerged work, stop and ask.

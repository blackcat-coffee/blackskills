# Does linking keep the `black-<category>:` prefix?

**Yes, in Claude Code, when the category folder itself is linked into `~/.claude/skills`.** Claude Code then loads it as a skills-directory plugin (`black-ai@skills-dir`). Linking single skill folders there would give unprefixed personal skills instead. Other agents have no prefix.

Tested 2026-12-24 with Claude Code 2.1.357 and OpenCode 2.6.7 (`deepseek-v4.1-flash-free`), using the placeholder skill `blackskills-hello`.

| Check | Result |
|---|---|
| Linked category in Claude Code | Skill listed and run as `black-ai:blackskills-hello` |
| Linked skill in OpenCode | Loaded and run as `blackskills-hello` |
| Both links present, OpenCode asked to list the skill | Listed once, from `~/.agents/skills` (the model's own report) |
| Edit, then a new session (both agents) | New text used, nothing reinstalled |
| Edit during an open interactive Claude Code session | **Old text**, also after `/clear`; new text after `/reload-plugins` |
| Plugin installed from a local marketplace | Run as `black-ai:blackskills-hello` |

The [skills docs](https://code.claude.com/docs/en/skills.md) say edits are picked up within a running session. That did not happen here through a linked plugin folder; an unlinked one was not compared.

## Installs from GitHub

Tested 2026-12-24 after the merge to `main`, with Claude Code 2.1.357 and GitHub Copilot CLI 1.0.129.

| Check | Result |
|---|---|
| Claude Code: add the marketplace, install `black-ai`, run | Run as `black-ai:blackskills-hello` |
| Copilot CLI: add the marketplace, install `black-ai` | Installed, 1 skill; listed as `blackskills-hello`, no prefix shown |
| Copilot CLI: skill linked into `~/.agents/skills` | Listed as `blackskills-hello` |
| Copilot CLI: run the skill | **Not tested**: monthly quota used up |

Not tested: Codex (not logged in).

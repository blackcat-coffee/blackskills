# blackskills

A library of [Agent Skills](https://agentskills.io), grouped into categories. Each category is one Claude Code plugin, named `black-<category>`.

| Category | Plugin | Skills |
|---|---|---|
| `ai` | `black-ai` | `skill-builder` (creates or updates a skill by interviewing you), `skill-report` (reports a skill that did the wrong thing), `wrap` and `resume` (carry work into a fresh session), `blackskills-hello` (placeholder that proves the install works) |
| `engineering` | `black-engineering` | `hatch` (finds something worth building and logs it as an issue), `next-up` (says what to do next in a project), `work-breakdown` (turns a request into GitHub issues) and `foreman` (runs cheaper coding agents on them; needs Python 3.11+, `gh` and at least one of OpenCode, Claude Code or Copilot CLI) |

Per agent, use **one** route for a category: a plugin install or the link, not both.

**[Read the documentation](docs/skills/README.md)** for what each skill does and how to use it.

## Install as a Claude Code plugin

```sh
claude plugin marketplace add blackcat-coffee/blackskills
claude plugin install black-ai@blackskills
claude plugin install black-engineering@blackskills
```

Skills run as `black-<category>:<name>`, for example `/black-ai:blackskills-hello`.

## Install as a GitHub Copilot CLI plugin

```sh
copilot plugin marketplace add blackcat-coffee/blackskills
copilot plugin install black-ai@blackskills
copilot plugin install black-engineering@blackskills
```

Copilot lists the skills without the prefix.

## Link for any agent, with live editing

Clone this repo, then run this from the clone (needs Python 3.8 or newer):

```sh
./scripts/link.py ai
./scripts/link.py engineering
```

It links:

- each skill into `~/.agents/skills/<name>`, which OpenCode, Codex and GitHub Copilot read, without a prefix
- the category folder into `~/.claude/skills/black-<category>`, which Claude Code loads as a plugin, so the prefix stays

Anything already at one of those paths is left alone and reported. If both skill folders are the same folder, only the skills are linked, so Claude Code shows them without the prefix. The links point into your clone, so do not move or delete it. To unlink, delete the links.

After editing a skill, nothing needs reinstalling: a new session reads the new text. In a Claude Code session that is already open, run `/reload-plugins`. After adding a skill, run the link command again.

## Carrying work into a fresh session

`/black-ai:wrap` saves a handoff in `.handoff/` in the worktree and deletes the older handoffs there. Clear the session and run `/black-ai:resume`, which loads the newest one. `.handoff/` is hidden from git.

In Claude Code, the plugin also suggests a wrap once the context passes 200K tokens, and again after each further 50K. Set `BLACK_WRAP_AT` to another number of tokens to change that. The hook needs `python3`. Other agents get no suggestion yet, and report the token figures as unknown.

## Adding a skill

Ask your agent for a new skill, or a change to one, which starts `skill-builder`. Its spec and test scenarios go in `specs/<name>/`, outside the plugin folders, so they are not installed.

By hand, put it in `categories/<category>/skills/<name>/SKILL.md`. Outside Claude Code there is no prefix, so a name may be used only once across all categories.

```sh
./scripts/check.py                      # names, front matter, links, credits, licences, template; reports token sizes
python3 -m unittest discover -s tests   # tests for the scripts
```

Inside Claude Code, OpenCode or Copilot CLI, the check also reports each skill's token size and its growth since `main`. The agent counts, with your own login, which sends the skill's text to its model and uses a little quota. Elsewhere, pass `--count claude`, `--count opencode` or `--count copilot`; `--count none` turns it off. OpenCode counts with `opencode/deepseek-v4.1-flash-free` unless `--model provider/model` names another, never with its own configured default; saved counts are kept per model. Copilot picks its model itself, so its saved counts are kept under its name alone; they can differ by a few tokens from run to run. Counting stops after 90 seconds or the first failure, showing `?` for what is left; when counting fails, the report shows the agent's reason in one line, and `--seconds` gives it longer.

A new category also needs `categories/<category>/.claude-plugin/plugin.json` and an entry in `.claude-plugin/marketplace.json`.

## Refreshing borrowed work

Work copied from others records its source and commit. This looks for newer versions upstream and opens a PR with them (needs `git` and a logged-in `gh`):

```sh
./scripts/refresh.py             # nothing newer means no PR
./scripts/refresh.py --dry-run   # only show what the PR would say
```

The PR is a draft when something needs a person: a change that clashes with local edits, a source that was removed, a changed upstream licence, or a failing check.

## Licence

[MIT](LICENSE)

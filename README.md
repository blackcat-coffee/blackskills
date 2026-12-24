# blackskills

A library of [Agent Skills](https://agentskills.io), grouped into categories. Each category is one Claude Code plugin, named `black-<category>`.

| Category | Plugin | Skills |
|---|---|---|
| `ai` | `black-ai` | `skill-builder` (creates or updates a skill by interviewing you), `blackskills-hello` (placeholder that proves the install works) |

Per agent, use **one** route for a category: a plugin install or the link, not both.

## Install as a Claude Code plugin

```sh
claude plugin marketplace add blackcat-coffee/blackskills
claude plugin install black-ai@blackskills
```

Skills run as `black-<category>:<name>`, for example `/black-ai:blackskills-hello`.

## Install as a GitHub Copilot CLI plugin

```sh
copilot plugin marketplace add blackcat-coffee/blackskills
copilot plugin install black-ai@blackskills
```

Copilot lists the skills without the prefix.

## Link for any agent, with live editing

Clone this repo, then run this from the clone (needs Python 3.8 or newer):

```sh
./scripts/link.py ai
```

It links:

- each skill into `~/.agents/skills/<name>`, which OpenCode, Codex and GitHub Copilot read, without a prefix
- the category folder into `~/.claude/skills/black-<category>`, which Claude Code loads as a plugin, so the prefix stays

Anything already at one of those paths is left alone and reported. If both skill folders are the same folder, only the skills are linked, so Claude Code shows them without the prefix. The links point into your clone, so do not move or delete it. To unlink, delete the links.

After editing a skill, nothing needs reinstalling: a new session reads the new text. In a Claude Code session that is already open, run `/reload-plugins`. After adding a skill, run the link command again.

## Adding a skill

Ask your agent for a new skill, or a change to one, which starts `skill-builder`. Its spec and test scenarios go in `specs/<name>/`, outside the plugin folders, so they are not installed.

By hand, put it in `categories/<category>/skills/<name>/SKILL.md`. Outside Claude Code there is no prefix, so a name may be used only once across all categories.

```sh
./scripts/check.py                      # names, front matter, links, credits, licences, template; reports token sizes
python3 -m unittest discover -s tests   # tests for the scripts
```

Inside Claude Code or OpenCode, the check also reports each skill's token size and its growth since `main`. The agent counts, with your own login, which sends the skill's text to its model and uses a little quota. Elsewhere, pass `--count claude` or `--count opencode`; `--count none` turns it off. Counting stops after 90 seconds or the first failure, showing `?` for what is left; `--seconds` gives it longer.

A new category also needs `categories/<category>/.claude-plugin/plugin.json` and an entry in `.claude-plugin/marketplace.json`.

## Licence

[MIT](LICENSE)

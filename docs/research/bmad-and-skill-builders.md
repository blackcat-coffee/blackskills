# BMad, skill builders, distribution and regeneration

Researched 2026-12-24. Primary sources only. "**Unverified**" marks claims not confirmed in a source; "**Inference**" marks my own reading.

Short source names (repos cloned at these commits):

- `BMAD/` = https://github.com/bmad-code-org/BMAD-METHOD/blob/2047f07/
- `ANT/` = https://github.com/anthropics/skills/blob/719bc4d/skills/skill-creator/
- `SKILLS/` = https://github.com/vercel-labs/skills/blob/cf40f6e/
- `MP/` = https://github.com/mattpocock/skills (read locally: plugin cache `mattpocock-skills/1.3.1/`)
- `CC/` = https://code.claude.com/docs/en/

## 1. BMad Method (v7.3.0) and its builder

**The big change:** BMad Builder is archived. v7 replaces it with **Toolsmith**: the `bmad-toolsmith` agent ("Smithy") plus `bmad-eval`. Builder's last release, v2.2.2, is what the v6 installer still installs ([bmad-builder README](https://github.com/bmad-code-org/bmad-builder)). v7.3.0 is dated 2026-12-22 in `BMAD/CHANGELOG.md` and 2026-12-23 on the [release](https://github.com/bmad-code-org/BMAD-METHOD/releases/tag/v7.3.0). v7 also cut most v6 skills into a few agents ([upgrade guide](https://github.com/bmad-code-org/BMAD-METHOD/blob/2047f07/docs/start/upgrade-from-v6.md)), so BMad experience from v6 is partly out of date.

### Create, edit, validate
- One skill with routes: `BUILD, SCAFFOLD, LOGS, EDIT, CONVERT, REVIEW, CUT, PACKAGE, VALIDATE, MIGRATE, EVAL` (`BMAD/skills/toolsmith/bmad-toolsmith/SKILL.md`).
- Build: discovery (1-2 questions at a time), confirmed plan, write, deterministic validators plus a craft check, hand-off with optional review or eval. There is a coached path and a fast path (`BMAD/docs/toolsmith/toolsmith.md`).
- `LOGS` proposes skills from session logs: the requests and corrections you keep repeating (same file).
- All output is judged against one rules file, `canon.md` (purpose test, completion criteria, progressive disclosure) (`BMAD/skills/toolsmith/bmad-toolsmith/canon.md`).
- `EDIT` changes one agreed thing; `CUT` shortens prose with a token and rule check; `REVIEW` is read-only at low/medium/high depth; `VALIDATE` is pass/fail (`BMAD/docs/toolsmith/modes.md`).
- `bmad-eval` modes: baseline, variant, customisation, quality, trigger, matrix (all installed skills competing). Uses cross-model judges, blind position-swapped A/B, and calibration against human labels. Runs turn permission prompts off and are not sandboxed (`BMAD/docs/toolsmith/bmad-eval.md`).
- v6 builder (for comparison): Build/Edit/Analyze intents, `--headless`, and a per-skill `.memlog.md` recording build decisions for resuming ([v2.2.2 workflow-builder](https://github.com/bmad-code-org/bmad-builder/blob/v2.2.2/skills/bmad-workflow-builder/SKILL.md)).

### Upgrade and migrate
- A module is skills plus `bmod.toml` (SemVer `version`, `update_source`). `bmad` checks for newer releases (cached 24h); tag-pinned installs stay pinned (`BMAD/docs/customize/add-modules.md`).
- `retired.toml` records renames and removals; setup offers deletion and moves override files. `migration-<n>.toml` holds `detect`, a prose `guide` and a `checklist`, run in order by `bmad migrate` (`BMAD/docs/reference/module-files.md`).
- `MIGRATE` converts old-format modules: plan table, approval, staged copy, validation (`BMAD/docs/toolsmith/migrate-an-old-module.md`).
- **Gap:** I found no mode that records which `canon.md` version built a skill, or that re-applies new rules to all built skills. Searched Toolsmith's `.md/.py/.toml` files. The nearest is running `REVIEW` or `EDIT` per skill or module.

### Third-party install
- `npx bmad-method` (wraps the Skills CLI), `npx skills add owner/repo/path --skill '*'`, or plugin marketplace `bmad-code-org/bmad-plugins`; then `bmad setup`. Needs `uv`; the npx routes also need Node 22+ (`BMAD/docs/start/install-bmad.md`).
- A repo can hold several modules in `skills/<code>/`, each installable alone (`BMAD/docs/toolsmith/distribute-your-module.md`).

### Customisation that survives updates
- Skills ship defaults in `customize.toml`. Users never edit installed files; sparse overrides live in `_bmad/custom/<skill>.toml` (team, committed) and `.user.toml` (personal, gitignored). Cross-skill rules go in `rules.toml` (`BMAD/docs/customize/customize-bmad.md`).
- `bmad-customize` writes the override conversationally and verifies the merge. Setup flags overrides that no longer fit (`custom_incompatible`, `custom_unused`) (`BMAD/skills/core-tools/bmad/references/setup.md`).

### Thorough and good for learning
- Docs explain the reasoning behind defaults (`BMAD/docs/start/why-bmad-works-this-way.md`).
- Covers the whole lifecycle with named roles: clarify, plan, build/verify, learn (`BMAD/docs/start/how-bmad-works.md`).
- Work is traceable: ticket as spec, result files showing checks per criterion, `NOT VERIFIED` for unrun checks ([v7.3.0 notes](https://github.com/bmad-code-org/BMAD-METHOD/releases/tag/v7.3.0)).

### What makes you babysit it
v7 has already reduced this: plain-English agents instead of menus, a `bmad` router, `auto` mode (upgrade guide; `BMAD/docs/build/autonomous-development-loops.md`). The remaining stops:
- Toolsmith agrees a plan before writing, asks before behaviour-changing fixes, offers review/eval at hand-off, and confirms coverage and run settings before evals (`discover.md`, `ship.md`, `bmad-eval.md`). `CUT` and `MIGRATE` each wait for approval and leave the commit or re-setup to you.
- Only the human marks a story `done`; story breakdowns need approval (`why-bmad-works-this-way.md`).
- Planning is split across personas and fresh chats per build session (same file). **Inference:** the human is the router and context carrier between them.
- Setup is a separate step after install and after module migration (which re-asks the module's questions).
- v6 specifically: agent menus with two-letter codes (upgrade guide).

## 2. Anthropic skill-creator
Source: `ANT/SKILL.md`.
- Loop: capture intent (mine the current conversation first), draft, 2-3 realistic prompts, run **with-skill and baseline** subagents in parallel (baseline for an edit = snapshot of the old version), grade assertions, benchmark pass rate/time/tokens, human reviews in an HTML viewer, revise, repeat.
- Improvement advice: generalise rather than overfit, keep it lean, explain why instead of MUSTs, turn scripts that every run re-writes into `scripts/`.
- Optional blind A/B comparison (`ANT/agents/comparator.md`).
- **Description optimisation:** about 20 should/should-not-trigger queries with near-misses, user reviews them, 60/40 train/test split, 3 runs per query, up to 5 iterations, winner picked on test score (`ANT/scripts/run_loop.py`). Needs `claude -p`, so it is Claude-specific.
- It has no notion of a builder version or bulk update.
- Claude Code also ships `claude plugin eval` for plugin eval suites ([manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)); not studied further.

## 3. Matt Pocock: writing-for-agents and releases
Writing rules (`MP/skills/productivity/writing-for-agents/SKILL.md`, `SKILL-MECHANICS.md`):
- Aim for the same **process** each run. A description is a "context pointer": one trigger per branch, leading word first.
- Two budgets: context load (always-loaded text) and cognitive load (what the human must remember).
- Information ladder with progressive disclosure; every step ends on a checkable, exhaustive completion criterion.
- Use pretrained "leading words", phrase positively, keep one source of truth, delete no-op sentences.
- User-invoked (`disable-model-invocation: true`) versus model-invoked; a router skill when user-invoked ones multiply.
- `retro` suggests environment improvements after a session (`MP/skills/engineering/retro/SKILL.md`): a ready pattern for feeding builder improvements.

Release practice:
- Changesets per change; CI opens a "version skills" PR and tags; a script syncs `package.json` version into `plugin.json` (`MP/.github/workflows/release.yml`, `scripts/sync-plugin-version.mjs`).
- Only promoted bucket folders ship, listed one by one in `plugin.json` `skills`; `in-progress/` and `deprecated/` stay out (`MP/CLAUDE.md`).
- Listed in the official Claude marketplace, which pins a commit SHA, so releases arrive when the pin moves (`MP/.agents/adr/0002-ship-as-a-claude-code-plugin.md`). The same ADR reports Codex and Copilot reading the Claude manifests (their claim; **unverified** by me).
- Cross-harness: `agents/openai.yaml` per skill for Codex (`MP/.agents/invocation.md`). Removals and renames are explained in the changelog, with manual `git mv` steps for users (`MP/CHANGELOG.md`).

## 4. Distribution

| | Claude Code marketplace | Agent Skills standard | `npx skills` (skills.sh) |
|---|---|---|---|
| Unit | plugin (many per repo) | skill folder | skill folder |
| Reach | Claude Code (others: see §3) | any conforming client | many agents ([list](https://github.com/vercel-labs/skills/blob/cf40f6e/docs/agents.md)) |
| Version | `version`, else commit SHA | only free-form `metadata` | content hash + commit in lock file |
| Update | manual, or auto if enabled | none defined | `check` / `update` |

**Marketplace** ([create](https://code.claude.com/docs/en/plugin-marketplaces), [host](https://code.claude.com/docs/en/plugins/host-marketplace), [loading](https://code.claude.com/docs/en/plugins/loading)):
- One `.claude-plugin/marketplace.json` lists any number of plugins, each with a relative `source` such as `./plugins/x`.
- Version resolves from `plugin.json`, then the marketplace entry, then the commit SHA. A set `version` that is not bumped means users get nothing new.
- Auto-update is **off by default** for third-party marketplaces.
- Installed plugins are copied to a cache: files outside the plugin folder are not available (symlinks within the marketplace are dereferenced).
- `renames` map migrates renamed or removed plugins; release channels are two marketplaces pointing at two refs.
- `${CLAUDE_PLUGIN_DATA}` survives updates; `userConfig` stores per-user settings ([manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)).

**Standard** ([specification](https://github.com/agentskills/agentskills/blob/83021e2/docs/specification.mdx)): required `name` (matches folder) and `description`; optional `license`, `compatibility`, `metadata`, `allowed-tools`. `SKILL.md` under 500 lines recommended. No versioning, dependency or update mechanism in the spec. `skills-ref validate` checks frontmatter.

**Skills CLI** ([commands](https://github.com/vercel-labs/skills/blob/cf40f6e/docs/commands.md), `SKILLS/README.md`):
- `add` installs from git; symlink by default; `skills-lock.json` stores hash and commit for project skills; `#ref` pins.
- `check` reports outdated, missing and locally modified; `update` advances; `--discover` picks up new skills, `--prune` removes deleted unchanged ones.
- Also reads skills declared in Claude marketplace/plugin manifests (`SKILLS/docs/creating-skills.md`).
- Whether `update` overwrites local edits: **unverified** (the docs only say they are detected and reported). Treat installed copies as read-only.

## 5. Regenerating skills when the builder's rules change
- No surveyed skill tool does this end to end (limited to the sources above; not an ecosystem-wide search).
- **Copier**: stores answers and template version, regenerates, diffs, re-applies your changes, runs pre/post migrations, leaves conflict markers ([updating](https://copier.readthedocs.io/en/stable/updating/)).
- **cruft**: `.cruft.json` records template commit, variables and skip list; `check` fails CI on drift; `update` shows the diff first ([docs](https://cruft.github.io/cruft/)).
- **BMad**: ordered migration files with detect, guide and checklist, suited to changes an agent performs rather than a script (§1).
- The catch for skills: generation is not deterministic, so "regenerate and three-way merge" yields noisy diffs (**inference**). Apply rule changes as targeted edits and verify behaviour with evals.

## Recommendations

### "Improve the builder, then update all built skills"
1. **Record provenance.** Each built skill gets `metadata: { builder: "blackskills", builder-version: "3" }` (strings, spec-compliant).
2. **Keep the intent separate from the output**, outside the shipped folder: `specs/<skill>.md` (purpose, triggers, decisions, constraints, hand edits worth keeping) and `evals/<skill>/`. This is the Copier answers file.
3. **One rules file plus a rule changelog.** Each builder version adds `migrations/<n>.md`: detect, instruction, checklist, and type `mechanical` (script) or `judgement` (agent).
4. **Test the builder first.** Rebuild two or three golden specs and compare before touching real skills.
5. **One `update-skills` command:** list skills behind the current version; on a branch, run the pending migrations in order as targeted edits (one subagent per skill, fresh context); validate; run evals old versus new; bump the stamp only when checks pass.
6. **Ask once, at the end:** a table of skill, changes, eval result, then one "yes" to merge. Failures stay on the old version and are listed with the reason. One commit per skill makes reverting easy.
7. **Protect hand edits.** Git history shows edits since the last build; fold them into the spec before migrating. Full regeneration only on request, shown as a diff.
8. **Improvement intake:** when a skill misbehaves, first add an eval case, then decide: fix the spec (this skill) or the rules (builder, then run step 5).
9. **Release:** changesets-style notes and CI that keeps versions in sync. One repo, one marketplace, a plugin per category (core, second-brain, ...), self-contained plugin folders, and a `renames` map from the first rename. Document `npx skills add` for other agents and tell Claude users to turn on auto-update.

### From BMad
**Take:** one builder with routes (build, edit, review, validate, migrate); a short canon that build and review share; deterministic validators before model judgement; `retired`/rename records and ordered migrations; overrides outside installed files; baseline, variant and trigger-matrix evals; log mining for new skills; docs that explain why.

**Avoid:** a separate `setup` step and its own runtime (`_bmad/`, `uv`, TOML layering) before a skill works; personas the user has to pick between; confirmations at each stage (approve once, and default to the fast path); unsandboxed eval runs with permissions off; layered per-skill customisation before anyone asks for it (start with one optional project preferences file); breaking restructures without aliases.

**For learning:** keep BMad's completeness as optional documentation (a "why" page per skill or category), outside the agent's context.

### Open decisions
- Explicit `version` (controlled releases, must bump) or none (every commit ships). I recommend explicit, automated in CI.
- Where eval runs execute and which judge model to use; description optimisation as shipped by Anthropic needs `claude -p`.

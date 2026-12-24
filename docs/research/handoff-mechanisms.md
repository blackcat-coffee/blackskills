# Handoff mechanisms: "yes" and carry on in a fresh context

Researched 2026-12-24 against Claude Code 2.1.357, OpenCode 2.6.7, Codex CLI 0.180.0, Copilot CLI 1.0.129, plus official docs. Gemini CLI from docs only.
Nothing here was run end to end. **Unverified** marks claims no source states outright. Sources are keys in [brackets], listed at the bottom.

## Bottom line

- A one-answer handoff is documented as possible through native code in **Claude Code** (a mod) and **OpenCode** (a TUI plugin), is plausible in **Copilot CLI** (experimental extension), and has a half-route in **Gemini CLI**.
- **Codex CLI** has no in-TUI route. It needs an external wrapper, or the user types `/clear` then "continue".
- **A shell hook alone can never do it** on any of the five: no documented hook output starts a new session, apart from Gemini's `clearContext`.
- **A skill (Markdown) alone can never do it.** It can write the handoff file and ask; something else must clear.
- The portable core is: handoff file in a known place + SessionStart hook that injects it. Native plugins then remove the manual `/clear`.

## Baseline: the existing skills

- `handoff` writes a summary to the OS temp dir; the user clears and points at it [MP].
- `claude-handoff` (in-progress) writes the summary, then runs `claude --bg -- "$(cat file)"`. Fresh context with no `/clear`, but the work moves to a background session the user opens via `claude agents` [MP][CC-help].

## Claude Code

**Read context usage**
- Status line stdin: `context_window.used_percentage`, `remaining_percentage`, `current_usage` [CC-status].
- Command hooks: `context_window` carries only `context_window_size`; usage is not listed [CC-hooks]. A hook would parse `transcript_path` (lags; format not a stable contract, **unverified**) or read a file the status line script wrote.
- Mods: `$.session.usage()` returns `context.tokens`, `window`, `percent` [CC-types].

**Clear / inject**
- `/clear` starts an empty conversation; aliases `/new`, `/reset`; it takes a name, not a prompt [CC-cmds].
- `SessionStart` fires with `source` = `startup|resume|clear|compact|fork`; `additionalContext` or plain stdout is injected [CC-hooks].
- `initialUserMessage` starts a turn only in `-p`, SDK, VS Code and cloud sessions, not the terminal TUI. So the user must still type something ("continue") [CC-hooks].
- Hooks have no controlling terminal and no documented "clear" output [CC-hooks].
- **Mods can do it** [CC-types]:
  - `$.session.load({})` swaps the conversation between turns; with no `id` it is a new session, "what /resume, /clear, /branch or a rewind does". Terminal only; rejects during a turn or dialog.
  - `$.prompt.submit({ text })` submits a prompt as a new turn.
  - `$.ui.ask(question, ["Yes","No"])` asks; rejects under `-p`.
  - `$.command.run` runs slash commands; whether it accepts `/clear` is **unverified**.
  - `turn.complete`, `session.compact` and `$.session.compact()` are hooks/calls a mod has.
- Mods ship inside plugins (`hooks/hooks.json` `modules`), installable from a GitHub marketplace [CC-mods].
- **Unverified:** that the mod's state survives the swap, so read the handoff from `$.store` or a file; that `session.load({})` fires `SessionStart(clear)`; public stability of the mods API.

**Compaction**
- Automatic and `/compact [instructions]`; `/autocompact <tokens>`, `--autocompact`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`, `DISABLE_AUTO_COMPACT` [CC-help][CC-cmds][CC-env].
- `PreCompact` can block, and its stdout adds summary instructions; `manual|auto` matchers [CC-hooks].

**Fresh context alternatives:** subagents have their own context window [CC-sub]; `--bg` sessions; `claude -p` loops [CC-help].

## OpenCode (v2)

- **Usage:** `session.usage.updated` event; experimental `GET /api/experimental/session/{id}/context/usage` [OC-api].
- **New session + inject:** server plugins get `ctx.session.create`, `.prompt`, `.compact`, `.context` and event subscription [OC-server]. TUI plugins get `context.client`, keymap/slash commands, dialogs and `context.ui.router.navigate({ type: "session", sessionID })` [OC-tui].
  - So: ask, create session, prompt it with the handoff, navigate to it. Every piece is documented; the combination is **unverified**.
  - A server plugin alone can create and prompt, but no documented way to move the user's TUI view.
- **Manual:** `/new` in the TUI [OC-cli].
- **Compaction:** `compaction.auto`, `buffer` (default 15%), `keep.tokens`, `background`; `POST .../compact` [OC-compact][OC-api].
- **Headless:** `opencode run`, HTTP API, `@opencode/client`, embeddable `@opencode/sdk` [OC-help][OC-sdk].
- v1 plugin examples found online will not match v2 (**unverified** how much carries over).

## Codex CLI

- **Usage:** `/status` for the user [CX-slash]. Documented common hook fields contain no token counts [CX-hooks]. App-server clients get `thread/tokenUsage/updated` with `modelContextWindow` [CX-app][CX-schema].
- **Clear:** `/clear` and `/new` are user-typed [CX-slash]. No hook output does it [CX-hooks].
- **Inject:** `SessionStart` with `source` = `startup|resume|clear|compact|fork`; stdout or `additionalContext` is added (default limit ~2,500 tokens, larger is saved to a file) [CX-hooks]. Non-managed hooks must be trusted via `/hooks`, and again after every change [CX-hooks].
- `codex queue --thread X --message Y` queues into an **existing** session, so it cannot create a fresh one [CX-help].
- **Plugins:** can bundle hooks [CX-hooks]; no documented UI/session-control API.
- **Compaction:** `/compact`; `model_auto_compact_token_limit`, `model_post_turn_compact_threshold_percent`, `compact_prompt` [CX-config]; `PreCompact`/`PostCompact` hooks [CX-hooks].
- **Programmatic (own client, not the user's TUI):** app-server `thread/start` with `sessionStartSource: "clear"`, `thread/compact/start`, `thread/inject_items` [CX-app][CX-schema]; `codex exec` [CX-help].

## GitHub Copilot CLI

- **Usage:** `/context` [CP-help]; SDK event `session.usage_info` (`currentTokens`, `tokenLimit`) [CP-sdk]. A custom `statusLine` gets session JSON [CP-help]; its context fields are **unverified**.
- **Clear:** `/clear [PROMPT]` and `/new [PROMPT]` start a new conversation, optionally with a first prompt [CP-ref]. So one line, `/clear continue from <file>`, already works by hand.
- **Inject:** `sessionStart` with `source` = `startup|resume|new` returns `additionalContext`; "prompt" hooks auto-submit text in new interactive sessions [CP-hooks]. That `/clear` yields `source: new` and fires prompt hooks is **unverified**.
- **Extensions (experimental)** join the foreground session, reload on `/clear`, and offer `session.ui.confirm` and `rpc.commands.enqueue("/…")` [CP-sdk][CP-ref]. Enqueuing `/clear <prompt>` would be the one-yes route: **unverified**, test first. Each extension needs user approval to launch [CP-ref].
- **Compaction:** automatic in background at about 80%, pauses at about 95%; `/compact [focus]`; `preCompact` hook is notify-only [CP-ctx][CP-hooks]. SDK exposes `backgroundCompactionThreshold`, `bufferExhaustionThreshold` [CP-sdk].
- Also reads `.claude/settings.json` hooks [CP-help].

## Gemini CLI (brief)

- `AfterAgent` hook output `hookSpecificOutput.clearContext: true` clears model memory; `decision: "deny"` + `reason` sends the reason as a new prompt [GM]. Combining both to restart from a handoff is **unverified**.
- `SessionStart` `source` = `startup|resume|clear` with `additionalContext`; `PreCompress` is observe-only [GM]. Not installed here.

## External wrappers

- **Multiplexer keys:** a script types `/clear` then "continue" (`tmux send-keys` [TMUX]; Herdr also controls panes). Works with any TUI. Fragile: needs the multiplexer, idle detection, and no open dialog or half-typed draft. A hook can launch it detached and wait for idle (**unverified**).
- **Headless loop:** a script runs `claude -p` / `codex exec` / `opencode run` / `copilot -p` per task, reading the handoff file [CC-help][CX-help][OC-help][CP-help]. Reliable and portable in shape, but the user leaves the normal TUI and permissions must be set up front. Copilot prompt hooks do not fire under `-p` [CP-hooks].

## Designs

| Design | User effort | Portability | Reliability |
|---|---|---|---|
| 1. Native plugin per agent | one "yes" | per-agent code; CC, OC; CP unverified; no Codex | good in CC/OC on paper; new APIs |
| 2. Handoff file + SessionStart hook | `/clear`, then "continue" | CC, Codex, CP, Gemini; OC needs a plugin | high |
| 3. Multiplexer wrapper | one "yes" | any TUI, multiplexer required | low to medium |
| 4. Headless/orchestrator script | "yes" or nothing | all, one adapter each | high, but not the TUI |
| 5. Orchestrate with subagents | nothing | all major agents (**unverified** beyond CC) | high; delays the problem, is not a handoff |
| 6. Compaction with custom instructions | nothing | all | high, but lossy and not fresh |

By user effort: 5 = 6, then 4, 1, 3, 2. By portability: 6, 2, 4, 5, 3, 1. By reliability: 6, 2, 5, 4, 1, 3. Rankings are judgement, not measured.

### Recommendation

Ship in layers, sharing one handoff file format:

1. **Skill** (portable): write the handoff to a predictable per-project file outside version control, redacted, with a consumed marker; then ask. A fixed path beats temp: hooks can find it.
2. **SessionStart hook** (portable): if an unconsumed handoff exists and source is clear/new, inject it. Floor experience: `/clear`, "continue".
3. **Native upgrade**, Claude Code first: a mod that watches `usage().context.percent` on `turn.complete`, asks Yes/No, then `session.load({})` + `prompt.submit()`. Then OpenCode TUI plugin, then test the Copilot extension route.
4. Keep the current session when the answer is no, and never clear unless the file was written and is non-empty.

### Test before committing

1. CC: `session.load({})` then `prompt.submit` from a mod; does `SessionStart` fire (avoid double injection)?
2. CP: does `commands.enqueue("/clear …")` work, and which `source` follows `/clear`?
3. OC: create, prompt, navigate from one TUI plugin.
4. Codex: does `SessionStart(clear)` fire right after `/clear` or only at the first prompt?

## Not possible (per the sources above)

- A shell hook or skill clearing the TUI itself in Claude Code, Codex or Copilot.
- A terminal Claude Code `SessionStart` hook starting the next turn by itself (`initialUserMessage` is ignored there).
- Codex TUI: programmatic clear from hooks, plugins or `codex queue`.
- A single implementation covering all agents with one "yes", short of a multiplexer or headless wrapper.

## Sources

- [MP] local mattpocock-skills 1.3.1: `skills/productivity/handoff/SKILL.md`, `skills/in-progress/claude-handoff/SKILL.md`
- [CC-help] `claude --help` · [CC-hooks] https://code.claude.com/docs/en/hooks · [CC-status] https://code.claude.com/docs/en/statusline
- [CC-cmds] https://code.claude.com/docs/en/commands · [CC-env] https://code.claude.com/docs/en/env-vars · [CC-sub] https://code.claude.com/docs/en/sub-agents
- [CC-types], [CC-mods] `claude-code.d.ts` and `SKILL.md` of the `plugin-authoring` skill bundled with Claude Code 2.1.357
- [OC-help] `opencode --help` · [OC-api] https://opencode.ai/docs/build/api · [OC-server] https://opencode.ai/docs/build/plugins/server/ · [OC-tui] https://opencode.ai/docs/build/plugins/cli/
- [OC-compact] https://opencode.ai/docs/compaction/ · [OC-cli] https://opencode.ai/docs/cli/tui/ · [OC-sdk] https://opencode.ai/docs/build/sdk/
- [CX-help] `codex --help`, `codex queue --help` · [CX-hooks] https://learn.chatgpt.com/docs/hooks · [CX-config] https://learn.chatgpt.com/docs/config-file/config-reference
- [CX-slash] https://developers.openai.com/codex/cli/slash-commands · [CX-app] https://developers.openai.com/codex/app-server · [CX-schema] `codex app-server generate-json-schema`
- [CP-help] `copilot --help`, `help commands|config|hooks` · [CP-sdk] bundled `copilot-sdk` of 1.0.129 (`docs/extensions.md`, `*.d.ts`)
- [CP-ref] https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference · [CP-hooks] https://docs.github.com/en/copilot/reference/hooks-reference
- [CP-ctx] https://docs.github.com/en/copilot/concepts/prompting-and-context/context-management
- [GM] https://geminicli.com/docs/hooks/reference/ · [TMUX] `man tmux`

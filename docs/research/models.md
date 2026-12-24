# Models: what each is for, what it costs, when to hand off

Checked 2026-12-24. Free line-ups change weekly; re-check before relying on a row.

**Marks:** "Best for" is **our judgement** from vendor positioning unless stated; nothing here was benchmarked by us. `?` = not found or unverified. `3P` = third-party source only.

Task keys: **P** planning/grilling, **I** implementation, **R** code review, **Re** research, **M** mechanical edits, **L** long-context reading, **V** vision.

## 1. OpenCode Zen free models

Sources: [Zen docs](https://opencode.ai/docs/zen/) (availability, privacy), [models.dev](https://models.dev/api.json) (limits, tools, modalities), local `opencode models`. All are free "for a limited time". Zen publishes **no rate limits**. All list tool calling. Zen says free-tier chat models require OpenCode, so other harnesses cannot use them.

| Model (`opencode/…`) | Context / max out | Best for (judgement) | Data terms |
|---|---|---|---|
| deepseek-v4.1-flash-free (1214 build) | 200K / 32K on Zen; [model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) says 1M | I, R, M, V. Best-documented free coder; 1214 adds parallel tool calls ([card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)) | Zero retention, no training |
| hy4-flash-free ("Hy4.1 flash") | 1M / 64K | I, L, V | Zero retention, no training |
| mimo-v2.6-flash-free | 200K / 32K on Zen ([vendor](https://mimo.mi.com/models/en-US/mimo-v2.6-flash): 1M / 128K) | M, V (also audio, video) | No model-specific exception on Zen page, so general zero-retention policy; page also says the team collects feedback: treat as `?` |
| muse-ember-1.1-free | 1M / 270K | M, V, subagent work (vendor pitches it for agent subtasks, [3P](https://www.marktechpost.com/2026/12/09/meta-muse-ember-1-1-release/)) | Not trained on; **30 days retained**; some regions only |
| nemotron-3.5-super-vl-free | 1M / 128K ([card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16)) | Re, L, V | **NVIDIA trial: logged and used to improve products; no personal/confidential data** |
| nemotron-3.5-lightning-free | 256K / 256K on Zen (card: up to 1M, [HF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16)) | M, fast subtasks (30B, 3B active) | Same NVIDIA trial terms |
| flint-v1.1-free | 256K / 256K | `?` no vendor page found | **May be used to improve the model**; 30 days |
| big-pickle (stealth) | 200K / 32K | `?` identity undisclosed | **May be used to improve the model** |
| iceman-free (stealth) | 256K / 128K | `?` identity undisclosed | **Retained and used to improve the model** |
| subq-savant-1.4-free | 4M shared in/out ([vendor](https://subq.ai/introducing-subq-savant)) | L, Re (whole repo in one request) | **Not on the Zen page today and marked `deprecated` on models.dev**, though `opencode models` still lists it. Terms `?`. Do not depend on it |

Also on the Zen page but not listed locally: Tidepool Alpha Free (stealth, retained and trained on).

SubQ claims (vendor-reported): RULER 98.0% at 128K vs 92.6% at 4M; DeepSWE 66.4, below Claude Sonnet 5.5 ([vendor](https://subq.ai/introducing-subq-savant)).

## 2. Local Ollama models (CPU)

Limits and capabilities from local `ollama show`. Free, offline, nothing leaves the machine. CPU speed was **not measured**.

| Model | Model max context | Tools | Vision | Best for (judgement) | Notes |
|---|---|---|---|---|---|
| qwen3.5:4b | 256K ([card](https://huggingface.co/Qwen/Qwen3.5-4B)) | yes | yes | M, simple tool loops, V | Best local default. Thinking on by default. Card advises ≥128K to keep thinking ability, which is impractical on CPU (judgement) |
| qwen2.5-coder:7b (and `-8k`) | 32K in this build; card says [128K](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct) | yes (declared) | no | M, small single-file edits | `-8k` pins `num_ctx` 8192 |
| qwen2.5-coder:3b | [32K](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct) | yes (declared) | no | completion, renames | Qwen **Research** licence, not Apache |
| gemma3:4b | 128K | **no** | yes | image captions, summarising | Unusable for agentic skills; Gemma Terms of Use |

**Gotcha:** Ollama defaults to **4K context** under 24 GiB VRAM, and advises ≥64K for agents and coding tools ([docs](https://docs.ollama.com/context-length)). A "declared" tools flag does not prove reliable tool use (unverified either way).

## 3. Other free tiers

| Tier | Models | Limits | Data terms |
|---|---|---|---|
| GitHub Copilot Free | Auto model selection only; no picker ([plans](https://docs.github.com/en/copilot/get-started/plans)) | 2,000 completions/month; chat and agent "limited"; AI-credit amount not published. Context/max out `?` | Since 2026-04-24, Free/Pro/Pro+ interaction data **trains models unless you opt out** ([GitHub](https://blog.github.com/news-insights/company-news/updates-to-github-copilot-interaction-data-usage-policy/)) |
| Gemini API free | Gemini 4 Hydrogen, Helium, 3.8/3.6 Flash, Flash-Lite line; **no** Gemini 4 Carbon/Neon ([pricing](https://aistudio.google.com/docs/pricing)) | Per project; live numbers only in AI Studio ([limits](https://aistudio.google.com/docs/rate-limits)). Helium: 1M in ([models](https://aistudio.google.com/docs/models)) | Free tier **used to improve products**, human review possible. Exception: in EEA/CH/UK the paid-tier data terms apply to unpaid use too, and apps *you serve* to users there must use paid ([terms](https://ai.google.dev/gemini-api/terms)) |

## 4. Paid frontier models

Prices USD per 1M tokens, input / output.

| Model | Context / max out | Price | Best for | Tools, vision |
|---|---|---|---|---|
| Claude Fable 5.2 | 1M / 128K | $8 / $40 | Hardest P, long-horizon agentic work | yes, yes |
| Claude Opus 5.6 | 1M / 128K | $4 / $20 | P, I, R; Anthropic's default recommendation | yes, yes |
| Claude Sonnet 5.6 | 1M / 128K | $2 / $10 | I, R at speed | yes, yes |
| Claude Haiku 5.5 | 1M / 128K | from $0.10 / $0.50 (more above 100K) | M, classification, routing | yes, yes |
| GPT-6.3 Astra | 1.05M / 128K | $8 / $40 | Hardest projects | yes, yes |
| GPT-6.2 Sol | 1.05M / 128K | $2 / $10 | I; OpenAI's go-to coding model | yes, yes |
| GPT-6.1 Terra | 1.05M / 128K | $1 / $5 | V, computer use | yes, yes |
| GPT-6 Luna | 1.05M / 128K | $0.10 / $0.50 | M, high volume | yes, yes |
| Gemini 4 Carbon | 1M / 64K or 1M | $4 / $20 | P, I, multimodal work | yes, yes |
| Gemini 4 Neon | 1M / 64K or 1M | $3 / $15 | I, faster | yes, yes |

Sources: [Anthropic models](https://platform.claude.com/docs/en/models/overview), [OpenAI models](https://developers.openai.com/api/docs/models) (no separate Codex model listed there), [Gemini models](https://aistudio.google.com/docs/models), [Gemini pricing](https://aistudio.google.com/docs/pricing). Gemini tool support is assumed from its agentic positioning.

API data terms: Anthropic retains data only as features need and never trains on it without permission; Fable 5.x **requires 30-day retention** ([docs](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)). OpenAI API: no training by default, abuse logs up to 30 days ([docs](https://developers.openai.com/api/docs/guides/your-data)). Gemini paid: not used to improve products ([pricing](https://aistudio.google.com/docs/pricing)). Consumer subscription terms (Claude, ChatGPT/Codex plans) were **not checked**.

## 5. Leading open-weight models

| Model | Context | Licence | Notes |
|---|---|---|---|
| Kimi K3.1 Pro | 1M ([card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)) | custom ("other") | Multimodal agentic; often ranked top open-weight ([3P](https://www.benchleader.com/best/open-weights-llm)) |
| GLM-5.3 | up to 1M in evals ([card](https://huggingface.co/zai-org/GLM-5.3)) | custom | Agentic coding |
| DeepSeek V4.1 Flash 1214 | 1M ([card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)) | MIT | Permissive agentic coder |
| Hy4 | 1M ([card](https://huggingface.co/tencent/Hy4)) | custom | Vision, long-horizon, research |
| Qwen3.8-27B | 256K native, 1M extensible ([card](https://huggingface.co/Qwen/Qwen3.8-27B)) | Apache-2.0 | Candidate single-GPU local coder |

Hosted price and data terms depend on the provider, not the weights. Vendor benchmarks use different harnesses and context limits, so do not compare them directly.

## 6. Context degradation ("context rot", smart vs dumb zone)

| Evidence | What it shows | Limits |
|---|---|---|
| [Lost in the Middle](https://arxiv.org/abs/2307.03172) (2023) | Information mid-context is used worse than at the start or end | Older models; position, not fill % |
| [Chroma, Context Rot](https://www.trychroma.com/research/context-rot) | 18 models all get less reliable as input grows, even on simple tasks; distractors and low question/answer similarity make it worse | Older generation (Claude 4, GPT-4.1, Gemini 2.5, Qwen3); **no single threshold** |
| [Lost in multi-turn](https://arxiv.org/abs/2505.06120) | 39% average drop multi-turn vs single-turn; wrong early assumptions are not recovered from | About turn structure, not length |
| [Long-context agents](https://arxiv.org/abs/2512.02445) | Some 1M-2M models drop >50% with 100K tokens of context | Models tested include older ones; effect depends on type and placement |
| [Coding agents as long-context processors](https://arxiv.org/abs/2603.20432) | Keeping corpora in files and searching them beat prior state of the art by 17.3% on average | Supports "read on demand" rather than loading |
| [Anthropic docs](https://platform.claude.com/docs/en/build-with-claude/context-windows) | Vendor states accuracy and recall degrade as tokens grow | No numbers |
| [Pocock's dictionary](https://github.com/mattpocock/dictionary-of-ai-coding/blob/main/dictionary/Smart%20zone.md) | Dumb zone "commonly begins around 125K-150K tokens" on frontier models, "though this is debated" | **Practitioner heuristic**, no study cited |
| [Horthy interview](https://newsletter.pragmaticengineer.com/p/context-engineering-with-dex-horthy) | Stops around 300-400K on 1M models, about 100K on smaller | Practitioner feel; read via search summary |

**Verdict**
- **Established:** quality falls as context grows, well before the hard limit, and depends on *what* fills it.
- **Not established:** any fill percentage or token count for a specific current model. We found no per-model study for the 2026 line-up. The "40% rule" and "100-150K smart zone" are folklore-grade heuristics: useful, not measured.
- Think in **absolute tokens**, not percent: a bigger window does not show a proportionally bigger smart zone.
- Vendor long-context retrieval scores (e.g. SubQ's) are not evidence about agentic coding quality.

## 7. Implications for skill design

### Capability tiers (skills name these, never models)

A single user-editable map file should resolve tier to model, so model churn never touches a skill.

| Tier | Use for | Examples today | Handoff at | Basis |
|---|---|---|---|---|
| `frontier` | grilling, planning, architecture, hard debugging, final review | Fable 5.2, Opus 5.6, GPT-6.3 Astra, Gemini 4 Carbon | 120K | judgement, anchored on Pocock/Horthy |
| `standard` | implementation, review, research | Sonnet 5.6, GPT-6.2 Sol, Gemini 4 Neon, Kimi K3.1 Pro | 100K | judgement |
| `economy` | mechanical edits, triage, extraction, search subagents | Haiku 5.5, GPT-6 Luna, Zen free models | 60K | judgement; less evidence of robustness |
| `local` | offline or private mechanical edits, no multi-step planning | qwen3.5:4b, qwen2.5-coder:7b | 75% of configured `num_ctx` (6K at 8K) | judgement; hard limit dominates |
| `bulk-read` (a flag, not a rank) | reading a very large corpus once, returning a short answer | SubQ Savant, Gemini, any 1M model | no multi-turn: one shot, then discard | judgement |

All thresholds are **defaults to be tuned**, none is measured. Cap each at `min(threshold, 60% of the window actually served)` so small or provider-capped windows stay safe (judgement).

### Rules that follow

1. **Hand off at task boundaries first**, token threshold second. One task per session (heuristic).
2. Warn at the threshold, then offer a one-word continue that writes the handoff and resumes fresh. Whether a harness can read token usage and clear itself must be checked per harness (not researched here).
3. Hand off on **symptoms** too: forgotten instructions, repeated corrected mistakes, a wrong early assumption ([multi-turn](https://arxiv.org/abs/2505.06120)).
4. Prefer files, search and subagents over pasting content into context ([paper](https://arxiv.org/abs/2603.20432)).
5. Put key instructions and state at the start or end of a handoff ([Lost in the Middle](https://arxiv.org/abs/2307.03172)).
6. **Privacy gate, separate from tier:** each model-map entry needs a `trains-on-data` flag. Private material (notes, second brain, client code) must not go to stealth, NVIDIA-trial, Flint, Gemini-free (outside EEA/CH/UK) or Copilot-Free-without-opt-out models.
7. Degrade gracefully: free models vanish, so each tier needs a fallback list.

## Open gaps

- Zen free-tier rate limits; Copilot AI-credit allowance; Gemini free numeric limits.
- Identity and quality of Big Pickle, Iceman, Flint; status of SubQ Savant free.
- CPU throughput and real tool-call reliability of local models (test locally).
- No independent benchmark comparison of the free models on our task types.

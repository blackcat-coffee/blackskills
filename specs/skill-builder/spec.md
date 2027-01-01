# Skill builder: spec

## Goal

Create or update a skill through an interview, with a spec and test scenarios that stay in the repo. Source: issues #2, #7, #8, #9, #10, #11, #29, #32 and #4.

## Decisions

- Interview by the Critical Decision Method, in `grilling` rounds, with no fixed questions. Findings: `docs/research/critical-decision-method.md`.
- Every question has a recommended answer and its reason, the account included: the Builder states its understanding and what it is unsure of. This departs from the method, which has people tell it unprompted; the risk that a plausible account is accepted instead of remembered is accepted. With nothing to go on it asks openly.
- "yes to all" accepts one round, as in `grilling`, not later ones.
- Every build has an issue where there is a tracker, so the work is followed there; its kind tells new skills, fixes and other changes apart. The interview stays out of it because issues may be public. Built skills track issues only if their task needs it.
- One build makes several skills only when they are closely related, as `wrap` and `resume` are.
- Every build ends with documentation for people, in the layout the user chose for another project: by topic, high level to detail, the same navigation top and bottom. It is plain Markdown because HTML will be made from it later.
- A script writes the navigation and checks links, since that needs no judgement; readability is the reviewer's. A repo with documentation of another shape keeps it.
- A topic is named after its skills: a topic called "Handoff" read like a `/handoff` command, which does not exist.
- How-to pages show real exchanges only, and no screenshots: the skills are used by chatting.
- Anyone may install it. Where a repo has no `categories/`, skills go in `skills/<name>/`.
- The agent may start it on its own: it is meant to fire when someone asks for a skill.
- Specs live in `specs/<name>/`, outside every plugin folder, because a plugin install copies the whole folder.
- Borrowed work is copied into `references/mattpocock/` (ADR 0001).
- The interview is saved as a plain Markdown draft in the Built skill's worktree, so it survives a fresh session in any agent; no hooks or agent memory. It also records progress after the interview. It is never committed, and is deleted when the user says yes to the report, because the spec replaces it.
- The worktree is made when the first answers come in, under a working name, since the name is not settled until the interview ends.
- A scenario never acts outside its throwaway copy.
- One sub-agent on a small model reviews; the scenarios run in the main session. Five sub-agents cost $1.18 a build against $0.44 without (one run each), too much for the gain. The confirmation summary asks for the sub-agent, because without that the Builder did the review itself.
- Every Built skill gets the two-axis code review, text-only ones too: on the Builder itself it found broken links and contradictions that the checks and tests missed. It runs before the scenarios, so they test the final text.
- `scripts/check.py` checks the mechanical rules of every skill, with no exemptions. A borrowed file is one with a `source:`, or in `references/<owner>/`; its `licence:` line names the notice files beside it. A link must stay inside its skill folder, because skills are linked one folder at a time. The template's `##` and `###` headings are the only ones allowed; anything finer goes under `####`.
- The PR is opened after the checks pass and before the user's yes, so there is something to say yes to; merging stays the user's, except for reported faults. The confirmation summary asks for it, as for the sub-agent (a guess: unproven that the agent then pushes without asking again).
- A failed check or test stops the PR. A scenario that still fails does not; the Evidence section shows it.
- `scripts/check.py` reports every skill's token size (description, main file, extra files) and any growth since `main`, and never fails because of it.
- The agent the session runs in counts, never a count of characters: the input tokens it reports for the text, minus those for an empty one, with tools off. It needs no API key. Testing with local models is out of scope. Being about 100 tokens off is fine.
- Text is sent in pieces of 6000 characters, because a local model with a small context window cuts off more without saying so.
- Claude Code, OpenCode and GitHub Copilot CLI are covered. Copilot picks its model itself, so its saved counts are kept under its name alone. OpenCode counts with `opencode/deepseek-v4.1-flash-free` by default, or the model `--model provider/model` names, never its own configured default, which may be a slow local model. Saved counts are kept per OpenCode model, and the report heading names it.
- Counting stops after 90 seconds or the first failure, so it cannot outlast an agent's shell timeout; when counting fails, the report shows the agent's reason in one line. `@` is rewritten before sending, because Claude Code would otherwise read and send the file it names.
- A Built skill is lean: work that needs no judgement goes in a script, which runs without the model reading or redoing it, and lines that change nothing the agent does are deleted. The scenarios show whether something needed was cut.
- An update is the same five steps; what differs is in `references/update.md`, so creating a skill does not load it.
- Where a skill and its spec disagree, the skill is right: that is how hand edits are kept. The skill is edited in place, never regenerated from the template, and pruning covers only added lines (guess: unproven on a large hand-edited skill).
- Only a skill with a spec is updated, because only that is a Built skill. A review never rewrites a hand edit.
- Uncommitted hand edits are asked about, because a new worktree leaves them behind.
- "Before" results come from the changed scenarios run on the unchanged skill, so they also show that a new scenario can fail.
- The version's last, middle or first number is raised for a fix, new behaviour, or a change users must adapt to (guess).
- Reported faults (improvement requests, filed by [skill-report](../skill-report/spec.md)) are fixed only when the owner asks in this repo, never in the background (#4). Their rules are in `references/reports.md`, so other builds do not load them.
- The owner decides whether a fault is one skill's or could occur in all; only the second changes the Builder.
- A change to the Builder adds an entry to `migrations.md`, marking each change mechanical or judgement; a skill's deliberate exceptions are kept (#4).
- For reported faults only, the yes to the finished PR also merges it, pulls `main` and cleans up, so the loop stays short (#4). Never with a failing check or a scenario newly failing.
- One PR per report, unless two share a cause.

## Outside the skill

Borrowed work is refreshed by `scripts/refresh.py` (#12), for every skill.

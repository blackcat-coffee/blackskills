# Skill builder: spec

## Goal

Create a skill through an interview, with a spec and test scenarios that stay in the repo. Source: issues #2 and #7.

## Decisions

- Interview by the Critical Decision Method, in `grilling` rounds, with no fixed questions. Findings: `docs/research/critical-decision-method.md`.
- Anyone may install it. Where a repo has no `categories/`, skills go in `skills/<name>/`.
- The agent may start it on its own: it is meant to fire when someone asks for a skill.
- Specs live in `specs/<name>/`, outside every plugin folder, because a plugin install copies the whole folder.
- Borrowed work is copied into `references/mattpocock/` (ADR 0001).
- A scenario never acts outside its throwaway copy.
- The confirmation summary asks for sub-agents. In a trial the Builder did both reviews and all scenarios itself although it could start them; our explanation is that agents such as Claude Code start sub-agents only when the user asks.
- Every Built skill gets the two-axis code review, text-only ones too: on the Builder itself it found broken links and contradictions that the checks and tests missed. It runs before the scenarios, so they test the final text.

## Not yet covered

Saving the interview (#8), mechanical checks and opening a PR (#9), token size (#10), updating a skill (#11), refreshing borrowed work (#12).

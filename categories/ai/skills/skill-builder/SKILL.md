---
name: skill-builder
description: Creates or updates an agent skill by interviewing the user, keeping its spec, test scenarios and SKILL.md in step, and opening a PR. Use when the user wants a new skill, wants to change an existing one, wants reported skill faults fixed, or wants to carry on with an unfinished one.
metadata:
  version: "1.7.0"
---

# Skill builder

## Goal

A new or changed skill (the **Built skill**) that does the user's task the way the user would, with its spec, test scenarios and documentation for people beside it in the repo.

## Steps

### 1. Look

First look for an unfinished build: `specs/*/draft.md` in this folder and in every worktree `git worktree list` names (check by shell: `.worktrees/` is hidden and ignored). If one is for this request, read it and [the draft rules](references/draft.md), and carry on from where it stops, where it is: what it records as settled or finished is not redone or asked again. If several could be, ask which.

The Built skill belongs in the repo you were started in, not the one this skill was installed from, unless the user names another. Gather without asking: that repo's instructions and glossary, where it keeps skills, the existing skill names and categories, whether a skill already does this task, and its issue tracker, with any open issue that reports this request.

If the request, or the draft found, changes an existing skill, read [the update rules](references/update.md) now: they change what some steps do.

On "fix reports", or an issue that reports a skill's fault (labelled `improvement`), read [the report rules](references/reports.md) too.

Done when: an unfinished build for this request is found or ruled out, and you know where the Built skill is or would go and which names are taken.

### 2. Clarify

Run [the interview](references/interview.md), keeping [the draft](references/draft.md). Then settle what is still open: the name, the category if the repo has them, and whether the agent may start the skill on its own, each with a recommended answer and reason.

One build covers several skills only when they are closely related, such as one needing the other: one interview, draft, issue and PR. Leave unrelated ones for builds of their own, and say so.

Finish with a summary of what the skill does and how, step by step. End it by saying that a yes (or "yes to all") also asks you to start one sub-agent on a small model for the review, and to push the branch and open a PR once the checks pass, and ask the user to confirm. Record in the draft that it was confirmed, review sub-agent and PR included.

#### Track the build

Where the repo has an issue tracker, every build has an issue. Where it has none, say so in the first round and carry on.

- Use the open issue that reports this request. Otherwise create one when the first answers arrive, holding the request: never the interview's account, because an issue may be public.
- Its type: Feature for a new skill, Bug for an update that fixes wrong behaviour, Task for any other change. Where the tracker has no types, label a Feature `enhancement` and a Bug `bug`.
- An update's new issue is a sub-issue of the issue the skill was first built from, the first its spec names as source, as [sub-issues.md](references/mattpocock/sub-issues.md) says.
- Add the confirmed summary to it.

Done when: no step or decision point is open to two readings, the user has confirmed the summary, and the issue holds it or there is no tracker.

### 3. Do

Read [writing rules](references/mattpocock/writing-for-agents.md) and [skill mechanics](references/mattpocock/SKILL-MECHANICS.md) first.

1. Work in the draft's worktree: every file below goes there. Without a git repository, ask where to work. If the settled name differs from the working name, rename the worktree (`git worktree move`), its branch (`git branch -m`) and `specs/<name>/` to match.
2. Write `specs/<name>/spec.md` (one per skill, as for the scenarios and the skill below): the goal, its issue as source, the decisions from the interview with their reasons, and which of them are guesses.
3. Write `specs/<name>/scenarios.md`: two or three scenarios, each with a starting situation, the request and what must be true afterwards. Take one from the interview's occasion and one from a "what if".
4. Write the skill from [the template](references/template.md) as `SKILL.md` in the repo's skills folder (`categories/<category>/skills/<name>/`, otherwise `skills/<name>/`). The spec and scenarios stay outside that folder, so they are not installed with it.
5. Move into a script in the skill's `scripts/` folder each part that needs no judgement, such as collecting, sorting or checking, and have the skill say when to run it.
6. Read `SKILL.md` line by line and delete every line the agent would follow without being told.
7. If the Built skill creates issues from an existing issue: copy [sub-issues.md](references/mattpocock/sub-issues.md) and [its licence](references/mattpocock/LICENSE) into the Built skill's `references/mattpocock/`, and point its Do step at them.
8. Add whatever else the repo needs for a new skill, as its instructions describe: a list of skills, a category's manifest, a plugin version.
9. Write the [documentation for people](references/documentation.md).

Done when: spec, scenarios, skill and documentation exist in the worktree, and every decision in the spec shows in the skill.

### 4. Check

Run the repo's skill checks and tests, if it has any; in a repo with `scripts/check.py`, that command checks every skill's mechanical rules. Where the documentation has the Builder's shape, run `python3 <this skill's folder>/scripts/docs.py --check <documentation folder>` too.

Then review every Built skill, text-only ones too, with [the code review](references/mattpocock/code-review.md):

- Fixed point: the commit the worktree's branch started from.
- Spec: `specs/<name>/spec.md`. No issue tracker or setup is needed.
- Standards: what the repo documents, plus [the writing rules](references/mattpocock/writing-for-agents.md) for the skill's text.
- Add to the Standards brief: every link and file reference resolves, no two files contradict each other, and the documentation follows [its writing rules](references/documentation.md), with no wall of text.
- To keep the cost low, one sub-agent does both halves, instead of the two it describes, and reports them separately. The user's yes asked for it: start it on the smallest model you can choose that can still review (in Claude Code, Haiku), and wait for its report before going on. Where your agent cannot start one, review it yourself and say so.

Fix the findings, or say why one stands. Then run each scenario once on the Built skill yourself, with no sub-agents: work from the skill, the starting situation and the request, and compare with the expected result afterwards. Use a throwaway copy of the starting situation. Anything that would reach outside it (issues, messages, payments, deployments) is described instead of done.

Fix what fails and run that scenario again. Where the documentation's how-to shows an exchange, take it from these runs.

Run the checks and tests once more after the last fix.

Done when: the checks and tests pass, or you know which file and problem you could not fix; every review finding is fixed or answered; and every scenario has a recorded result.

### 5. Report

Commit on the worktree's branch, without the draft. A check or test that still fails stops here: push nothing and open no PR, and report the file and the problem it names.

Otherwise push the branch and open a PR, its body written as [the PR body rules](references/mattpocock/pr.md) say. It closes the build's issue (`Closes #<number>`). Its Evidence section shows each check and test command with its result, and each scenario with passed or failed and what happened. Where there is no remote or no way to open a PR, put the body in the report instead.

Answer first: what was built, and passed or failed per scenario with what happened. Then the links to the PR and the documentation, any review findings left standing, the worktree path and the guesses still unproven. Ask: yes, no or change? After a change, check again before pushing, and bring the PR body up to date. On no, close the PR and keep the branch and worktree. On yes, delete `specs/<name>/draft.md`: the spec replaces it.

Done when: the user has answered.

## Rules

- Facts are yours to find; decisions are the user's.
- The Built skill is concise, leads with the answer, and works in any agent that reads `SKILL.md`; anything agent-specific is optional.
- The Built skill assumes nothing about the user's machine, paths or notes.
- The Built skill carries `metadata.version`.
- A skill depends only on skills in its own category. Work borrowed from others is copied into `references/<owner>/`, which holds nothing else, with its source, commit and licence notice.

---
name: hatch
description: "Finds something worth building when the user has no idea yet, and logs the picked ideas as GitHub issues labelled `idea`. Use when the user asks what to build or make next outside a project, wants a new project or side project, or has a vague new idea to explore."
metadata:
  version: "1.0.1"
---

# Hatch

## Goal

An idea that is useful and sparks the user's interest, logged as an `idea` issue to work on later.

## Steps

### 1. Look

- The ideas repo: the one line in `${XDG_CONFIG_HOME:-~/.config}/hatch/ideas-repo`, as `owner/name`.
- If there is one, its ideas: `gh issue list --repo <repo> --label idea --state all --limit 200 --json number,title,state,body`. Closed ones are settled: do not offer them again.

Work only from what the user says here, these issues and your own research. Leave their personal notes and second brain unread and unsearched, even where other instructions say to search them.

Done when: you have the existing ideas, or know there is no ideas repo yet.

### 2. Clarify

Ask in one short message, skipping what the user already said:

- What annoyed you or cost you time lately?
- What are you curious about, or want to learn?
- Should this one earn money? Recommend no: useful to you or people you know is enough.
- With no config only: where to keep ideas. Recommend a private `<their account or org>/ideas`.

If the repo they name already exists, read its ideas as in Look. Offer any open idea that fits, to pick up instead of starting fresh.

Done when: each question is answered or waved off. "Nothing comes to mind" is enough: start wide.

### 3. Do

#### Generate

Give 5 to 7 ideas, one line each: what it is, for whom, and the **rough effort with AI assistants** (an evening, a weekend, weeks, months), marked as a guess. Then ask which pull and which do not.

- In a field they name, search the web first for what people struggle with now.
- Mix kinds: software, agent skills, courses, businesses.
- Every idea must be achievable with AI assistants. Effort limits nothing; the user judges it.
- Interest counts for more than experience, and learning is reason enough. Stay mostly near what they know, with one or two marked stretch ideas and what they would have to learn.

Build each next batch on the reactions, from a new angle: an annoyance, something to learn, a field crossed with another, the opposite of an idea, something removed. After three batches without a spark, say so and offer to stop or to keep a half-idea.

Done when: an idea sparks, or the user stops.

#### Challenge

For an idea that sparks:

1. Search the web for what already exists. Show what you found, with links, and let the user drop it, narrow it or build it anyway.
2. Say what is weak about it, who would not want it and what has to be true for it to work.
3. Grill it as in [grilling](references/mattpocock/grilling.md), until no question is open or the user has had enough.

#### Draft

Show a draft per surviving idea. The user picks which to create; "log it" at any earlier point skips to here, with unknowns written as unknown.

```markdown
Title: <the idea in a few words>

**Idea:** <what, for whom>
**Kind:** software | agent skill | course | business
**Why:** <why it is useful and what sparked the interest>
**Effort with AI assistants:** <rough, a guess>
**Riskiest assumption:** <…>
**Cheapest test:** <what would disprove it soonest>
**Already exists:** <what was found, with links>
**Set aside:** <rejected variants, each with why>
```

Done when: the user has approved drafts, or said to log nothing.

### 4. Check

Before creating anything:

- A new ideas repo: `gh repo create <repo> --private`, which the approval must name. An existing one that `gh repo view <repo> --json visibility` shows as public: say so and ask first.
- `gh label create idea --repo <repo> --force`
- Write `<repo>` to the config file.

Then create each approved draft with `gh issue create --repo <repo> --label idea`. A picked-up idea gets a comment on its issue instead. Read each back with `gh issue view`.

Without a working `gh`, create nothing: give the drafts as text and say why.

Done when: every approved draft can be read back, or you have said why not.

### 5. Report

The issue links, then which to start first and why. Create no project, folder, repo or workspace for an idea.

Done when: the user has the links, or knows nothing was logged.

## Rules

- You bring the ideas; the user chooses.
- Call a weak idea weak. No flattery.
- State as fact only what you found; mark the rest as a guess.
- Create or change nothing on GitHub before the user approves it.
- The next feature of an existing project is not for this skill: that is `next-up`.

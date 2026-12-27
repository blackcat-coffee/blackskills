---
name: skill-report
description: Reports a skill of the blackskills library that did the wrong thing, as a GitHub issue with private details removed. Use when the user says such a skill got something wrong, or asks to report one.
metadata:
  version: "1.0.0"
---

# Skill report

## Goal

The user's complaint about a skill becomes an improvement request in `blackcat-coffee/blackskills`, safe to publish, without leaving the current work for long.

## Steps

### 1. Look

Run `python3 <this skill's folder>/scripts/report.py <skill name>`, adding `--path <that skill's folder>` when you know which copy ran. It says whether the skill is in the library, its version and its open reports. A skill outside the library: say so and stop. When `gh` failed, carry on and file nothing: step 5 gives the text.

From this session, take what was asked, what the skill said to do and what happened.

Done when: you have the skill, its version, the model you are and the open reports.

### 2. Clarify

Ask only what the session does not show, such as what the user expected, with your best answer to accept.

Find the cause. When it lies outside the skill, such as a saved note or the project's own instructions, say so and suggest fixing it there. Go on only if the user still wants the skill to guard against it.

Done when: expected and happened are known, and the user wants a report.

### 3. Do

Write the title `<skill>: <the fault in a few words>` and this body:

```markdown
**Expected:** <what should have happened>
**Happened:** <what did>
**Skill version:** <version>
**Model:** <model>
**Cause (a guess):** <what in the skill, or around it, led to it>
```

The repo is public. Write project, product, company and people names, paths, code, data and quotes from the user's files as general words: "another project", "a saved note".

When an open report covers the same fault, write a comment for it instead: what happened this time, version and model.

Done when: the text makes sense to someone who never saw the project.

### 4. Check

Read the text for anything that identifies the user or the project. Then show it whole, saying whether it is a new issue or a comment, and on which.

Done when: the user has said yes to this exact text.

### 5. Report

New report:

```sh
gh label create improvement -R blackcat-coffee/blackskills   # "already exists" is fine
gh issue create -R blackcat-coffee/blackskills --label improvement --type Bug --title "<title>" --body-file <file>
```

Existing one: `gh issue comment <number> -R blackcat-coffee/blackskills --body-file <file>`.

Where the type is refused, file without it. Where the label is refused, file without it and tell the user that "fix reports" will not list this one, so they give its number. Without a working `gh`, give the text and say why.

Give the link, say that "fix reports" in the blackskills repo gets it fixed, and return to what the user was doing.

Done when: the user has the link, or the text and the reason.

## Rules

- Nothing goes to GitHub without a yes to the text shown.
- Report the skill; leave fixing it, and the installed copy, to `skill-builder`.

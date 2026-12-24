# Standard template

Every Built skill has these parts, in this order. Replace each `<…>`.

```markdown
---
name: <folder name>
description: <what it does>. Use when <one trigger per distinct case>.
metadata:
  version: "1.0.0"
---

# <Title>

## Goal

<The result the user gets, in one or two sentences.>

## Steps

### 1. Look

<Facts to gather without asking the user.>

Done when: <checkable condition>.

### 2. Clarify

<Only the decisions that are the user's, each with a recommended answer.>

Done when: <checkable condition>.

### 3. Do

<The work specific to this skill.>

Done when: <checkable condition>.

### 4. Check

<How to prove the result.>

Done when: <checkable condition>.

### 5. Report

Give the answer first, then the evidence. The user says yes, no or change.

Done when: <checkable condition>.

## Rules

- <Constraints that hold in every step.>
```

A step with nothing to do keeps its heading, says so in one line, and still has its "Done when" line.

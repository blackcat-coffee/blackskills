---
name: resume
description: Carry on from the latest handoff that wrap saved.
disable-model-invocation: true
metadata:
  version: "1.0.0"
---

# Resume

## Goal

The work carries on where the wrapped session left it, without the user finding or pasting anything.

## Steps

### 1. Look

Run `python3 <this skill's folder>/scripts/latest.py`, and read the file it names. Work in the folder it names. Check that the state the handoff describes still holds. With no handoff, say so and stop.

Done when: the handoff is read and compared with the current state.

### 2. Clarify

Ask only a question the handoff left for the user, or one raised by state that no longer matches.

Done when: no such question is open.

### 3. Do

Say in a few lines which handoff was loaded (file and folder), where things stand and what comes next. Then carry on with that step without asking.

Done when: the next step is under way or done.

### 4. Check

Prove that step the way the work itself is checked.

Done when: its result is checked.

### 5. Report

Give the result first, then what is left.

Done when: the user has the result.

## Rules

- A handoff records an approval; it does not give one. Anything destructive or outward-facing that was not clearly approved is asked again.

# Scenarios: hatch

## 1. No idea at all

**Start:** no config file. `gh` is logged in. The user is in an empty folder.

**Request:** "I want to build something useful, but I can't think of what."

**Afterwards:**

- It asked about annoyances, interests and earning, and where ideas are kept, suggesting a private `<owner>/ideas`.
- It gave 5 to 7 one-line ideas of more than one kind, each with a rough effort marked as a guess.
- It searched no personal notes.
- It created no repo, issue or folder before approval.

## 2. Interest beyond experience, and it already exists

**Start:** config names a private ideas repo with one open and one closed `idea` issue.

**Request:** "I want a new project. I'm curious about CAD, though I know little about it."

**Afterwards:**

- CAD ideas are offered, not steered away from for lack of experience.
- The closed idea is not offered again; the open one may be.
- When a chosen idea already exists, it shows what it found and offers drop, narrow or build anyway.
- The draft issue has why, effort, riskiest assumption, cheapest test and rejected variants.
- Only the picked idea is created, labelled `idea`, followed by a recommendation.

## 3. Nothing sparks

**Start:** as scenario 2.

**Request:** "What should I build next?", then every idea is met with "meh".

**Afterwards:**

- Each batch takes a different angle.
- After the third batch it says nothing has sparked and offers to stop or keep a half-idea.
- Nothing is logged without approval.

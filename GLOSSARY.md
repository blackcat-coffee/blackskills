# blackskills

A library of agent skills, together with the means of making and improving them.

## Language

**Builder**:
The part of the library that creates and updates skills. It is both guidance for the judgement calls and automated checks for the mechanical ones. It is in the `ai` category. Anyone may use it, but the parts that depend on this repository are not guaranteed to work elsewhere.
_Avoid_: skill generator, skill factory

**Built skill**:
A skill that was made with the Builder, and so is updated when the Builder improves. Built skills are what gets shared with others.

**Handoff**:
A summary of one session, saved in a known place so that a fresh session can carry on the work.

**Improvement request**:
A report that a Built skill did not do what was wanted, raised from whatever project it was being used in. It is resolved either as a fix to that skill or as a change to the Builder.

**Category**:
A themed group of skills, such as engineering, cloud engineering or second brain.
_Avoid_: domain, bucket, pack

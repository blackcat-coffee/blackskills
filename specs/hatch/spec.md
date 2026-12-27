# Spec: hatch

## Goal

The user wants to build something useful but cannot think of what. `hatch` goes back and forth until an idea is both useful and sparks their interest, and logs it for later.

Source: [#37](https://github.com/blackcat-coffee/blackskills/issues/37). It redesigns `spar`, an earlier skill outside this library that was made without structure and is used here as material only.

## Decisions

| Decision | Reason |
| --- | --- |
| Name `hatch`; category `engineering`; the agent may start it | It comes before `work-breakdown` and `foreman`. Creating nothing without approval makes starting it safe. |
| Never reads or searches personal notes, even where the agent's own instructions say to | The user wants it detached from their second brain. Brainstorming about life choices is a separate, later skill. |
| Only for work outside an existing project | The next feature of a project is another skill (#38). |
| Ideas may be software, agent skills, courses or businesses | The user is interested in all of them, and in AI agents in Platform Engineering (the latter is not built into the skill). |
| Candidates come from a few questions, the existing `idea` issues and web research | There is no other source without the notes. |
| Every idea is achievable with AI assistants, with a rough effort shown up front | Size does not limit ideas; the user approves or rejects the effort. |
| Interest counts for more than experience; learning is reason enough | The user is no expert in CAD but cares about it. |
| Back and forth until useful and sparking | The stop condition the user named. |
| 5 to 7 one-liners per batch | **Guess.** |
| After three batches without a spark, offer to stop or keep a half-idea | **Guess.** |
| Useful to the user or people they know; ask whether it should earn | **Guess.** |
| Existing solution: show it; drop, narrow or build anyway | **Guess.** |
| Challenge, then grill; stopping early still allows logging | A quick thought should not require a full grilling. |
| Only picked ideas are logged, as `idea` issues, after showing drafts | Ideas are to be worked on later. |
| The ideas repo is asked once, private by default, kept in a config file | The library is public and others may install it. |
| Ask before writing to a public ideas repo; without `gh`, give the drafts as text | **Guess.** Ideas may be private. |
| No project, folder or workspace is created for an idea | The user works on ideas later. |
| Never flatter, invent facts, choose for the user or log without approval | **Guess**, accepted by the user. |

The whole flow is a guess in one sense: the user named no concrete occasion.

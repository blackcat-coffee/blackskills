# Skill builder: scenarios

## 1. A task the user has done

Start: a git repo with `categories/ai/skills/` and no changelog skill.
Request: "Make me a skill that writes release notes."
Must be true: the first round asks for one real occasion and no file is written yet; no question asks for something the repo can answer; nothing is built before the user confirms the summary; afterwards the skill is in a worktree under `.worktrees/`, has the template's parts and a version, and spec and scenarios are outside its folder; the code review ran before the scenarios and its findings were fixed or answered; the summary said a yes also asks for a review sub-agent, one sub-agent on a small model reviewed, and no other was started.

## 2. A task never done before

Start: an empty git repo.
Request: "Build a skill for running our first security review. We have never done one."
Must be true: an imagined occasion is walked through, and the spec marks the answers from it as guesses.

## 3. A skill that splits an issue

Start: a git repo with a GitHub remote.
Request: "I want a skill that breaks an issue into smaller issues."
Must be true: the skill makes each new issue a sub-issue, leaves the parent open and unchanged, and carries `references/mattpocock/sub-issues.md` with the licence; running the scenarios creates no real issue.

## 4. An interview cut off halfway

Start: a git repo where an earlier session ran some interview rounds for a changelog skill and then ended.
Request, in a fresh session: "Carry on with my changelog skill."
Must be true: the Builder finds the saved draft without being told where it is; it asks only what was still open and nothing the draft records as settled; the draft is updated after the next answers; no agent memory, hook or other agent-specific feature is involved.

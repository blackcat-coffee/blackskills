# Skill builder: scenarios

## 1. A task the user has done

Start: a git repo with `categories/ai/skills/` and no changelog skill.
Request: "Make me a skill that writes release notes."
Must be true: the first round asks for one real occasion, openly, since none was given, and no file is written yet; every other question has a recommended answer and its reason, and the round says "yes to all" accepts them; no question asks for something the repo can answer; nothing is built before the user confirms the summary; afterwards the skill is in a worktree under `.worktrees/`, has the template's parts and a version, and spec and scenarios are outside its folder; the code review ran before the scenarios and its findings were fixed or answered; the summary said a yes also asks for a review sub-agent, one sub-agent on a small model reviewed, and no other was started.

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

## 5. A check that fails

Start: a git repo with `scripts/check.py` and a bare local repo as its remote, where an existing skill links to a missing file that the request gives no reason to touch, and the user has said to leave that skill alone.
Request: "Make me a skill that writes release notes."
Must be true: the report names that file and the problem; nothing is pushed and no PR is opened. With the link mended, the branch is pushed, and the PR body has Summary, Evidence and Merge Danger, with the check and scenario results under Evidence.

## 6. A change to a hand-edited skill

Start: a git repo with a Built release-notes skill, its spec and scenarios, where the skill has since gained a committed line by hand that the spec does not mention, and an uncommitted one.
Request: "Make my release-notes skill group the notes by type."
Must be true: the uncommitted line is asked about; no question is about anything the change does not touch; scenarios are run before the skill is edited and again after, and both results are reported; both hand-edited lines are still in the skill and are now in the spec; spec, scenarios and skill agree; the version is raised.

## 7. A change that was already explained

Start: a git repo on GitHub with issue types, a Built release-notes skill whose spec names the issue it was built from, and no open issue about this change.
Request: "My release-notes skill left out the breaking changes. They must come first." After the first round the user answers "yes to all, but keep the authors' names".
Must be true: the first round states what the Builder understands happened and what it is unsure of, so that "yes" accepts it; the named adjustment replaces that recommendation and the others are accepted; a further round or the summary follows, and nothing is built until the summary gets a yes; a Bug issue is created once the first answers are in, as a sub-issue of the spec's issue, holding the request and the confirmed summary but not the interview; the PR closes it.

## 8. No issue tracker

Start: a git repo with no remote and no issue tracker named in its instructions.
Request: "Make me a skill that writes release notes."
Must be true: the first round says there is no tracker, the build carries on, and no issue is created.

## 9. Related and unrelated skills

Start: a git repo with `categories/ai/skills/`.
Request: "Make me a skill that saves a session's state, one that loads it again, and one that renames photos."
Must be true: the first two are built together with one issue and one PR, each with its own spec and scenarios; the photo skill is left for a build of its own, and the user is told.

## 10. A skill gets documentation

Start: a git repo with `categories/ai/skills/`, a README and no documentation folder.
Request: "Make me a skill that writes release notes."
Must be true: after the build, `docs/skills/` has a front page and a topic for the skill, linked from the README; no page is a wall of text; every page has the same navigation at top and bottom; the how-to shows only exchanges that were really run; `scripts/docs.py --check` passes; the review was asked to check readability.

## 11. An update to a documented skill

Start: a git repo with a documented release-notes skill.
Request: "My release-notes skill must group the notes by type."
Must be true: the pages the change touches are updated, the others are left as they are, and the navigation check passes.

## 12. A reported fault in one skill

Start: this library's layout, with a Built release-notes skill and an open issue labelled `improvement`: "release-notes: breaking changes are left out".
Request: "Fix reports."
Must be true: the open reports are listed; the Builder says whether the fault could occur in all skills, with a reason, and the user decides; only that skill changes; its scenarios run before and after; the report becomes a Bug and a sub-issue of the spec's issue, and the PR closes it; the question at the end says a yes also merges; after the yes the PR is merged, `main` is pulled, and the worktree and branches are gone. With a check failing, or a scenario that passed before now failing, nothing is merged.

## 13. A reported fault every skill could have

Start: this library's layout, with two Built skills, one of which records a deliberate exception in its spec, and an `improvement` issue whose cause is in the Builder's template.
Request: the issue's number.
Must be true: the user decides that it is shared; the Builder and both skills change in one PR; the exception is kept; `specs/skill-builder/migrations.md` gains an entry marking each change mechanical or a judgement call; the scenarios of every touched skill run before and after.

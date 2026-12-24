<!-- nav -->
← [Skill builder](README.md) · [Wrap and resume →](../wrap-and-resume/README.md)

[Docs](../README.md) › [Skill builder](README.md) › **Build or change a skill**
<!-- /nav -->

# Build or change a skill

You'll ask for a change, answer a round of questions and approve a summary.

## 1. Ask

Open your agent in the project the skill belongs to. Say what you want in your own words.

```text
My release-notes skill left out the breaking changes. They must come first.
```

## 2. Read the questions

Each one has a suggested answer. This is part of a real first round:

```text
Q1 - What happened: You ran the skill, and the notes either missed the breaking
changes or mixed them in with everything else, because the skill only says "list
each change in one line with its author". [...] Is that right?

➡️ Yes, that is what happened.

Q3 - Unsure cases: If the agent can't tell whether a change is breaking, should
it list it in the breaking section, marked "possibly breaking", with the reason?

➡️ Yes.
A false alarm costs you a quick check, while a missed one can break a user's setup.

Reply "yes to all" to accept these recommendations, or give the numbers you want
to change.
```

## 3. Answer

- Type `yes to all` to accept every suggestion in this round.
- Or name what differs, such as `yes to all, but 3: leave unsure cases out`.

There may be more rounds. They go on until nothing is left unclear.

## 4. Approve the summary

The builder sums up what the skill will do. Your yes lets it write the skill, test and review it, and open a pull request.

## 5. Decide

Read the report. Answer yes, no or what to change, and merge the pull request yourself when you are happy.

<!-- nav -->
---

← [Skill builder](README.md) · [Wrap and resume →](../wrap-and-resume/README.md)

[Docs](../README.md) › [Skill builder](README.md) › **Build or change a skill**
<!-- /nav -->

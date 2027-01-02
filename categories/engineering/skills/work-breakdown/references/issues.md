# Issue templates

`foreman` reads these headings, so keep them as they are.

## Parent

Label `work-breakdown` (`gh label create work-breakdown --color 0E8A16 --force`). The request came from an issue: make that one the parent and add the sections to it, keeping its text.

```markdown
## Goal
<The behaviour that exists when this is done.>

## Out of scope
- <What looks related but is not part of it.>

## Acceptance criteria
- [ ] <Checkable by a command or a visible result.>

## Full tests
`<one command that runs every test>`

## Blocked by
<#n of an unmerged parent, or None>
```

## Sub-issue

Create each as a sub-issue of the parent ([how](mattpocock/sub-issues.md)), in blocking order, so that "Blocked by" can name real numbers.

```markdown
## Goal
<The behaviour that exists when this issue is done.>

## Tasks
1. <A step the worker can finish and commit.>

## Files
- path/to/file (new)
- path/to/other (edit)

## Test
`<the command that passes when done>`

## Quick test
`<a narrow command for use while working; leave the section out if tests cannot be filtered>`

## Blocked by
<#n, or None>

## Out of scope
<What the worker leaves alone.>

## Worker
- tier: M
- sensitive: no (build scripts only)
- complex: no (a lookup table on two inputs)
- agent: builder-deepseek
```

The test runs without a person and ends by itself. A folder under `## Files` ends in `/`.

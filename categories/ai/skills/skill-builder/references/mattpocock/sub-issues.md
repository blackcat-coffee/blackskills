---
source:
  - https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/to-tickets/SKILL.md
  - https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/setup-matt-pocock-skills/issue-tracker-github.md
commit: 688f28b1fffc493a91d0d92f4a41ec1a8a853194
licence: MIT, see LICENSE in this folder
changes: excerpt of two sentences from to-tickets and one tracker bullet; headings added; "database id, as in **Blocking** below" replaced by the command that gets the id
---

# Issues made from an existing issue

If the source was an existing issue, make each ticket its sub-issue (tracker doc's operation).

Do NOT close or modify any parent issue.

## The operation, on GitHub

- **Make an issue a sub-issue of a parent**: `gh issue create --parent <parent> ...`, or `gh issue edit <parent> --add-sub-issue <child>` afterwards (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>` (database id: `gh api repos/<owner>/<repo>/issues/<child> --jq .id`). Without sub-issues, put `Part of #<parent>` at the top of the child body.

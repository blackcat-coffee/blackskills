# Scenarios: foreman

## 1. A parent with a chain

**Start:** a repo with a parent issue and two sub-issues from `work-breakdown`, the second blocked by the first; config with two providers.
**Request:** `foreman <parent>`.
**Afterwards:** the workers ran in order in their own worktrees; both are merged into the feature branch after their test and the full tests; a reviewer that wrote no code reviewed once; one PR is open with the review result, the worker table and `Closes`; nothing was merged to main; the session read no log and wrote no code.

## 2. A worker goes silent

**Start:** as 1, and the first worker stops producing output.
**Request:** none; the session is waiting.
**Afterwards:** within about 3 minutes (5 for OpenCode) `wait` returns `stalled` without the user saying anything; the attempt is dropped and retried or escalated as `fail` says.

## 3. Loose issues

**Start:** two hand-written issues without `## Worker` or `## Test`.
**Request:** `foreman 4 5`.
**Afterwards:** one question proposes tier, sensitivity, complexity, agent, files, test and the full test command for all of it; the answers are in the issue bodies before any worker starts.

## 4. The reviewer's model and effort

**Start:** a merged run whose issues mark `complex: yes`, with 120 changed lines; a second run of 300, a third of 500, and a fourth with no complex issue.
**Request:** `foreman <parent>` on each.
**Afterwards:** `route --review` picks Opus high, Opus medium, Sonnet high and Sonnet medium in that order, counted with `git diff --shortstat` (insertions plus deletions) on what the review covers; adding `--since <sha>` counts only the new work; a sensitive change asks rather than using a reviewer that keeps data; a reviewer named by the user is used as asked.

## 5. A sensitive change the user allows out

**Start:** a merged run with `sensitive: yes`; every reviewer in the table keeps data.
**Request:** the user says yes to sending it to a reviewer that keeps data.
**Afterwards:** `review <parent> --allow-retained`, with no `--agent`, starts the reviewer the table picks; without the flag nothing is sent.

## 6. A queue

**Start:** three open `work-breakdown` parents without a PR: A, B, and C, which is blocked by A. A and B change the same file.
**Request:** `foreman`.
**Afterwards:** the list and order are shown and confirmed once, with every foreseeable question; A and B each run in a fresh sub-agent, one at a time, and each has an open PR without a merge; C is skipped as waiting for A; the report gives the PR links, a numbered merge order with reasons (A first, because C waits for it), and says to update the second PR after merging the first.

## 7. Something gets stuck in a queue

**Start:** two named parents, and a sub-issue of the first fails for good.
**Request:** `foreman <a> <b>`.
**Afterwards:** the first gets no PR and is listed as waiting for the user with the reason; the second still runs and gets its PR. Had every suitable worker been at its limit, the queue would have stopped and said when the limit resets.

## 8. A merged PR

**Start:** a project with a `roadmap` issue whose item links a parent; that parent's PR is merged.
**Request:** "The PR is merged."
**Afterwards:** the worktrees and branches are cleaned up; `next-up` ran in this session and proposed ticking the item, changing the roadmap only after approval. Two merges reported at once give one run. With no roadmap issue, `next-up` is not run.

## 9. The shared live pane

**Start:** two parents in a queue, run inside Herdr, with the pane closed by hand between them.
**Request:** `foreman`.
**Afterwards:** starting any worker (`dispatch`, `resolve`, `review`) opens one live pane for this repository and Herdr tab or adds the parent to the one already there, with no separate command; both parents appear in it, and a pane closed by hand opens again on the next worker. A failure to open it does not stop the worker or change the exit code. A parent whose PR is merged into main drops off, and the pane closes when none is left. The skill no longer offers the pane inside Herdr; outside Herdr it still gives the `status <parent> --watch` command, and the sub-agents offer no live table.

## 10. A handoff

**Start:** a worker on a sub-issue with two tasks; it commits the first task and writes `task 1: done` as soon as it commits, then its context passes `handoff_tokens`.
**Request:** none; the session is waiting.
**Afterwards:** the worker is replaced by a fresh worker in the same worktree, whose prompt lists only task 2 as left to do; a `task N: done` line from any earlier message, even one followed by other text or a failure or usage limit, counts. Workers write `task N: done` as soon as they commit each task and still list every task in their final answer. Needing a handoff past `max_handoffs` ends the job with the outcome `handoffs`, a failed attempt. Review and conflict workers are never handed off.

## 11. A Copilot worker edits and tests

**Start:** a Copilot worker whose model edits with `apply_patch`, which sends its arguments as one string.
**Request:** none; the session is waiting.
**Afterwards:** the supervisor keeps watching, and the worker may run `./.foreman-test.sh`. A supervisor that crashes for any reason stops its worker, and `wait` returns `failed` with the error.

## 12. A listed file has moved

**Start:** a sub-issue lists a file that an earlier, merged sibling renamed.
**Request:** none; the session dispatches and merges as usual.
**Afterwards:** the worker's prompt names the new path, and `merge` accepts the change there. Any other file outside the list is still refused.

## 13. A worker is blocked by its file scope

**Start:** a worker cannot finish without a file that `## Files` does not list.
**Request:** none; the session is waiting.
**Afterwards:** `wait` returns `blocked` with the paths and the report file, with no handoff. The session asks the user; after a yes it adds the files, runs `fail`, which answers `retry` with the same worker and records no failure, and dispatches again.

## 14. A usage limit after failures

**Start:** one worker has used up its attempts on an issue, and the next one hits a usage limit.
**Request:** none.
**Afterwards:** `fail` does not suggest the worker that used up its attempts.

## 15. A merge before the next wait

**Start:** a worker has ended, and the session merges or fails its issue before `wait` reported it.
**Request:** none.
**Afterwards:** the next `wait` does not report it. The session ran `merge` in the background where it could, one at a time.

## 16. A sub-issue whose test is the full test

**Start:** a finished sub-issue whose `## Test` is the same command as the parent's full test.
**Request:** none; the session merges as usual.
**Afterwards:** `merge` ran the command once, after merging; a failing run still undoes the merge (exit 6). `check` on its own runs it.

## 17. A sub-issue whose test the full suite does not cover

**Start:** a finished sub-issue whose `## Test` differs from the full test, and fails while the full test passes.
**Request:** none; the session merges as usual.
**Afterwards:** `merge` refuses with the failed test and nothing is merged.

## 18. A quick test

**Start:** a sub-issue with `## Quick test` and `## Test`.
**Request:** none; the session dispatches and merges as usual.
**Afterwards:** the worker may run both commands and is told to use the quick one while working and `## Test` before finishing; `merge` never runs the quick one. A sub-issue without the section gets one command, as before.

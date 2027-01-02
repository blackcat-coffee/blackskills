#!/usr/bin/env python3
"""Run cheaper coding agents on GitHub issues: route, dispatch, wait, check, merge, clean up."""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("foreman needs Python 3.11 or newer")

import agents
import jobs
import routing
from common import (HERE, TIERS, Fail, config, config_files, diff_lines, gh, git, repo_root, run, set_state,
                    sub_issue_numbers, user_config_path, view_issue)

# A worker's shell is limited to a list of commands, which a test with a pipe never matches: it runs a script.
TEST_SCRIPT = ".foreman-test.sh"
QUICK_SCRIPT = ".foreman-quick-test.sh"

PROMPT = """You are a worker. Do exactly the issue below, in the current folder: a git worktree made for you.
Read the repository's agent instructions (AGENTS.md or CLAUDE.md) first, then follow these rules:

{rules}

# Issue #{number}: {title}

{body}
"""


# ---------- shared by the subcommands ----------

def settings():
    cfg = config(repo_root())
    if not cfg["models"]:
        raise Fail("no providers are set up: run `config`", 2)
    return cfg


def model_of(cfg, agent):
    if agent not in cfg["models"]:
        raise Fail(f"unknown agent or its provider is not set up: {agent}", 2)
    return cfg["models"][agent]


def worktree_path(name):
    return repo_root() / ".worktrees" / name


def issue_branch(parent, number):
    return f"issue/{parent}-{number}"


def branch_of(parent):
    branch = jobs.feature_branch(parent)
    if not branch:
        raise Fail(f"#{parent} has no feature branch yet: run `start {parent}`", 2)
    return branch


def feature_worktree(parent):
    path = worktree_path(f"feat-{parent}")
    if not path.is_dir():
        add_worktree(path, branch_of(parent))
    return path


def add_worktree(path, *args):
    root = repo_root()
    exclude = root / ".git" / "info" / "exclude"
    for name, probe in ((".worktrees/", ".worktrees/x"), (TEST_SCRIPT, TEST_SCRIPT), (QUICK_SCRIPT, QUICK_SCRIPT)):
        if not git("check-ignore", probe, cwd=root, check=False):
            exclude.parent.mkdir(parents=True, exist_ok=True)
            with exclude.open("a") as handle:
                handle.write(f"\n{name}\n")
    git("worktree", "add", path, *args, cwd=root)


def drop_worktree(path, branch):
    root = repo_root()
    if path.is_dir():
        git("worktree", "remove", "--force", path, cwd=root)
    if git("branch", "--list", branch, cwd=root):
        git("branch", "-D", branch, cwd=root)


def merged_numbers(parent):
    """The issues whose merge commit is on the feature branch."""
    branch = jobs.feature_branch(parent)
    if not branch:
        return set()
    log = git("log", branch, "--merges", "--format=%s", cwd=repo_root())
    return {int(n) for n in re.findall(r"^Merge issue #(\d+):", log, re.MULTILINE)}


def members(parent):
    """The issues a parent stands for: its sub-issues, or itself when it has none."""
    listed = jobs.read_json(jobs.run_dir(parent) / "members.json") or []
    return sorted(set(listed) | set(sub_issue_numbers(parent))) or [parent]


def last_job(parent, issue):
    found = [job for job in jobs.jobs(parent) if job["issue"] == issue]
    return found[-1] if found else None


def listed_files(issue):
    return [f.removeprefix("./") for f in issue["files"]]


def full_test(parent, given):
    command = given or view_issue(parent)["full_test"]
    if not command:
        raise Fail(f"#{parent} names no full test command: pass --full-test", 2)
    return command


def diff_base(feature, since=None):
    return since or git("merge-base", "origin/HEAD", "HEAD", cwd=feature, check=False) \
        or git("merge-base", "main", "HEAD", cwd=feature)


def shell_test(command, cwd, minutes):
    """Run a test command. Returns whether it passed and the last lines of its output."""
    try:
        result = subprocess.run(["bash", "-c", command], cwd=cwd, stdin=subprocess.DEVNULL, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, errors="replace",
                                timeout=minutes * 60)
    except subprocess.TimeoutExpired:
        return False, f"timed out after {minutes} min"
    return result.returncode == 0, "\n".join(result.stdout.strip().split("\n")[-20:])


def table(parent):
    """One line per worker run: issue, tier, model, stage, time, ho, tokens, last action."""
    merged = merged_numbers(parent)
    latest = {job["issue"]: job for job in jobs.jobs(parent)}
    rows = [("issue", "tier", "model", "stage", "time", "ho", "tokens", "last action")]
    for issue, job in latest.items():
        result = job["result"]
        if result:
            stage = "merged" if issue in merged else result["outcome"]
            seconds, last, tokens = result.get("seconds", 0), result.get("last", ""), result.get("tokens")
            handoffs = result.get("handoffs", 0)
        else:
            progress = jobs.live_progress(job)
            stage = "running" if jobs.alive(job.get("pid")) else "lost"
            seconds = job.get("seconds_offset", 0) + time.time() - job.get("worker_started_wall", job["started"])
            last, tokens, handoffs = progress.last, progress.tokens, job.get("handoffs", 0)
        model = (result or {}).get("model") or job["model"]
        rows.append((f"#{issue}" if isinstance(issue, int) else issue, job.get("tier", "-"), model.split("/")[-1][:28],
                     stage, f"{int(seconds) // 60}m{int(seconds) % 60:02d}", str(handoffs),
                     f"{tokens / 1000:.0f}k" if tokens else "?", last))
    widths = [max(len(str(row[i])) for row in rows) for i in range(7)]
    return "\n".join("  ".join([*(str(row[i]).ljust(widths[i]) for i in range(7)), str(row[7])]) for row in rows)


def launch(cfg, parent, issue, agent, prompt, cwd, tests, tier, read_only=False, tasks=(), quick=None):
    model = model_of(cfg, agent)
    if agents.model_gone(model):
        raise Fail(f"{agent} uses {model['model']}, which is no longer offered", 2)
    if len(jobs.running(parent)) >= cfg["limits"]["max_parallel"]:
        raise Fail("max_parallel workers are running: wait for one", 5)
    paid = [j for j in jobs.running(parent) if j.get("paid")]
    if model.get("cost") == "paid" and len(paid) >= cfg["limits"]["max_paid"]:
        raise Fail("max_paid paid workers are running: wait for one, or pick an unpaid worker", 5)
    scripts = [(TEST_SCRIPT, tests)] if tests else []
    if quick:
        scripts.append((QUICK_SCRIPT, [quick]))
    for name, commands in scripts:
        script = Path(cwd, name)
        script.write_text("\n".join(["#!/usr/bin/env bash", *commands]) + "\n")
        script.chmod(0o755)
    # Run by its path: Copilot matches a `bash …` command by `bash` alone, which would allow any command.
    tests = [f"./{name}" for name, _ in scripts]
    command, env = agents.command(model["provider"], model["model"], model.get("effort"), prompt, tests, read_only)
    limits = cfg["limits"]
    job = jobs.start(parent, issue, {
        "agent": agent, "provider": model["provider"], "model": model["model"], "tier": tier,
        "paid": model.get("cost") == "paid", "cwd": str(cwd), "command": command, "env": env,
        "prompt": prompt, "effort": model.get("effort"), "tests": tests, "read_only": read_only,
        "tasks": list(tasks),
        "handoff_tokens": limits["handoff_tokens"], "max_handoffs": limits["max_handoffs"],
        "max_s": 60 * limits[f"max_min_{tier}"], "silence_s": 60 * limits["silence_min"],
        "command_s": 60 * limits["test_timeout_min"],
        # OpenCode reports a command only when it ends, so its silence must outlast a test run.
        **({"silence_s": 60 * max(limits["silence_min"], limits["test_timeout_min"])}
           if model["provider"] == "opencode" else {})})
    try:
        import pane
        pane.follow(parent)
    except Exception:
        pass
    return job


# ---------- subcommands ----------

def cmd_config(args):
    if args.write:
        providers = [p for p in args.write.split(",") if p]
        if unknown := set(providers) - set(agents.PROVIDERS):
            raise Fail(f"unknown provider: {', '.join(unknown)}", 2)
        path = user_config_path()
        if path.exists():
            raise Fail(f"{path} exists: edit it", 2)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"[limits]\nmax_parallel = {args.max_parallel}\nmax_paid = {args.max_paid}\n\n"
                        + "".join(f"[providers.{p}]\n" for p in providers))
        print(f"wrote {path}")
        return
    root = repo_root()
    files = config_files(root)
    print(f"installed CLIs: {', '.join(agents.installed()) or 'none'}")
    if not files:
        print(f"no config: ask which providers to use, then `config --write a,b` writes {user_config_path()}")
        return
    cfg = config(root)
    print(f"config: {', '.join(map(str, files))}")
    print(f"providers: {', '.join(cfg['providers'])}")
    print(" ".join(f"{k}={cfg['limits'][k]}" for k in ("max_parallel", "max_paid", "max_attempts")))


def yes_no(value):
    if isinstance(value, bool):
        return value
    if value.lower() in ("yes", "y", "true", "1"):
        return True
    if value.lower() in ("no", "n", "false", "0"):
        return False
    raise argparse.ArgumentTypeError("give yes or no")


def reviewer_for(cfg, parent, since, sensitive, writers, lines=None, complex=None):
    """The reviewer the table picks for a run, from the diff size and its issues."""
    feature = feature_worktree(parent)
    if lines is None:
        lines = diff_lines(diff_base(feature, since), cwd=feature)
    if complex is None:
        complex = any(view_issue(n)["complex"] for n in [parent, *members(parent)])
    return routing.reviewers(cfg, sensitive, writers, lines, complex)


def cmd_route(args):
    cfg = settings()
    if args.review:
        sensitive = args.sensitive or bool(args.parent and any(
            view_issue(n)["sensitive"] for n in members(args.parent)))
        if args.parent and (args.lines is None or args.complex is None):
            found = reviewer_for(cfg, args.parent, args.since, sensitive, args.writers.split(","),
                                 args.lines, args.complex)
        else:
            found = routing.reviewers(cfg, sensitive, args.writers.split(","), args.lines or 0,
                                      bool(args.complex))
        skipped = []
    else:
        if args.tier not in TIERS:
            raise Fail("give --tier S, M or L, or --review", 2)
        found, skipped = routing.rank(cfg, args.tier, args.sensitive, args.busy.split(","), args.no_paid,
                                      args.no_trial)
    for line in skipped:
        print(f"skipped {line}", file=sys.stderr)
    if not found:
        raise Fail("no worker fits: ask the user", 3)
    for name, reason in found[:args.top]:
        print(f"{name}\t{cfg['models'][name]['model']}\t{reason}")


def cmd_plan(args):
    parent = args.issues[0]
    if len(args.issues) > 1:
        jobs.write_json(jobs.run_dir(parent) / "members.json", args.issues)
    numbers, merged = members(parent), merged_numbers(parent)
    top = view_issue(parent)
    open_blockers = [n for n in top["blocked_by"] if n not in numbers and view_issue(n)["state"] == "OPEN"]
    print(f"parent #{parent}: {top['title']}")
    if open_blockers:
        print(f"BLOCKED until merged: {', '.join(f'#{n}' for n in open_blockers)}")
    if numbers != [parent]:
        print(f"full test: {top['full_test'] or 'MISSING'}")
    print(f"feature branch: {jobs.feature_branch(parent) or 'none'}")
    reviewed = re.findall(r"<!-- foreman-reviewed (\w+) -->", gh("issue", "view", str(parent), "--json", "comments"))
    if reviewed:
        print(f"reviewed up to: {reviewed[-1]}")
    for number in numbers:
        issue = top if number == parent else view_issue(number)
        state = "merged" if number in merged else "closed" if issue["state"] == "CLOSED" else "open"
        waits = [n for n in issue["blocked_by"] if n in numbers and n not in merged]
        job = last_job(parent, number)
        if state == "open" and job:
            state = job["result"]["outcome"] if job["result"] else "running"
        line = (f"#{number} {state} tier={issue['tier'] or '?'} "
                f"sensitive={ {True: 'yes', False: 'no', None: '?'}[issue['sensitive']] } "
                f"complex={ {True: 'yes', False: 'no', None: '?'}[issue['complex']] } "
                f"agent={issue['agent'] or '?'}")
        if waits:
            line += f" waits={','.join(f'#{n}' for n in waits)}"
        if issue["missing"] and state == "open":
            line += f" MISSING={','.join(issue['missing'])}"
        print(f"{line} | {issue['title'][:60]}")


def open_prs():
    """The open PR of each parent that has one, by parent number."""
    listed = json.loads(gh("pr", "list", "--state", "open", "--limit", "100", "--json",
                           "number,url,headRefName,isDraft,additions,deletions,files"))
    found = {}
    for pr in listed:
        if match := re.match(r"feat/(\d+)-", pr.get("headRefName", "")):
            found[int(match[1])] = pr
    return found


def open_parents():
    listed = gh("issue", "list", "--label", "work-breakdown", "--state", "open", "--limit", "100", "--json", "number")
    return sorted(issue["number"] for issue in json.loads(listed))


def waiting_on(number, parents):
    """The listed parents that are blocked by this one."""
    return [n for n, issue in parents.items() if number in issue["blocked_by"]]


def cmd_queue(args):
    numbers = args.parents or open_parents()
    if args.parents:
        loose = [n for n in numbers if not sub_issue_numbers(n)]
        if len(loose) == len(numbers):
            print(f"loose issues, no queue: run `plan {' '.join(map(str, numbers))}`")
            return
        if loose:
            raise Fail(f"mixed: {', '.join(f'#{n}' for n in loose)} has no sub-issues: ask the user", 2)
    parents, prs = {n: view_issue(n) for n in numbers}, open_prs()
    run_now, skipped = [], []
    for number, issue in parents.items():
        blockers = [n for n in issue["blocked_by"] if view_issue(n)["state"] == "OPEN"]
        name = f"#{number} {issue['title']}"
        if number in prs:
            skipped.append(f"skip: {name} (has PR {prs[number]['url']})")
        elif blockers:
            skipped.append(f"skip: {name} (waits for {', '.join(f'#{n}' for n in blockers)})")
        elif issue["state"] == "OPEN":
            resume = ", resume" if jobs.feature_branch(number) else ""
            run_now.append((-len(waiting_on(number, parents)), number, f"run: {name}{resume}"))
        else:
            skipped.append(f"skip: {name} (closed)")
    print("\n".join([line for *_, line in sorted(run_now)] + skipped) or "nothing to queue")


def cmd_merge_order(args):
    prs = open_prs()
    built = {n: prs[n] for n in args.parents if n in prs}
    parents = {n: view_issue(n) for n in set(open_parents()) | set(built)}
    files = {n: {f["path"] for f in pr["files"]} for n, pr in built.items()}
    ordered, free, drafts = [], [], []
    for number, pr in built.items():
        shares = sorted(n for n, other in built.items() if n != number and not other["isDraft"] and files[n] & files[number])
        waits = waiting_on(number, parents)
        if pr["isDraft"]:
            drafts.append(f"not ready (draft): {pr['url']} (#{number})")
        elif shares or waits:
            ordered.append((-len(waits), pr["additions"] + pr["deletions"], number, shares, waits))
        else:
            free.append(f"any time: {pr['url']} (#{number})")
    done = set()
    for position, (_, size, number, shares, waits) in enumerate(sorted(ordered), 1):
        reasons = [f"{', '.join(f'#{n}' for n in waits)} waits for it"] if waits else []
        if earlier := [n for n in shares if n in done]:
            reasons.append(f"changes files of {', '.join(f'#{n}' for n in earlier)}: after that merge, "
                           f"`update {number}` and push")
        elif shares:
            reasons.append(f"changes files of {', '.join(f'#{n}' for n in shares)}, {size} lines")
        done.add(number)
        print(f"{position}. {built[number]['url']} (#{number}): {'; '.join(reasons)}")
    for line in free + drafts + [f"no open PR: #{n}" for n in args.parents if n not in built]:
        print(line)


def cmd_start(args):
    root, parent = repo_root(), args.parent
    branch = jobs.feature_branch(parent)
    if not branch:
        own = members(parent)
        blockers = [n for n in view_issue(parent)["blocked_by"] if n not in own and view_issue(n)["state"] == "OPEN"]
        if blockers:
            raise Fail(f"#{parent} is blocked until {', '.join(f'#{n}' for n in blockers)} is merged", 5)
        slug = re.sub(r"[^a-z0-9]+", "-", view_issue(parent)["title"].lower()).strip("-")[:40].rstrip("-")
        branch = f"feat/{parent}-{slug or 'work'}"
        git("fetch", "origin", cwd=root, check=False)
        base = "origin/HEAD" if git("rev-parse", "--verify", "--quiet", "origin/HEAD", cwd=root, check=False) else "HEAD"
        git("branch", "--no-track", branch, base, cwd=root)
    print(f"{branch} in {feature_worktree(parent)}")


def cmd_dispatch(args):
    cfg, parent = settings(), args.parent
    issue = view_issue(args.issue)
    agent = args.agent or issue["agent"]
    missing = [m for m in issue["missing"] if m != "agent"]
    if missing or not agent:
        raise Fail(f"#{args.issue} is missing: {', '.join(missing or ['agent'])}", 2)
    model = model_of(cfg, agent)
    if args.issue in merged_numbers(parent):
        raise Fail(f"#{args.issue} is already merged", 5)
    switched_from = None
    if agents.model_gone(model):
        found, _ = routing.rank(cfg, issue["tier"], issue["sensitive"], no_trial=True)
        paid = [name for name, _ in found if cfg["models"][name].get("cost") == "paid"]
        replacement = next((name for name, _ in found if cfg["models"][name].get("cost") != "paid"), None)
        if not replacement:
            raise Fail(f"{agent} uses {model['model']}, which is no longer offered; "
                       f"paid choices: {', '.join(paid) or 'none'}: pass --agent", 2)
        switched_from = f"{agent} uses {model['model']}, which is no longer offered"
        agent = replacement
        model = model_of(cfg, agent)
    if issue["sensitive"] and model.get("data") != "zero-retention":
        raise Fail(f"#{args.issue} is sensitive and {agent} keeps or trains on data: pick another", 2)
    waits = [n for n in issue["blocked_by"] if n in members(parent) and n not in merged_numbers(parent)]
    if waits:
        raise Fail(f"#{args.issue} waits for {', '.join(f'#{n}' for n in waits)}", 5)
    if any(job["issue"] == args.issue for job in jobs.running(parent)):
        raise Fail(f"#{args.issue} already has a running worker", 5)
    path = worktree_path(f"issue-{args.issue}")
    branch = issue_branch(parent, args.issue)
    previous = last_job(parent, args.issue)
    if path.is_dir() and previous and not previous.get("counted"):
        raise Fail(f"#{args.issue} has an earlier attempt: `merge` it if it is done, else `fail` it first", 5)
    drop_worktree(path, branch)
    add_worktree(path, "-b", branch, branch_of(parent))
    rules = (HERE.parent / "references" / "worker-rules.md").read_text()
    prompt = PROMPT.format(rules=rules, number=args.issue, title=issue["title"], body=issue["body"])
    if moves := jobs.renamed(listed_files(issue), branch_of(parent)):
        prompt += ("\nFiles under `## Files` have moved since the issue was written. Use the new path:\n"
                   + "".join(f"- `{old}` is now `{new}`\n" for old, new in moves.items()))
    try:
        launch(cfg, parent, args.issue, agent, prompt, path, [issue["test"]], issue["tier"], tasks=issue["tasks"],
               quick=issue["quick_test"])
    except Fail:
        drop_worktree(path, branch)
        raise
    set_state(args.issue, "in-progress")
    if switched_from:
        print(f"{switched_from}; using {agent}")
    print(table(parent))


def mark_limit(job):
    key = f"agent:{job['agent']}" if job["provider"] == "opencode" else f"provider:{job['provider']}"
    routing.mark(key, "usage limit", hours=24 if job["provider"] == "opencode" else 5)


def cmd_wait(args):
    parent, deadline = args.parent, time.monotonic() + args.timeout
    while True:
        ready, active = [], []
        for job in jobs.jobs(parent):
            if job.get("seen"):
                continue
            if not job["result"] and not jobs.alive(job.get("pid")):
                job["result"] = jobs.read_json(job["result_file"]) or {
                    "outcome": "failed", "detail": "the worker was lost (restart or kill)", "seconds": 0, "last": ""}
                jobs.write_json(job["result_file"], job["result"])
            (ready if job["result"] else active).append(job)
        if ready or not active or time.monotonic() > deadline:
            break
        time.sleep(float(os.environ.get("FOREMAN_POLL", "2")))
    for job in ready:
        result = job["result"]
        if result["outcome"] == "limit":
            mark_limit(job)
        name = f"#{job['issue']}" if isinstance(job["issue"], int) else job["issue"]
        print(f"{name} {result['outcome']} ({job['agent']}) {result['detail']}".rstrip())
        if result.get("final") and (result["outcome"] == "blocked" or not isinstance(job["issue"], int)):
            print(f"report: {result['final']}")
        stored = jobs.read_json(job["path"])
        jobs.write_json(job["path"], {**stored, "seen": True})
    if ready:
        print(table(parent))
    elif active:
        print(f"still running: {', '.join(str(j['issue']) for j in active)}")
        raise Fail("", 4)
    else:
        print("no worker is running")
        raise Fail("", 3)


def check(cfg, parent, number, full=None):
    """What is wrong with a finished issue branch. An empty list means it can be merged.

    `full` is the full test command a merge runs afterwards: an issue test that is the same is left to it."""
    issue, path = view_issue(number), worktree_path(f"issue-{number}")
    job = last_job(parent, number)
    if not path.is_dir() or not job:
        return [f"#{number} has no worktree or worker run"]
    if not job["result"]:
        return ["the worker is still running"]
    result = job["result"]
    tasks_left = jobs.result_tasks_left(result, issue["tasks"])
    task_problem = ([f"#{number} has tasks left undone: "
                     + ", ".join(f"task {t['n']}: {t['text']}" for t in tasks_left)] if tasks_left else [])
    if result.get("outcome") == "blocked":
        return [f"#{number} is blocked: {result.get('detail', '')}"]
    if result.get("outcome") == "handoffs":
        return [f"#{number} ran out of handoffs", *task_problem]
    base = git("merge-base", branch_of(parent), "HEAD", cwd=path)
    problems = list(task_problem)
    if git("status", "--porcelain", cwd=path):
        problems.append("uncommitted changes in the worktree")
    changed = git("diff", "--name-only", base, "HEAD", cwd=path).split("\n")
    if changed == [""]:
        problems.append("nothing was committed")
    else:
        allowed = listed_files(issue)
        allowed += jobs.renamed(allowed, branch_of(parent)).values()
        extra = [c for c in changed if not any(c == a or (a.endswith("/") and c.startswith(a)) for a in allowed)]
        if extra:
            problems.append(f"changed files the issue does not list: {', '.join(extra)}")
    if issue["test"] != full:
        passed, output = shell_test(issue["test"], path, cfg["limits"]["test_timeout_min"])
        if not passed:
            problems.append(f"test failed: {issue['test']}\n{output}")
    return problems


def cmd_check(args):
    problems = check(settings(), args.parent, args.issue)
    if problems:
        raise Fail("\n".join(problems), 6)
    print(f"#{args.issue} ok")


def record(parent, number, outcome, job):
    result = job["result"] or {}
    routing.add_history({"repo": repo_root().name, "issue": number, "tier": job["tier"], "agent": job["agent"],
                         "outcome": outcome, "active_s": result.get("seconds"), "tokens": result.get("tokens")})


def mark_seen(parent, number):
    """An issue that is merged or dropped has nothing left for `wait` to report."""
    for job in jobs.jobs(parent):
        if job["issue"] == number and job["result"]:
            jobs.write_json(job["path"], {**jobs.read_json(job["path"]), "seen": True})


def failed_attempts(parent, number):
    """How many attempts each worker has failed on this issue."""
    return Counter(j["agent"] for j in jobs.jobs(parent) if j["issue"] == number and j.get("counted"))


def spent_workers(cfg, parent, number):
    """The workers that used up their attempts on this issue."""
    return [a for a, n in failed_attempts(parent, number).items() if n >= cfg["limits"]["max_attempts"]]


def cmd_merge(args):
    cfg, parent, number = settings(), args.parent, args.issue
    command = full_test(parent, args.full_test)
    if problems := check(cfg, parent, number, command):
        raise Fail("\n".join(problems), 6)
    issue, feature = view_issue(number), feature_worktree(parent)
    if git("status", "--porcelain", cwd=feature):
        raise Fail(f"{feature} has uncommitted changes", 6)
    branch = issue_branch(parent, number)
    result = run(["git", "merge", "--no-ff", "-m", f"Merge issue #{number}: {issue['title']}", branch],
                 cwd=feature, check=False)
    if result.returncode:
        files = git("diff", "--name-only", "--diff-filter=U", cwd=feature)
        git("merge", "--abort", cwd=feature, check=False)
        raise Fail(f"merge conflict in: {files or result.stderr.strip()}", 7)
    passed, output = shell_test(command, feature, cfg["limits"]["test_timeout_min"])
    if not passed:
        git("reset", "--keep", "HEAD~1", cwd=feature)
        raise Fail(f"full tests failed after the merge, which is undone:\n{output}", 6)
    record(parent, number, "merged", last_job(parent, number))
    mark_seen(parent, number)
    drop_worktree(worktree_path(f"issue-{number}"), branch)
    set_state(number, "merged")
    print(f"#{number} merged into {branch_of(parent)}")
    print(table(parent))


def cmd_fail(args):
    """Throw away a failed attempt and say what to do next."""
    cfg, parent, number = settings(), args.parent, args.issue
    job = last_job(parent, number)
    if not job:
        raise Fail(f"#{number} has no worker run", 2)
    jobs.stop(job)
    job = last_job(parent, number)
    outcome = (job["result"] or {}).get("outcome")
    drop_worktree(worktree_path(f"issue-{number}"), issue_branch(parent, number))
    issue = view_issue(number)
    if outcome == "limit":
        if not job.get("seen"):
            mark_limit(job)
        mark_seen(parent, number)
        found, _ = routing.rank(cfg, job["tier"], issue["sensitive"], spent_workers(cfg, parent, number),
                                no_trial=True)
        print(f"switch {found[0][0]}" if found
              else "wait: every suitable worker is at its limit or out of attempts here")
        return
    mark_seen(parent, number)
    if outcome == "blocked" and not args.impossible:
        print(f"retry {job['agent']}")
        return
    if not args.impossible:
        record(parent, number, "failed", job)
    jobs.write_json(job["path"], {**jobs.read_json(job["path"]), "counted": True})
    attempts = failed_attempts(parent, number)[job["agent"]]
    verdict, agent = ("give-up", "") if args.impossible else routing.next_worker(
        cfg, job["agent"], job["tier"], attempts, issue["sensitive"], spent_workers(cfg, parent, number))
    if verdict == "give-up":
        set_state(number, "failed")
    print(f"{verdict} {agent}".strip())


def cmd_stop(args):
    job = last_job(args.parent, args.issue)
    if not job:
        raise Fail(f"#{args.issue} has no worker run", 2)
    jobs.stop(job)
    print(table(args.parent))


def cmd_status(args):
    if args.pane:
        import pane
        return pane.open_pane(args.parent)
    while True:
        text = table(args.parent)
        if not args.watch:
            return print(text)
        print(f"\033[2J\033[H#{args.parent}  {time.strftime('%H:%M:%S')}  (Ctrl-C to close)\n\n{text}", flush=True)
        time.sleep(2)


def cmd_update(args):
    """Merge the latest main into the feature branch and run the full tests."""
    cfg, root = settings(), repo_root()
    feature = feature_worktree(args.parent)
    command = full_test(args.parent, args.full_test)
    git("fetch", "origin", cwd=root, check=False)
    main = "origin/HEAD" if git("rev-parse", "--verify", "--quiet", "origin/HEAD", cwd=root, check=False) else "main"
    if not git("rev-parse", "--verify", "--quiet", "MERGE_HEAD", cwd=feature, check=False):
        result = run(["git", "merge", "--no-edit", main], cwd=feature, check=False)
        if result.returncode:
            files = git("diff", "--name-only", "--diff-filter=U", cwd=feature)
            raise Fail(f"merge conflict, left for `resolve`: {files or result.stderr.strip()}", 7)
    elif git("diff", "--name-only", "--diff-filter=U", cwd=feature):
        raise Fail("conflicts are still unresolved", 7)
    passed, output = shell_test(command, feature, cfg["limits"]["test_timeout_min"])
    if not passed:
        raise Fail(f"full tests failed after merging {main}:\n{output}", 6)
    print(f"{branch_of(args.parent)} has {main}, full tests pass")


def cmd_resolve(args):
    """A worker that resolves the conflicts `update` left in the feature worktree."""
    cfg, feature = settings(), feature_worktree(args.parent)
    files = git("diff", "--name-only", "--diff-filter=U", cwd=feature)
    if not files:
        raise Fail("there is no conflict to resolve", 2)
    command = full_test(args.parent, args.full_test)
    prompt = (f"A merge of main into this branch stopped on conflicts in:\n{files}\n\nResolve them so that both "
              f"sides keep working, run `./{TEST_SCRIPT}`, then `git add` the files and `git commit --no-edit`. "
              "Change nothing else and never push.")
    launch(cfg, args.parent, "resolve", args.agent, prompt, feature, [command], "M")
    print(table(args.parent))


def cmd_review(args):
    cfg, parent = settings(), args.parent
    feature = feature_worktree(parent)
    base = diff_base(feature, args.since)
    specs, seen = [], {parent}
    specs.append(f"# Parent #{parent}\n{view_issue(parent)['body']}")
    for number in members(parent):
        if number not in seen:
            issue = view_issue(number)
            specs.append(f"# Sub-issue #{number}: {issue['title']}\n{issue['body']}")
    sensitive = any(view_issue(n)["sensitive"] for n in members(parent))
    if args.agent:
        agent = args.agent
        model_of(cfg, agent)
    else:
        writers = [j["agent"] for j in jobs.jobs(parent) if isinstance(j["issue"], int)]
        found = reviewer_for(cfg, parent, args.since, sensitive and not args.allow_retained, writers)
        if not found:
            raise Fail("no reviewer fits: ask the user", 2)
        agent = found[0][0]
    if sensitive and model_of(cfg, agent).get("data") != "zero-retention" and not args.allow_retained:
        raise Fail(f"the change holds sensitive data and {agent} keeps data: ask the user, "
                   "then pass --allow-retained", 2)
    rules = (HERE.parent / "references" / "review.md").read_text()
    scope = f" -- {shlex.join(args.paths)}" if args.paths else ""
    prompt = f"{rules}\n\nThe change: `git diff {base}...HEAD{scope}`\n\n" + "\n\n".join(specs)
    name = f"review{len([j for j in jobs.jobs(parent) if str(j['issue']).startswith('review')]) + 1}"
    launch(cfg, parent, name, agent, prompt, feature, [], "review", read_only=True)
    print(table(parent))


def cmd_reviewed(args):
    sha = git("rev-parse", "HEAD", cwd=feature_worktree(args.parent))
    gh("issue", "comment", str(args.parent), "--body", f"Reviewed up to {sha[:10]}.\n<!-- foreman-reviewed {sha} -->")
    print(f"recorded review of {sha[:10]}")


def cmd_report(args):
    """The Markdown table of what each issue took, for the PR."""
    totals = {}
    for job in jobs.jobs(args.parent):
        entry = totals.setdefault(job["issue"], {"runs": 0, "seconds": 0, "tokens": 0, "workers": []})
        result = job["result"] or {}
        entry["runs"] += 1
        entry["seconds"] += result.get("seconds") or 0
        entry["tokens"] += result.get("tokens") or 0
        model = result.get("model") or job["model"]
        if model not in entry["workers"]:
            entry["workers"].append(model)
    print("| Issue | Models | Runs | Tokens | Agent time |\n|---|---|---|---|---|")
    for issue, entry in totals.items():
        name = f"#{issue}" if isinstance(issue, int) else issue
        tokens = f"{entry['tokens']:,}" if entry["tokens"] else "unknown"
        print(f"| {name} | {', '.join(entry['workers'])} | {entry['runs']} | {tokens} | "
              f"{entry['seconds'] / 60:.1f} min |")
    seconds = sum(e["seconds"] for e in totals.values())
    print(f"| **Total** | | {sum(e['runs'] for e in totals.values())} | "
          f"{sum(e['tokens'] for e in totals.values()):,} | {seconds / 60:.1f} min |")
    print("\nWorkers only: the foreman session's own use is not counted.")


def cmd_cleanup(args):
    root, parent = repo_root(), args.parent
    branch = branch_of(parent)
    merged = json.loads(gh("pr", "list", "--head", branch, "--state", "merged", "--json", "number,headRefOid"))
    if not merged:
        raise Fail(f"no merged PR for {branch}: nothing is removed", 3)
    head = merged[0]["headRefOid"]
    if run(["git", "merge-base", "--is-ancestor", branch, head], cwd=root, check=False).returncode:
        raise Fail(f"{branch} has commits that are not in PR #{merged[0]['number']}: nothing is removed", 4)
    path = worktree_path(f"feat-{parent}")
    if path.is_dir() and git("status", "--porcelain", cwd=path):
        raise Fail(f"{path} has uncommitted changes: nothing is removed", 4)
    if jobs.running(parent):
        raise Fail("workers are still running", 4)
    leftovers = git("for-each-ref", "--format=%(refname:short)", f"refs/heads/issue/{parent}-*", cwd=root)
    drop_worktree(path, branch)
    if git("ls-remote", "--heads", "origin", branch, cwd=root, check=False):
        git("push", "origin", "--delete", branch, cwd=root)
    git("fetch", "--prune", "origin", cwd=root, check=False)
    if git("branch", "--show-current", cwd=root) in ("main", "master"):
        git("merge", "--ff-only", "origin/HEAD", cwd=root, check=False)
    shutil.rmtree(jobs.run_dir(parent), ignore_errors=True)
    print(f"removed {branch} and its worktree")
    if leftovers:
        print(f"left for you to check: {leftovers.replace(chr(10), ', ')}")


def cmd_limits(args):
    if args.action == "list":
        for key, mark in routing.marks().items():
            print(f"{key} until {time.strftime('%a %H:%M', time.localtime(mark['until']))}: {mark['reason']}")
        return
    key = f"provider:{args.name}" if args.name in agents.PROVIDERS else f"agent:{args.name}"
    if args.action == "mark":
        routing.mark(key, "limit reported by the user", hours=args.hours)
    else:
        routing.write_marks({k: v for k, v in routing.marks().items() if k != key})
    print(f"{args.action}ed {key}")


def parser():
    top = argparse.ArgumentParser(prog="foreman.py", description=__doc__)
    sub = top.add_subparsers(dest="command", required=True)

    def add(name, function, help, *arguments):
        command = sub.add_parser(name, help=help)
        command.set_defaults(function=function)
        for flags, options in arguments:
            command.add_argument(*flags, **options)

    def arg(*flags, **options):
        return flags, options

    parent, issue = arg("parent", type=int), arg("issue", type=int)
    tests = arg("--full-test", default="")
    add("config", cmd_config, "show the config, or write the first one",
        arg("--write", help="providers, comma-separated"), arg("--max-parallel", type=int, default=3),
        arg("--max-paid", type=int, default=1))
    add("route", cmd_route, "rank the workers for a tier, or the reviewers",
        arg("--tier", type=str.upper), arg("--sensitive", action="store_true"), arg("--busy", default=""),
        arg("--no-paid", action="store_true"), arg("--no-trial", action="store_true"),
        arg("--review", action="store_true"), arg("--writers", default=""), arg("--top", type=int, default=3),
        arg("--lines", "--changed", type=int), arg("--complex", nargs="?", const=True, default=None,
                                                  type=yes_no), arg("--since", default=""),
        arg("parent", type=int, nargs="?"))
    add("plan", cmd_plan, "the issues of a parent and what each still needs", arg("issues", type=int, nargs="+"))
    add("queue", cmd_queue, "which parents a queue runs, in order", arg("parents", type=int, nargs="*"))
    add("merge-order", cmd_merge_order, "the order to merge the queue's PRs", arg("parents", type=int, nargs="+"))
    add("start", cmd_start, "make the feature branch and worktree", parent)
    add("dispatch", cmd_dispatch, "start a worker on an issue", parent, issue, arg("--agent"))
    add("wait", cmd_wait, "until a worker ends", parent, arg("--timeout", type=int, default=540))
    add("check", cmd_check, "files, commit and test of a finished issue", parent, issue)
    add("merge", cmd_merge, "check, merge into the feature branch, run the full tests", parent, issue, tests)
    add("fail", cmd_fail, "drop an attempt and say what next", parent, issue,
        arg("--impossible", action="store_true", help="the issue cannot be done; not the worker's fault"))
    add("stop", cmd_stop, "stop a running worker", parent, issue)
    add("status", cmd_status, "the table of workers", parent, arg("--watch", action="store_true"),
        arg("--pane", action="store_true", help="show it live in a new Herdr pane"))
    add("update", cmd_update, "merge main into the feature branch and test", parent, tests)
    add("resolve", cmd_resolve, "a worker for merge conflicts", parent, arg("--agent", required=True), tests)
    add("review", cmd_review, "a read-only worker that reviews the change", parent,
        arg("--agent"), arg("--since"), arg("--paths", nargs="*"),
        arg("--allow-retained", action="store_true"))
    add("reviewed", cmd_reviewed, "record what has been reviewed", parent)
    add("report", cmd_report, "tokens and time per issue", parent)
    add("cleanup", cmd_cleanup, "after the PR is merged", parent)
    add("limits", cmd_limits, "usage limits", arg("action", choices=["list", "mark", "clear"]),
        arg("name", nargs="?"), arg("--hours", type=float, default=5))
    return top


def main(argv):
    if argv[:1] == ["_supervise"]:
        jobs.supervise(argv[1])
        return 0
    if argv[:1] == ["_pane"]:
        import pane
        pane.watch(argv[1], table)
        return 0
    args = parser().parse_args(argv)
    try:
        args.function(args)
    except Fail as error:
        if str(error):
            print(f"foreman: {error}", file=sys.stderr)
        return error.code
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

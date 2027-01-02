"""One worker run: a supervisor process that watches it and writes what happened.

The supervisor outlives the foreman session, so a stuck worker is stopped even when nobody waits.
"""

import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import agents
from common import HERE, Fail, cache_dir, git, repo_root


def run_dir(parent):
    root = repo_root()
    path = cache_dir() / "runs" / f"{root.name}-{abs(hash_path(root))}" / str(parent)
    path.mkdir(parents=True, exist_ok=True)
    return path


def hash_path(path):
    """A number that stays the same between runs, unlike `hash`."""
    value = 0
    for byte in str(path).encode():
        value = (value * 131 + byte) % 10**9
    return value


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        return None


def write_json(path, data):
    temporary = Path(f"{path}.tmp")
    temporary.write_text(json.dumps(data, indent=2))
    temporary.replace(path)


def jobs(parent):
    """Every run of this parent, oldest first, with its result where it has one."""
    found = []
    for path in run_dir(parent).glob("*.job.json"):
        job = read_json(path)
        if job:
            job["path"] = str(path)
            job["result"] = read_json(job["result_file"])
            found.append(job)
    return sorted(found, key=lambda job: job["started"])


def alive(pid):
    try:
        os.kill(pid, 0)
    except (OSError, TypeError):
        return False
    return True


def running(parent):
    return [job for job in jobs(parent) if not job["result"] and alive(job.get("pid"))]


def start(parent, issue, job):
    """Write the job and leave a detached supervisor to run it."""
    folder = run_dir(parent)
    number = len(list(folder.glob(f"{issue}-*.job.json"))) + 1
    base = folder / f"{issue}-{number}"
    job.update(issue=issue, parent=parent, started=time.time(), log=f"{base}.log", errors=f"{base}.err",
               result_file=f"{base}.result.json")
    path = f"{base}.job.json"
    write_json(path, job)
    process = subprocess.Popen([sys.executable, str(HERE / "foreman.py"), "_supervise", path],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=open(f"{base}.supervisor", "w"), start_new_session=True)
    job["pid"] = process.pid
    write_json(path, job)
    return job


def kill(process):
    """Stop a worker and everything it started."""
    for stop in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, stop)
        except OSError:
            return
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            continue


def clear_index_lock(cwd):
    git_dir = git("rev-parse", "--git-dir", cwd=cwd, check=False)
    if not git_dir:
        return
    lock = Path(git_dir)
    if not lock.is_absolute():
        lock = Path(cwd) / lock
    lock = lock / "index.lock"
    try:
        lock.unlink()
    except OSError:
        pass


def task_status(text, tasks):
    done = {int(n) for n in re.findall(r"(?mi)^task\s+(\d+)\s*:\s*done\s*$", text or "")}
    return [task for task in tasks if task["n"] not in done]


def result_tasks_left(result, tasks):
    """The tasks a finished run never reported done."""
    if "tasks_left" in result:
        return result["tasks_left"]
    final = result.get("final")
    text = Path(final).read_text() if final and Path(final).is_file() else ""
    return task_status(text, tasks)


def handoff_prompt(original, cwd, progress, tasks_left=(), parent=None):
    commits = ""
    if parent is not None:
        feature = feature_branch(parent, cwd)
        if feature and (base := git("merge-base", feature, "HEAD", cwd=cwd, check=False)):
            commits = git("log", "--oneline", f"{base}..HEAD", cwd=cwd, check=False)
    status = git("status", "--short", cwd=cwd, check=False)
    diff = git("diff", "--stat", cwd=cwd, check=False)
    staged = git("diff", "--stat", "--cached", cwd=cwd, check=False)
    parts = [original, "", "---", "You are carrying on earlier work in this worktree. Keep the worktree as it is.",
             "", "Commits on this branch:", commits or "(none)", "", "Uncommitted changes (git status):",
             status or "(clean)", "", "Diff stat:", diff or "(none)"]
    if staged:
        parts += ["", "Staged diff stat:", staged]
    if tasks_left:
        parts += ["", "Tasks left to do:", *[f"- task {t['n']}: {t['text']}" for t in tasks_left]]
    parts += ["", "The previous worker's last message:", progress.text or progress.last or "(none)"]
    return "\n".join(parts)


def supervise(job_path):
    """Run a job. If the supervisor itself fails, its worker must not carry on unwatched."""
    job, workers = read_json(job_path), []
    try:
        watch(job_path, job, workers)
    except Exception as error:
        if workers:
            kill(workers[-1])
            kill_leftovers(workers[-1])
        write_json(job["result_file"], {
            "outcome": "failed", "detail": f"the supervisor crashed: {type(error).__name__}: {error}"[:200],
            "seconds": int(time.time() - job["started"]), "tokens": None, "last": ""})
        raise


def blocked_on(text):
    """The files a worker says it cannot finish without, or None."""
    found = re.findall(r"(?mi)^blocked:\s*(\S.*?)\s*$", text or "")
    if not found or re.match(r"(?i)(none|nothing|no|n/a)\b", found[-1]):
        return None
    return found[-1]


def watch(job_path, job, workers):
    provider = job["provider"]
    total_tokens = 0
    total_seconds = 0
    handoffs = 0
    max_handoffs = int(job.get("max_handoffs", 0))
    handoff_tokens = int(job.get("handoff_tokens", 0))
    prompt = job.get("prompt", "")
    can_handoff = handoff_tokens > 0 and isinstance(job.get("issue"), int)
    offset = 0
    stopping = []
    reports = []
    tasks_left = task_status("", job.get("tasks") or [])
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))
    with open(job["log"], "a") as log, open(job["errors"], "a") as errors:
        while True:
            progress = agents.Progress(provider)
            command, cmd_env = agents.command(provider, job["model"], job.get("effort"), prompt,
                                              job.get("tests", []), job.get("read_only", False))
            env = {**agents.worker_env(provider, job["cwd"]), **cmd_env}
            try:
                worker = subprocess.Popen(command, cwd=job["cwd"], env=env, stdin=subprocess.DEVNULL,
                                          stdout=log, stderr=errors, start_new_session=True)
                workers.append(worker)
            except OSError as error:
                write_json(job["result_file"], {"outcome": "failed", "detail": str(error),
                                                "seconds": total_seconds, "tokens": total_tokens or None,
                                                "last": "", "handoffs": handoffs, "tasks_left": tasks_left})
                return
            started = heard = time.monotonic()
            size, verdict, detail = 0, None, ""
            while worker.poll() is None:
                time.sleep(float(os.environ.get("FOREMAN_POLL", "1")))
                now = time.monotonic()
                grown = os.path.getsize(job["log"]) + os.path.getsize(job["errors"])
                if grown != size:
                    size, heard = grown, now
                    offset = read_new(job["log"], offset, progress)
                if stopping:
                    verdict, detail = "stopped", "stopped on request"
                elif now - started > job["max_s"]:
                    verdict, detail = "overtime", f"ran longer than {job['max_s'] / 60:.0f} min"
                elif can_handoff and progress.context > handoff_tokens:
                    verdict, detail = "handoff", ""
                elif not progress.running and now - heard > job["silence_s"]:
                    verdict, detail = "stalled", f"silent for {job['silence_s'] / 60:.0f} min"
                elif progress.running and now - heard > job["silence_s"] + job["command_s"]:
                    verdict, detail = "stalled", "a command ran past the test time limit"
                if verdict:
                    kill(worker)
                    break
            kill_leftovers(worker)
            offset = read_new(job["log"], offset, progress)
            reports.append(progress.text or "")
            total_tokens += progress.tokens or 0
            total_seconds += int(time.monotonic() - started)
            tasks_left = task_status("\n".join(progress.texts), tasks_left)
            if not verdict:
                stderr = Path(job["errors"]).read_text(errors="replace")
                failed = worker.returncode or progress.error
                verdict = "failed" if failed else "done"
                if failed:
                    detail = progress.error or stderr.strip()[-200:] or f"exit {worker.returncode}"
                    if limit := agents.limit_in(progress, stderr):
                        verdict, detail = "limit", limit
                elif files := blocked_on(progress.text):
                    verdict, detail = "blocked", f"needs {files}"
                elif tasks_left:
                    verdict, detail = "handoff", ""
            if verdict == "handoff":
                if handoffs >= max_handoffs:
                    verdict, detail = "handoffs", f"needed more than {max_handoffs} handoffs"
                else:
                    handoffs += 1
                    clear_index_lock(job["cwd"])
                    prompt = handoff_prompt(job.get("prompt", ""), job["cwd"], progress, tasks_left,
                                            job.get("parent"))
                    job["handoffs"] = handoffs
                    job["seconds_offset"] = total_seconds
                    job["worker_started_wall"] = time.time()
                    write_json(job_path, job)
                    continue
            break
    text = "\n".join(reports)
    text_file = None
    if text:
        text_file = job["result_file"].replace(".result.json", ".final.md")
        Path(text_file).write_text(text)
    write_json(job["result_file"], {
        "outcome": verdict, "detail": " ".join(detail.split())[:500], "tokens": total_tokens or None,
        "model": progress.model, "seconds": total_seconds, "last": progress.last,
        "final": text_file, "handoffs": handoffs, "tasks_left": tasks_left})


def kill_leftovers(worker):
    try:
        os.killpg(worker.pid, signal.SIGKILL)
    except OSError:
        pass


def read_new(path, offset, progress):
    """Feed the complete lines added since `offset` to `progress`."""
    with open(path, "rb") as handle:
        handle.seek(offset)
        data = handle.read()
    end = data.rfind(b"\n") + 1
    for line in data[:end].splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            progress.feed(event)
    return offset + end


def live_progress(job):
    progress = agents.Progress(job["provider"])
    for event in agents.events(job["log"]):
        progress.feed(event)
    return progress


def stop(job):
    """Ask the supervisor to stop its worker, and wait for the result."""
    if job["result"] or not alive(job.get("pid")):
        return
    os.kill(job["pid"], signal.SIGTERM)
    for _ in range(150):
        if read_json(job["result_file"]):
            return
        time.sleep(0.1)
    raise Fail(f"the worker of #{job['issue']} did not stop")


def renamed(paths, branch):
    """Where the listed files that are gone from `branch` were moved to, as {old: new}."""
    root, moves = repo_root(), {}
    for path in paths:
        now, seen = path, set()
        while now not in seen and not git("ls-tree", "--name-only", branch, "--", now, cwd=root):
            seen.add(now)
            gone = git("log", "-1", "--format=%H", "--no-renames", "--diff-filter=D", branch, "--", now, cwd=root)
            if not gone:
                break
            changes = git("diff-tree", "-r", "-M", "-z", "--name-status", "--diff-filter=R", f"{gone}^", gone,
                          cwd=root).split("\0")
            to = next((new for old, new in zip(changes[1::3], changes[2::3]) if old == now), None)
            if not to:
                break
            now = to
        if now != path and git("ls-tree", "--name-only", branch, "--", now, cwd=root):
            moves[path] = now
    return moves


def feature_branch(parent, cwd=None):
    """The parent's feature branch, or None. A remote one is found in a fresh clone."""
    cwd = cwd or repo_root()
    names = git("for-each-ref", "--format=%(refname:short)", f"refs/heads/feat/{parent}-*", cwd=cwd)
    if names:
        return names.split("\n")[0]
    remote = git("for-each-ref", "--format=%(refname:lstrip=3)", f"refs/remotes/origin/feat/{parent}-*",
                 cwd=cwd)
    return remote.split("\n")[0] or None

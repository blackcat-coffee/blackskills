"""One worker run: a supervisor process that watches it and writes what happened.

The supervisor outlives the foreman session, so a stuck worker is stopped even when nobody waits.
"""

import json
import os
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


def supervise(job_path):
    job = read_json(job_path)
    provider = job["provider"]
    progress = agents.Progress(provider)
    offset = 0
    stopping = []
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))
    with open(job["log"], "w") as log, open(job["errors"], "w") as errors:
        env = {**agents.worker_env(provider, job["cwd"]), **job["env"]}
        try:
            worker = subprocess.Popen(job["command"], cwd=job["cwd"], env=env, stdin=subprocess.DEVNULL,
                                      stdout=log, stderr=errors, start_new_session=True)
        except OSError as error:
            write_json(job["result_file"], {"outcome": "failed", "detail": str(error), "seconds": 0, "last": ""})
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
            elif not progress.running and now - heard > job["silence_s"]:
                verdict, detail = "stalled", f"silent for {job['silence_s'] / 60:.0f} min"
            elif progress.running and now - heard > job["silence_s"] + job["command_s"]:
                verdict, detail = "stalled", "a command ran past the test time limit"
            if verdict:
                kill(worker)
                break
        kill_leftovers(worker)
    read_new(job["log"], offset, progress)
    stderr = Path(job["errors"]).read_text(errors="replace")
    if not verdict:
        failed = worker.returncode or progress.error
        verdict = "failed" if failed else "done"
        if failed:
            detail = progress.error or stderr.strip()[-200:] or f"exit {worker.returncode}"
            if limit := agents.limit_in(progress, stderr):
                verdict, detail = "limit", limit
    text_file = None
    if progress.text:
        text_file = job["result_file"].replace(".result.json", ".final.md")
        Path(text_file).write_text(progress.text)
    write_json(job["result_file"], {
        "outcome": verdict, "detail": " ".join(detail.split())[:200], "tokens": progress.tokens,
        "model": progress.model, "seconds": int(time.monotonic() - started), "last": progress.last,
        "final": text_file})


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


def feature_branch(parent):
    """The parent's feature branch, or None. A remote one is found in a fresh clone."""
    names = git("for-each-ref", "--format=%(refname:short)", f"refs/heads/feat/{parent}-*", cwd=repo_root())
    if names:
        return names.split("\n")[0]
    remote = git("for-each-ref", "--format=%(refname:lstrip=3)", f"refs/remotes/origin/feat/{parent}-*",
                 cwd=repo_root())
    return remote.split("\n")[0] or None

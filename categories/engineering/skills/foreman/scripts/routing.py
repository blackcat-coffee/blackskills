"""Which worker gets an issue: cost, fit, past results and usage limits."""

import json
import statistics
import time

import agents
from common import cache_dir

COSTS = ("free", "credits", "paid")
TRIAL_RUNS = 3
FAILING_RATE = 0.6


def history_path():
    return cache_dir() / "worker-history.jsonl"


def history():
    try:
        lines = history_path().read_text().splitlines()
    except OSError:
        return []
    entries = []
    for line in lines:
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


def add_history(entry):
    history_path().parent.mkdir(parents=True, exist_ok=True)
    with history_path().open("a") as handle:
        handle.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **entry}) + "\n")


def tier_stats(tier):
    stats = {}
    for entry in history():
        if entry.get("tier") != tier or entry.get("outcome") not in ("merged", "failed"):
            continue
        record = stats.setdefault(entry.get("agent"), {"runs": 0, "merged": 0, "times": []})
        record["runs"] += 1
        if entry["outcome"] == "merged":
            record["merged"] += 1
            if entry.get("active_s"):
                record["times"].append(entry["active_s"])
    return stats


def limits_path():
    return cache_dir() / "worker-limits.json"


def marks():
    """The usage limits still in force, by `agent:<name>` or `provider:<name>`."""
    try:
        data = json.loads(limits_path().read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return {key: mark for key, mark in data.items()
            if isinstance(mark, dict) and (mark.get("until") or 0) > time.time()}


def write_marks(data):
    limits_path().parent.mkdir(parents=True, exist_ok=True)
    limits_path().write_text(json.dumps(data, indent=2))


def mark(key, reason, until=None, hours=5):
    data = marks()
    data[key] = {"until": until or time.time() + hours * 3600, "reason": reason}
    write_marks(data)
    return data[key]


def limit_of(name, provider):
    found = marks()
    return found.get(f"agent:{name}") or found.get(f"provider:{provider}")


def fit(model, tier):
    return (model.get("fit") or {}).get(tier)


def rank(cfg, tier, sensitive=False, busy=(), no_paid=False, no_trial=False):
    """The suitable workers, best first, as (name, reason), and why others were skipped."""
    stats, found, skipped, cheaper_limited = tier_stats(tier), [], [], []
    for order, (name, model) in enumerate(cfg["models"].items()):
        if fit(model, tier) not in ("good", "ok") or name in busy:
            continue
        if agents.model_gone(model):
            skipped.append(f"{name}: {model['model']} is no longer offered")
            continue
        cost = model.get("cost", "paid")
        if (no_paid and cost == "paid") or (sensitive and model.get("data") != "zero-retention"):
            continue
        record = stats.get(name, {"runs": 0, "merged": 0, "times": []})
        runs, merged = record["runs"], record["merged"]
        if runs >= TRIAL_RUNS and merged / runs < FAILING_RATE:
            skipped.append(f"{name}: {merged}/{runs} merged on {tier}")
            continue
        if limit := limit_of(name, model["provider"]):
            skipped.append(f"{name}: {limit['reason']} until {time.strftime('%a %H:%M', time.localtime(limit['until']))}")
            if cost != "paid":
                cheaper_limited.append(name)
            continue
        median = statistics.median(record["times"]) if record["times"] else None
        reason = f"{merged}/{runs} merged on {tier}" if runs else f"no runs on {tier}"
        reason += f", {cost}" + (f", ~{median / 60:.0f}m" if median else "")
        key = (COSTS.index(cost), model.get("cost_rank", 0) if cost == "paid" else 0,
               -round((merged + 1) / (runs + 2), 1), 0 if fit(model, tier) == "good" else 1,
               median or float("inf"), order)
        found.append({"name": name, "reason": reason, "key": key, "runs": runs, "cost": cost})
    found.sort(key=lambda c: c["key"])
    untested = [c for c in found if c["runs"] < TRIAL_RUNS and c["cost"] == "free"]
    if untested and not no_trial and tier in ("S", "M"):
        trial = min(untested, key=lambda c: (c["runs"], c["key"][2:]))
        found.remove(trial)
        trial["reason"] = "trial: " + trial["reason"]
        found.insert(0, trial)
    for candidate in found:
        if candidate["cost"] == "paid" and cheaper_limited:
            candidate["reason"] += f", fallback: {', '.join(cheaper_limited)} limited"
    return [(c["name"], c["reason"]) for c in found], skipped


def review_rank(lines, complex):
    """The rank in models.toml that the reviewer table picks for this diff."""
    if not complex:
        return 4
    return 1 if lines <= 150 else 2 if lines <= 400 else 3


def reviewers(cfg, sensitive=False, writers=(), lines=0, complex=False):
    """The reviewer the table picks, those that wrote none of the code first."""
    rank = review_rank(lines, complex)
    found = []
    for name, model in cfg["models"].items():
        if model.get("review") != rank or limit_of(name, model["provider"]):
            continue
        if sensitive and model.get("data") != "zero-retention":
            continue
        wrote = model.get("model") in [cfg["models"].get(w, {}).get("model") for w in writers]
        found.append((wrote, name))
    return [(name, "also wrote code here" if wrote else "wrote none of the code") for wrote, name in sorted(found)]


def next_worker(cfg, agent, tier, attempts, sensitive=False, spent=()):
    """After a failed attempt: retry, the next stronger worker, or nothing."""
    if attempts < cfg["limits"]["max_attempts"]:
        return "retry", agent
    order = [n for n in cfg["escalation"] if n in cfg["models"]]
    after = order[order.index(agent) + 1:] if agent in order else order
    suitable = dict(rank(cfg, tier, sensitive, spent, no_trial=True)[0])
    for name in after:
        if name != agent and name in suitable:
            return "escalate", name
    return "give-up", ""

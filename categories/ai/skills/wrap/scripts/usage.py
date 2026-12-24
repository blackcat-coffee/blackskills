"""Token counts from Claude Code's record of a session."""

import json
import os
from pathlib import Path

# Enough to hold the last reply, without reading a long session whole.
TAIL = 1_000_000


def replies(lines):
    """Each reply's usage, once: a reply can be written over several lines."""
    found = {}
    for line in lines:
        try:
            entry = json.loads(line)
            message = entry["message"]
            if entry["type"] == "assistant" and message["usage"]:
                found[message["id"]] = (entry.get("isSidechain", False), message["usage"])
        except (ValueError, KeyError, TypeError):
            continue
    return list(found.values())


def inputs(usage):
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    return sum(usage.get(key) or 0 for key in keys)


def context(transcript):
    """The tokens the model held at its last reply, or None if that cannot be read."""
    try:
        with open(transcript, "rb") as file:
            # The end is enough, unless one very large line pushed the last reply out of it.
            for start in (max(0, os.path.getsize(transcript) - TAIL), 0):
                file.seek(start)
                lines = file.read().decode("utf-8", "replace").splitlines()
                main = [usage for side, usage in replies(lines) if not side and inputs(usage)]
                if main:
                    return inputs(main[-1])
    except OSError:
        pass
    return None


def session():
    """This session's (context, total tokens), sub-agents included. None for what is not known."""
    name = os.environ.get("CLAUDE_CODE_SESSION_ID")
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    found = sorted(home.glob(f"projects/*/{name}.jsonl")) if name else []
    if not found:
        return None, None
    total = 0
    for path in [found[0], *found[0].with_suffix("").rglob("*.jsonl")]:
        with open(path, encoding="utf-8", errors="replace") as lines:
            total += sum(inputs(u) + (u.get("output_tokens") or 0) for _, u in replies(lines))
    return context(found[0]), total or None

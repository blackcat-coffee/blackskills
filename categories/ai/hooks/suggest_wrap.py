#!/usr/bin/env python3
"""Claude Code hook: tell the agent to suggest a wrap once the context is large."""

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/wrap/scripts"))
from usage import context  # noqa: E402

THRESHOLD = 200_000
AGAIN = 50_000


def main():
    data = json.load(sys.stdin)
    if data.get("agent_id"):
        return
    tokens = context(data["transcript_path"])
    if tokens is None:
        return
    threshold = int(os.environ.get("BLACK_WRAP_AT") or THRESHOLD)
    # 0 below the threshold, 1 past it, and one more for each further step.
    level = max(0, (tokens - threshold) // AGAIN + 1)
    memory = Path(tempfile.gettempdir(), f"black-wrap-{os.path.basename(data['session_id'])}")
    said = int(memory.read_text()) if memory.exists() else 0
    if level == said:
        return
    memory.write_text(str(level))
    if level < said:
        return
    note = (
        f"The context is at {tokens // 1000}K tokens. At the end of this reply, suggest in one or two"
        " sentences that the user wraps up: the black-ai:wrap skill, then /clear and /black-ai:resume."
        " Suggest it; wrap once the user says yes."
    )
    event = data.get("hook_event_name")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": note}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # A suggestion is never worth an error in someone's session.
        pass

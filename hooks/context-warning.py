#!/usr/bin/env python3
"""Stop hook: warns the user when the session's context grows large.

When a turn ends with the context at or past a limit, it shows one message that
suggests /clear. Each limit warns once, and again only after the context has
dropped below it (for example after /compact).

It never blocks or continues the session: it always exits 0 and only ever prints
`systemMessage`. Hooks don't receive the current token count, so it is read from
the transcript, whose format is internal to Claude Code: anything unexpected
there means no warning. The transcript is written asynchronously, so a warning
can come one turn late.
"""
import json
import os
import pathlib
import re
import sys

# The second limit sits below the default auto-compaction (about 367K tokens on
# 1M models), so the user can choose /clear before it runs.
LIMITS = [
    (200_000, "Consider finishing this step, saving what the next session needs, and running /clear."),
    (350_000, "Second warning: automatic compaction may be close. Save what the next session needs and run /clear now."),
]
TOKEN_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def entry_tokens(line):
    """Context size reported by a main-session assistant entry, otherwise 0."""
    try:
        entry = json.loads(line)
        if entry["type"] != "assistant" or entry.get("isSidechain"):
            return 0
        usage = entry["message"]["usage"]
        return sum(usage.get(field) or 0 for field in TOKEN_FIELDS)
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return 0


def context_tokens(transcript):
    lines = pathlib.Path(transcript).read_bytes().splitlines()
    return next((tokens for tokens in map(entry_tokens, reversed(lines)) if tokens), 0)


def swap_level(session_id, level):
    """Store how many limits the session is past, and return the previous number."""
    cache = pathlib.Path(os.environ.get("XDG_CACHE_HOME") or pathlib.Path.home() / ".cache")
    state = cache / "claude-harness" / "context-warning" / re.sub(r"[^\w-]", "_", session_id)
    try:
        previous = int(state.read_text())
    except (FileNotFoundError, ValueError):  # first warning, or an interrupted write
        previous = 0
    if level == 0:
        state.unlink(missing_ok=True)
    elif level != previous:
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(str(level))
    return previous


def main():
    try:
        event = json.load(sys.stdin)
        tokens = context_tokens(event["transcript_path"])
        level = sum(tokens >= limit for limit, _ in LIMITS)
        previous = swap_level(event["session_id"], level)
    except (OSError, ValueError, KeyError, TypeError):
        return  # a warning is never worth disturbing the session
    if level > previous:
        print(json.dumps({"systemMessage": f"Context at {tokens // 1000}K tokens: {LIMITS[level - 1][1]}"}))


if __name__ == "__main__":
    main()

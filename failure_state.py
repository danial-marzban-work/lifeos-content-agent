"""Per-item failure counters and quarantine (shared by analyze.py and the two
send scripts).

One small JSON file per queue, each a plain object keyed by post id:

    {"<post id>": {"attempts": 2,
                   "last_attempt": "2026-12-05T10:00:00Z",
                   "reason": "invalid_output",
                   "quarantined": false}}

* attempts      - how many DEFINITIVE failures this post has had in this queue.
* last_attempt  - UTC time of the latest one.
* reason        - a short code from a fixed list (never raw error text, so
                  nothing sensitive or huge is stored).
* quarantined   - True once `attempts` reached MAX_ATTEMPTS. A quarantined
                  post is skipped by its queue but is NEVER deleted from
                  data/posts.json or data/analysis.json.

The files (one per queue, so the queues stay independent):
    data/analysis_failures.json    analysis (Gemini) queue
    data/send_failures.json        Telegram
    data/send_failures_bale.json   Bale

Only definitive, item-specific failures are ever recorded here. Transient or
global problems (network, timeout, 429, 5xx, bad key, ...) must never reach
`record_failure`; that is the caller's job (see analyze.py / send_*.py).

Manual recovery: delete the post's entry from the file (README explains how).
"""
import json
import os
from datetime import datetime, timezone

from jsonio import write_json_atomic

MAX_ATTEMPTS = 3

# The only reasons that may be stored.
REASONS = {
    "invalid_output",     # analysis: no valid result for this post
    "message_too_long",   # send: message rejected for its length
    "bad_entities",       # send: message rejected for its formatting/entities
    "bad_message",        # send: other confirmed message-format rejection
}


class FailureStateError(Exception):
    """The state file exists but cannot be trusted (not valid JSON / not an
    object / a malformed entry). The run stops loudly instead of silently starting from an empty
    state, which would release every quarantined post."""


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _entry_problem(pid, entry):
    """Return a short description of what is wrong with one entry, or None if
    it is valid. Nothing is ever repaired or guessed: a bad entry could be a
    quarantined post, and dropping it would silently release that post."""
    if not isinstance(pid, str) or not pid.strip():
        return "empty post id"
    if not isinstance(entry, dict):
        return "entry is not an object"
    attempts = entry.get("attempts")
    if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 1:
        return "'attempts' must be an integer >= 1"
    if not isinstance(entry.get("last_attempt"), str):
        return "'last_attempt' must be a string"
    reason = entry.get("reason")
    if not isinstance(reason, str):
        return "'reason' must be a string"
    if reason not in REASONS:
        return "'reason' is not a known reason code"
    quarantined = entry.get("quarantined")
    if not isinstance(quarantined, bool):
        return "'quarantined' must be true or false"
    if quarantined and attempts < MAX_ATTEMPTS:
        return f"'quarantined' is true but 'attempts' is below {MAX_ATTEMPTS}"
    return None


def load_state(path):
    """Read a state file. Missing file -> {}. Anything untrustworthy -> FailureStateError:
    invalid JSON, a root that is not an object, or ANY malformed entry. Entries
    are never skipped, repaired or reset.

    Manual recovery stays possible: deleting a post's entry resets it, and a
    valid entry with quarantined=false (attempts >= MAX_ATTEMPTS) is a manual
    release."""
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (ValueError, OSError) as e:
        raise FailureStateError(f"{path} is not valid JSON ({type(e).__name__}); fix or delete the file") from None
    if not isinstance(raw, dict):
        raise FailureStateError(f"{path} must contain a JSON object, found {type(raw).__name__}")
    state = {}
    for pid, entry in raw.items():
        problem = _entry_problem(pid, entry)
        if problem:
            raise FailureStateError(
                f"{path}: malformed entry for {pid!r} ({problem}); fix or delete that entry")
        state[pid] = {"attempts": entry["attempts"], "last_attempt": entry["last_attempt"],
                      "reason": entry["reason"], "quarantined": entry["quarantined"]}
    return state


def save_state(path, state):
    write_json_atomic(path, state)


def is_quarantined(state, pid):
    entry = state.get(pid)
    return bool(entry and entry["quarantined"])


def record_failure(state, pid, reason, now=None):
    """Count one definitive failure for `pid`; quarantine at MAX_ATTEMPTS.
    Returns the entry."""
    if reason not in REASONS:
        raise ValueError(f"unknown failure reason {reason!r}")
    entry = state.get(pid) or {"attempts": 0, "last_attempt": "", "reason": "", "quarantined": False}
    entry = dict(entry)
    entry["attempts"] += 1
    entry["last_attempt"] = now or _now()
    entry["reason"] = reason
    entry["quarantined"] = entry["attempts"] >= MAX_ATTEMPTS
    state[pid] = entry
    return entry


def clear(state, pid):
    """Forget everything about `pid` (used after a success). True if changed."""
    return state.pop(pid, None) is not None


def summary(state):
    """(tracked, quarantined) counts."""
    return len(state), sum(1 for e in state.values() if e["quarantined"])

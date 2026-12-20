"""Script-level fail-closed guard for scripts that talk to real services.

The workflows already refuse to start the sensitive jobs from any ref but
main (see .github/workflows/*.yml). This module is the second line of defence
INSIDE the scripts that send a real message or call a real API: when the
script runs under GitHub Actions it refuses to continue unless the run is on
refs/heads/main AND was started by an event the script expects. Anything
missing or unexpected is a refusal (fail closed).

Outside GitHub Actions (a local run, the unit tests) the guard does nothing:
tests call the scripts' functions with mocks and never reach the entry points
that call `require()`.

Standard library only; it reads environment variables and nothing else.
"""
import os
import sys

MAIN_REF = "refs/heads/main"
# Events that may start the daily pipeline (fetch, analyze, send, status).
PIPELINE_EVENTS = ("schedule", "workflow_dispatch")
# Events that may start a manual real-API check.
MANUAL_ONLY = ("workflow_dispatch",)

EXIT_REFUSED = 2


def refusal(env=None, allowed_events=PIPELINE_EVENTS):
    """Return "" when the run may continue, otherwise the reason it must not."""
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") != "true":
        return ""
    ref = env.get("GITHUB_REF", "")
    event = env.get("GITHUB_EVENT_NAME", "")
    if ref != MAIN_REF:
        return f"refusing to run: GITHUB_REF is {ref!r}, not {MAIN_REF!r}; nothing was sent or called"
    if event not in allowed_events:
        return (f"refusing to run: event {event!r} is not one of {sorted(allowed_events)}; "
                "nothing was sent or called")
    return ""


def require(allowed_events=PIPELINE_EVENTS, env=None):
    """Exit with code 2 (after one `::error::` line) when `refusal()` says no."""
    reason = refusal(env, allowed_events)
    if reason:
        print(f"::error::runtime_guard: {reason}")
        sys.exit(EXIT_REFUSED)

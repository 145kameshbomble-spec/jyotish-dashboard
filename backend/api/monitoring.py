"""Error monitoring, wired only when SENTRY_DSN is set.

Two deliberate choices, both from docs/PRINCIPLES.md:

- It is entirely opt-in. With no DSN the app imports nothing and sends nothing, so a
  self-hoster gets no third-party traffic they did not ask for.
- Birth data must never leave this server in an error report. `send_default_pii` stays
  off and `_scrub` strips request bodies and the birth fields out of every event before
  it is sent, so a stack trace carrying a chart payload is redacted rather than shipped.
"""
from __future__ import annotations

import logging
import os

logger = logging.getLogger("jyotish.monitoring")

SENSITIVE_KEYS = {
    "name", "date_of_birth", "time_of_birth", "latitude", "longitude",
    "place_name", "timezone", "email", "question", "birth_data", "life_events",
    "session_token", "token", "authorization", "cookie",
}
REDACTED = "[redacted]"


def _scrub(node):
    if isinstance(node, dict):
        return {
            key: (REDACTED if key.lower() in SENSITIVE_KEYS else _scrub(value))
            for key, value in node.items()
        }
    if isinstance(node, list):
        return [_scrub(item) for item in node]
    return node


def _before_send(event, _hint):
    request = event.get("request")
    if request:
        request.pop("data", None)      # the POST body is birth data on nearly every route
        request.pop("cookies", None)
        if "headers" in request:
            request["headers"] = {
                key: (REDACTED if key.lower() in SENSITIVE_KEYS else value)
                for key, value in request["headers"].items()
            }
        if "query_string" in request:
            request["query_string"] = REDACTED
    if "extra" in event:
        event["extra"] = _scrub(event["extra"])
    for exception in event.get("exception", {}).get("values", []):
        for frame in exception.get("stacktrace", {}).get("frames", []):
            frame.pop("vars", None)    # local variables routinely hold the chart dict
    return event


def init_monitoring() -> bool:
    """Returns True if monitoring was actually enabled."""
    dsn = os.environ.get("SENTRY_DSN")
    if not dsn:
        logger.info("Error monitoring: not configured (no SENTRY_DSN)")
        return False
    try:
        import sentry_sdk
    except ImportError:
        logger.warning("SENTRY_DSN is set but sentry-sdk is not installed; monitoring is off")
        return False

    sentry_sdk.init(
        dsn=dsn,
        environment=os.environ.get("ENVIRONMENT", "development"),
        traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "0.0")),
        send_default_pii=False,
        before_send=_before_send,
    )
    logger.info("Error monitoring: enabled")
    return True

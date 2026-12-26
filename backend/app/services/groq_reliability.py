"""Bounded retry policy for the optional advanced Groq planner.

Only transient provider failures are retried. Do not retry invalid plans,
HTTP 400, or schema errors; never expose provider payloads in API errors.
"""
from functools import wraps
import logging
import time

log = logging.getLogger(__name__)
TRANSIENT_CODES = {429, 500, 502, 503, 504}
TRANSIENT_NAMES = {"RateLimitError", "APITimeoutError", "APIConnectionError", "InternalServerError"}

class AdvancedSQLPlannerError(RuntimeError):
    """Sanitized error for an advanced planner failure."""

def _transient(exc):
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True
    status = getattr(exc, "status_code", None)
    if status is not None:
        return status in TRANSIENT_CODES
    return type(exc).__name__ in TRANSIENT_NAMES

def retry_groq_planner(func=None, *, attempts=2, base_delay=0.5, sleep=time.sleep):
    """At most two attempts by default, with exponential backoff.

    Inject sleep for deterministic tests. No silent deterministic fallback.
    """
    if not isinstance(attempts, int) or not 1 <= attempts <= 3:
        raise ValueError("attempts must be 1..3")
    if not isinstance(base_delay, (int, float)) or not 0 <= base_delay <= 2:
        raise ValueError("base_delay must be between 0 and 2 seconds")
    def decorate(planner):
        @wraps(planner)
        def wrapped(*args, **kwargs):
            for attempt in range(attempts):
                try:
                    return planner(*args, **kwargs)
                except Exception as exc:
                    retryable = _transient(exc)
                    if retryable and attempt + 1 < attempts:
                        delay = min(base_delay * (2 ** attempt), 4)
                        log.warning("Advanced SQL planner transient failure; retry %s/%s", attempt + 1, attempts - 1)
                        sleep(delay)
                        continue
                    category = "temporarily unavailable" if retryable else "could not produce a valid plan"
                    log.warning("Advanced SQL planner failed (%s)", type(exc).__name__)
                    raise AdvancedSQLPlannerError("Advanced SQL planner " + category) from exc
        return wrapped
    return decorate(func) if func is not None else decorate

"""Bounded, synchronous retries for transient LLM failures; no secret-bearing logs."""
import json
import random
import time
from datetime import datetime, timezone
from backend.app.services.agent_observability import enabled, configure_observability, LOGGER

RETRY_STATUSES = {429, 500, 502, 503, 504}
TIMEOUT_NAMES = {"APITimeoutError", "TimeoutException", "ConnectTimeout", "ReadTimeout", "PoolTimeout"}
CONNECTION_NAMES = {"APIConnectionError", "ConnectError", "ReadError", "RemoteProtocolError"}


class PlannerUnavailable(RuntimeError):
    """Safe public error with optional sanitized provider code."""
    def __init__(self, message="LLM planner unavailable", *, provider_code=None):
        super().__init__(message)
        self.provider_code = provider_code


def _status_code(exc):
    status = getattr(exc, "status_code", None)
    if status is None:
        status = getattr(getattr(exc, "response", None), "status_code", None)
    return status if type(status) is int else None


def is_transient(exc):
    """Retry only known transient HTTP status codes and transport exception types."""
    code = _status_code(exc)
    if code is not None:
        return code in RETRY_STATUSES
    return any(cls.__name__ in TIMEOUT_NAMES | CONNECTION_NAMES for cls in type(exc).__mro__)


def _retry_after(exc, cap):
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", {}) or {}
    raw = headers.get("retry-after")
    if raw is None:
        return None
    try:
        value = float(raw)
    except (ValueError, TypeError):
        return None
    return min(cap, max(0.0, value)) if value == value else None


def provider_error_code(exc):
    """Log a short machine-readable code only, never the provider error message."""
    body = getattr(exc, "body", None)
    if not isinstance(body, dict):
        return None
    error = body.get("error", body)
    if not isinstance(error, dict):
        return None
    code = error.get("code")
    if isinstance(code, str) and 1 <= len(code) <= 48 and all(
            c.isascii() and (c.isalnum() or c in "_-") for c in code):
        return code
    return None


def _log_attempt(attempt, status, exc=None, delay_ms=None):
    if not enabled():
        return
    configure_observability()
    LOGGER.info(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": "llm_retry", "component": "supervisor_planner",
        "attempt": attempt, "status": status,
        "http_status": _status_code(exc) if exc is not None else None,
        "error_type": type(exc).__name__ if exc is not None else None,
        "provider_code": provider_error_code(exc) if exc is not None else None,
        "delay_ms": delay_ms,
    }, separators=(",", ":")))


def invoke_with_resilience(call, *, max_attempts=2, base_delay=0.5, max_delay=2.0,
                           sleep=time.sleep, jitter=lambda: random.uniform(0.0, 0.1)):
    """Call once or retry transient failures, at most max_attempts total.

    The caller must set SDK-level max_retries=0 to prevent compounded retries.
    """
    if not 1 <= max_attempts <= 3:
        raise ValueError("max_attempts must be between 1 and 3")
    if base_delay < 0 or max_delay < 0:
        raise ValueError("retry delays must be nonnegative")
    for attempt in range(1, max_attempts + 1):
        try:
            return call()
        except Exception as exc:
            transient = is_transient(exc)
            if not transient or attempt == max_attempts:
                _log_attempt(attempt, "exhausted" if transient else "not_retryable", exc)
                raise PlannerUnavailable(provider_code=provider_error_code(exc)) from None
            delay = _retry_after(exc, max_delay)
            if delay is None:
                delay = min(max_delay, base_delay * (2 ** (attempt - 1)) + max(0, jitter()))
            _log_attempt(attempt, "retrying", exc, round(delay * 1000, 3))
            sleep(delay)

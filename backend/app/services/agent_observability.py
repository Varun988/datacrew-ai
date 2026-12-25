"""Opt-in, content-free structured node execution logs for DataCrew AI."""
import functools
import json
import logging
import os
import time
from datetime import datetime, timezone

LOGGER = logging.getLogger("datacrew.agent_execution")


def enabled():
    return os.getenv("DATACREW_OBSERVABILITY", "0").strip().lower() in {"1", "true", "yes"}


def configure_observability():
    """Add one stdout handler only when explicitly enabled."""
    if not enabled():
        return
    if not any(getattr(h, "_datacrew_observability", False) for h in LOGGER.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        handler._datacrew_observability = True
        LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False


def observe_agent(name, fn):
    """Wrap a synchronous LangGraph node without changing state or return values.

    Never serialize the state, user question, SQL plan, result or exception text.
    """
    @functools.wraps(fn)
    def wrapped(state, *args, **kwargs):
        if not enabled():
            return fn(state, *args, **kwargs)
        configure_observability()
        started = time.perf_counter()
        status, error_type = "completed", None
        try:
            return fn(state, *args, **kwargs)
        except Exception as exc:
            status, error_type = "failed", type(exc).__name__
            raise
        finally:
            record = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "agent_execution", "agent": name,
                "status": status,
                "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                "error_type": error_type,
            }
            LOGGER.info(json.dumps(record, separators=(",", ":")))
    return wrapped

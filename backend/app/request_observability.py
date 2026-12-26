"""Privacy-aware request logging for the full-stack ASGI app."""
import json
import logging
import time
import uuid

LOG = logging.getLogger("datacrew.http")
if not LOG.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    LOG.addHandler(handler)
LOG.setLevel(logging.INFO)
LOG.propagate = False

class RequestObservability:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        # Only log API calls; avoid SPA asset noise, query strings, file names,
        # multipart contents, question text, and any user-provided headers.
        if not path.startswith("/api/"):
            return await self.app(scope, receive, send)
        request_id = uuid.uuid4().hex
        started = time.perf_counter()
        status = 500
        async def wrapped_send(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message = dict(message)
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message["headers"] = headers
            await send(message)
        try:
            await self.app(scope, receive, wrapped_send)
        except Exception:
            # Do not include exception text; it can contain secrets or data.
            LOG.error("API request failed: request_id=%s", request_id)
            raise
        finally:
            duration = round((time.perf_counter() - started) * 1000, 2)
            # Avoid user-controlled paths; classify by known route only.
            route = ("analysis" if path.rstrip("/") == "/api/v1/agent-analysis/unified" else
                     "health" if path.rstrip("/") == "/api/v1/health" else "other_api")
            LOG.info(json.dumps({"event":"api_request", "request_id":request_id,
                                 "route":route, "method":scope.get("method", ""),
                                 "status":status, "duration_ms":duration}))

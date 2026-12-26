"""Protect the single Render worker from concurrent expensive analyses."""
import asyncio
import os
import threading

PATH = "/api/v1/agent-analysis/unified"

class AnalysisConcurrencyGuard:
    def __init__(self, app):
        self.app = app
        self.limit = int(os.getenv("DATACREW_MAX_CONCURRENT_ANALYSES", "2"))
        if not 1 <= self.limit <= 16:
            raise ValueError("DATACREW_MAX_CONCURRENT_ANALYSES must be 1 through 16")
        self.active = 0
        self.lock = threading.Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") != "POST" or scope.get("path", "").rstrip("/") != PATH:
            return await self.app(scope, receive, send)
        with self.lock:
            accepted = self.active < self.limit
            if accepted:
                self.active += 1
        if not accepted:
            body = b'{"detail":"Analysis service is busy. Please retry shortly."}'
            await send({"type":"http.response.start", "status":503, "headers":[
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
                (b"retry-after", b"10"),
                (b"cache-control", b"no-store")]})
            await send({"type":"http.response.body", "body":body})
            return
        try:
            await self.app(scope, receive, send)
        finally:
            # Release even if the request raises or is cancelled.
            with self.lock:
                self.active -= 1

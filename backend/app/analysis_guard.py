import os
import time
import threading
from collections import deque

PATH = "/api/v1/agent-analysis/unified"

class AnalysisRateGuard:
    """Single-process global sliding-window budget for costly POST requests."""
    def __init__(self, app):
        self.app = app
        self.limit = int(os.getenv("DATACREW_ANALYSIS_REQUESTS_PER_MINUTE", "6"))
        if not 1 <= self.limit <= 120:
            raise ValueError("Analysis rate limit must be between 1 and 120")
        self.timestamps = deque()
        self.lock = threading.Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") != "POST" or scope.get("path", "").rstrip("/") != PATH:
            return await self.app(scope, receive, send)
        with self.lock:
            now = time.monotonic()
            while self.timestamps and now - self.timestamps[0] >= 60:
                self.timestamps.popleft()
            blocked = len(self.timestamps) >= self.limit
            if blocked:
                retry = max(1, 60 - int(now - self.timestamps[0]))
            else:
                self.timestamps.append(now)
        if blocked:
            body = b'{"detail":"Analysis rate limit reached. Retry shortly."}'
            await send({"type": "http.response.start", "status": 429, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), (b"retry-after", str(retry).encode()), (b"cache-control", b"no-store")]})
            await send({"type": "http.response.body", "body": body})
            return
        return await self.app(scope, receive, send)

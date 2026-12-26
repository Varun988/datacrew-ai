"""ASGI request-body protection for the unified analytics upload endpoint."""
import os

PATH = "/api/v1/agent-analysis/unified"

class UploadGuard:
    def __init__(self, app):
        self.app = app
        self.max_bytes = int(os.getenv("DATACREW_MAX_UPLOAD_BODY_BYTES", str(11 * 1024 * 1024)))
        if not 1024 <= self.max_bytes <= 50 * 1024 * 1024:
            raise ValueError("DATACREW_MAX_UPLOAD_BODY_BYTES must be between 1024 and 52428800")

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") != "POST" or scope.get("path", "").rstrip("/") != PATH:
            return await self.app(scope, receive, send)
        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        content_type = headers.get(b"content-type", b"").lower()
        if not content_type.startswith(b"multipart/form-data;") or b"boundary=" not in content_type:
            return await self.reject(send, 415, "Expected multipart/form-data with boundary")
        length = headers.get(b"content-length")
        if length is not None:
            try:
                size = int(length)
                if size < 0:
                    raise ValueError()
            except ValueError:
                return await self.reject(send, 400, "Invalid Content-Length")
            if size > self.max_bytes:
                return await self.reject(send, 413, "Upload request too large")
        # Buffer only a bounded body. This handles chunked requests without trusting Content-Length.
        chunks = []
        total = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            chunk = message.get("body", b"")
            total += len(chunk)
            if total > self.max_bytes:
                return await self.reject(send, 413, "Upload request too large")
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        body = b"".join(chunks)
        delivered = False
        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()
        return await self.app(scope, replay, send)

    @staticmethod
    async def reject(send, status, detail):
        import json
        body = json.dumps({"detail": detail}).encode()
        await send({"type": "http.response.start", "status": status, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), (b"cache-control", b"no-store")]})
        await send({"type": "http.response.body", "body": body})

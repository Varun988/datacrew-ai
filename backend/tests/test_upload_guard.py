import asyncio
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("upload_guard", Path(__file__).resolve().parents[1] / "app/upload_guard.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class UploadGuardTests(unittest.TestCase):
    def setUp(self):
        self.seen = []
        async def inner(scope, receive, send):
            if scope["path"] == module.PATH:
                data = bytearray()
                while True:
                    m = await receive()
                    if m["type"] == "http.disconnect": break
                    data.extend(m.get("body", b""))
                    if not m.get("more_body", False): break
                self.seen.append(bytes(data))
            await send({"type":"http.response.start", "status":200, "headers":[]})
            await send({"type":"http.response.body", "body":b"ok"})
        with patch.dict("os.environ", {"DATACREW_MAX_UPLOAD_BODY_BYTES":"1024"}):
            self.guard = module.UploadGuard(inner)

    def run_request(self, chunks, headers=None, path=module.PATH):
        headers = headers if headers is not None else [(b"content-type", b"multipart/form-data; boundary=x")]
        messages = [{"type":"http.request", "body": c, "more_body":i < len(chunks)-1} for i,c in enumerate(chunks)]
        sent = []
        async def receive():
            return messages.pop(0) if messages else {"type":"http.disconnect"}
        async def send(m): sent.append(m)
        asyncio.run(self.guard({"type":"http", "method":"POST", "path":path, "headers":headers}, receive, send))
        return sent[0]["status"]

    def test_streaming_oversize_rejected(self):
        self.assertEqual(self.run_request([b"a"*700,b"b"*400]), 413)
        self.assertEqual(self.seen, [])

    def test_content_length_rejected_early(self):
        headers=[(b"content-type",b"multipart/form-data; boundary=x"),(b"content-length",b"2000")]
        self.assertEqual(self.run_request([b"hi"],headers), 413)

    def test_content_type_rejected(self):
        self.assertEqual(self.run_request([b"hi"],[(b"content-type",b"text/plain")]),415)

    def test_valid_chunks_replayed(self):
        self.assertEqual(self.run_request([b"abc",b"def"]),200)
        self.assertEqual(self.seen,[b"abcdef"])

    def test_other_route_unchanged(self):
        self.assertEqual(self.run_request([],path="/api/v1/health"),200)

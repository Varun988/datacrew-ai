import asyncio
import importlib.util
import json
import logging
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("obs", Path(__file__).resolve().parents[1] / "app/request_observability.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ObservabilityTests(unittest.TestCase):
    def run_case(self, path, status=200):
        sent=[]
        async def inner(scope, receive, send):
            await send({"type":"http.response.start", "status":status, "headers":[]})
            await send({"type":"http.response.body", "body":b"ok"})
        async def receive(): return {"type":"http.request", "body":b"", "more_body":False}
        async def send(m): sent.append(m)
        with self.assertLogs("datacrew.http", level="INFO") if path.startswith("/api/") else _NoLogContext():
            asyncio.run(module.RequestObservability(inner)({"type":"http", "path":path, "method":"POST", "query_string":b"secret=x"}, receive, send))
        return sent

    def test_api_request_id(self):
        result=self.run_case("/api/v1/health")
        headers=dict(result[0]["headers"])
        self.assertEqual(len(headers[b"x-request-id"]),32)

    def test_frontend_unmodified(self):
        result=self.run_case("/")
        self.assertNotIn(b"x-request-id", dict(result[0]["headers"]))

    def test_error_status_preserved(self):
        result=self.run_case("/api/v1/agent-analysis/unified",429)
        self.assertEqual(result[0]["status"],429)

class _NoLogContext:
    def __enter__(self): return self
    def __exit__(self,*args): return False

import asyncio
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("guard", Path(__file__).resolve().parents[1] / "app/analysis_guard.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class GuardTests(unittest.TestCase):
    def test_limit_and_bypass(self):
        calls = []
        async def inner(scope, receive, send):
            calls.append(scope["path"])
            await send({"type":"http.response.start", "status":200, "headers":[]})
            await send({"type":"http.response.body", "body":b"ok"})
        with patch.dict("os.environ", {"DATACREW_ANALYSIS_REQUESTS_PER_MINUTE":"2"}):
            guard = module.AnalysisRateGuard(inner)
        def request(path, method="POST"):
            out=[]
            async def receive(): return {"type":"http.request", "body":b"", "more_body":False}
            async def send(message): out.append(message)
            asyncio.run(guard({"type":"http", "path":path, "method":method}, receive, send))
            return out[0]["status"]
        self.assertEqual(request(module.PATH), 200)
        self.assertEqual(request(module.PATH), 200)
        self.assertEqual(request(module.PATH), 429)
        self.assertEqual(request("/api/v1/health", "GET"), 200)
        self.assertEqual(len(calls), 3)

    def test_bad_config(self):
        with patch.dict("os.environ", {"DATACREW_ANALYSIS_REQUESTS_PER_MINUTE":"0"}):
            with self.assertRaises(ValueError): module.AnalysisRateGuard(None)

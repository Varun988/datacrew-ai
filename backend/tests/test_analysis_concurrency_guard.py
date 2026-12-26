import asyncio
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("overload", Path(__file__).resolve().parents[1] / "app/analysis_concurrency_guard.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ConcurrencyGuardTests(unittest.TestCase):
    def test_overload_and_recovery(self):
        async def scenario():
            started = asyncio.Event()
            release = asyncio.Event()
            async def inner(scope, receive, send):
                started.set()
                await release.wait()
                await send({"type":"http.response.start", "status":200, "headers":[]})
                await send({"type":"http.response.body", "body":b"ok"})
            with patch.dict("os.environ", {"DATACREW_MAX_CONCURRENT_ANALYSES":"1"}):
                guard = module.AnalysisConcurrencyGuard(inner)
            async def request():
                out=[]
                async def receive(): return {"type":"http.request", "body":b"", "more_body":False}
                async def send(m): out.append(m)
                await guard({"type":"http", "method":"POST", "path":module.PATH}, receive, send)
                return out
            first = asyncio.create_task(request())
            await started.wait()
            second = await request()
            self.assertEqual(second[0]["status"],503)
            self.assertIn((b"retry-after",b"10"),second[0]["headers"])
            release.set()
            self.assertEqual((await first)[0]["status"],200)
            self.assertEqual((await request())[0]["status"],200)
            self.assertEqual(guard.active,0)
        asyncio.run(scenario())

    def test_exception_releases_slot(self):
        async def failing(scope, receive, send): raise RuntimeError("test")
        with patch.dict("os.environ", {"DATACREW_MAX_CONCURRENT_ANALYSES":"1"}):
            guard=module.AnalysisConcurrencyGuard(failing)
        async def scenario():
            with self.assertRaises(RuntimeError):
                await guard({"type":"http", "method":"POST", "path":module.PATH},None,None)
        asyncio.run(scenario())
        self.assertEqual(guard.active,0)

    def test_invalid_limit(self):
        with patch.dict("os.environ", {"DATACREW_MAX_CONCURRENT_ANALYSES":"0"}):
            with self.assertRaises(ValueError): module.AnalysisConcurrencyGuard(None)

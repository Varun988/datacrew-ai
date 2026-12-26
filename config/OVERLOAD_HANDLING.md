# Milestone 15.5.4: Graceful overload handling

The full-stack entry point now limits simultaneous calls to
`POST /api/v1/agent-analysis/unified`. Default **2 active analyses** per
process. Extra requests return `503 Service Unavailable`, JSON detail and
`Retry-After: 10` without invoking Groq. Slots are released in a `finally`
block, including when requests raise exceptions or are cancelled.

Optional Render environment variable:
`DATACREW_MAX_CONCURRENT_ANALYSES` (integer 1-16). On 512 MiB Render Free,
start with 1 or 2 and observe actual memory and latency.

Tests:

```bash
uv run python -m unittest discover -s backend/tests -p test_analysis_concurrency_guard.py -v
uv run pytest -q
cd frontend && npm test && npm run build
```

Rebuild Dockerfile.fullstack and verify the homepage, health and a small
analysis locally before deploying. This limit is **per process**, not global
across workers or instances, and does not time out hung agent tasks. It does
not replace durable LangGraph checkpoints, retries with backoff, or a job queue.
Do not automatically retry expensive analysis requests without an idempotency
strategy, because partial work may already have incurred model usage.

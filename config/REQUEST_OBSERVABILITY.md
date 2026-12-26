# Milestone 15.5.3: Request observability

The full-stack FastAPI entry point now records one JSON-formatted log event per
`/api/` request using the `datacrew.http` logger. Fields include request ID,
coarse route category, method, HTTP status, and duration in milliseconds.
Responses receive `X-Request-ID`. This complements, rather than replaces,
existing LangGraph agent traces.

The middleware intentionally does **not** log question text, dataset content,
file names, URL query parameters, request headers, IP addresses, or exception
tracebacks. Logs are emitted only if your logging configuration enables INFO
for `datacrew.http` (Uvicorn may not show INFO for this logger by default).

Tests:

```bash
uv run python -m unittest discover -s backend/tests -p test_request_observability.py -v
uv run pytest -q
```

Rebuild Dockerfile.fullstack and verify the homepage, health and a small
analysis before deploying. This is request-level telemetry, not full distributed
tracing or durable monitoring. Future work can add OpenTelemetry trace spans,
correlation to agent executions, metrics, and an external log sink.

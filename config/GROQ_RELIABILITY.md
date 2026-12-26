# Milestone 16.2D.2: Groq planner reliability

The advanced planner uses a bounded retry decorator: 2 attempts total, 0.5-second
backoff. Only timeouts, connection failures, HTTP 429 and 500/502/503/504 retry.
HTTP 400 and invalid structured outputs fail immediately. Exhausted attempts
raise a sanitized `AdvancedSQLPlannerError`, preserving the original exception
as the Python cause for debugging. There is **no automatic fallback** to the
standard SQL workflow and no raw provider error in the public exception text.

The flag `DATACREW_ENABLE_ADVANCED_SQL` remains OFF by default. Do not enable
on Render until the HTTP error mapping and deployment checks are reviewed.

Run:
`uv run pytest -q backend/tests/test_groq_reliability.py`
`uv run pytest -q`
Then repeat the local advanced SQL API smoke test.

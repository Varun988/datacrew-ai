# M15.5.1 Analysis rate guard

Adds a **global, single-process** limit to POST /api/v1/agent-analysis/unified.
Default: 6 requests per 60 seconds, configurable using Render environment variable
`DATACREW_ANALYSIS_REQUESTS_PER_MINUTE` (integer 1 through 120).
Returns HTTP 429 and Retry-After when exceeded. Health and frontend are unaffected.

Run from repository root:

```bash
uv run python -m unittest discover -s backend/tests -p test_analysis_guard.py -v
uv run pytest -q
cd frontend && npm test && npm run build
```

Rebuild Dockerfile.fullstack and test locally before pushing to Render.
This is NOT per-user limiting, authentication, concurrent-work protection, or a
shared multi-worker limit. It resets on restart and can reject legitimate users
when multiple people use the demo. Add upload limits, auth, and edge/distributed
rate limiting before inviting unrestricted traffic. Keep GROQ_API_KEY server-side.
Rollback by reverting the commit and redeploying.

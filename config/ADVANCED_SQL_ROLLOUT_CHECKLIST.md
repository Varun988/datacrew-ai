# M16.2D.4: Advanced SQL failure injection and controlled rollout

## Required local checks

1. `uv run pytest -q backend/tests/test_advanced_api_failure_injection.py`
2. `uv run pytest -q`
3. Start backend with `DATACREW_ENABLE_ADVANCED_SQL=true` **locally only**.
4. `uv run python scripts/datacrew_m162c3_e2e_smoke.py`
5. `cd frontend && npm test && npm run build`
6. Confirm normal (non-`advanced:`) questions still use the legacy path.
7. Review `git status --short`, changed files, and Render environment variables.

## Go/no-go

- API error injection returns 503 for temporary provider failure, 502 for
  invalid planner response, 500 for failed result verification.
- Error bodies never expose secrets, exception messages, or stack traces.
- No real Groq calls in failure-injection tests.
- Feature remains **OFF** on Render; no deployment or flag change in this milestone.
- Review top-N selection semantics, error observability, and API limits before
  considering any production rollout.

The tests intentionally fail if route/bridge symbol names have changed. Inspect
that integration instead of skipping or weakening the tests.

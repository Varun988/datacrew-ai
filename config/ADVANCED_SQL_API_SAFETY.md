# Milestone 16.2D.3: API error safety

Registers narrowly scoped FastAPI exception handlers:

- AdvancedSQLPlannerError, transient/retry-exhausted: HTTP 503, Retry-After: 2.
- AdvancedSQLPlannerError, invalid planner output: HTTP 502.
- AdvancedSQLResultError, independent verification mismatch: HTTP 500.

All response bodies use fixed, sanitized `detail` messages; original provider
errors remain in the Python exception chain for backend debugging. Existing
standard analytics handlers and routes are not modified.

This does not change the feature flag. Keep `DATACREW_ENABLE_ADVANCED_SQL`
disabled on Render. Test failures through the actual API before rollout.

Run `uv run pytest -q backend/tests/test_advanced_sql_api_errors.py`,
then `uv run pytest -q`, and the local advanced SQL smoke test.

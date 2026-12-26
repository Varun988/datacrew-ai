# Milestone 16.2C.1: Unified advanced SQL bridge

Adds an **explicit opt-in** branch to `run_unified` only. Advanced SQL is selected
when BOTH conditions are met:

1. `DATACREW_ENABLE_ADVANCED_SQL=true` in the backend process, AND
2. the question begins with `advanced:` (case-insensitive, leading spaces allowed).

Example: `advanced: Show the top five regions by total revenue and order count`.

Without both conditions, `run_unified` follows the original workflow unchanged.
The bridge returns the usual top-level response keys, but `sql.rows` contains
multiple metric columns and `plan.advanced_sql` contains the structured plan.
The React results dashboard has **not** been updated to render these yet.

This milestone does not modify `build_unified_graph`, conversation endpoints,
existing planner behavior, or the frontend. Do not set the flag on Render yet.
There is no automatic fallback on advanced planning errors: the explicit
advanced request fails clearly, rather than returning an unrelated calculation.

Tests:

```bash
uv run pytest -q backend/tests/test_advanced_unified_bridge.py
uv run pytest -q
```

Next: update frontend to display dynamic metric columns, test a local unified
API request with the feature flag on, then consider production rollout.

# Milestone 16.3.1: Advanced SQL edge-case probes

This is a **test-only, non-deployment** checkpoint. It does not alter SQL execution,
Groq behavior, environment variables, or Render configuration.

## Scope
- Fractional sum/avg/min/max and non-null count, including all-null groups.
- Null grouping keys and NULLS LAST metric sorting.
- Native integer grouping-key order without metric order.
- Deterministic tie-breaking across top-N boundary.
- Datetime grouping keys and scalar all-null aggregates.

## Run
`uv run pytest backend/tests/test_advanced_edge_cases_m1631.py -v`

Then `uv run pytest -q` (previous baseline: 178 passing).

A failing test is a **finding**, not permission to loosen verification. Capture the
failure and repair the relevant semantic mismatch in a separate guarded patch.
Keep `DATACREW_ENABLE_ADVANCED_SQL` unset/false on Render. Do not deploy.

# M16.2a Advanced SQL execution foundation

A **standalone, deterministic** multi-metric DuckDB executor is added. It accepts
validated structured plans, not executable SQL text. It supports up to five
metrics (`count`, `sum`, `avg`, `min`, `max`), one grouping column, ordering by a
metric alias, and top-N results capped at 100. Column names are checked against
the uploaded DataFrame and quoted; limit is parameterized.

This checkpoint intentionally **does not** wire the new executor into the live
LangGraph workflow or call Groq. The existing frontend, response schema,
Supervisor, SQL Analyst and Validator remain unchanged. In the next checkpoint,
we can add an optional LLM-generated `AdvancedSQLPlan` and independent pandas
validation, behind a disabled-by-default feature flag.

Test:

```bash
uv run pytest -q backend/tests/test_advanced_sql.py
uv run pytest -q
```

Do not enable advanced execution in production until grouped/multi-metric
validation, request planning, and frontend result rendering are implemented.

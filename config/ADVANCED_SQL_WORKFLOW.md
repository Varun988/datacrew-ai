# M16.2B: Optional Groq-powered advanced SQL agent

This adds `backend.app.agents.advanced_sql_workflow`, a standalone LangGraph
Supervisor -> SQL Analyst -> Validator workflow. The Supervisor calls Groq's
`openai/gpt-oss-20b` using structured `AdvancedSQLPlan` output; only column
names and dtypes (not dataset rows) are sent. DuckDB runs allowlisted SQL
constructed by the existing M16.2A executor. Pandas independently checks the
result. No arbitrary LLM-generated SQL text is executed.

**Default OFF:** `DATACREW_ENABLE_ADVANCED_SQL` must be exactly `true` to run
`run_advanced_sql`. It is NOT wired into `/api/v1/agent-analysis/unified` or
the React dashboard yet. Do not set this flag on Render at this checkpoint.

Test (no Groq usage):

```bash
uv run pytest -q backend/tests/test_advanced_sql_workflow.py
uv run pytest -q
```

A controlled local Groq invocation can be tested later with a non-sensitive
DataFrame and your Codespaces `GROQ_API_KEY`. This implementation currently
supports one grouping column and up to five metrics, with no filters or joins.
When groups exceed the result limit without metric ordering, validation reports
`not_verified` rather than claiming correctness. A production integration will
also require updating the API response and frontend table to support multiple
metric columns, and adding a deterministic fallback for planner failures.

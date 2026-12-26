# DataCrew AI: Codebase Walkthrough, Control Flow and Interview Handbook

> **Documentation snapshot:** 26 December 2026. This is a study and interview companion, not a claim that the complete current GitHub checkout was inspected. The historical source walkthrough below derives from a source-dump-based README through 25 December; the update sections incorporate later user-shared code, tests, and deployment observations. Where the two disagree, the **current checkpoint notes** take precedence. Validate exact functions and line numbers against your current checkout before an interview.

## How to use this handbook

1. Read **Current checkpoint** and **Architecture at a glance** first.
2. Follow the **standard request walkthrough** with `unified_workflow.py` open in Codespaces.
3. Follow the **advanced request walkthrough** with the feature flag **off**. Never enable it on Render just for documentation.
4. Use the **file ownership map** to navigate the repository.
5. Rehearse the **interview questions and answer outlines**, then use the historical deep dive for supporting detail.

## Current checkpoint: what is actually verified

| Area | Evidence from user-shared output | Interpretation / boundary |
|---|---|---|
| Backend tests | `uv run pytest -q`: **188 passed in 3.33s** after milestone 16.3.1 | A successful local suite, not a production SLA |
| Advanced edge cases | **10 passed**: fractional/null metrics, ordering, top-N ties, datetime groups, scalar nulls | Edge-case regression coverage, not exhaustive correctness proof |
| Advanced bridge and failure tests | **13 passed** targeted tests | Tests cover flag/prefix gate, response contract, verification failures and sanitized HTTP errors |
| Frontend | **9 tests passed** and `npm run build` succeeded in an earlier checkpoint | Chart component mocked in one dashboard test; real Plotly rendering not proven by that test |
| Production | Render manually deployed **`3be95d5`**, with `/`, `/docs`, `/openapi.json`, `/api/v1/health`, `/api/v1/ready` responding 200 | Standard workflow demonstrated; no full load/security audit |
| GitHub | Test-only milestone 16.3.1 pushed as **`190c7a2`** | No evidence that `190c7a2` was deployed to Render |
| Advanced SQL | `DATACREW_ENABLE_ADVANCED_SQL` absent in Render environment; local flag false | **Disabled by default**; do not claim a live production advanced execution |
| Plotly optimization | Suggested installer was **not run** | Full Plotly dependency remains in the supplied frontend component |
| Observability 16.3.3 | Inspection requested, results not yet provided | Do not claim new per-node timing or correlation instrumentation |

## Architecture at a glance

**User → React/TypeScript UI → FastAPI upload/analysis endpoint → unified routing → LangGraph supervisor → specialized worker nodes → DuckDB/pandas and optional Groq → validation → insights/Plotly JSON → API response → dashboard.**

The **supervisor** plans and routes work; workers specialize in discovery, quality, SQL analysis, statistics, visualization, validation, and insights. This is a graph-orchestrated multi-worker architecture. Not every worker necessarily calls an LLM: deterministic code and tool execution are deliberate features. The exact execution order depends on the plan; the observed production example traced **Supervisor → SQL Analyst → Validator → Insights**.

**Trust boundaries:** user-supplied question and file bytes are untrusted; model-generated plans are untrusted; SQL and metrics must pass allowlists/validation; numerical claims must be checked against executed results; the frontend treats visualization JSON as untrusted. Never equate a model's explanation with verification.

## File ownership map: current paths to open

| File | Responsibility | Interview discussion |
|---|---|---|
| `backend/app/main.py` | FastAPI application, middleware/handlers, router registration | Why central exception registration matters |
| `backend/app/api/unified_analysis.py` | Upload + unified analysis HTTP boundary | Input validation, exception ordering, response contract |
| `backend/app/agents/unified_workflow.py` | `run_unified`, standard graph and supervisor/worker routing | State, conditional edges, delegation and trace |
| `backend/app/agents/advanced_unified_bridge.py` | Two-part advanced opt-in gate; response adaptation | Safe rollout and compatibility |
| `backend/app/agents/advanced_sql_workflow.py` | Advanced Groq planning, graph, execution and verification orchestration | LLM as planner, deterministic executor, fail closed |
| `backend/app/services/advanced_sql.py` | Structured metric plan and DuckDB query construction | Allowlisted operations, identifiers and parameter handling |
| `backend/app/services/advanced_sql_hardening.py` | Independent result verification | Oracle, top-N ties, null and numeric semantics |
| `backend/app/services/groq_reliability.py` | Bounded Groq retry and specialized errors | Retryable vs permanent failure |
| `backend/app/services/advanced_sql_api_errors.py` | Sanitized API error mapping | 502 vs 503 vs 500, no raw secrets |
| `backend/app/agents/sql_workflow.py` | Dataset reader and earlier SQL graph | Parsing and evolution of the architecture |
| `backend/app/services/ingestion.py` | CSV/XLSX ingestion and profiling | Type inference, bad input, resource limits |
| `backend/app/services/analytics.py` | Standard safe DuckDB analytics | Why not execute arbitrary generated SQL |
| `backend/app/services/filtered_analytics.py` | Validated filtered aggregations | Predicate safety and type coercion |
| `backend/app/services/statistics.py` | pandas statistics | Deterministic analytics |
| `backend/app/services/visualization.py` | Plotly-compatible figure JSON | Chart provenance and data consistency |
| `backend/app/services/insights.py` | Narrative synthesis grounded in results | Hallucination prevention |
| `backend/app/services/conversation_memory.py` | PostgreSQL-backed conversation turns | Persistence, privacy and retention |
| `backend/app/services/conversation_sessions.py` | Session/dataset binding | Preventing cross-session data leakage |
| `backend/app/services/conversation_context.py` | Bounded history retrieval | Context windows and prompt injection |
| `backend/app/services/memory_planning.py` | History passed as untrusted context | Memory is context, not authority |
| `backend/app/services/llm_resilience.py` | Standard-path LLM error resilience | Backoff, graceful failures |
| `backend/app/services/structured_fallback.py` | Structured-response fallback | Schema enforcement |
| `backend/app/services/llm_usage.py` | LLM usage instrumentation in earlier code | Token/latency signals vs end-to-end timing |
| `backend/app/services/agent_observability.py` | Existing worker log facility in older source snapshot | Verify before extending observability |
| `frontend/src/components/AnalyticsChart.tsx` | Validates figure shape and renders `react-plotly.js` | Frontend trust boundary and bundle size |
| `frontend/src/components/ResultsDashboard.test.tsx` | UI contract regression tests | Mock limitations and integration test gaps |
| `backend/tests/test_advanced_edge_cases_m1631.py` | Ten SQL edge-case regressions | Boundary value testing |
| `config/ADVANCED_SQL_EDGE_CASES_M1631.md` | Edge-case scope and test instructions | Test traceability |

> **Scope note:** This map combines paths from the earlier source snapshot and subsequent user-shared code/test output. It is not a freshly generated `git ls-files` inventory.

## Standard request: control flow, step by step

1. **UI upload:** the React frontend accepts a dataset and question; the client sends an analysis request to FastAPI. Confirm the current request field names in `frontend/src` and `backend/app/api/unified_analysis.py` rather than assuming them.
2. **HTTP boundary:** FastAPI validates upload size/type and request inputs, then passes trusted-enough parsed values to the application layer. The dataset itself remains untrusted.
3. **Route selection:** `run_unified` checks the optional advanced bridge. When the environment flag is absent or the `advanced:` prefix is absent, it uses the standard unified path.
4. **Dataset preparation:** CSV/XLSX is read into a dataframe; ingestion/profiling identifies columns and data types. Dataset-specific constraints and parse errors are handled here.
5. **Planning:** the supervisor uses question, dataset metadata and any permitted bounded conversation context to select tasks. Treat the plan as a proposal, not executable authority.
6. **Graph execution:** LangGraph invokes selected nodes. Discovery/quality inspect the dataset; SQL analysis computes aggregates; statistics computes deterministic metrics; visualization builds Plotly JSON when selected.
7. **Validation:** compare computed results to expected semantics and reject mismatches rather than publishing unverified numeric claims.
8. **Insights:** produce an explanation based on the verified result and available metadata, not on invented rows or model intuition.
9. **Response:** serialize the unified contract (`question`, `plan`, `discovery`, `quality`, `sql`, `statistics`, `visualization`, `validation`, `insights`, `trace`, `status`; optional fields may be null).
10. **Rendering:** the dashboard shows tables, verification status, execution trace, narrative and an interactive chart when a valid figure is returned.

**Example (illustrative, not a captured live request):** With columns `region,revenue` and a question “total revenue by region,” a planner can select SQL analysis, validation and insights. DuckDB computes grouped sums; the validator checks the numbers; the UI shows grouped rows. This describes the design, not a guaranteed route for every phrasing.

## Advanced request: control flow and security boundary

The opt-in predicate in `backend/app/agents/advanced_unified_bridge.py` is conceptually:

```python
PREFIX = "advanced:"

def is_advanced_request(question: str) -> bool:
    return (
        os.getenv("DATACREW_ENABLE_ADVANCED_SQL", "false").lower() == "true"
        and isinstance(question, str)
        and question.lstrip().lower().startswith(PREFIX)
    )
```

1. The **feature flag AND prefix** are both required. A flag alone must not route ordinary questions into the advanced path.
2. The bridge strips `advanced:` and rejects an empty remaining question.
3. `read_dataset(filename, data)` parses the uploaded dataset.
4. `run_advanced_sql(actual_question, frame)` coordinates the structured Groq planner, graph nodes, DuckDB execution and independent validation.
5. The model proposes **structured metrics** (e.g. `sum(revenue) AS total_rev`, `avg(revenue) AS avg_rev`, `count(*) AS txn_count`), group/order/limit. The application validates fields and operations; it does **not** blindly execute model-authored free-form SQL.
6. Query generation and execution use an allowlisted, deterministic path. Verify rows and top-N selection semantics against the dataframe/independent logic, including ties, null groups, and numeric edge cases.
7. If verification fails, **fail closed**. Do not return an apparently verified analytical answer.
8. The bridge maps the result back into the unified response shape: `plan.tasks=['sql_analyst']`, `plan.advanced_sql`, `sql`, `validation`, `trace`, `status`; absent workers return `None`.
9. Specialized exceptions must propagate to registered FastAPI handlers. The ordering matters because `AdvancedSQLResultError` subclasses `ValueError`: catching `ValueError` first can swallow the specialized error.
10. Error handlers sanitize responses: targeted tests exercise 503 (provider temporarily unavailable), 502 (invalid plan), and 500 (verification failure) without live Groq calls.

**Operational rule:** keep `DATACREW_ENABLE_ADVANCED_SQL` unset/off in Render unless a separate release review explicitly authorizes enabling it. The latest production confirmation is of the standard workflow, not advanced execution.

## Example advanced result contract

The following is a **schematic test-style shape**, not a captured API payload:

```json
{
  "question": "revenue metrics by region",
  "plan": {
    "tasks": ["sql_analyst"],
    "advanced_sql": {
      "metrics": [
        {"operation": "sum", "column": "revenue", "alias": "total_rev"},
        {"operation": "avg", "column": "revenue", "alias": "avg_rev"},
        {"operation": "count", "column": null, "alias": "txn_count"}
      ],
      "group_by": "region",
      "order_by": "total_rev",
      "limit": 5
    }
  },
  "sql": {"rows": [{"group_value": "North", "total_rev": 4000, "avg_rev": 2000, "txn_count": 2}], "row_count": 1},
  "validation": {"status": "verified"},
  "status": "completed"
}
```

Other top-level unified keys are omitted from this **abbreviated illustration**; the real bridge preserves them with `None` where applicable. Do not infer exact `status` enum values from this example; inspect the current implementation.

## Agentic AI concepts you should be able to explain

- **Agent vs tool:** an agent is a decision-making workflow component; a tool is a callable capability such as DuckDB aggregation. A LangGraph node can be deterministic and still be a specialized worker in the orchestration.
- **Supervisor/delegation:** the supervisor decides which specialists should run. Workers receive constrained state and return structured updates, rather than chatting freely with each other.
- **Handoff:** a graph edge/state transition transfers control and accumulated results. The trace is evidence of execution order, not proof of independent model calls or timings.
- **State:** graph state carries plan, dataset-derived artifacts, intermediate results and trace. Keep it serializable for checkpointing and avoid placing large/raw sensitive data in durable state without policy.
- **Checkpointing:** snapshot graph progress so a run can resume after interruption. PostgreSQL-backed checkpointer demos and conversation memory serve different purposes.
- **Memory:** conversation turns help interpret follow-up questions. Memory is untrusted historical input and must be scoped to the right session/dataset.
- **Determinism:** DuckDB/pandas calculations and verification should be reproducible; LLM outputs are not guaranteed to be.
- **Fail closed:** when a critical validation step cannot establish correctness, return an explicit error rather than silently treating a result as valid.
- **Idempotency:** retrying a read-only query is generally safer than repeating a side effect. Checkpoint/resume must avoid duplicate writes if side effects are later introduced.
- **Evaluation:** unit tests cover known contracts; adversarial cases and offline evaluation assess routing and planning; production observability would assess real failures and latency.

## Interview questions: architecture and code (model answers)

### 1. Why did you build DataCrew AI as multiple agents instead of one chatbot?
**Answer:** Analytics requires separable responsibilities: interpret intent, inspect data, compute facts, validate facts, and communicate insights. A supervisor and specialized nodes make each step independently testable, constrain the model's authority, and support tracing and selective execution. It costs more orchestration complexity than a single prompt.

### 2. What exactly is agentic about the system?
**Answer:** LangGraph maintains state, chooses a task sequence through a supervisor, delegates to specialized workers, and aggregates their outputs. It is not just a chain of prompts. Some workers are deterministic; I would not misrepresent every worker as a separate LLM.

### 3. Walk through a user request from browser to result.
**Answer:** React sends file/question to FastAPI; the endpoint validates; `run_unified` selects the standard or gated advanced path; dataset parsing produces a dataframe; the supervisor plans; LangGraph executes selected nodes; DuckDB/pandas compute; validation checks; insights explain; the API returns structured JSON; the dashboard renders results and optional Plotly figures.

### 4. What does LangGraph provide over calling Python functions directly?
**Answer:** Explicit nodes, state transitions, conditional routing, inspectable traces and checkpoint integration. The trade-off is extra graph/state complexity and more careful error propagation.

### 5. How does one agent pass data to another?
**Answer:** Through typed/structured graph state updated by nodes, not necessarily through agent-to-agent chat. The supervisor's task plan and earlier node outputs become inputs to subsequent nodes.

### 6. How do you prevent SQL injection or arbitrary model code execution?
**Answer:** The model proposes a structured plan; the backend checks operations and column references against allowed values, then constructs queries in application code. User/model strings must not be concatenated into executable SQL without identifier validation and value parameterization.

### 7. Why DuckDB instead of PostgreSQL for analytics?
**Answer:** DuckDB is convenient for in-process analytical queries on dataframes and uploaded files. PostgreSQL is better suited here to durable session/conversation/checkpoint records. These are distinct workloads, not interchangeable databases.

### 8. What is the difference between a correct SQL query and a verified result?
**Answer:** Syntactically valid SQL can still implement the wrong aggregation, ordering, null semantics or top-N selection. Independent verification checks actual returned rows/metrics against expected semantics, and refuses to mark a mismatch as verified.

### 9. Why is top-N validation tricky?
**Answer:** The cutoff may contain ties; order direction, null placement, group key types and deterministic tie-breaks affect which rows qualify. Tests must verify membership and ordering semantics, not just the row count.

### 10. What edge cases did you test in milestone 16.3.1?
**Answer:** Fractional metrics and nulls across `sum`, `avg`, `min`, `max`, `count`; null group ordering; integer groups; tied top-N boundary; datetime group keys; scalar all-null sum. Ten tests passed locally.

### 11. Why require both an environment flag and `advanced:`?
**Answer:** It creates a deployment-wide kill switch and a per-request explicit opt-in. Ordinary requests cannot accidentally enter a new execution path merely because the feature is deployed.

### 12. Does deploying advanced code mean advanced SQL is live?
**Answer:** No. The code can be deployed with the flag absent, defaulting off. The confirmed Render release ran the standard workflow; advanced live execution was not demonstrated.

### 13. How are LLM provider failures handled?
**Answer:** With bounded retries for retryable errors, specialized exceptions and sanitized API responses. Infinite retries can amplify load and latency; returning raw provider exceptions can leak sensitive context.

### 14. Why does exception catch order matter in your API?
**Answer:** `AdvancedSQLResultError` is a `ValueError` subclass. If the generic `ValueError` handler runs first, it can hide the specialized error and bypass the intended sanitized FastAPI mapping. Tests assert the correct propagation.

### 15. What do HTTP 502, 503 and 500 mean in your injected failure tests?
**Answer:** 503 indicates a temporarily unavailable model/provider path; 502 indicates an unusable upstream/planner result; 500 represents an internal verification failure. These are tested contracts, not proof every possible runtime error maps perfectly.

### 16. How do you prevent hallucinated business insights?
**Answer:** Give the insights step computed/verified aggregates, require references to actual returned values, and avoid using model prose as a numerical source of truth. Additional automated factuality evaluation would strengthen this.

### 17. What is the role of the Validator agent?
**Answer:** It is a trust boundary between computation and user-visible claims. It checks data/result consistency; if critical verification fails, the system should not display a verified badge.

### 18. Why store conversation history in PostgreSQL?
**Answer:** Durable, session-scoped turns survive process restarts. A bounded context window can support follow-up queries, while retention, isolation and prompt-injection protections remain essential.

### 19. Is conversation memory the same as LangGraph checkpointing?
**Answer:** No. Memory records conversational context across turns; checkpointing captures execution state for pause/resume and recovery. They can share PostgreSQL infrastructure but have different semantics.

### 20. How would you test a multi-agent graph without spending Groq tokens?
**Answer:** Mock planner/model boundaries, test graph routing and state transitions, use deterministic data fixtures and failure injection. Reserve a small bounded live smoke suite for provider compatibility.

### 21. What does `188 passed` demonstrate?
**Answer:** The local backend regression suite passed at that commit. It does not prove production load capacity, data privacy compliance, full browser compatibility or every possible model response.

### 22. What is the limitation of your Plotly dashboard test?
**Answer:** The dashboard test mocks `AnalyticsChart`, so it checks conditional mounting but not the actual Plotly renderer. A browser-level or component integration test is needed for rendering confidence.

### 23. Why is the frontend bundle large?
**Answer:** The supplied `AnalyticsChart.tsx` imports the full Plotly package. A smaller distribution or selective bundle could reduce it, but the optimization was explicitly deferred and is not an implemented improvement.

### 24. What did you verify in production?
**Answer:** A controlled Render deployment of `3be95d5`, successful readiness/health/docs HTTP responses, and one standard analysis path with grouped revenue and a verified result. I did not run a comprehensive production performance or security audit.

### 25. What is your deployment rollback plan?
**Answer:** Keep auto-deploy off for controlled releases, confirm feature flags and secrets, deploy a known commit, smoke test endpoints and a standard analysis, monitor logs, and revert to a previous Render revision if needed. The existence of a rollback control is not proof rollback was exercised.

### 26. How would you measure agent performance?
**Answer:** Correlate request ID with per-node start/end times, model token usage, retry counts, failure category, handoffs and total latency. Avoid logging raw datasets, API keys or sensitive questions. The 16.3.3 enhancement is pending inspection, so I would describe it as planned.

### 27. What would you improve next for production readiness?
**Answer:** Add verified agent-level observability, real chart integration tests, request/data size and concurrency load tests, privacy/retention controls, security review, structured eval datasets and a documented rollback drill. Optimize Plotly only after measuring its impact.

### 28. Why use Groq?
**Answer:** It fit the project's low-cost/free-tier development constraint for model-assisted planning and insights. The code still needs timeouts, bounded retries, provider-specific schema handling and a fallback strategy because free-tier availability and quotas can change.

### 29. What is a meaningful handoff trace?
**Answer:** It records the nodes actually visited and ideally correlated metadata. A trace like `Supervisor → SQL Analyst → Validator → Insights` proves ordering in that run, not that every node used an LLM or how long it took.

### 30. How would you prevent prompt injection from an uploaded dataset or conversation?
**Answer:** Treat all user-supplied data/history as data, not instructions; constrain model output to schemas; restrict tools to safe allowlisted operations; scope memory; never let text in cells override system/tool policy; test malicious cell strings.

### 31. How would you add a new specialist agent?
**Answer:** Define its input/output state contract, deterministic tools, routing condition, error behavior and tests; register it in the graph; extend the response schema only compatibly; add evaluation cases and trace events.

### 32. What is the most important lesson from this project?
**Answer:** An agentic analytics system is credible when its model decisions are bounded by deterministic execution, independent validation, observable handoffs and explicit failure contracts, not when it merely produces fluent answers.

## Practical code-reading checklist in Codespaces

```bash
cd /workspaces/datacrew-ai
git status -sb
git rev-parse --short HEAD
find backend/app -type f -name '*.py' | sort
find frontend/src -type f | sort
sed -n '1,260p' backend/app/agents/unified_workflow.py
sed -n '1,240p' backend/app/api/unified_analysis.py
sed -n '1,260p' backend/app/agents/advanced_sql_workflow.py
sed -n '1,260p' backend/app/services/advanced_sql.py
sed -n '1,260p' backend/app/services/advanced_sql_hardening.py
uv run pytest -q
cd frontend && npm test -- --run && npm run build
```

For a safe observability baseline inspection (no writes):

```bash
cd /workspaces/datacrew-ai
ls backend/app/services/*observ* 2>/dev/null || true
grep -R -n -E 'agent_trace|execution_time|duration_ms|request_id' backend/app/agents backend/app/core backend/app/services --include='*.py' | head -80
sed -n '1,260p' backend/app/main.py
grep -n -A 45 'def build_unified_graph' backend/app/agents/unified_workflow.py
git status -sb
```

## Source and evidence provenance

- Earlier source-dump-based project README (reproduced below as a **historical deep dive**).
- User-shared bridge implementation, `AnalyticsChart.tsx`, `frontend/package.json`, and UI test excerpts.
- User-shared backend pytest output (188 passing, ten edge cases, thirteen targeted advanced tests), Git push output, Render deployment/health evidence and frontend checkpoint results.
- No live repository clone, secrets, current Render environment access, or fresh test execution was performed in preparing this handbook.

---

# Historical deep dive: source snapshot through 25 December 2026

> **Important:** The material below is an earlier comprehensive code walkthrough. Its top-level maturity, test counts, and deployment statements reflect the **older snapshot** and are superseded by the current checkpoint above. File-level behavior may also have changed after the snapshot. Use it for concepts and earlier implementation details, not as the definitive current release inventory.

# DataCrew AI

**A multi-agent, natural-language data analytics backend built with Python, FastAPI, LangGraph, Groq, pandas, DuckDB, and optional PostgreSQL conversation persistence.**

> **Project maturity:** Working backend prototype and portfolio project. The React frontend and production deployment are planned, **not implemented in the reviewed code**. The last reported local regression run passed **119 tests in 2.55 seconds**; the live unified API smoke suite passed **3/3**. GitHub Actions workflow is present, but a successful remote CI run was not supplied. These are dated development observations, not claims of production reliability.
>
> **Evidence:** This document is based on seven source-code dumps, their file manifest, and the development/test outputs shared through 25 December 2026. It describes the code at that snapshot. Where intent is inferred, it is marked as an interpretation; where work is proposed, it is labeled **Future improvement**.

## Table of contents

1. [Project overview](#1-project-overview)
2. [Technology stack and fundamentals](#2-technology-stack-and-fundamentals)
3. [System architecture](#3-system-architecture)
4. [Repository structure and navigation](#4-repository-structure-and-navigation)
5. [Implementation walkthrough](#5-implementation-walkthrough)
6. [End-to-end workflows](#6-end-to-end-workflows)
7. [Data storage and database schema](#7-data-storage-and-database-schema)
8. [API reference](#8-api-reference)
9. [Design decisions and trade-offs](#9-design-decisions-and-trade-offs)
10. [Setup and execution](#10-setup-and-execution)
11. [Testing and code quality](#11-testing-and-code-quality)
12. [Performance security and scalability](#12-performance-security-and-scalability)
13. [Limitations and roadmap](#13-limitations-and-roadmap)
14. [Technical interview preparation](#14-technical-interview-preparation)
15. [Glossary](#15-glossary)
16. [Errors encountered and lessons learned](#16-errors-encountered-and-lessons-learned)
17. [Documentation accuracy checklist](#17-documentation-accuracy-checklist)

---

## 1. Project overview

### What is DataCrew AI?

DataCrew AI lets a user upload a **CSV or Excel spreadsheet** and ask questions such as “Calculate total revenue,” “Show revenue by region,” “Check missing values,” or “Create a histogram.” Rather than treating every question as a chatbot prompt, the system uses an LLM-powered **Supervisor** to choose specialized tools or agents, runs calculations in deterministic Python/SQL code, and returns structured results with an execution trace.

**Problem addressed:** A nontechnical analyst may know the business question but not SQL, pandas, or charting APIs. A raw LLM answer may hallucinate numbers. DataCrew AI separates language understanding from numeric computation and includes independent verification for supported SQL aggregations.

**Intended users:** Analysts exploring small to medium spreadsheets, developers studying agent orchestration, and reviewers evaluating practical AI engineering. It is **not** a production multi-tenant SaaS offering.

### Main capabilities in the reviewed backend

- CSV/XLSX ingestion and profiling; missing-value counts.
- LLM-driven task delegation to **Discovery, Quality, SQL Analyst, Statistics, Visualization, and Insights** workers; a **Validator** is inserted automatically after SQL work.
- Controlled DuckDB aggregations: `count`, `sum`, `avg`, `min`, `max`; grouping and up to three equality filters.
- Deterministic pandas statistics: mean, median, standard deviation, correlation, and IQR outlier count.
- Plotly chart **JSON specifications**, not rendered browser charts or image files.
- Optional opt-in, single-user development conversation sessions backed by PostgreSQL.
- Dataset registry with UUID references, file checksums, and a checkpoint-friendly graph state.
- Bounded LLM retries, specific `tool_use_failed` JSON fallback, token/latency observability, and offline tests.
- A 40-case planning benchmark; its offline oracle mode is **not** a measure of live model accuracy.

### Example: “Calculate total revenue”

For a CSV containing revenue values `10`, `20`, blank, and `30`, the Supervisor can produce a structured plan for `sql_analyst` with `operation=sum`, `column=revenue`. The SQL worker executes `SUM(revenue)` in DuckDB, returning **60**. The Validator independently computes a pandas sum and returns `verified` when results agree. The API includes the plan, SQL result, validation status, and a trace such as `supervisor → sql_analyst → validator`. A blank value does not contribute to the sum. The exact LLM plan may vary between calls; numeric correctness is checked separately.

### What makes this an engineering project rather than a chatbot demo?

The model is responsible for **planning**, not unrestricted execution. Pydantic constrains plan structure; service-layer checks constrain operations and columns; DuckDB computes the answer; pandas can cross-check it; FastAPI enforces request boundaries; and tests distinguish provider failures from planning mistakes. This is a deliberately layered system, not a claim that the LLM is always correct.

## 2. Technology stack and fundamentals

| Technology or concept | Actual usage | Why / trade-off |
|---|---|---|
| **Python ≥3.12** | All backend modules, scripts, and tests; `pyproject.toml` | Fast iteration and mature data ecosystem; CPU-heavy work still requires careful concurrency. |
| **FastAPI / Starlette** | `backend/app/main.py`, `backend/app/api/*` | Typed HTTP endpoints, multipart uploads, validation, OpenAPI docs; not an authentication solution by itself. |
| **Pydantic** | `UnifiedPlan`, `SQLPlan`, `StatisticsPlan`, `VisualizationPlan`, `InsightResponse`; settings | Validates structured model output and configuration; semantic correctness still requires business checks. |
| **LangGraph** | `build_unified_graph`, `build_sql_workflow`, legacy `build_workflow` | Explicit worker nodes, conditional routing, checkpoint/resume; more machinery than a single function pipeline. |
| **LangChain / langchain-groq** | `ChatGroq` planners and Insights Agent | Convenient model interface and structured output; subject to provider availability and output failures. |
| **Groq, `openai/gpt-oss-20b`** | `groq_unified_planner`, `groq_sql_planner`, `generate_insights` | LLM interpretation and narration; network dependency, quotas, non-determinism. A free tier is not an unlimited guarantee. |
| **pandas** | CSV/XLSX parsing, profiling, statistics, validation | Simple DataFrame operations; entire bounded dataset is loaded in process memory. |
| **DuckDB** | `analytics.py`, `filtered_analytics.py` | In-process analytical SQL over registered DataFrames; not the application's durable user database. |
| **PostgreSQL + psycopg** | Conversation turns/sessions, optional LangGraph checkpoint demos | Durable relational records and checkpoint support; requires separate database setup and operations. |
| **Plotly Express** | `visualization.py` | Produces serializable chart specifications; a frontend must render them. |
| **uv / uv.lock** | Dependency resolution and commands | Reproducible Python environments; the lockfile was present in the manifest but not dumped in full. |
| **pytest / httpx TestClient** | `backend/tests/*` | Fast, mostly offline regression tests; mocks do not prove live model reliability. |
| **Ruff** | Listed as dev dependency | Available for linting; no reviewed CI step currently runs Ruff. |
| **GitHub Actions** | `.github/workflows/backend-tests.yml` | Automated pytest on push/PR; remote execution success has not been independently confirmed. |

### Programming concepts applied

- **Procedural and functional composition:** Most workers are small functions accepting state and returning partial state updates (`unified_workflow.py`).
- **Object-oriented programming:** `DatasetRegistry`, `ConversationMemory`, `ConversationSessions`, `ConversationContext`, and Pydantic models encapsulate responsibilities.
- **Dependency injection:** `build_unified_graph(planner=..., registry=..., checkpointer=...)` accepts replacements, enabling deterministic tests without Groq or PostgreSQL.
- **Typed state:** `TypedDict` describes LangGraph state shape, while Pydantic validates model plans at runtime.
- **Separation of concerns:** HTTP transport in `api/`, orchestration in `agents/`, computation and persistence in `services/`.
- **Async boundary:** FastAPI `async def` reads uploads asynchronously; synchronous graph/SQL work is dispatched with `run_in_threadpool` in the analysis APIs.
- **Error contracts:** Known input/analytics errors become HTTP 422, oversize uploads 413, unexpected workflow failures 503. A global 500 handler exists for otherwise unhandled exceptions.
- **Caching:** `get_settings()` uses `functools.lru_cache`; there is no evidence of a general query-result cache.

### SOLID principles, honestly applied

The code exhibits **single-responsibility tendencies** (ingestion, analytics, memory, API routing are separate) and **dependency inversion at key seams** (injected planner/registry). It is not a formally audited SOLID architecture: `unified_workflow.py` still contains planning, graph construction, node implementations, and result assembly in one module. A future refactor could extract worker implementations and contracts without claiming that this has already happened.

## 3. System architecture

### High-level architecture

```mermaid
flowchart TD
    U[API client / future frontend] --> F[FastAPI /api/v1]
    F --> I[Upload validation and pandas ingestion]
    F --> W[LangGraph unified workflow]
    W --> R[Local DatasetRegistry]
    W --> P[Groq Supervisor planner]
    P --> S[Pydantic UnifiedPlan]
    S --> D[Discovery / Quality]
    S --> Q[SQL Analyst: DuckDB]
    S --> T[Statistics: pandas]
    S --> V[Visualization: Plotly JSON]
    Q --> X[Validator: pandas]
    D --> N[Optional Insights: Groq]
    X --> N
    W --> O[Structured API response and trace]
    F -. opt-in conversation API .-> C[PostgreSQL sessions and turns]
    W -. optional checkpoint saver .-> K[PostgreSQL checkpoints]
```

**Reading the diagram:** The client uploads data and a question. FastAPI checks request boundaries. The unified workflow stores/references the dataset and asks Groq for a structured task plan. Worker functions execute only supported operations. A Validator follows SQL analysis, and optional Insights summarizes structured evidence. The response is JSON; no frontend was present in the reviewed snapshot. PostgreSQL is optional for conversation/checkpoint workflows, not required for the ordinary unified upload endpoint.

### Unified graph scheduling

```mermaid
flowchart LR
    A([START]) --> B[Supervisor]
    B -->|next_task| C{Worker}
    C --> D[Discovery]
    C --> E[Quality]
    C --> F[SQL Analyst]
    C --> G[Statistics]
    C --> H[Visualization]
    C --> I[Validator]
    C --> J[Insights]
    D --> K[Advance]
    E --> K
    F --> K
    G --> K
    H --> K
    I --> K
    J --> K
    K -->|pending task| C
    K -->|done| Z([END])
```

The Supervisor deduplicates requested tasks, inserts `validator` immediately after `sql_analyst`, moves `insights` to the end, and stores the remaining work in `pending`. `advance` pops the next task. The graph uses `recursion_limit=20` in the unified runner. **The Validator is not an independently LLM-planned task**: it is inserted by the orchestrator.

### Request sequence: aggregation

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI unified endpoint
    participant Registry as DatasetRegistry
    participant Graph as LangGraph Supervisor
    participant Groq
    participant SQL as DuckDB SQL worker
    participant Validator as pandas Validator
    Client->>API: POST multipart file + question
    API->>Graph: run_unified(question, filename, bytes)
    Graph->>Registry: register validated dataset
    Registry-->>Graph: dataset_id
    Graph->>Groq: schema + question, structured plan
    Groq-->>Graph: SQLPlan
    Graph->>Registry: read dataset by ID
    Graph->>SQL: run_aggregate / filtered_aggregate
    SQL-->>Graph: result rows
    Graph->>Validator: recompute expected result
    Validator-->>Graph: verified / mismatch
    Graph-->>API: plan, sql, validation, trace
    API-->>Client: JSON response
```

The **API** does not itself run SQL. It delegates to `run_unified()` via a threadpool. Dataset bytes are persisted locally before graph execution; graph state contains the reference ID rather than a DataFrame in persisted runs. The LLM sees schema metadata in the Supervisor request, not the dataset rows. The optional Insights worker receives compact evidence and calls Groq separately.

### Error flow

```mermaid
flowchart TD
    A[Request] --> B{Valid multipart / size?}
    B -->|No| C[422 validation or 413 too large]
    B -->|Yes| D[Run workflow]
    D --> E{Known DatasetError / AnalyticsError / ValueError?}
    E -->|Yes| F[HTTP 422]
    E -->|No| G{Unexpected exception?}
    G -->|Yes| H[Log server-side; HTTP 503 sanitized]
    G -->|No| I[HTTP 200 JSON]
```

Not all service errors are in the unified endpoint's explicit 422 tuple; for example, errors of other classes can become 503. Internal server logs can contain exception details even when HTTP responses are sanitized.

## 4. Repository structure and navigation

The tree below groups meaningful reviewed files rather than listing every test and demonstration file separately.

```text
datacrew-ai/
├── README.md                         # This documentation
├── pyproject.toml                    # Python dependencies and dev group
├── uv.lock                           # Dependency lockfile (manifest verified)
├── .gitignore                        # Local secrets, cache and backup exclusions
├── .github/workflows/
│   └── backend-tests.yml             # Push/PR backend pytest workflow
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI app factory and router registration
│   │   ├── core/
│   │   │   ├── config.py             # Pydantic settings, cached getter
│   │   │   └── logging.py            # JSON log formatter
│   │   ├── api/
│   │   │   ├── health.py             # Health and readiness
│   │   │   ├── datasets.py           # Upload profiling
│   │   │   ├── agent_analysis.py     # Legacy discovery/quality API
│   │   │   ├── sql_analysis.py       # SQL-only API
│   │   │   ├── unified_analysis.py   # Main multi-agent API
│   │   │   └── conversations.py      # Opt-in development conversation API
│   │   ├── agents/
│   │   │   ├── workflow.py           # Legacy LangGraph workflow
│   │   │   ├── sql_workflow.py       # SQL-only graph and read_dataset
│   │   │   └── unified_workflow.py   # Unified planner, workers and routing
│   │   └── services/
│   │       ├── ingestion.py          # CSV/XLSX profiling
│   │       ├── dataset_registry.py   # Local persisted files and checksums
│   │       ├── analytics.py          # Allowlisted DuckDB aggregations
│   │       ├── filtered_analytics.py # Parameterized equality filters and validation
│   │       ├── statistics.py         # pandas statistics
│   │       ├── visualization.py      # Plotly JSON charts
│   │       ├── insights.py           # Evidence-grounded Groq narrative
│   │       ├── llm_resilience.py     # Bounded retries, sanitized errors
│   │       ├── structured_fallback.py# tool_use_failed JSON fallback
│   │       ├── llm_usage.py          # Token and latency logs
│   │       ├── agent_observability.py# Worker execution logs
│   │       ├── conversation_memory.py# PostgreSQL turns
│   │       ├── conversation_sessions.py # PostgreSQL session binding
│   │       ├── conversation_context.py  # Bounded history retrieval
│   │       ├── memory_planning.py    # Untrusted history in planning prompt
│   │       ├── memory_evaluation.py  # Conversational plan scoring
│   │       ├── filter_planning_evaluation.py # Plan scoring
│   │       └── expanded_agent_benchmark.py  # 40 curated cases
│   └── tests/                         # 119 reported passing backend tests
└── scripts/
    ├── expanded_agent_eval.py         # Offline oracle or bounded live Groq batch
    ├── filter_planning_eval_demo.py   # Six-case plan evaluation demo
    ├── checkpoint_demo.py            # LangGraph checkpoint demonstration
    ├── unified_postgres_demo.py       # PostgreSQL graph persistence demo
    ├── unified_recovery_demo.py       # Pause/resume demonstration
    ├── unified_sql_postgres_demo.py   # SQL + validator checkpoint demo
    ├── create_checkpoint_env.py       # Local database credentials helper
    └── ...                            # Memory, registry, logging and retry demos
```

**Recommended reading order:** `main.py` → `api/unified_analysis.py` → `agents/unified_workflow.py` → `agents/sql_workflow.py` → `services/dataset_registry.py` → `services/analytics.py` and `filtered_analytics.py` → `services/llm_resilience.py` and `structured_fallback.py` → representative tests. This order follows an actual request.

**Test navigation:** `test_unified_workflow.py` tests worker ordering; `test_unified_filtered_sql.py` tests grouped/filtered execution; `test_persistence_e2e.py` tests checkpoint state and corrupted datasets; `test_structured_fallback.py` tests provider fallback; `test_m1453_unified_api_errors.py` tests HTTP error contracts; `test_expanded_agent_benchmark.py` checks scoring scope. Other reviewed files cover ingestion, SQL, statistics, charts, memory, API authentication, observability, and recovery.

## 5. Implementation walkthrough

### 5.1 Entry point and configuration

`backend/app/main.py` exposes `app = create_app()`. The app factory loads `Settings` from `backend/app/core/config.py` (defaults: app name `DataCrew AI`, version `0.1.0`, environment `development`, `debug=False`, log level `INFO`) and installs JSON logging. It registers `/api/v1` routers for health, datasets, legacy analysis, SQL-only analysis, and unified analysis. Only when `DATACREW_ENABLE_CONVERSATIONS=1` does module-level code register conversation routes.

`Settings` uses Pydantic Settings with `.env` loading and `extra='ignore'`. `get_settings()` is `@lru_cache`-decorated, so environment changes after first access may not be reflected until the cache is cleared or the process restarts.

### 5.2 HTTP upload boundary

`backend/app/api/unified_analysis.py::unified_analysis()` accepts multipart `file` and `question` fields. FastAPI enforces question length **3–1000 characters**. The endpoint reads at most `MAX_BYTES + 1` bytes and rejects oversize uploads with **413**. It closes the upload file in `finally`, then runs the synchronous workflow in a threadpool:

```python
return await run_in_threadpool(run_unified, question, file.filename or "", data)
```

This prevents the async request handler from directly blocking the event loop on synchronous computation. It does **not** make the underlying LLM call, pandas, or DuckDB execution nonblocking, nor does it add request queues or backpressure.

### 5.3 Reading and persisting data

`sql_workflow.py::read_dataset()` accepts `.csv` and `.xlsx`, reads via pandas (`read_csv` or `read_excel(..., engine='openpyxl')`), and rejects empty or excessive datasets: **10 MiB**, **100,000 rows**, **200 columns**, or duplicate names. The ingestion profiling service separately reports types and missing values.

`unified_workflow.py::run_unified()` first calls `read_dataset()` to validate, then registers original bytes using `DatasetRegistry(Path('.datacrew/datasets'))`. The registry assigns a 32-character UUID hex ID and writes `data.csv` or `data.xlsx` plus `metadata.json` under that ID. Metadata includes original filename, extension, byte size, and SHA-256 checksum. A read verifies size and hash before returning bytes. Registry alone permits up to **20 MiB**, but normal unified API uploads are capped at **10 MiB**.

The graph receives `{'question': ..., 'dataset_id': ...}`, not the DataFrame. `load_frame()` reopens and reparses the dataset for each worker that needs it. This makes state checkpoint-friendly but incurs repeated parsing costs. A legacy `frame` state path exists for offline tests and should **not** be checkpointed.

### 5.4 Structured planning

`unified_workflow.py::groq_unified_planner(question, frame)` builds a schema of column names and pandas dtypes, constructs `ChatGroq(model='openai/gpt-oss-20b', temperature=0, max_retries=0, timeout=20)`, and calls `invoke_planner_with_usage(model, UnifiedPlan, messages)`. `UnifiedPlan` has a nonempty list of tasks and optional `sql`, `statistics`, and `visualization` plans.

A simplified version of the contract:

```python
class SQLPlan(BaseModel):
    operation: Literal['count', 'sum', 'avg', 'min', 'max']
    column: str | None = None
    group_by: str | None = None
    filters: list[SQLFilter] = Field(default_factory=list, max_length=3)
```

**Why both schema and service validation?** Pydantic restricts operation names and plan shape; service functions verify actual column existence, type compatibility, and supported filter values. The schema does not prove that an LLM understood the business intent.

### 5.5 Supervisor and task ordering

`build_unified_graph()` accepts an injected `planner`, `registry`, optional `checkpointer`, optional `interrupt_before`, and optional `memory_context`. The Supervisor validates the plan with `UnifiedPlan.model_validate`, removes duplicate tasks, ensures selected analytical tasks have corresponding arguments, inserts a Validator immediately after SQL, and schedules Insights last. `StateGraph` adds each worker and an `advance` node; `route()` reads `next_task`.

The `trace` list records execution order. A trace is useful for debugging but is not a full distributed trace or proof that each worker's output is correct.

### 5.6 Discovery and quality workers

`discovery()` returns row count and column names. `quality()` returns missing counts by column and a total missing count. These are deterministic pandas computations. The legacy `workflow.py` uses a simpler two-worker plan (`discovery`, `quality`) and receives an already computed dataset profile. It is intentionally distinct from the unified endpoint.

### 5.7 SQL Analyst and safe execution

For an unfiltered, ungrouped plan, the unified SQL worker calls `services/analytics.py::run_aggregate()`. That function only permits `count/sum/avg/min/max`, validates columns, constructs a fixed SQL template, quotes identifiers, registers a DataFrame as `dataset` in an in-memory DuckDB connection, executes, returns rows, and closes the connection. It never accepts raw user SQL as a query string.

For grouping or equality filters, the worker uses `services/filtered_analytics.py::filtered_aggregate()`. It validates up to three filters, allows only `eq`, and passes non-null values as DuckDB `?` parameters. A `None` value becomes `IS NULL`. The plan's column names are checked against the DataFrame and escaped as SQL identifiers.

```python
clauses.append(f'{field} IS NULL' if value is None else f'{field} = ?')
if value is not None:
    values.append(value)
# Later: conn.execute(query, values)
```

This distinction matters: **identifiers** cannot generally be bound as SQL values, so they must be allowlisted and quoted; **filter values** are bound parameters. Grouped results are capped at 100 groups, though the filtered path currently fetches rows before applying that limit.

### 5.8 Validator

For simple ungrouped SQL, `validator()` independently calculates the expected value with pandas (`count`, `sum`, `mean`, `min`, `max`) and compares with the SQL result using `math.isclose(rel_tol=1e-9, abs_tol=1e-9)`. For grouped or filtered queries it delegates to `validate_filtered_aggregate()`, which independently filters and groups in pandas, compares keys and values, and returns `verified` or `mismatch`.

The separate SQL-only graph (`sql_workflow.py`) explicitly reports grouped results as `not_verified`; the **unified** graph has the newer grouped validator. Do not conflate these two endpoint behaviors.

### 5.9 Statistics and visualization

`statistics.py::calculate()` supports `mean`, `median`, `std`, `correlation`, and `outliers_iqr`. It rejects nonnumeric columns and invalid or undefined inputs. Correlation requires at least two paired, varying observations. The IQR outlier count uses bounds `Q1 - 1.5 × IQR` and `Q3 + 1.5 × IQR`.

`visualization.py::build_chart()` supports `bar`, `scatter`, and `histogram` and returns a JSON-serialized Plotly figure with provenance metadata. Scatter and histogram use up to **1,000 nonmissing rows**; bars use a compatible SQL aggregate when available or a pandas grouped sum capped at **100 groups**. **No frontend renderer or server-side PNG generation is implemented in the reviewed source.**

### 5.10 Insights

`insights.py::generate_insights(evidence)` sends a compact evidence dictionary, not raw dataset rows, to Groq and validates an `InsightResponse` with `summary`, up to five `findings`, and up to five `caveats`. The prompt instructs the model not to invent numbers or causes and to flag missing verification. This is a grounding attempt, not a formal guarantee against hallucination.

### 5.11 LLM resilience, fallback, and usage

`llm_resilience.py::invoke_with_resilience()` defaults to **two total attempts** for recognized transient statuses `429, 500, 502, 503, 504` and known transport errors. It applies capped backoff/jitter and sanitizes failures into `PlannerUnavailable`. It does **not** retry HTTP 400 by default.

`structured_fallback.py::invoke_structured_with_fallback()` catches a sanitized provider code `tool_use_failed` and makes **one additional plain JSON request**. It parses a JSON object and validates it with `schema.model_validate()`. Invalid JSON, markdown fences, invalid schema, and oversized output fail safely. The fallback may increase token use. It is **not** used for arbitrary errors.

`llm_usage.py` extracts real provider token counts where available; missing counts remain `None`, not estimates. `agent_observability.py::observe_agent()` records worker name, status, duration, and error class without serializing state or prompt content. Logs can still require appropriate operational access controls.

### 5.12 Optional conversations

`api/conversations.py` is **opt-in** and explicitly described as single-user development functionality. `/start` registers a dataset, creates a PostgreSQL session, executes the unified graph, and stores a user turn plus compact assistant evidence. `/follow-up` resolves the session's dataset ID, retrieves bounded history, builds an untrusted-history prompt, executes, and appends turns.

`memory_planning.py::memory_aware_question()` labels history as untrusted and uses it only to resolve references. `conversation_context.py` caps retrieval to a default 10 turns / 6,000 characters. These are defense-in-depth measures, **not a proven prompt-injection security boundary**.

## 6. End-to-end workflows

### Workflow A: dataset profile

**Trigger:** `POST /api/v1/datasets/profile` with CSV/XLSX. **Path:** FastAPI → `profile_dataset()` → pandas → JSON row count, column dtypes, missing counts. **Failure:** unsupported extension or parse error 422; oversize 413. This endpoint profiles data and does **not** persist the uploaded file.

### Workflow B: unified numeric aggregation

**Trigger:** `POST /api/v1/agent-analysis/unified` with `sales.csv` and `Calculate total revenue`. **Path:** upload guard → `run_unified` → `read_dataset` → registry → Supervisor/Groq → `UnifiedPlan` → SQL Analyst/DuckDB → Validator/pandas → response. **Failure:** bad input or unsupported analytical plan may produce 422; unexpected provider/workflow failure becomes sanitized 503. **Observed live example:** a supplied sales dataset returned `145000.0`, `validation.status='verified'`, trace `supervisor, sql_analyst, validator`.

### Workflow C: filtered aggregation

**Trigger:** “Calculate total revenue for North region.” **Path:** SQLPlan contains equality filter → `filtered_aggregate` builds parameterized `WHERE region = ?` → DuckDB computes → pandas validator applies equivalent filter and compares. **Failure:** unknown column, unsupported operator, more than three filters, or too many groups is rejected.

### Workflow D: discovery plus insights

**Trigger:** “Describe this dataset.” **Path:** Supervisor selects `discovery` and optionally `insights` → deterministic column/row metadata → Groq summarizes evidence. **Observed live smoke trace:** `supervisor, discovery, insights`. **Failure:** Insights model error can fail the workflow; the reviewed graph does not implement partial success recovery for every worker.

### Workflow E: opt-in multi-turn conversation

```mermaid
sequenceDiagram
    participant Client
    participant API as Conversation API
    participant PG as PostgreSQL
    participant Registry
    participant Graph
    Client->>API: POST /start with token, file, question
    API->>Registry: register dataset
    API->>PG: create session(dataset_id)
    API->>Graph: analyze first question
    API->>PG: append user + assistant evidence
    API-->>Client: session_id + result
    Client->>API: POST /follow-up with token, session_id, question
    API->>PG: resolve dataset_id and recent turns
    API->>Graph: analyze with untrusted history context
    API->>PG: append turns
    API-->>Client: follow-up result
```

**Failure:** invalid token 403, missing session 404, invalid data 422, unexpected service failure 503. This API has a shared development token, not per-user ownership authorization.

### Workflow F: checkpoint and resume

`build_unified_graph(..., checkpointer=saver, interrupt_before=['quality'])` can pause before Quality. A new graph compiled with the same saver and `thread_id` can resume with `graph.invoke(None, config=config)`. `test_unified_recovery.py` verifies completed Discovery is not rerun. PostgreSQL versions are demonstrated in `scripts/unified_recovery_demo.py`; the normal `/unified` route does **not** attach a PostgreSQL checkpointer by default.

## 7. Data storage and database schema

### Four distinct data-management roles

1. **pandas DataFrames:** transient in-memory parsed dataset used by workers.
2. **DuckDB `:memory:`:** transient analytical SQL execution engine, not a durable business database.
3. **Local dataset registry:** durable-on-this-host original CSV/XLSX bytes under `.datacrew/datasets/<dataset_id>/` with `metadata.json` and SHA-256 checksum.
4. **PostgreSQL:** optional conversation turns, session-to-dataset bindings, and LangGraph checkpoint demonstrations.

### PostgreSQL conversation schema

```mermaid
erDiagram
    DATACREW_CONVERSATION_SESSIONS {
        UUID session_id PK
        TEXT dataset_id
        TIMESTAMPTZ created_at
    }
    DATACREW_CONVERSATION_TURNS {
        BIGSERIAL id PK
        UUID session_id
        TEXT role
        TEXT content
        TIMESTAMPTZ created_at
    }
    DATACREW_CONVERSATION_SESSIONS ||..o{ DATACREW_CONVERSATION_TURNS : "logical session_id association (no declared FK)"
```

`conversation_sessions.py` creates `datacrew_conversation_sessions(session_id UUID PRIMARY KEY, dataset_id TEXT NOT NULL, created_at TIMESTAMPTZ ...)` and validates dataset ID format (`32` lowercase hex characters). `conversation_memory.py` creates `datacrew_conversation_turns(id BIGSERIAL PRIMARY KEY, session_id UUID NOT NULL, role TEXT CHECK user/assistant, content TEXT, created_at TIMESTAMPTZ)` plus index `(session_id, id DESC)`.

**Important:** The code declares **no foreign key** between these tables. The diagram depicts a logical association only. `ConversationSessions` checks that a dataset exists in the local registry; that dataset is not a PostgreSQL row. There is no reviewed ORM or migration framework: `setup()` executes `CREATE TABLE IF NOT EXISTS` directly through psycopg.

### CRUD and transaction behavior

- `ConversationSessions.create/get_dataset_id/delete`: insert, read, and delete session records.
- `ConversationMemory.append/recent/delete_session`: insert, read recent ordered turns, delete turns.
- psycopg context-managed connections perform database operations; no cross-table transaction coordinates creation, graph execution, and memory append as one atomic unit.
- Registry `register/read/delete`: filesystem operations, not SQL CRUD. It uses exclusive file creation, `fsync` for dataset bytes, and cleanup on write failure; metadata write is not a fully atomic transactional filesystem operation.
- No documented retention policy, user ownership model, encryption-at-rest design, or automatic cleanup of old datasets.

### Indexing and scalability

The `(session_id, id DESC)` index supports recent-turn retrieval. Other query plans and index tuning are not evidenced. Local files and in-memory DuckDB suit a single-host prototype; multiple application instances would need shared object storage, a registry metadata store, and authorization boundaries.

## 8. API reference

All paths below include the `/api/v1` prefix. Use `multipart/form-data` for file uploads; FastAPI validates missing form fields. The app exposes `/docs` for generated Swagger UI. **No general authentication is implemented on the non-conversation routes in the reviewed code.**

| Method | Endpoint | Request | Success | Notable errors |
|---|---|---|---|---|
| GET | `/api/v1/health` | None | `{"status":"healthy","service":"DataCrew AI","version":"0.1.0"}` | Global 500 if unexpected |
| GET | `/api/v1/ready` | None | `{"status":"ready"}` | Static response; no dependency probes |
| POST | `/api/v1/datasets/profile` | `file` | `filename`, `rows`, `columns`, `note` | 413, 422 |
| POST | `/api/v1/agent-analysis/run` | `file`, `question` | `tasks`, `discovery`, `quality`, `trace`, `status` | 413, 422, 503 |
| POST | `/api/v1/agent-analysis/query` | `file`, `question` | `plan`, `result`, `validation`, `trace` | 413, 422, 503 |
| POST | `/api/v1/agent-analysis/unified` | `file`, `question` | `plan`, worker results, `validation`, `trace`, `status` | 413, 422, 503 |
| POST | `/api/v1/agent-analysis/conversations/start` | `file`, `question`; `X-Datacrew-Dev-Token` | `session_id`, `dataset_id`, result | 403, 413, 422, 503 |
| POST | `/api/v1/agent-analysis/conversations/follow-up` | `session_id`, `question`; dev token | `session_id`, `dataset_id`, result | 403, 404, 422, 503 |

Conversation routes exist **only** if `DATACREW_ENABLE_CONVERSATIONS=1` when the application module is imported. Both require `DATACREW_DEV_API_TOKEN` of at least 24 characters and compare the request header with `hmac.compare_digest`. This is not production multi-tenant authentication.

### Unified endpoint: request and response

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/agent-analysis/unified \
  -F 'file=@sample_data/sales.csv' \
  -F 'question=Calculate total revenue'
```

`sample_data/sales.csv` is an **example path**: use a CSV that exists in your checkout. The response shape below is from the supplied live run (values are dataset-specific):

```json
{
  "question": "Calculate total revenue",
  "plan": {
    "tasks": ["sql_analyst"],
    "sql": {"operation": "sum", "column": "revenue", "group_by": null, "filters": []},
    "statistics": null,
    "visualization": null
  },
  "discovery": null,
  "quality": null,
  "sql": {"operation": "sum", "column": "revenue", "group_by": null,
          "rows": [{"result": 145000.0}], "row_count": 1},
  "statistics": null,
  "visualization": null,
  "validation": {"status": "verified"},
  "insights": null,
  "trace": ["supervisor", "sql_analyst", "validator"],
  "status": "completed"
}
```

**Why the distinction between `/run` and `/unified` matters:** `/run` invokes `agents/workflow.py`, whose task vocabulary is only `discovery` and `quality`. `/unified` invokes `run_unified()`, whose plan is nested under `plan.tasks`. Calling `/run` for total revenue is the wrong contract; expecting top-level `tasks` from `/unified` is also wrong.

### Other examples

```bash
# Dataset profile
curl -sS -X POST http://127.0.0.1:8000/api/v1/datasets/profile \
  -F 'file=@sample_data/sales.csv'

# SQL-only endpoint
curl -sS -X POST http://127.0.0.1:8000/api/v1/agent-analysis/query \
  -F 'file=@sample_data/sales.csv' \
  -F 'question=Calculate total revenue'

# Health and readiness
curl -i http://127.0.0.1:8000/api/v1/health
curl -i http://127.0.0.1:8000/api/v1/ready
```

### Development conversation request

```bash
# Only after enabling the conversation routes and configuring PostgreSQL:
curl -sS -X POST http://127.0.0.1:8000/api/v1/agent-analysis/conversations/start \
  -H "X-Datacrew-Dev-Token: $DATACREW_DEV_API_TOKEN" \
  -F 'file=@sample_data/sales.csv' \
  -F 'question=Calculate total revenue'
```

The token must be supplied locally and **never** committed. The follow-up request uses the returned `session_id` as a form field and the same header. Do not enable these routes on a public multi-user deployment without real authentication and ownership checks.

## 9. Design decisions and trade-offs

| Decision (implemented) | Why it fits | Alternative and trade-off |
|---|---|---|
| LangGraph explicit state machine | Makes worker order, validation, and checkpoint/resume visible | A single sequential function is simpler but less expressive for branching/recovery. |
| LLM plans, deterministic tools execute | Keeps numeric computation out of free-form LLM text | Free-form text-to-SQL is more flexible but raises safety and correctness risks. |
| Pydantic plan contracts | Rejects malformed plans early | Plain dictionaries are flexible but weaker at runtime validation. |
| DuckDB over pandas DataFrames | Efficient SQL aggregates without a separate analytics server | PostgreSQL could centralize storage but introduces data-loading and operational complexity. |
| Local DatasetRegistry with UUID IDs | Avoids DataFrame checkpoint serialization | Shared object storage is required for distributed deployment. |
| pandas independent validator | Detects mismatches with SQL results | Duplicates computation and can share semantic mistakes with the plan. |
| Strict equality filters | Narrow, testable SQL surface | Rich predicates and joins are useful but increase validation complexity. |
| Groq structured output + targeted fallback | Recovers a specific provider tool-call failure | Extra model call consumes tokens; fallback is not guaranteed to succeed. |
| Opt-in conversation API | Keeps experimental persistence/auth out of default route | Production use needs user identity, tenant ownership, and lifecycle controls. |
| Mostly offline pytest suite | Fast, deterministic, no model quota | Does not measure live LLM accuracy or uptime. |

**Inferred motivation, not a source-code claim:** The evolution from legacy `/run` to SQL-only `/query` to unified `/unified` suggests incremental development and backward compatibility. The code proves the routes coexist; it does not prove the original author's complete decision history.

## 10. Setup and execution

### Prerequisites

- Python **3.12 or newer** (reviewed project requires `>=3.12`).
- `uv` available on PATH.
- A Git checkout of this repository.
- A Groq API key **only for live LLM requests**. The reviewed source uses `ChatGroq`; the standard environment variable expected by its SDK is `GROQ_API_KEY`. This variable is supplied externally, not defined by `Settings` in `core/config.py`.
- PostgreSQL **only** for optional conversation and durable checkpoint demos.

### Clone and install

```bash
git clone <YOUR_REPOSITORY_URL>
cd datacrew-ai
uv sync --frozen
```

`<YOUR_REPOSITORY_URL>` must be replaced with the real URL. The manifest confirms a `uv.lock` file exists; the lockfile contents were not provided in the dump. If working without a lockfile, use `uv sync` rather than `--frozen`.

### Environment configuration

`core/config.py` reads `.env` for `app_name`, `app_version`, `environment`, `debug`, and `log_level`. The following are **actual variables used by other modules**:

| Variable | Where used | Required? |
|---|---|---|
| `GROQ_API_KEY` | LangChain Groq client integration | For live Groq requests; provide externally |
| `DATACREW_OBSERVABILITY` | `agent_observability.py`, `llm_usage.py`, resilience logs | Optional, default disabled |
| `DATACREW_ENABLE_CONVERSATIONS` | `main.py` | Optional; `1` registers conversation routes |
| `DATACREW_DEV_API_TOKEN` | `api/conversations.py` | Required for conversation requests; minimum 24 chars |
| `DATABASE_URL` | `api/conversations.py` | Required for conversations unless `.env.checkpoint` supplies it |
| `LANGGRAPH_STRICT_MSGPACK` | PostgreSQL checkpoint demo scripts | Set by demos; not a general API requirement |

**Example local setup** (do not commit credentials):

```bash
# In a local shell, supply your own Groq key without printing it:
export GROQ_API_KEY='<YOUR_GROQ_API_KEY>'
export DATACREW_OBSERVABILITY=1
```

`.gitignore` excludes `.env`, `.env.*`, and `.datacrew/`. Do not put real tokens into the README, source, screenshots, or commits. The `.env.checkpoint` file is generated by a helper and should remain local.

### Start the API

```bash
uv run uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` or check `http://127.0.0.1:8000/api/v1/health`. Codespaces may forward port 8000 for browser access. The API is a backend service; the reviewed repository has **no React frontend yet**.

### Local testing

```bash
uv run pytest backend/tests -q
uv run pytest backend/tests/test_m1453_unified_api_errors.py -v
uv run python -m scripts.expanded_agent_eval --offset 0 --limit 40
```

The default expanded evaluation is an **offline oracle**. For a bounded **live** model batch (consumes provider quota):

```bash
uv run python -m scripts.expanded_agent_eval --live --offset 0 --limit 5
```

### PostgreSQL development demos

The reviewed scripts expect a PostgreSQL database named `datacrew`, local user `datacrew`, and credentials configured via `.env.checkpoint`. The code does **not** provide a complete Docker Compose or PostgreSQL provisioning file in the reviewed dump. Create the database/user yourself with appropriate local privileges, then:

```bash
uv run python scripts/create_checkpoint_env.py
uv run python -m scripts.unified_postgres_demo
uv run python -m scripts.unified_recovery_demo
uv run python -m scripts.unified_sql_postgres_demo
```

`create_checkpoint_env.py` writes a random password and `DATABASE_URL` with mode `0600`; it does **not** itself create the PostgreSQL role or database or set that role's password. Align your local PostgreSQL credentials with the generated file before running demos. The optional conversation API also needs `DATACREW_ENABLE_CONVERSATIONS=1` at server startup and `DATACREW_DEV_API_TOKEN` in the server environment.

### Development versus production

For local development, the command above is sufficient. **No verified production deployment configuration is included in the reviewed code**. Do not interpret `uvicorn --host 0.0.0.0` alone as a production-ready deployment. Before public exposure, add authentication, tenant isolation, upload/LLM rate limits, storage lifecycle, TLS/reverse proxy, operational secrets management, and deployment health checks.

### Common setup problems

| Symptom | Likely cause | Check |
|---|---|---|
| `URLError` from API smoke script | Uvicorn not running or wrong port | `curl -i http://127.0.0.1:8000/docs` |
| `tasks: ["discovery"]` for revenue request | Called legacy `/run` endpoint | Use `/agent-analysis/unified` |
| Unified smoke says `tasks=null` | Read top-level `tasks` instead of `plan.tasks` | Update response parser |
| Groq authentication failure | Missing/invalid `GROQ_API_KEY` | Check local environment; never print key |
| `PlannerUnavailable` | Provider/tool-output failure or exhausted transient retries | Enable sanitized observability; inspect error class/code |
| Conversation routes return 404 | Opt-in flag disabled when server imported | Set `DATACREW_ENABLE_CONVERSATIONS=1`, restart |
| Conversation requests return 403 | Missing/invalid dev token | Supply `X-Datacrew-Dev-Token` and configured token |
| Database URL error | PostgreSQL not configured | Set `DATABASE_URL` or local `.env.checkpoint` |
| Dataset checksum mismatch | Local persisted bytes changed | Re-upload; investigate filesystem integrity |

## 11. Testing and code quality

### Implemented test strategy

The reviewed suite uses `pytest`, `fastapi.testclient.TestClient`, fixtures, `monkeypatch`, injected fake planners, and `InMemorySaver`. Important coverage includes:

- **Unit:** ingestion, SQL identifier handling, aggregations, statistics, visualization, memory validation, token metadata extraction, retry classification.
- **Graph integration:** Supervisor routing, worker ordering, SQL → Validator, Insights ordering, filters/grouping, checkpoint serialization, pause/resume.
- **API integration (offline):** endpoint status codes, multipart inputs, sanitized error bodies, stubbed planner/worker calls.
- **Live manual smoke:** unified endpoint with real Groq; supplied results showed 3/3 smoke scenarios passing and correct values for a four-row fixture.
- **Planning evaluation:** 40 curated cases: 32 SQL-plan-scored and 8 routing-only; a narrowly accepted `statistics.mean` alternative for unfiltered average revenue.

### Commands and interpretation

```bash
uv run pytest backend/tests -q
uv run pytest backend/tests/test_structured_fallback.py -v
uv run pytest backend/tests/test_unified_recovery.py -v
uv run python -m scripts.expanded_agent_eval
```

The latest supplied local result was **119 passed in 2.55 seconds**. This is a **test count**, not code-coverage percentage. The 40/40 offline oracle benchmark validates benchmark wiring against known answers; it is **not** a 100% live model accuracy claim. Live Groq evaluations must be reported with date, batch scope, failures, and model/provider details.

### CI

`.github/workflows/backend-tests.yml` triggers on `push` and `pull_request`, uses Python 3.12 and `astral-sh/setup-uv@v6`, and runs offline pytest. If `uv.lock` exists, it uses `uv run --frozen pytest backend/tests -q`; otherwise `uv run pytest backend/tests -q`. It does not provide Groq secrets or execute live evaluation. A remote green workflow run was **not** included in the supplied evidence.

### Quality gaps

Ruff is installed as a dev dependency but not run by the reviewed workflow. No code-coverage report, load test, browser E2E test, production penetration test, or multi-tenant authorization test was supplied. A future CI enhancement could add `uv run ruff check .`, coverage reporting, type checks, and a small set of controlled integration tests.

## 12. Performance security and scalability

### Existing protections

- **Upload size:** 10 MiB at API and parsing boundaries; row/column caps 100,000/200.
- **SQL safety:** fixed operation vocabulary, validated/quoted identifiers, parameterized equality values, max three filters, max 100 result groups.
- **Input validation:** Pydantic plan schemas, FastAPI form lengths, UUID/session checks, filename path rejection, checksum verification.
- **LLM resilience:** bounded retries and a narrowly triggered structured JSON fallback; provider errors sanitized at the planner boundary.
- **Observability:** opt-in metadata-only worker and token logs, not raw prompts or dataset rows.
- **Conversation safeguards:** development token, bounded history, dataset-session binding, explicit untrusted-history labeling.

### Risks and bottlenecks

1. **No authentication on main analysis endpoints.** A public deployment would allow unauthenticated use of LLM and CPU resources.
2. **Local registry is not tenant-aware.** Dataset IDs are validated but there are no user ownership checks, expiration, or distributed storage semantics.
3. **Repeated dataset parsing:** `load_frame()` reloads CSV/XLSX per worker, potentially costly for 100k-row datasets.
4. **In-memory computation:** pandas and DuckDB consume application memory; concurrency can multiply peak usage.
5. **Provider latency and quota:** live Groq calls can fail or become slow. `temperature=0` does not guarantee deterministic routing.
6. **Grouped filtered query fetches before group-count enforcement:** a database-side cap could avoid extra result materialization.
7. **Error logging:** HTTP errors are sanitized, but `logger.exception()` writes server-side stack traces; protect log access and avoid sensitive content in exception messages.
8. **Weak readiness probe:** `/ready` does not check PostgreSQL, Groq, storage, or other dependencies.
9. **Conversation consistency:** creating a session, running a graph, and appending turns are not one atomic transaction.
10. **Fallback is not a universal fix:** only `tool_use_failed` triggers the extra JSON call; schema or content errors can still fail.

### Suggested scaling approach (not implemented)

At 10× traffic, first instrument p50/p95 latency, request concurrency, memory, provider error rates, and dataset sizes; add rate limits and request quotas; cache parsed datasets within bounded lifetimes; use shared object storage and persistent metadata; isolate CPU-heavy jobs in workers. At 100× traffic, introduce a job queue, horizontally scalable API, per-tenant authorization, durable task status, resource quotas, and observability across services. Validate each change with load tests before claiming capacity.

## 13. Limitations and roadmap

**Current limitations, verified or directly implied by the reviewed source:**

- No implemented frontend. React/TypeScript/Vite is planned, not part of this snapshot.
- No verified public production deployment.
- Legacy and unified endpoints have different task vocabularies and response shapes.
- Main analysis API lacks production authentication, quotas, and per-user dataset ownership.
- PostgreSQL conversation endpoints are explicitly development-only and opt-in.
- Local dataset registry lacks retention and multi-instance support.
- SQL supports a constrained aggregation/filter language, not arbitrary joins or complex analytics.
- Plotly specifications are returned as JSON; a browser renderer is not yet implemented.
- Offline tests and planning benchmarks do not prove live model accuracy or prompt-injection security.
- Some demos require separately provisioned PostgreSQL.

**Prioritized future improvements:**

1. **Frontend MVP:** React + TypeScript + Vite; dataset upload, question entry, results, Plotly rendering, agent trace, and error states.
2. **API contract consolidation:** clearly mark `/run` legacy, document `/unified`, add response schemas and OpenAPI examples.
3. **Authentication and authorization:** user identities, dataset/session ownership, secure secret handling, rate limiting, and audit trails.
4. **Data lifecycle:** retention, deletion, object storage, metadata database, and cleanup of failed/incomplete workflows.
5. **Performance:** parse-once request cache, database-side group limits, asynchronous job processing for long-running tasks.
6. **Evaluation:** broader semantic scoring, held-out datasets, adversarial prompts, repeated live runs, cost/latency dashboards.
7. **Operational maturity:** real readiness probes, deployment configuration, CI lint/type/coverage gates, load tests, and alerts.

## 14. Technical interview preparation

### A. Interview-ready project explanations

#### 30-second introduction

> I built DataCrew AI, a multi-agent analytics backend that lets users upload CSV or Excel files and ask questions in natural language. A Groq-powered Supervisor selects specialized agents for SQL, statistics, data quality, visualization, or insights. The key engineering decision was to keep the LLM responsible for planning while deterministic pandas and DuckDB code performs calculations. SQL results can be independently verified, and I added error handling, observability, checkpoint-friendly dataset references, and an offline regression suite that most recently passed 119 tests.

#### Two-minute explanation

> The problem I wanted to solve was making spreadsheet analysis accessible without requiring users to write SQL or pandas code, while avoiding the risk of an LLM inventing numerical answers. I used FastAPI for multipart uploads and LangGraph to orchestrate a Supervisor and specialized workers. The Supervisor sees column names and types and produces a Pydantic-validated plan. A SQL Analyst executes only allowlisted aggregates in DuckDB, optionally with parameterized equality filters, and a Validator recomputes supported results in pandas. Other workers handle dataset structure, missing values, statistics, Plotly chart specifications, and evidence-grounded narrative insights.
>
> I store uploaded dataset bytes in a local UUID-based registry and pass dataset IDs through graph state rather than serializing DataFrames into checkpoints. I also built optional PostgreSQL-backed conversation sessions, bounded retries for transient LLM failures, a specific JSON fallback for Groq's `tool_use_failed`, and privacy-conscious logs. The most important lesson was to test agent planning, deterministic execution, and HTTP integration separately. For example, a routing test initially called a legacy endpoint and falsely suggested the Supervisor was broken. The backend is a working prototype; frontend and production hardening are next.

#### Five-minute technical walkthrough

> **1. Request boundary:** The user sends a multipart CSV/XLSX file and question to `/api/v1/agent-analysis/unified`. FastAPI validates form fields, reads only up to the 10 MiB limit plus one byte, and dispatches synchronous processing to a threadpool.
>
> **2. Data handling:** `run_unified()` parses and validates the dataset, registers original bytes under a UUID, and places only `dataset_id` and the question in graph state. This design avoids checkpointing large pandas objects. The trade-off is repeated parsing when workers load the dataset.
>
> **3. Planning:** The Supervisor constructs a schema-only prompt and calls Groq's `openai/gpt-oss-20b` through LangChain. Pydantic validates `UnifiedPlan`, which contains task names and typed arguments. The graph deduplicates tasks, inserts a Validator after SQL, and schedules Insights last.
>
> **4. Execution:** Discovery and Quality use pandas. SQL uses DuckDB with fixed operations and parameterized equality filters. Statistics uses pandas. Visualization returns Plotly JSON. Insights calls Groq with compact structured evidence rather than raw rows.
>
> **5. Verification:** The SQL Validator recomputes ungrouped or filtered/grouped results with pandas and returns `verified` or `mismatch`. This checks numerical agreement, but not whether the LLM selected the right business question.
>
> **6. Reliability:** I added bounded retry logic for 429/5xx and recognized transport failures, a one-shot JSON fallback only for `tool_use_failed`, safe token/latency logs, and a 40-case planning benchmark. I distinguish offline oracle tests from live model accuracy.
>
> **7. Persistence and tests:** Local dataset files are checksum-verified. Optional PostgreSQL stores conversation sessions and turns; LangGraph checkpoint demos show pause/resume. I use injected planners and FastAPI TestClient to run tests without consuming Groq quota. The last local suite passed 119 tests, with a separate 3/3 live unified API smoke run. For production, I would add user auth, tenant isolation, rate limits, shared storage, stronger CI gates, and a frontend.

### B. Explaining the architecture on a whiteboard

Start with **client → FastAPI → LangGraph Supervisor → typed plan → deterministic workers → Validator → JSON response**. Draw Groq outside the deterministic computation boundary. Add local dataset registry below LangGraph and optional PostgreSQL for conversations/checkpoints. State explicitly that DuckDB is an in-process analytics engine, not the PostgreSQL conversation database. Finally explain why `/run` is legacy and `/unified` is the primary multi-agent endpoint.

### C. Essential technical concepts: short interview answers

- **Agent orchestration:** LangGraph schedules named workers based on a Supervisor-generated task list; workers return partial state updates.
- **Structured output:** Pydantic constrains model response shape, but execution services still validate semantic constraints.
- **Tool safety:** The model cannot submit arbitrary SQL; it selects operations and arguments from an allowlist.
- **Validation:** Independent pandas calculations check DuckDB numerical outputs, not user-intent interpretation.
- **Checkpointing:** Persist graph state with dataset references rather than large DataFrames; use a saver and `thread_id` for resume.
- **Backoff:** Retry transient failures with bounded delay and jitter; do not retry permanent errors indiscriminately.
- **Observability:** Log event metadata and token counts without prompts or dataset content.
- **Prompt injection:** Mark conversation history untrusted and constrain how it influences planning; this reduces but does not eliminate risk.
- **Idempotency:** Re-running a graph may repeat side effects; explicit checkpoint resume skips completed nodes in tested scenarios, but the system lacks general idempotency keys for uploads.
- **CI:** Offline pytest runs on push/PR; live model evaluations are kept separate to avoid quota and flakiness.

### D. 36 project-specific interview questions and answers

**1. What problem does DataCrew AI solve?**  It translates natural-language questions about CSV/XLSX data into controlled analytics operations. The value is reducing SQL/pandas expertise required while keeping numeric execution outside the LLM.

**2. Why is it multi-agent rather than a single chatbot?**  Different workers have bounded responsibilities: Discovery, Quality, SQL, Statistics, Visualization, Insights, and Validator. LangGraph explicitly schedules them and records a trace; a chatbot-only design would mix planning, calculation, and explanation.

**3. Why LangGraph?**  It provides explicit state, conditional edges, and checkpoint/resume capabilities. The trade-off is additional orchestration complexity compared with a plain Python pipeline.

**4. What does the Supervisor actually do?**  `groq_unified_planner()` produces `UnifiedPlan`; `supervisor()` validates it, deduplicates tasks, inserts Validator after SQL, and moves Insights last. It does not itself calculate revenue.

**5. Why Pydantic?**  `UnifiedPlan`, `SQLPlan`, and related models reject invalid operation names and missing structural fields. Pydantic cannot guarantee that the selected column matches the user's intent, so service validation and evaluation remain necessary.

**6. Why not let Groq generate and execute SQL directly?**  Arbitrary generated SQL could read unexpected data or execute unsupported operations. DataCrew AI uses fixed aggregation templates, column allowlisting, and parameterized filter values.

**7. What happens for “Calculate total revenue”?**  FastAPI accepts file/question; registry stores dataset; Supervisor chooses SQL sum; DuckDB calculates; pandas Validator checks; response includes `plan`, `sql`, `validation`, and `trace`.

**8. How are multiple tasks ordered?**  The Supervisor constructs `pending` and `next_task`; an `advance` node pops tasks. SQL is followed by Validator, and Insights runs after other selected tasks.

**9. Why FastAPI?**  Typed endpoints, multipart handling, validation, and OpenAPI docs fit a Python analytics backend. FastAPI does not automatically provide authentication or background job infrastructure.

**10. Why `run_in_threadpool()`?**  The graph and data services are synchronous. Running them in a threadpool avoids directly blocking the async event loop, although it does not remove CPU/memory costs.

**11. Why DuckDB instead of PostgreSQL for analytics?**  DuckDB runs in process over pandas DataFrames without loading each upload into a persistent server database. PostgreSQL is used separately for optional durable conversation records and checkpoints.

**12. What is the difference between `COUNT(*)` and `COUNT(revenue)`?**  `COUNT(*)` counts all rows; `COUNT(revenue)` excludes null revenue entries. `run_aggregate()` selects the appropriate expression based on whether `column` is `None`.

**13. How do you prevent SQL injection?**  Only allowlisted operations are accepted, identifiers must match actual columns and are quoted, and equality values use `?` parameters. The tests include an injection-like value that remains data, not SQL syntax.

**14. Why is the SQL Validator separate?**  It recomputes supported results in pandas and detects mismatches in DuckDB output or result handling. It is not a proof that the LLM understood the question correctly.

**15. How are grouped aggregates validated?**  The unified path uses `validate_filtered_aggregate()` to group/filter in pandas, compare group keys, and check values. The older SQL-only graph explicitly labels grouped validation `not_verified`.

**16. What limits exist on uploads?**  Normal API uploads are 10 MiB, with 100k-row and 200-column parsing limits. The registry has a separate 20 MiB storage limit; these are distinct boundaries.

**17. Why use UUID dataset IDs?**  They decouple external file names from stored paths and make graph state small. A UUID alone is not authorization; production access must check ownership.

**18. Why SHA-256 checksums?**  The registry stores a hash of uploaded bytes and verifies it on read, detecting unexpected changes. A checksum is not encryption or a substitute for access control.

**19. What is persisted in graph state?**  In normal persisted runs, the question, dataset ID, plan, task queue, results, and trace can be checkpointed. The full DataFrame is not stored; offline tests explicitly assert this.

**20. How does pause/resume work?**  LangGraph uses a checkpointer and `thread_id`. Tests pause before Quality and resume with `invoke(None, config=...)`, showing Discovery and the Supervisor are not rerun.

**21. Is PostgreSQL required for every API call?**  No. The standard unified upload endpoint uses local registry and in-memory computation. PostgreSQL is for opt-in conversation storage and checkpoint demos.

**22. What database tables are present?**  `datacrew_conversation_sessions` and `datacrew_conversation_turns`. They are logically linked by `session_id`, but the reviewed DDL declares no foreign key.

**23. How is conversation history bounded?**  Retrieval defaults to 10 turns and 6,000 characters, with limits enforced by `ConversationContext` and `format_context`. This constrains prompt size and historical context.

**24. How is prompt injection addressed?**  The code labels history untrusted and instructs the model to ignore instructions within it. This is defense in depth; no security proof or adversarial coverage claim is made.

**25. What authentication is implemented?**  Optional conversation routes require a shared development token checked with `hmac.compare_digest`. Main analysis routes lack general user authentication; production needs identity and ownership checks.

**26. How are LLM rate limits handled?**  `invoke_with_resilience()` retries known transient statuses including 429, with bounded backoff and at most two attempts by default. Other errors are sanitized rather than retried blindly.

**27. What is `tool_use_failed`?**  It is the provider error code observed when structured/tool-call generation failed. The fallback makes one plain JSON request and validates it against the same Pydantic schema; it is not a universal retry.

**28. Why track token usage?**  `llm_usage.py` reads actual provider metadata and logs token counts plus latency when observability is enabled. Missing counts remain null rather than invented.

**29. What is the 40-case benchmark measuring?**  It checks task routing and structured SQL plan fields for curated synthetic questions. There are 32 SQL-plan cases and 8 routing-only cases; it is not end-to-end execution accuracy.

**30. Why accept `statistics.mean` for one average question?**  For an unfiltered average of `revenue`, the Statistics Agent's mean is a narrowly defined semantic alternative to SQL AVG. The evaluator does not silently accept arbitrary task substitutions.

**31. What does 119 passing tests prove?**  It demonstrates the reviewed local regression suite passed at that checkpoint. It does not imply 100% coverage, production readiness, or a specific live Groq success rate.

**32. How is visualization implemented?**  `build_chart()` constructs validated Plotly Express figures and returns Plotly JSON with provenance. A browser UI has not yet been implemented.

**33. How do you handle unexpected API failures?**  Endpoint code logs the exception server-side and returns a generic 503 message. The global app handler returns a generic 500 for otherwise unhandled exceptions.

**34. How would you handle 10× traffic?**  Measure bottlenecks first, then add rate limiting, parsed-data caching, background jobs, provider quotas, and shared storage. Current repeated parsing and synchronous model calls are likely pressure points.

**35. How would you handle 100× traffic?**  Separate API from worker execution, use durable job queues, shared object storage, tenant-scoped metadata, horizontally scalable workers, and distributed monitoring. These are future designs, not current capabilities.

**36. What would you rebuild differently?**  Consolidate legacy endpoint contracts, extract worker modules, add explicit response models and auth boundaries, improve data lifecycle management, and integrate frontend and CI quality gates earlier. Keep the core separation of LLM planning and deterministic execution.

### E. Challenging follow-up questions

**If the Validator says `verified`, can you trust the answer?**  You can trust that two implementations agree on the **selected plan** within their numerical tolerances. You cannot conclude that the plan answered the intended business question or that source data is correct. I would add semantic plan evaluation and user-visible plan explanations.

**Could `temperature=0` make Groq deterministic?**  It reduces sampling randomness but provider behavior, model revisions, tool-call formatting, and transient errors can still vary. This is why I keep offline deterministic tests separate from live evaluation.

**What happens if a dataset disappears after a checkpoint?**  `load_frame()` uses the dataset ID and registry. Missing files raise `FileNotFoundError`; checksum changes raise `DatasetRegistryError`. Tests verify failure rather than silently using stale or unrelated data.

**What happens if the Insights call fails after SQL succeeds?**  The reviewed unified graph does not provide a general partial-success response contract; an exception can fail the overall request. A future design could persist partial results and mark individual worker statuses.

**Why not store all rows in PostgreSQL?**  This prototype optimizes for quick analysis of uploaded spreadsheets and avoids schema migration per dataset. At scale, shared object storage or a managed analytical store may be more appropriate; PostgreSQL remains suitable for session metadata.

**What is the biggest security concern?**  The main analysis endpoints lack authentication and quotas. A publicly exposed endpoint could consume model quota and compute resources. I'd implement identity, ownership, rate limits, file scanning/validation, and storage retention before deployment.

**Where could numerical verification itself be wrong?**  pandas and DuckDB may differ in null handling, dtype coercion, floating-point behavior, or grouping semantics. The code uses tolerances and explicit null handling, but I would add property-based tests across diverse data types.

**How would you know the LLM is improving?**  Use a versioned held-out benchmark, repeated live runs, per-field plan scores, semantic alternatives with explicit rules, provider failure rates, latency, token counts, and end-to-end numeric tests. Never call offline oracle pass rate model accuracy.

### F. Code-level interview prompts

| Function / class | What to explain at the whiteboard |
|---|---|
| `groq_unified_planner` | Schema-only prompt, ChatGroq options, Pydantic structured plan, why model rows are not sent. |
| `build_unified_graph` | Typed state, Supervisor, worker nodes, `pending`, `advance`, conditional edges, Validator/Insights ordering. |
| `run_unified` | Validate, register, invoke graph by dataset ID, assemble JSON result. |
| `DatasetRegistry.register/read` | UUID, safe filename, exclusive writes, SHA-256 integrity, local-storage limits. |
| `run_aggregate` | Operation allowlist, identifier quoting, in-memory DuckDB, result schema. |
| `filtered_aggregate` | Equality-filter validation, parameter binding, `IS NULL`, group cap. |
| `validate_filtered_aggregate` | Independent pandas filtering/grouping and tolerance-based comparison. |
| `invoke_with_resilience` | Retry classification, bounded attempts, backoff/jitter, sanitized exceptions. |
| `invoke_structured_with_fallback` | Exact trigger `tool_use_failed`, JSON parsing, schema validation, one fallback call. |
| `ConversationContext.retrieve` | Session binding, recent-turn and character budgets, untrusted history. |
| `observe_agent` | Decorator preserving worker behavior and avoiding sensitive state logs. |
| `test_unified_recovery` | Checkpointer, `thread_id`, interrupt, resume without rerunning completed nodes. |

## 15. Glossary

| Term | Beginner-friendly meaning in DataCrew AI |
|---|---|
| **Agent** | A specialized worker function or LLM-assisted component with a defined task. |
| **Supervisor** | The planner that decides which workers should run. |
| **LangGraph** | A framework for connecting stateful worker nodes and routing between them. |
| **Node** | One step in the graph, such as SQL Analyst or Validator. |
| **State** | Shared information passed through the graph: question, dataset ID, plan, results, trace. |
| **Checkpoint** | Saved graph state used to inspect or resume a workflow. |
| **Thread ID** | Identifier LangGraph uses to find a particular checkpointed execution. |
| **LLM** | Large language model; here Groq-hosted `openai/gpt-oss-20b` plans and summarizes. |
| **Structured output** | A model response constrained to a typed JSON-like schema. |
| **Pydantic** | Python library for runtime data validation and typed models. |
| **FastAPI** | Python framework exposing HTTP endpoints and validation. |
| **Multipart upload** | HTTP request format carrying file bytes and form fields together. |
| **HTTP 413** | Request payload too large. |
| **HTTP 422** | Request or analytical input cannot be processed as valid. |
| **HTTP 503** | Service unavailable; here a sanitized workflow failure response. |
| **DataFrame** | pandas table-like structure with rows and columns. |
| **DuckDB** | Embedded analytical SQL engine used over DataFrames. |
| **PostgreSQL** | Durable relational database used for optional conversation and checkpoint features. |
| **SQL aggregation** | COUNT/SUM/AVG/MIN/MAX computation over rows. |
| **Parameterized query** | SQL with values bound separately, e.g. `WHERE region = ?`. |
| **SQL injection** | Malicious input that changes the intended SQL statement; mitigated here through fixed templates and bound values. |
| **Validator** | Worker that recomputes supported SQL results independently with pandas. |
| **UUID** | Unique identifier used for datasets and conversation sessions. |
| **SHA-256** | Hash algorithm used to detect changes in persisted dataset bytes. |
| **IQR** | Interquartile range, `Q3 - Q1`; used to count statistical outliers. |
| **Plotly JSON** | Serializable chart specification a future frontend can render. |
| **Retry/backoff** | Reattempting temporary failures after bounded delays. |
| **Jitter** | Small random delay added to reduce synchronized retries. |
| **Rate limit / 429** | Provider signal that too many requests were made. |
| **Observability** | Logging useful metadata about timing, status, errors, and token usage. |
| **Token usage** | Provider-reported input/output model token counts. |
| **Prompt injection** | Instructions hidden in untrusted data trying to override intended behavior. |
| **CI** | Continuous integration: automated tests on code changes. |
| **Fixture** | Known sample data used to make a test repeatable. |
| **Monkeypatch** | pytest mechanism replacing functions/environment temporarily during a test. |
| **Dependency injection** | Passing a planner or registry into a function so it can be replaced in tests. |
| **Idempotency** | A repeated operation has no additional unintended effect; not generally guaranteed for all uploads here. |

## 16. Errors encountered and lessons learned

These incidents are drawn from the supplied development history and test outputs, not invented production outages.

| Incident | Evidence and cause established | Fix / response | Interview lesson |
|---|---|---|---|
| **Groq structured-output `tool_use_failed`** | Live count-revenue planning returned HTTP 400 with provider code `tool_use_failed`; exact provider-internal cause was not established. | Added sanitized provider-code classification and a single plain-JSON fallback validated by Pydantic. | Distinguish permanent tool-call failure from transient rate limiting; don't blindly retry 400. |
| **Average-revenue benchmark false negative** | Groq selected `statistics.mean(revenue)` rather than expected SQL `avg(revenue)`. | Accepted only that narrowly defined semantic alternative; kept SQL-plan correctness as not applicable. | Evaluation should recognize valid alternative paths without hiding genuine mistakes. |
| **Provider failure counted as planning failure** | Benchmark initially conflated LLM request failure with an incorrect plan. | Added `provider_failures`, `planning_failures`, and safe `error_type` classification. | Separate infrastructure reliability from model decision quality. |
| **API smoke `URLError`** | Three requests failed to connect; later `/docs` returned HTTP 200 after server availability was checked. | Started/verified Uvicorn and retried. | Check transport before debugging agents. |
| **Wrong endpoint tested** | `/agent-analysis/run` selected only Discovery/Quality for revenue questions. Source shows it invokes legacy `workflow.py`. | Switched tests to `/agent-analysis/unified`. | Understand endpoint contracts and migration history before changing model prompts. |
| **Unified smoke falsely reported 0/3** | Test script expected top-level `tasks`; unified response nests them under `plan.tasks`. | Updated parser and added numeric/validation assertions. | A broken test harness can misdiagnose a working system. |
| **End-to-end numeric verification** | Updated smoke returned 3/3: discovery, sum 60, nonmissing count 3 on a four-row fixture. | Asserted actual values and Validator status, not merely HTTP 200. | Successful HTTP status is not proof of correct analytics. |
| **Failure-recovery test gap** | Previously no dedicated seven-case unified API error-contract suite. | Added deterministic tests for 422/413/503 and successful pass-through; local suite reached 119 passing. | Test expected failures and safe error bodies as first-class behavior. |
| **Untracked project files before CI** | Git status showed numerous new services/tests not yet tracked. | Recommended explicit staging and review before push. | CI only tests what is committed to the remote repository. |
| **Potential misleading CI success claim** | Workflow file was installed, but remote Actions result was not provided. | Documented CI as configured, not remotely verified. | State precisely what evidence supports each reliability claim. |

### Retrospective: what would I improve in the development process?

1. Define API response contracts before writing smoke tests; keep legacy and unified routes clearly labeled.
2. Version evaluation cases and separate routing, plan-field, execution, and provider-availability metrics.
3. Add integration assertions for numeric values and traces early, not just 200 responses.
4. Build resilience only for observed failure classes, with strict validation and controlled token cost.
5. Commit milestone source/tests together before expecting CI to reproduce local results.
6. Record architecture decisions and setup steps continuously to make documentation and interview preparation easier.


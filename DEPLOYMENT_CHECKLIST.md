# DataCrew AI deployment readiness checklist

This project is an evolving portfolio prototype. A passing build is not a production deployment.

## Continuous integration

- Frontend Quality runs `npm ci`, `npm test`, and `npm run build` on push and pull requests.
- The existing Backend Tests workflow runs offline pytest.
- Check the Actions tab for actual remote results before marking CI verified.

## Before hosting

1. Choose a backend host that supports a persistent Python FastAPI process and your workload limits.
2. Store `GROQ_API_KEY` in the backend host's secret manager. Never put it in a `VITE_*` variable or frontend source.
3. The frontend currently calls same-origin `/api/v1/agent-analysis/unified`. Deploy behind a reverse proxy routing `/api/` to FastAPI, or deliberately configure and test a secure alternative. A static-only frontend host without a proxy will not make the API work.
4. Also route the backend health endpoint used by the frontend; inspect the actual health path before configuring the proxy.
5. Configure HTTPS, upload size limits (10 MiB application cap), request timeouts, and allowed origins.
6. Decide how to handle uploaded data, retention, logs, and user access before sharing a public endpoint. The current local dataset registry and optional checkpointing are not multi-tenant isolation.
7. Run a deployed smoke test: upload a small CSV, calculate total revenue, verify the reported validation state, and render a chart.
8. Review large Plotly async chunk and free-tier compute/model limits. Lazy loading reduces initial JS but not total Plotly transfer.

## Suggested deployment topology

Browser -> HTTPS reverse proxy -> static Vite build (/) and FastAPI (/api/)

Do not expose Groq secrets to the browser. Do not mark production-ready without security, persistence, and reliability review.

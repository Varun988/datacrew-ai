# Milestone 15.4.2: Production configuration

This checkpoint supplies **templates and preflight validation**, not a live deployment.

## Intended topology

Browser -> HTTPS reverse proxy -> Vite static build (`/`) + FastAPI (`/api/`).

The frontend uses relative API paths:
- `POST /api/v1/agent-analysis/unified`
- `GET /api/v1/health`

Keeping both paths on the same origin avoids embedding a backend URL or model key in browser code.

## Environment and secrets

- Configure `GROQ_API_KEY` in the backend host's secret manager, not in Vite variables or committed `.env` files.
- The `.env.example` is a **template** and contains no credentials.
- Do not assume optional PostgreSQL checkpointing is ready for public multi-user use.
- Review backend-specific settings and whether its startup requires Groq at boot.

## Deployment order

1. Run `python scripts/check_datacrew_deploy_config.py` from the repository root.
2. Run `cd frontend && npm test && npm run build`.
3. Run offline backend tests: `uv run pytest backend/tests -q`.
4. Verify `GET /api/v1/health` and `POST /api/v1/agent-analysis/unified` locally.
5. Configure a host with Python, FastAPI, persistent process supervision, and secure server-side secrets.
6. Serve `frontend/dist` behind HTTPS and proxy `/api/` to the FastAPI service.
7. Check upload cap, timeout, logs, retention, rate limiting, authentication requirements, and Groq free-tier limits.
8. Test live upload and analysis from the public URL before advertising it.

## Important limitations

- The Nginx example listens on HTTP port 8080 **for demonstration only**. A real deployment must terminate TLS and set a real hostname.
- Uploaded data and local dataset registry may not persist on ephemeral hosts.
- Never put `GROQ_API_KEY` in `VITE_*` variables: Vite exposes those in browser bundles.
- The preflight script does not prove production security or verify cloud provider configuration.

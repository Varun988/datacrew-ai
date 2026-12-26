# M15.5.5 Full-stack deployment smoke test

Run this against a local Docker container first, then Render. Default mode
makes no Groq calls and checks:
- React homepage is served
- `/api/v1/health` is healthy
- `X-Request-ID` header is present
- Unsupported upload content type returns HTTP 415

```bash
# terminal A
docker build -f Dockerfile.fullstack -t datacrew-fullstack:local .
docker run --rm -p 127.0.0.1:8001:8000 datacrew-fullstack:local

# terminal B, from repo root
uv run python scripts/smoke_datacrew_fullstack.py --base-url http://127.0.0.1:8001
```

Optional real analysis (one Groq request, requires backend GROQ_API_KEY):

```bash
uv run python scripts/smoke_datacrew_fullstack.py --base-url http://127.0.0.1:8001 --live-analysis
```

After deployment, run **default mode** against
`https://datacrew-ai.onrender.com`. Do not run the optional live test repeatedly
on the public free-tier service. The live test assumes the existing
`sample_data/sales.csv` has total revenue 145000. A nonzero exit code indicates
failure; 0 means all selected checks passed.

This is a smoke test, not a complete integration/security suite. It does not
verify 429/503 under load, agent handoffs beyond the example response, or
persistent state across Render restarts.

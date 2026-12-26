# Backend container checkpoint 15.4.3a

This is **container packaging**, not a public deployment or security certification.

## Prerequisites

- Docker available in Codespaces (`docker version`).
- `uv.lock` committed and up to date.
- The runtime dependency set includes `uvicorn`; verify during build.

## Local build and health smoke

```bash
docker build -f Dockerfile.backend -t datacrew-backend:local .
docker run --rm -p 127.0.0.1:8000:8000 datacrew-backend:local
```

In another terminal:

```bash
python scripts/smoke_datacrew_backend_http.py http://127.0.0.1:8000
```

The health route should respond without requiring a Groq model call. A real analysis needs a backend-only `GROQ_API_KEY` secret. Do not paste keys into shell history or commit them.

## Hosting considerations

- Use a platform that runs a Python container and supports runtime secrets.
- Configure HTTPS and proxy `/api/` to this container.
- Keep model credentials on the backend only.
- The `.datacrew/datasets` directory is **ephemeral** unless a persistent volume is mounted. A single worker and local filesystem are not multi-user isolation.
- The image runs one Uvicorn process, no background queue or durable storage.
- Public exposure requires authentication or deliberate access controls, rate limiting, upload retention policy, and monitoring.
- If your host changes `PORT`, adjust the command or platform container port configuration. This example binds port 8000.

## Troubleshooting

- If `uv sync` fails, check `uv.lock` and native Python dependencies; do not bypass the lockfile silently.
- If health returns 404, verify `backend/app/main.py` and the current health router path.
- If health works but analysis fails, check backend-only Groq secret and provider limits.

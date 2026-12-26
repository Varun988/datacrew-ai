# DataCrew AI: single-origin Render deployment

This is a portfolio demonstration setup, not production-grade multi-tenant hosting.

## Why a single service?

The Vite frontend calls relative `/api/v1/` endpoints. Serving static React files
from the same FastAPI service avoids browser CORS and cross-origin credential issues.
It also avoids paying for another service. The backend API is unchanged.

## Test in Codespaces first

```bash
docker build -f Dockerfile.fullstack -t datacrew-fullstack:local .
docker run --rm -p 127.0.0.1:8000:8000 datacrew-fullstack:local
```

Open `http://127.0.0.1:8000/` and `http://127.0.0.1:8000/api/v1/health`.
Verify Home, About, Features, Architecture and Workspace. Then test a small
non-sensitive CSV using the existing Groq key only in the backend environment.

## Render update (after local verification)

1. In your existing Render Web Service, open Settings > Build & Deploy.
2. Change **Dockerfile Path** to `./Dockerfile.fullstack`.
3. Keep repository root directory blank, runtime Docker, and port 8000.
4. Keep `GROQ_API_KEY` in Render Environment, never in Vite variables.
5. Push the files to GitHub and deploy the new commit.
6. Visit the existing Render URL root `/` for the React site and `/api/v1/health` for the API.

## Security and limits

- The existing public analysis API remains unauthenticated. Do not invite
  unrestricted public uploads until you add authentication, rate limiting,
  quotas, and a retention policy for uploaded data.
- The Render Free plan sleeps and uses ephemeral filesystem storage.
- A combined service increases image build work and may exceed 512 MB RAM during
  real analysis. Monitor runtime memory and test representative queries.
- A successful health check does not prove Groq analytics are working.

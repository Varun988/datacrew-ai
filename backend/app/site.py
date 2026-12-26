"""Serve the built frontend and existing FastAPI routes from one ASGI app.

Only used by Dockerfile.fullstack. API routes are registered before the static
mount; the frontend uses hash routes so no server-side SPA path fallback needed.
"""
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from backend.app.main import app

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend_dist"
if not (FRONTEND_DIST / "index.html").is_file():
    raise RuntimeError("frontend_dist/index.html missing; use Dockerfile.fullstack")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")

# DataCrew M15.5.1 guard
from backend.app.analysis_guard import AnalysisRateGuard
app.add_middleware(AnalysisRateGuard)

# DataCrew M15.5.2 upload guard
from backend.app.upload_guard import UploadGuard
app.add_middleware(UploadGuard)

# DataCrew M15.5.3 request observability
from backend.app.request_observability import RequestObservability
app.add_middleware(RequestObservability)

# DataCrew M15.5.4 overload guard
from backend.app.analysis_concurrency_guard import AnalysisConcurrencyGuard
app.add_middleware(AnalysisConcurrencyGuard)

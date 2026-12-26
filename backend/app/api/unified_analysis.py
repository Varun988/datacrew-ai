"""Single API endpoint for a dynamically delegated multi-agent analysis."""
import logging
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from backend.app.agents.unified_workflow import run_unified
from backend.app.services.ingestion import DatasetError, MAX_BYTES
from backend.app.services.analytics import AnalyticsError
from backend.app.services.groq_reliability import AdvancedSQLPlannerError
from backend.app.services.advanced_sql_hardening import AdvancedSQLResultError

router = APIRouter(prefix="/agent-analysis", tags=["Agents"])
logger = logging.getLogger(__name__)

@router.post("/unified")
async def unified_analysis(file: UploadFile = File(...),
                           question: str = Form(..., min_length=3, max_length=1000)):
    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 10 MiB")
    try:
        return await run_in_threadpool(run_unified, question, file.filename or "", data)
    except (AdvancedSQLPlannerError, AdvancedSQLResultError):
        # Let the dedicated FastAPI exception handlers sanitize these failures.
        raise
    except (DatasetError, AnalyticsError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unified workflow failed")
        raise HTTPException(status_code=503, detail="Agent workflow unavailable") from exc

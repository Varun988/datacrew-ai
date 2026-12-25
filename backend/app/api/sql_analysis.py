"""Bounded upload API for SQL analysis agents."""
import logging
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from backend.app.agents.sql_workflow import analyze_sql
from backend.app.services.ingestion import DatasetError, MAX_BYTES
from backend.app.services.analytics import AnalyticsError

router = APIRouter(prefix="/agent-analysis", tags=["Agents"])
logger = logging.getLogger(__name__)

@router.post("/query")
async def query_dataset(file: UploadFile = File(...), question: str = Form(..., min_length=3, max_length=1000)):
    try:
        content = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 10 MiB")
    try:
        return await run_in_threadpool(analyze_sql, question, file.filename or "", content)
    except (DatasetError, AnalyticsError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("SQL agent workflow failed")
        raise HTTPException(status_code=503, detail="Agent workflow unavailable") from exc

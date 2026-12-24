"""Upload a dataset and execute the first multi-agent analysis workflow."""
import logging
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from backend.app.agents.workflow import analyze
from backend.app.services.ingestion import DatasetError, MAX_BYTES, profile_dataset

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent-analysis", tags=["Agents"])

@router.post("/run")
async def run_agent_analysis(
    file: UploadFile = File(...),
    question: str = Form(..., min_length=3, max_length=1000),
) -> dict:
    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Dataset exceeds 10 MiB")
    try:
        profile = await run_in_threadpool(profile_dataset, file.filename or "", data)
    except DatasetError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    try:
        result = await run_in_threadpool(analyze, question, profile)
    except Exception as exc:
        logger.exception("Agent workflow failed")
        raise HTTPException(status_code=503, detail="Agent workflow unavailable") from exc
    return {
        "question": question,
        "dataset_profile": profile,
        "tasks": result.get("tasks", []),
        "discovery": result.get("discovery"),
        "quality": result.get("quality"),
        "trace": result.get("trace", []),
        "status": "completed" if result.get("next_task") == "done" else "incomplete",
    }

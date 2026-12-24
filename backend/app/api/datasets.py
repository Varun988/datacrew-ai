"""Dataset profiling endpoint."""
from fastapi import APIRouter, File, HTTPException, UploadFile
from backend.app.services.ingestion import DatasetError, MAX_BYTES, profile_dataset

router = APIRouter(prefix="/datasets", tags=["Datasets"])

@router.post("/profile")
async def profile_upload(file: UploadFile = File(...)) -> dict:
    try:
        data = await file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(status_code=413, detail="File exceeds 10 MiB")
        try:
            return profile_dataset(file.filename or "", data)
        except DatasetError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        await file.close()

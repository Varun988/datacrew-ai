from fastapi import APIRouter

from backend.app.core.config import get_settings

router = APIRouter(tags=["System"])


@router.get("/health")
def health_check():
    settings = get_settings()

    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@router.get("/ready")
def readiness_check():
    return {
        "status": "ready"
    }
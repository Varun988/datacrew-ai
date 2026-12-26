from backend.app.api.unified_analysis import router as unified_router
from backend.app.api.sql_analysis import router as sql_analysis_router
from backend.app.api.agent_analysis import router as agent_analysis_router
from backend.app.api.datasets import router as datasets_router
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.app.api.health import router as health_router
from backend.app.core.config import get_settings
from backend.app.core.logging import configure_logging


def create_app() -> FastAPI:

    settings = get_settings()

    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
    )

    app.include_router(
        health_router,
        prefix="/api/v1",
    )

    @app.exception_handler(Exception)
    async def global_exception_handler(
        request: Request,
        exc: Exception,
    ):
        logging.exception(
            "Unhandled application error"
        )

        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred.",
            },
        )

    app.include_router(datasets_router, prefix="/api/v1")

    app.include_router(agent_analysis_router, prefix="/api/v1")

    app.include_router(sql_analysis_router, prefix="/api/v1")

    app.include_router(unified_router, prefix="/api/v1")

    return app


app = create_app()

# Milestone 12.5: opt-in single-user conversation endpoints
import os as _datacrew_os
if _datacrew_os.environ.get('DATACREW_ENABLE_CONVERSATIONS') == '1':
    from backend.app.api.conversations import router as _conversation_router
    app.include_router(_conversation_router, prefix='/api/v1')

# M16.2D.3: advanced SQL API exception handlers
from backend.app.services.advanced_sql_api_errors import register_advanced_sql_errors
register_advanced_sql_errors(app)

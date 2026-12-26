"""Safe, narrowly scoped FastAPI exception mapping for advanced SQL."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from backend.app.services.groq_reliability import AdvancedSQLPlannerError
from backend.app.services.advanced_sql_hardening import AdvancedSQLResultError


def register_advanced_sql_errors(app: FastAPI) -> None:
    """Register only advanced SQL exceptions; preserve normal API behavior."""
    @app.exception_handler(AdvancedSQLPlannerError)
    async def advanced_planner_error(request: Request, exc: AdvancedSQLPlannerError):
        temporary = str(exc) == "Advanced SQL planner temporarily unavailable"
        status = 503 if temporary else 502
        detail = ("Advanced analytics is temporarily unavailable. Please retry later."
                  if temporary else "Advanced analytics could not produce a valid query plan.")
        headers = {"Retry-After": "2"} if temporary else None
        return JSONResponse(status_code=status, content={"detail": detail}, headers=headers)

    @app.exception_handler(AdvancedSQLResultError)
    async def advanced_validation_error(request: Request, exc: AdvancedSQLResultError):
        # A failed server-side verification is not a client input error.
        return JSONResponse(status_code=500, content={"detail": "Advanced analytics verification failed."})

import asyncio
import json
from fastapi import FastAPI
from backend.app.services.advanced_sql_api_errors import register_advanced_sql_errors
from backend.app.services.groq_reliability import AdvancedSQLPlannerError
from backend.app.services.advanced_sql_hardening import AdvancedSQLResultError


def handle(exc):
    app = FastAPI()
    register_advanced_sql_errors(app)
    handler = app.exception_handlers[type(exc)]
    response = asyncio.run(handler(None, exc))
    return response.status_code, json.loads(response.body), response.headers


def test_rate_limit_exhaustion_maps_to_503():
    code, body, headers = handle(AdvancedSQLPlannerError("Advanced SQL planner temporarily unavailable"))
    assert code == 503
    assert headers["retry-after"] == "2"
    assert body == {"detail": "Advanced analytics is temporarily unavailable. Please retry later."}


def test_invalid_planner_response_maps_to_502():
    code, body, _ = handle(AdvancedSQLPlannerError("Advanced SQL planner could not produce a valid plan"))
    assert code == 502
    assert "query plan" in body["detail"]


def test_failed_metric_validation_maps_to_500():
    code, body, _ = handle(AdvancedSQLResultError("private data: revenue 999"))
    assert code == 500
    assert body == {"detail": "Advanced analytics verification failed."}


def test_error_payload_does_not_expose_secrets():
    for exc in (AdvancedSQLPlannerError("secret-token"), AdvancedSQLResultError("secret-token")):
        _, body, _ = handle(exc)
        assert "secret-token" not in str(body)


def test_other_handlers_are_untouched():
    app = FastAPI()
    existing = dict(app.exception_handlers)
    register_advanced_sql_errors(app)
    for key, value in existing.items():
        assert app.exception_handlers[key] is value

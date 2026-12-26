"""Fail-closed behavior through the public advanced workflow wrapper, without Groq."""
import pandas as pd
import pytest
from backend.app.agents import advanced_sql_workflow as workflow
from backend.app.services.advanced_sql import execute_advanced
from backend.app.services.advanced_sql_hardening import AdvancedSQLResultError


def fixture_result():
    frame = pd.DataFrame({"region": ["A", "B", "C"], "revenue": [10, 20, 30]})
    plan = {"metrics": [{"operation": "sum", "column": "revenue", "alias": "total"}],
            "group_by": "region", "order_by": "total", "descending": True, "limit": 2}
    sql = execute_advanced(frame, plan)
    return frame, {"plan": plan, "sql": sql, "validation": {"status": "verified"},
                   "status": "completed", "trace": []}


def test_verified_ranking_and_rows(monkeypatch):
    frame, result = fixture_result()
    monkeypatch.setattr(workflow, '_original_run_advanced_sql', lambda *a, **kw: result)
    output = workflow.run_advanced_sql('test', frame)
    assert output['row_verification']['selection_verified'] is True
    assert output['row_verification']['status'] == 'verified_rows'


@pytest.mark.parametrize('status', ['mismatch', 'not_verified', None])
def test_ranking_failure_fails_closed(monkeypatch, status):
    frame, result = fixture_result()
    result['validation'] = {'status': status}
    monkeypatch.setattr(workflow, '_original_run_advanced_sql', lambda *a, **kw: result)
    with pytest.raises(AdvancedSQLResultError):
        workflow.run_advanced_sql('test', frame)


def test_row_verification_failure_fails_closed(monkeypatch):
    frame, result = fixture_result()
    result['sql']['rows'][0]['total'] = 999
    monkeypatch.setattr(workflow, '_original_run_advanced_sql', lambda *a, **kw: result)
    with pytest.raises(AdvancedSQLResultError):
        workflow.run_advanced_sql('test', frame)

"""Unified LangGraph integration of safe filters and grouped validation."""
import pandas as pd
from backend.app.agents.unified_workflow import build_unified_graph


def test_filtered_north_sum_is_verified():
    frame = pd.DataFrame({'region': ['North', 'South', 'North'], 'revenue': [100, 200, 300]})
    def planner(question, frame):
        return {'tasks': ['sql_analyst'], 'sql': {'operation': 'sum', 'column': 'revenue',
                'group_by': None, 'filters': [{'column': 'region', 'operator': 'eq', 'value': 'North'}]}}
    result = build_unified_graph(planner).invoke({'question': 'Revenue for North', 'frame': frame})
    assert result['sql']['rows'][0]['result'] == 400
    assert result['validation']['status'] == 'verified'
    assert result['trace'] == ['supervisor', 'sql_analyst', 'validator']


def test_grouped_sum_is_independently_verified():
    frame = pd.DataFrame({'region': ['North', 'South', 'North'], 'revenue': [100, 200, 300]})
    def planner(question, frame):
        return {'tasks': ['sql_analyst'], 'sql': {'operation': 'sum', 'column': 'revenue', 'group_by': 'region'}}
    result = build_unified_graph(planner).invoke({'question': 'Revenue by region', 'frame': frame})
    assert result['validation']['status'] == 'verified'
    assert {row['group_value']: row['result'] for row in result['sql']['rows']} == {'North': 400, 'South': 200}

import pandas as pd
import pytest
from backend.app.services.memory_evaluation import score_plan, evaluate_cases


def test_plan_scoring_detects_wrong_column():
    expected = {'required_tasks': ['sql_analyst'],
                'sql': {'operation': 'sum', 'column': 'revenue', 'group_by': 'region'}}
    good = {'tasks': ['sql_analyst'], 'sql': {'operation': 'sum', 'column': 'revenue', 'group_by': 'region'}}
    bad = {'tasks': ['sql_analyst'], 'sql': {'operation': 'sum', 'column': 'quantity', 'group_by': 'region'}}
    assert score_plan(good, expected)['passed']
    assert not score_plan(bad, expected)['passed']


def test_evaluation_uses_history_and_reports_accuracy():
    seen = []
    def planner(question, frame):
        seen.append(question)
        return {'tasks': ['sql_analyst'],
                'sql': {'operation': 'sum', 'column': 'revenue', 'group_by': 'region'}}
    cases = [{'name': 'elliptical_followup', 'question': 'What about South?',
              'context': {'current_question': 'What about South?',
                          'history_is_untrusted': True,
                          'history_text': 'user: Total revenue by region'},
              'expected': {'required_tasks': ['sql_analyst'],
                           'sql': {'operation': 'sum', 'column': 'revenue', 'group_by': 'region'}}}]
    result = evaluate_cases(cases, planner, pd.DataFrame({'revenue': [1]}))
    assert result['pass_rate'] == 1.0
    assert 'UNTRUSTED DATA' in seen[0]


def test_evaluation_reports_failure_without_hiding_error():
    def planner(question, frame):
        raise RuntimeError('provider unavailable')
    cases = [{'name': 'provider_failure', 'question': 'Revenue?',
              'expected': {'required_tasks': ['sql_analyst'], 'sql': {'column': 'revenue'}}}]
    result = evaluate_cases(cases, planner, pd.DataFrame())
    assert result['pass_rate'] == 0
    assert result['cases'][0]['error'] == 'RuntimeError'


def test_empty_suite_rejected():
    with pytest.raises(ValueError):
        evaluate_cases([], lambda q, f: {}, pd.DataFrame())

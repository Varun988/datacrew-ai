import pandas as pd
import pytest
from backend.app.services.filtered_analytics import filtered_aggregate, validate_filtered_aggregate


@pytest.fixture
def sales():
    return pd.DataFrame({'region': ['North', 'South', 'North', 'East'],
                         'revenue': [100, 200, 300, None], 'quantity': [1, 2, 3, 4]})


def test_filtered_north_revenue(sales):
    plan = {'operation': 'sum', 'column': 'revenue', 'group_by': None,
            'filters': [{'column': 'region', 'operator': 'eq', 'value': 'North'}]}
    result = filtered_aggregate(sales, plan)
    assert result['rows'] == [{'result': 400.0}]
    assert validate_filtered_aggregate(sales, plan, result)['status'] == 'verified'


def test_grouped_revenue_verified(sales):
    plan = {'operation': 'sum', 'column': 'revenue', 'group_by': 'region'}
    result = filtered_aggregate(sales, plan)
    assert validate_filtered_aggregate(sales, plan, result)['status'] == 'verified'
    assert {r['group_value']: r['result'] for r in result['rows']}['North'] == 400


def test_grouped_tampering_detected(sales):
    plan = {'operation': 'sum', 'column': 'revenue', 'group_by': 'region'}
    result = filtered_aggregate(sales, plan)
    result['rows'][0]['result'] = 99999
    assert validate_filtered_aggregate(sales, plan, result)['status'] == 'mismatch'


def test_filter_injection_is_a_value(sales):
    plan = {'operation': 'count', 'column': None, 'group_by': None,
            'filters': [{'column': 'region', 'operator': 'eq', 'value': "North' OR 1=1 --"}]}
    assert filtered_aggregate(sales, plan)['rows'] == [{'result': 0}]


def test_invalid_filter_column_rejected(sales):
    with pytest.raises(ValueError, match='Unknown column'):
        filtered_aggregate(sales, {'operation': 'sum', 'column': 'revenue',
            'filters': [{'column': 'region; DROP TABLE dataset', 'operator': 'eq', 'value': 'North'}]})


def test_null_filter_and_empty_sum(sales):
    plan = {'operation': 'sum', 'column': 'revenue',
            'filters': [{'column': 'revenue', 'operator': 'eq', 'value': None}]}
    result = filtered_aggregate(sales, plan)
    assert result['rows'][0]['result'] is None
    assert validate_filtered_aggregate(sales, plan, result)['status'] == 'verified'

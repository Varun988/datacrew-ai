"""Safe DuckDB aggregations with parameterized equality filters and Pandas validation.

Standalone Milestone 13.1 engine. Existing endpoints are not changed yet.
"""
from __future__ import annotations
import math
import numbers
import pandas as pd
import duckdb

OPS = {'count': 'COUNT', 'sum': 'SUM', 'avg': 'AVG', 'min': 'MIN', 'max': 'MAX'}
MAX_GROUPS = 100


def identifier(frame: pd.DataFrame, column: str) -> str:
    if not isinstance(column, str) or column not in frame.columns:
        raise ValueError('Unknown column')
    return '"' + column.replace('"', '""') + '"'


def validate_plan(frame: pd.DataFrame, plan: dict) -> tuple:
    if not isinstance(plan, dict) or plan.get('operation') not in OPS:
        raise ValueError('Unsupported operation')
    op = plan['operation']
    col, group = plan.get('column'), plan.get('group_by')
    if col is None and op != 'count':
        raise ValueError('Aggregation column required')
    if col is not None:
        identifier(frame, col)
    if group is not None:
        identifier(frame, group)
    if op in ('sum', 'avg') and not pd.api.types.is_numeric_dtype(frame[col]):
        raise ValueError('Numeric column required')
    filters = plan.get('filters') or []
    if not isinstance(filters, list) or len(filters) > 3:
        raise ValueError('Up to three filters allowed')
    for filt in filters:
        if not isinstance(filt, dict) or filt.get('operator') != 'eq':
            raise ValueError('Only eq filters supported')
        identifier(frame, filt.get('column'))
        value = filt.get('value')
        if value is not None and (not isinstance(value, (str, int, float, bool)) or
                                  (isinstance(value, float) and not math.isfinite(value))):
            raise ValueError('Invalid filter value')
    return op, col, group, filters


def filtered_aggregate(frame: pd.DataFrame, plan: dict) -> dict:
    op, col, group, filters = validate_plan(frame, plan)
    expr = 'COUNT(*)' if op == 'count' and col is None else f'{OPS[op]}({identifier(frame, col)})'
    select = f'{identifier(frame, group)} AS group_value, ' if group else ''
    clauses, values = [], []
    for filt in filters:
        field = identifier(frame, filt['column'])
        value = filt.get('value')
        clauses.append(f'{field} IS NULL' if value is None else f'{field} = ?')
        if value is not None:
            values.append(value)
    where = (' WHERE ' + ' AND '.join(clauses)) if clauses else ''
    grouping = f' GROUP BY {identifier(frame, group)}' if group else ''
    query = f'SELECT {select}{expr} AS result FROM dataset{where}{grouping}'
    with duckdb.connect(database=':memory:') as conn:
        conn.register('dataset', frame)
        rows = conn.execute(query, values).fetchall()
    if len(rows) > MAX_GROUPS:
        raise ValueError('Too many groups')
    result_rows = ([{'group_value': key, 'result': value} for key, value in rows] if group
                   else [{'result': rows[0][0]}])
    return {'operation': op, 'column': col, 'group_by': group, 'filters': filters,
            'rows': result_rows, 'row_count': len(result_rows)}


def validate_filtered_aggregate(frame: pd.DataFrame, plan: dict, result: dict) -> dict:
    op, col, group, filters = validate_plan(frame, plan)
    subset = frame
    for filt in filters:
        series = subset[filt['column']]
        value = filt.get('value')
        subset = subset.loc[series.isna() if value is None else series.eq(value).fillna(False)]
    def aggregate(series):
        if op == 'count':
            return int(len(series)) if col is None else int(series[col].count())
        data = series[col]
        if op == 'sum':
            return data.sum(min_count=1)
        return {'avg': data.mean, 'min': data.min, 'max': data.max}[op]()
    def normalize(value):
        return None if pd.isna(value) else value
    def equal(a, b):
        a, b = normalize(a), normalize(b)
        if a is None or b is None:
            return a is None and b is None
        if isinstance(a, numbers.Number) and isinstance(b, numbers.Number):
            return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-9)
        return a == b
    rows = result.get('rows', [])
    if group is None:
        ok = len(rows) == 1 and equal(aggregate(subset), rows[0].get('result'))
    else:
        expected = {str(normalize(key)): aggregate(part) for key, part in subset.groupby(group, dropna=False)}
        actual = {str(normalize(row.get('group_value'))): row.get('result') for row in rows}
        ok = len(rows) == len(expected) and set(actual) == set(expected) and all(
            equal(expected[key], actual[key]) for key in expected)
    return {'status': 'verified' if ok else 'mismatch'}

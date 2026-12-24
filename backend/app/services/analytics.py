"""Safe, allowlisted analytical operations over an in-memory DataFrame."""
import duckdb
import pandas as pd

OPERATIONS = {"count", "sum", "avg", "min", "max"}
MAX_GROUPS = 100

class AnalyticsError(ValueError):
    """Invalid analytical request."""


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def run_aggregate(frame: pd.DataFrame, operation: str, column: str | None = None,
                  group_by: str | None = None) -> dict:
    """Execute a fixed SQL template; callers never provide executable SQL."""
    if operation not in OPERATIONS:
        raise AnalyticsError("Unsupported operation")
    if frame.empty:
        raise AnalyticsError("Dataset is empty")
    if len(frame) > 100000 or len(frame.columns) > 200:
        raise AnalyticsError("Dataset exceeds analytics limits")
    if not frame.columns.is_unique or not all(isinstance(c, str) for c in frame.columns):
        raise AnalyticsError("Columns must have unique string names")
    if column is not None and column not in frame.columns:
        raise AnalyticsError("Unknown analytical column")
    if operation != "count":
        if column not in frame.columns:
            raise AnalyticsError("Unknown analytical column")
        if not pd.api.types.is_numeric_dtype(frame[column]):
            raise AnalyticsError("Aggregate requires a numeric column")
    if group_by is not None and group_by not in frame.columns:
        raise AnalyticsError("Unknown grouping column")
    if operation == "count":
        expr = 'COUNT(*)' if column is None else f'COUNT({quote_identifier(column)})'
    else:
        expr = f'{operation.upper()}({quote_identifier(column)})'
    select = f'{expr} AS result'
    group_sql = ''
    if group_by is not None:
        group = quote_identifier(group_by)
        select = f'{group} AS group_value, ' + select
        group_sql = f' GROUP BY {group} ORDER BY {group} LIMIT {MAX_GROUPS + 1}'
    query = f'SELECT {select} FROM dataset{group_sql}'
    conn = duckdb.connect(database=':memory:')
    try:
        conn.register('dataset', frame)
        cursor = conn.execute(query)
        names = [d[0] for d in cursor.description]
        records = [dict(zip(names, row)) for row in cursor.fetchall()]
    except duckdb.Error as exc:
        raise AnalyticsError("Analytical query failed") from exc
    finally:
        conn.close()
    if len(records) > MAX_GROUPS:
        raise AnalyticsError("Too many groups; refine the analysis")
    return {"operation": operation, "column": column, "group_by": group_by,
            "rows": records, "row_count": len(records)}

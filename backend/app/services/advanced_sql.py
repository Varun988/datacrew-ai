"""Safe multi-metric DuckDB analytics, standalone until workflow integration."""
from typing import Literal
import duckdb
import pandas as pd
from pydantic import BaseModel, Field, model_validator

class Metric(BaseModel):
    operation: Literal["count", "sum", "avg", "min", "max"]
    column: str | None = None
    alias: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,39}$")

class AdvancedSQLPlan(BaseModel):
    metrics: list[Metric] = Field(min_length=1, max_length=5)
    group_by: str | None = None
    order_by: str | None = None
    descending: bool = True
    limit: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def validate_aliases(self):
        aliases = [m.alias for m in self.metrics]
        if len(set(aliases)) != len(aliases):
            raise ValueError("Duplicate metric aliases")
        if self.order_by is not None and self.order_by not in aliases:
            raise ValueError("Sort field must be a metric alias")
        return self

def quote(name):
    return '"' + name.replace('"', '""') + '"'

def execute_advanced(frame: pd.DataFrame, plan: dict) -> dict:
    spec = AdvancedSQLPlan.model_validate(plan)
    if frame.empty or len(frame) > 100000 or len(frame.columns) > 200:
        raise ValueError("Dataset empty or exceeds limits")
    if not frame.columns.is_unique or not all(isinstance(c, str) for c in frame.columns):
        raise ValueError("Dataset columns must be unique strings")
    if spec.group_by is not None and spec.group_by not in frame.columns:
        raise ValueError("Unknown grouping column")
    expressions=[]
    for metric in spec.metrics:
        if metric.column is not None and metric.column not in frame.columns:
            raise ValueError("Unknown metric column")
        if metric.operation != "count":
            if metric.column is None or not pd.api.types.is_numeric_dtype(frame[metric.column]):
                raise ValueError("Numeric metric column required")
        expr = "COUNT(*)" if metric.operation == "count" and metric.column is None else f"{metric.operation.upper()}({quote(metric.column)})"
        expressions.append(f"{expr} AS {quote(metric.alias)}")
    group = quote(spec.group_by) if spec.group_by else None
    select = ([f"{group} AS group_value"] if group else []) + expressions
    query = "SELECT " + ", ".join(select) + " FROM dataset"
    if group:
        query += f" GROUP BY {group}"
    if spec.order_by:
        query += f" ORDER BY {quote(spec.order_by)} {'DESC' if spec.descending else 'ASC'} NULLS LAST"
        if group:
            query += ", group_value ASC NULLS LAST"
    elif group:
        query += " ORDER BY group_value ASC NULLS LAST"
    query += " LIMIT ?"
    with duckdb.connect(database=":memory:") as conn:
        conn.register("dataset", frame)
        cursor=conn.execute(query,[spec.limit])
        names=[c[0] for c in cursor.description]
        rows=[dict(zip(names,row)) for row in cursor.fetchall()]
    return {"rows":rows,"row_count":len(rows),"advanced_plan":spec.model_dump()}

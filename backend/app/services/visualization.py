"""Validated chart specifications for a frontend; no server-side image rendering."""
import json
import pandas as pd
import plotly.express as px
import plotly.io as pio

class VisualizationError(ValueError):
    pass

def build_chart(frame: pd.DataFrame, kind: str, x: str, y: str | None = None,
                sql_result: dict | None = None) -> dict:
    if kind not in {"bar", "scatter", "histogram"}:
        raise VisualizationError("Unsupported chart type")
    if x not in frame.columns:
        raise VisualizationError("Unknown x column")
    if kind in {"bar", "scatter"}:
        if y not in frame.columns or not pd.api.types.is_numeric_dtype(frame[y]):
            raise VisualizationError("A numeric y column is required")
    if kind == "scatter":
        if not pd.api.types.is_numeric_dtype(frame[x]):
            raise VisualizationError("Scatter x must be numeric")
        source = frame[[x, y]].dropna().head(1000)
        fig = px.scatter(source, x=x, y=y, title=f"{y} vs {x}")
        provenance = "sampled_rows_max_1000"
    elif kind == "histogram":
        if not pd.api.types.is_numeric_dtype(frame[x]):
            raise VisualizationError("Histogram x must be numeric")
        source = frame[[x]].dropna().head(1000)
        fig = px.histogram(source, x=x, title=f"Distribution of {x}")
        provenance = "sampled_rows_max_1000"
    else:
        if sql_result and sql_result.get("group_by") == x and sql_result.get("column") == y and sql_result.get("operation") == "sum":
            rows = sql_result["rows"]
            source = pd.DataFrame({x: [r["group_value"] for r in rows],
                                   y: [r["result"] for r in rows]})
            provenance = "duckdb_sql_result"
        else:
            source = frame.groupby(x, dropna=False)[y].sum(min_count=1).reset_index().head(100)
            provenance = "pandas_grouped_sum_max_100"
        fig = px.bar(source, x=x, y=y, title=f"Total {y} by {x}")
    return {"kind": kind, "x": x, "y": y, "provenance": provenance,
            "plotly": json.loads(pio.to_json(fig, validate=True))}

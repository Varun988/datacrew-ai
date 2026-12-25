"""Bounded, deterministic statistical calculations on numeric DataFrame columns."""
import math
import pandas as pd

class StatisticsError(ValueError):
    pass

def calculate(frame: pd.DataFrame, operation: str, column: str,
              second_column: str | None = None) -> dict:
    if operation not in {"mean", "median", "std", "correlation", "outliers_iqr"}:
        raise StatisticsError("Unsupported statistical operation")
    if frame.empty or len(frame) > 100000 or len(frame.columns) > 200:
        raise StatisticsError("Dataset is empty or exceeds limits")
    if column not in frame.columns or not pd.api.types.is_numeric_dtype(frame[column]):
        raise StatisticsError("A valid numeric column is required")
    series = frame[column].dropna()
    if series.empty:
        raise StatisticsError("Column has no non-missing values")
    if operation == "correlation":
        if second_column not in frame.columns or not pd.api.types.is_numeric_dtype(frame[second_column]):
            raise StatisticsError("Correlation requires a second numeric column")
        pair = frame[[column, second_column]].dropna()
        if len(pair) < 2 or pair[column].nunique() < 2 or pair[second_column].nunique() < 2:
            raise StatisticsError("Correlation requires at least two varying paired observations")
        value = float(pair[column].corr(pair[second_column]))
        count = len(pair)
    elif operation == "outliers_iqr":
        q1, q3 = series.quantile([0.25, 0.75])
        spread = q3 - q1
        low, high = q1 - 1.5 * spread, q3 + 1.5 * spread
        value = int(((series < low) | (series > high)).sum())
        count = len(series)
    else:
        value = float({"mean": series.mean, "median": series.median,
                       "std": series.std}.get(operation, series.mean)())
        count = len(series)
    if isinstance(value, float) and not math.isfinite(value):
        raise StatisticsError("Statistic is undefined for this dataset")
    return {"operation": operation, "column": column, "second_column": second_column,
            "value": value, "observations": count}

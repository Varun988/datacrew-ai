"""Deterministic profiling for bounded CSV and Excel uploads."""
from io import BytesIO
from pathlib import Path
import pandas as pd

MAX_BYTES = 10 * 1024 * 1024

class DatasetError(ValueError):
    pass

def profile_dataset(filename: str, data: bytes) -> dict:
    ext = Path(filename).suffix.lower()
    if ext not in {".csv", ".xlsx"}:
        raise DatasetError("Only CSV and XLSX are supported")
    if not data or len(data) > MAX_BYTES:
        raise DatasetError("File must be nonempty and at most 10 MiB")
    try:
        if ext == ".csv":
            frame = pd.read_csv(BytesIO(data), nrows=100001)
        else:
            frame = pd.read_excel(BytesIO(data), engine="openpyxl", nrows=100001)
    except Exception as exc:
        raise DatasetError("Unable to parse dataset") from exc
    if len(frame) > 100000 or len(frame.columns) > 200:
        raise DatasetError("Dataset exceeds row or column limits")
    return {
        "filename": Path(filename).name,
        "rows": len(frame),
        "columns": [
            {"name": str(name), "dtype": str(frame.iloc[:, i].dtype),
             "missing": int(frame.iloc[:, i].isna().sum())}
            for i, name in enumerate(frame.columns)
        ],
        "note": "XLSX profiling uses the first worksheet; uploaded data is not persisted",
    }

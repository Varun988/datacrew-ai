"""Dataset profiling regression tests."""
from io import BytesIO
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.services.ingestion import DatasetError, profile_dataset

def test_csv_zero_and_missing():
    result = profile_dataset("sales.csv", b"sales,region\n0,North\n,South\n")
    assert result["rows"] == 2
    assert result["columns"][0]["missing"] == 1

def test_excel():
    output = BytesIO()
    pd.DataFrame({"amount": [0, 5]}).to_excel(output, index=False)
    assert profile_dataset("sales.xlsx", output.getvalue())["rows"] == 2

@pytest.mark.parametrize("filename,data", [("bad.exe", b"x"), ("empty.csv", b"")])
def test_invalid(filename, data):
    with pytest.raises(DatasetError):
        profile_dataset(filename, data)

def test_api():
    client = TestClient(create_app())
    response = client.post("/api/v1/datasets/profile", files={"file": ("a.csv", b"value\n1\n2\n", "text/csv")})
    assert response.status_code == 200
    assert response.json()["rows"] == 2

def test_api_rejects_extension():
    client = TestClient(create_app())
    response = client.post("/api/v1/datasets/profile", files={"file": ("bad.exe", b"abc")})
    assert response.status_code == 422

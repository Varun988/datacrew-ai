"""Demonstrate durable dataset IDs without changing the existing API."""
from pathlib import Path
from backend.app.services.dataset_registry import DatasetRegistry

if __name__ == "__main__":
    store = DatasetRegistry(Path(".datacrew/datasets"))
    result = store.register("example.csv", b"region,revenue\nNorth,100\nSouth,200\n")
    print({"dataset_id": result["dataset_id"], "size_bytes": result["size_bytes"], "sha256": result["sha256"]})
    print("Read back:", DatasetRegistry(Path(".datacrew/datasets")).read(result["dataset_id"]).decode())

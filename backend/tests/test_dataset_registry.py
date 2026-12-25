import hashlib
import pytest
from backend.app.services.dataset_registry import DatasetRegistry, DatasetRegistryError


def test_register_and_read_after_new_instance(tmp_path):
    store = DatasetRegistry(tmp_path / "datasets")
    data = b"product,revenue\nA,100\n"
    metadata = store.register("sales.csv", data)
    assert len(metadata["dataset_id"]) == 32
    assert metadata["sha256"] == hashlib.sha256(data).hexdigest()
    reopened = DatasetRegistry(tmp_path / "datasets")
    assert reopened.read(metadata["dataset_id"]) == data
    assert reopened.get_path(metadata["dataset_id"]).suffix == ".csv"


def test_rejects_invalid_uploads(tmp_path):
    store = DatasetRegistry(tmp_path)
    for name, content in [("../evil.csv", b"a"), ("x.exe", b"a"), ("x.csv", b""), ("folder\\x.csv", b"a")]:
        with pytest.raises(DatasetRegistryError):
            store.register(name, content)


def test_rejects_bad_id_and_detects_corruption(tmp_path):
    store = DatasetRegistry(tmp_path)
    with pytest.raises(DatasetRegistryError):
        store.read("../etc/passwd")
    meta = store.register("sales.csv", b"x,y\n1,2\n")
    store.get_path(meta["dataset_id"]).write_bytes(b"changed")
    with pytest.raises(DatasetRegistryError, match="checksum"):
        store.read(meta["dataset_id"])


def test_delete(tmp_path):
    store = DatasetRegistry(tmp_path)
    meta = store.register("sales.xlsx", b"test")
    store.delete(meta["dataset_id"])
    with pytest.raises(FileNotFoundError):
        store.get_metadata(meta["dataset_id"])

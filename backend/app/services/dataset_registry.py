"""Local dataset storage. Store only dataset IDs in checkpointed graph state.

Single-host development implementation, not a multi-tenant storage service.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import uuid

MAX_DATASET_BYTES = 20 * 1024 * 1024
ALLOWED_SUFFIXES = {".csv", ".xlsx"}
_ID = re.compile(r"^[0-9a-f]{32}$")

class DatasetRegistryError(ValueError):
    pass

class DatasetRegistry:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _id(self, dataset_id: str) -> str:
        if not isinstance(dataset_id, str) or not _ID.fullmatch(dataset_id):
            raise DatasetRegistryError("Invalid dataset ID")
        return dataset_id

    def register(self, filename: str, content: bytes) -> dict:
        if not isinstance(filename, str) or not filename or "\x00" in filename:
            raise DatasetRegistryError("Invalid filename")
        # Reject path components instead of silently accepting arbitrary paths.
        if filename != Path(filename).name or "\\" in filename:
            raise DatasetRegistryError("Filename must not contain a path")
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise DatasetRegistryError("Only CSV and XLSX are supported")
        if not isinstance(content, bytes) or not (0 < len(content) <= MAX_DATASET_BYTES):
            raise DatasetRegistryError("Dataset must be 1 byte to 20 MiB")
        dataset_id = uuid.uuid4().hex
        folder = self.root / dataset_id
        folder.mkdir(mode=0o700)
        data_path = folder / ("data" + suffix)
        metadata = {
            "dataset_id": dataset_id,
            "original_filename": filename,
            "extension": suffix,
            "size_bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
        try:
            # Exclusive creation: never overwrite an existing dataset.
            with data_path.open("xb") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            (folder / "metadata.json").write_text(json.dumps(metadata, sort_keys=True), encoding="utf-8")
        except Exception:
            data_path.unlink(missing_ok=True)
            (folder / "metadata.json").unlink(missing_ok=True)
            folder.rmdir()
            raise
        return metadata

    def get_metadata(self, dataset_id: str) -> dict:
        dataset_id = self._id(dataset_id)
        path = self.root / dataset_id / "metadata.json"
        if not path.is_file():
            raise FileNotFoundError("Dataset not found")
        metadata = json.loads(path.read_text(encoding="utf-8"))
        if metadata.get("dataset_id") != dataset_id or metadata.get("extension") not in ALLOWED_SUFFIXES:
            raise DatasetRegistryError("Invalid dataset metadata")
        return metadata

    def get_path(self, dataset_id: str) -> Path:
        metadata = self.get_metadata(dataset_id)
        path = self.root / dataset_id / ("data" + metadata["extension"])
        if not path.is_file() or path.is_symlink():
            raise FileNotFoundError("Dataset file not found")
        return path

    def read(self, dataset_id: str) -> bytes:
        metadata = self.get_metadata(dataset_id)
        path = self.get_path(dataset_id)
        data = path.read_bytes()
        if len(data) != metadata["size_bytes"] or hashlib.sha256(data).hexdigest() != metadata["sha256"]:
            raise DatasetRegistryError("Dataset checksum mismatch")
        return data

    def delete(self, dataset_id: str) -> None:
        metadata = self.get_metadata(dataset_id)
        folder = self.root / dataset_id
        (folder / ("data" + metadata["extension"])).unlink(missing_ok=True)
        (folder / "metadata.json").unlink(missing_ok=True)
        folder.rmdir()

import hashlib
import json
from datetime import datetime
from pathlib import Path

from mlops.traceability import (
    dataset_sha256,
    build_metadata,
    get_git_commit,
    get_git_dirty,
)

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "mlops/datasets/evaluation_dataset.json"


def test_dataset_sha256(tmp_path):
    path = tmp_path / "dataset.json"
    path.write_bytes(b"test")

    expected = hashlib.sha256(b"test").hexdigest()

    assert dataset_sha256(path) == expected


def test_dataset_hash_changes(tmp_path):
    path = tmp_path / "dataset.json"

    path.write_bytes(b"version1")
    first_hash = dataset_sha256(path)

    path.write_bytes(b"version2")
    second_hash = dataset_sha256(path)

    assert first_hash != second_hash


def test_metadata_configuration():
    metadata = build_metadata(
        "test-run",
        DATASET,
        {"requested_top_k": 4},
        {"keyword_accuracy": 0.8},
    )

    assert metadata["run_id"] == "test-run"
    assert metadata["configuration"]["requested_top_k"] == 4
    assert metadata["metrics"]["keyword_accuracy"] == 0.8
    assert len(metadata["dataset"]["sha256"]) == 64


def test_metadata_serialization():
    metadata = build_metadata(
        "test-run", DATASET, {}, {}
    )

    assert json.loads(json.dumps(metadata)) == metadata
    assert datetime.fromisoformat(
        metadata["timestamp_utc"]
    ).tzinfo is not None


def test_git_commit():
    commit = get_git_commit()

    assert commit is None or len(commit) == 40


def test_git_dirty():
    result = get_git_dirty()

    assert result is None or isinstance(result, bool)

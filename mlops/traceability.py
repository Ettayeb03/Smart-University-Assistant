import hashlib
import subprocess
import platform
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def get_git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def get_git_dirty():
    try:
        result = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
        return bool(result.strip())
    except (OSError, subprocess.SubprocessError):
        return None


def dataset_sha256(path):
    return hashlib.sha256(
        Path(path).read_bytes()
    ).hexdigest()


def build_metadata(run_id, dataset_path, params, metrics):
    return {
        "schema_version": 1,
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": get_git_commit(),
        "git_tracked_files_modified": get_git_dirty(),
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "dataset": {
            "path": Path(dataset_path).relative_to(ROOT).as_posix(),
            "sha256": dataset_sha256(dataset_path),
        },
        "configuration": params,
        "metrics": metrics,
    }
